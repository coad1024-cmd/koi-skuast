"""Live HTTP and Playwright Chromium acceptance tests for http://127.0.0.1:8353."""
import json
import pathlib
import unittest
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "graph" / "web"
BASE_URL = "http://127.0.0.1:8353"
CHROMIUM_PATH = "/usr/bin/chromium-browser"


def _fetch(path):
    with urllib.request.urlopen(BASE_URL + path, timeout=10) as resp:
        return resp.status, resp.read().decode("utf-8")


class TestLiveHTTPParity(unittest.TestCase):
    def test_static_and_api_endpoints_200_and_disk_parity(self):
        for path, disk_path in [
            ("/affiliations.html", WEB_DIR / "affiliations.html"),
            ("/affiliations.json", WEB_DIR / "affiliations.json"),
            ("/", WEB_DIR / "index.html"),
        ]:
            with self.subTest(path=path):
                status, body = _fetch(path)
                self.assertEqual(status, 200)
                self.assertEqual(body, disk_path.read_text())

        for api_path in ("/api/tree", "/api/schema", "/api/affiliations/summary"):
            with self.subTest(path=api_path):
                status, body = _fetch(api_path)
                self.assertEqual(status, 200)
                payload = json.loads(body)
                self.assertIsInstance(payload, dict)

        schema_payload = json.loads(_fetch("/api/schema")[1])
        self.assertIn("institution_group", schema_payload.get("kinds") or {})

        tree_payload = json.loads(_fetch("/api/tree")[1])
        self.assertGreater((tree_payload.get("counters") or {}).get("affiliations_orgs", 0), 1261)

        summary_payload = json.loads(_fetch("/api/affiliations/summary")[1])
        disk_affil = json.loads((WEB_DIR / "affiliations.json").read_text())
        self.assertEqual(
            (summary_payload.get("counts") or summary_payload.get("meta", {}).get("counts") or {}).get("organizations"),
            len(disk_affil.get("organizations") or []),
        )


class TestPlaywrightUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._pw = sync_playwright().start()
        cls.browser = cls._pw.chromium.launch(headless=True, executable_path=CHROMIUM_PATH)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls._pw.stop()

    def _new_tracked_page(self):
        page = self.browser.new_page(viewport={"width": 1440, "height": 900})
        errors = {"console": [], "page": [], "http": []}
        page.on("console", lambda m: errors["console"].append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors["page"].append(str(e)))
        page.on(
            "response",
            lambda r: errors["http"].append((r.status, r.url))
            if r.url.startswith(BASE_URL) and r.status >= 400
            else None,
        )
        return page, errors

    def _assert_clean(self, errors):
        self.assertEqual(errors["console"], [], f"Console errors: {errors['console']}")
        self.assertEqual(errors["page"], [], f"Page errors: {errors['page']}")
        self.assertEqual(errors["http"], [], f"HTTP >=400 errors: {errors['http']}")

    def test_affiliations_directory_decluttered_default_and_interactions(self):
        page, errors = self._new_tracked_page()
        try:
            page.goto(f"{BASE_URL}/affiliations.html", wait_until="networkidle")
            page.wait_for_function("() => !document.getElementById('filters').hidden")

            count_text = page.locator("#count").inner_text()
            self.assertNotIn("Loading", count_text)
            self.assertEqual(page.locator("#groupBy").input_value(), "type")
            self.assertEqual(page.locator("#layerMode").input_value(), "all")

            buckets = page.locator("details.group-bucket")
            self.assertGreater(buckets.count(), 0)
            open_buckets = page.locator("details.group-bucket[open]").count()
            self.assertEqual(open_buckets, 0, "Default unfiltered directory view must start collapsed/decluttered")

            # Layer-1 compact mode
            page.select_option("#layerMode", "layer1")
            page.locator("details.group-bucket").first.locator("summary").click()
            self.assertEqual(page.locator(".raw-affiliations").count(), 0)

            # Layer-2 pivoted entity index
            page.select_option("#layerMode", "layer2")
            self.assertGreater(page.locator("#results details").count(), 0)
            l2_count = page.locator("#count").inner_text()
            self.assertTrue(len(l2_count.strip()) > 0)

            # Back to all layers + flat list + scholarly raw affiliation toggle
            page.select_option("#layerMode", "all")
            page.select_option("#groupBy", "flat")
            page.fill("#query", "Aalborg")
            page.wait_for_function("() => document.querySelectorAll('details.entity').length >= 1")
            entity = page.locator("details.entity").first
            entity.locator("summary").click()
            raw_toggle = entity.locator("details.raw-affiliations")
            self.assertGreater(raw_toggle.count(), 0)
            self.assertFalse(raw_toggle.first.evaluate("el => el.open"))
            raw_toggle.first.locator("summary").click()
            self.assertTrue(raw_toggle.first.evaluate("el => el.open"))
            self.assertIn("Aalborg", raw_toggle.first.inner_text())

            # Multi-facet filters inside #advanced-filters + reset
            adv = page.locator("#advanced-filters")
            if adv.count() and not adv.evaluate("el => el.open"):
                adv.locator("summary").click()
            for selector in ("#type", "#status", "#category", "#lifecycle", "#subunit", "#domain", "#work", "#district", "#country"):
                self.assertGreater(page.locator(selector).count(), 0, f"Missing filter {selector}")
            page.click("#reset-filters")
            self.assertEqual(page.locator("#query").input_value(), "")
            self._assert_clean(errors)
        finally:
            page.close()

    def test_affiliations_url_deep_link_hydration_and_auto_expand(self):
        for query_str, check_sel, expected_val in [
            ("?q=INFLIBNET", "#query", "INFLIBNET"),
            ("?domain=postharvest", "#domain", "postharvest"),
            ("?type=Government%20or%20public%20body", "#type", "Government or public body"),
        ]:
            with self.subTest(query_str=query_str):
                page, errors = self._new_tracked_page()
                try:
                    page.goto(f"{BASE_URL}/affiliations.html{query_str}", wait_until="networkidle")
                    page.wait_for_function("() => !document.getElementById('filters').hidden")
                    self.assertEqual(page.locator(check_sel).input_value(), expected_val)
                    if page.locator("details.group-bucket").count() > 0:
                        self.assertGreater(page.locator("details.group-bucket[open]").count(), 0)
                    self._assert_clean(errors)
                finally:
                    page.close()

    def test_ecosystem_graph_controls_sector_clicks_and_line_connections(self):
        page, errors = self._new_tracked_page()
        try:
            page.goto(f"{BASE_URL}/", wait_until="networkidle")
            page.wait_for_function("() => document.querySelectorAll('#counters > div').length >= 8")

            box = page.locator("#graph").bounding_box()
            self.assertIsNotNone(box)
            self.assertGreater(box["width"], 200)
            self.assertGreater(box["height"], 200)

            self.assertGreater(page.locator("#legend").inner_text().find("Institutional network"), -1)
            self.assertGreater(page.locator("#layer-controls").count(), 0)

            # Toggle layer controls and legend buttons without error
            for btn in page.locator("#layer-controls input, #layer-controls button").all():
                btn.click()
                btn.click()
            page.locator("#legend .tog").first.click()
            page.locator("#legend .tog").first.click()

            # Sample clicks across canvas to exercise sector/group picking without 404s
            for rx, ry in [(0.3, 0.35), (0.7, 0.35), (0.35, 0.65), (0.65, 0.65), (0.5, 0.3), (0.5, 0.7)]:
                page.mouse.click(box["x"] + box["width"] * rx, box["y"] + box["height"] * ry)
                page.wait_for_timeout(120)

            # Ask the graph + open a line with institutional connections
            page.locator(".eg").first.click()
            page.wait_for_function("() => document.querySelectorAll('#loglist .row').length >= 1")

            # Pick a line known to have institutional_connections via /api/line
            schema_data = json.loads(_fetch("/api/schema")[1])
            chosen_line = None
            for line_obj in schema_data["lines"]:
                detail = json.loads(_fetch(f"/api/line/{line_obj['key']}")[1])
                if (detail.get("institutional_connections") or {}).get("total", 0) > 0:
                    chosen_line = line_obj["key"]
                    break
            self.assertIsNotNone(chosen_line, "Expected at least one research line with institutional_connections")
            page.select_option("#line", chosen_line)
            page.click("#goline")
            page.wait_for_function(
                "() => document.getElementById('branch').innerText.toLowerCase().includes('institutional')"
            )
            self._assert_clean(errors)
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
