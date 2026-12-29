"""Black-box acceptance and regression tests for the SKUAST-K affiliations pipeline."""
import json
import pathlib
import subprocess
import sys
import unittest
from collections import defaultdict
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
GRAPH_DIR = ROOT / "graph"
DATA_DIR = GRAPH_DIR / "data"
BATCHES_DIR = DATA_DIR / "affiliations"
OUTPUT_JSON = GRAPH_DIR / "web" / "affiliations.json"
SEARCH_LOG = DATA_DIR / "public_services_search_log.json"
LAYER2_OVERLAY = DATA_DIR / "affiliations_layer2_enrichment.json"
ECOSYSTEM_SEED = GRAPH_DIR / "ecosystem_seed.json"

sys.path.insert(0, str(GRAPH_DIR))
import research  # noqa: E402
import schema  # noqa: E402

VALID_STATUSES = {"Documented", "Indexed", "Listed", "Lead"}
VALID_TYPE_GROUPS = {
    "University, college or school",
    "Research institute or lab",
    "Government or public body",
    "Company or firm",
    "Association or nonprofit",
    "International organization",
    "Other",
}
MANDATORY_R1_TARGETS = [
    "All India Radio",
    "Doordarshan",
    "Prasar Bharati",
    "Thomson Reuters",
    "Elsevier",
    "British Council",
    "UNDP",
    "FAO",
    "UNICEF",
    "UNESCO",
]
BASELINE_PUBLIC_SERVICES_RECORDS = {
    ("INFLIBNET Centre", "https://skuastkashmir.ac.in/frmPDF.aspx?FN=circular+for+uploading+thesis+26032025.pdf#page=1"),
    ("CABI", "https://skuastkashmir.ac.in/library/pages/information-base-annual-progress-reports.html"),
    ("EBSCO Information Services", "https://skuastkashmir.ac.in/library/pages/information-base-annual-progress-reports.html"),
    ("Datanet India Limited", "https://skuastkashmir.ac.in/library/pages/collection-e-repository.html"),
    ("National Agricultural Education Accreditation Board (NAEAB)", "https://skuastkashmir.ac.in/frmPDF.aspx?FN=20_ranking-compressed.pdf#page=65"),
    ("Centre of Excellence for Dairy Skills in India (CEDSI)", "https://epaper.kashmirobserver.net/uploads/epaper/2021-12/61ca18efc746d.pdf#page=3"),
    ("Agriculture Skill Council of India (ASCI)", "https://epaper.kashmirobserver.net/uploads/epaper/2021-12/61ca18efc746d.pdf#page=3"),
}
NEW_REQUIRED_STATUS_FILES = {
    "regulatory_accreditation.json",
    "procurement_finance.json",
    "historical_press_disclosures.json",
}
BASELINE_BATCH_FILES = {
    "scholarly_network.json",
    "scholarly_expansion.json",
    "university_records.json",
    "government_extension.json",
    "industry.json",
    "civic_partner_records.json",
    "public_services.json",
}
BASELINE_SEED_KEYS = {
    "patents",
    "publications",
    "technologies",
    "units",
    "programmes",
    "people",
    "startups",
    "incubation",
    "faculties",
    "divisions",
    "staff",
    "collaborations",
    "funded_projects",
    "schemes",
    "startup_funding",
    "funding_programmes",
    "funding_not_found",
    "enterprises",
    "enterprise_counts",
    "enterprise_conflicts",
    "departments",
}
BASELINE_COUNTER_KEYS = {
    "lines",
    "answered",
    "gaps",
    "unfunded",
    "dark",
    "patents",
    "publications",
    "people",
    "units",
    "unclassified",
    "funding_programmes",
    "enterprises",
    "departments",
    "requests",
}


def _validate_ecosystem_hooks(hooks, context):
    if hooks is None:
        return
    if not isinstance(hooks, dict):
        raise AssertionError(f"{context}: ecosystem_hooks must be dict or None, got {type(hooks).__name__}")
    for d in hooks.get("domains") or []:
        if d not in schema.DOMAINS:
            raise AssertionError(f"{context}: unknown domain key {d!r}")
    for w in hooks.get("works") or []:
        if w not in schema.WORK_BY_KEY:
            raise AssertionError(f"{context}: unknown work key {w!r}")
    for dist in hooks.get("districts") or []:
        if dist not in schema.DISTRICTS:
            raise AssertionError(f"{context}: unknown district key {dist!r}")


class TestBatchInputsAndSearchLog(unittest.TestCase):
    def test_all_affiliation_batches_valid(self):
        batch_files = sorted(BATCHES_DIR.glob("*.json"))
        self.assertGreaterEqual(len(batch_files), 7)
        for path in batch_files:
            with self.subTest(batch=path.name):
                rows = json.loads(path.read_text())
                self.assertIsInstance(rows, list, f"{path.name} must be a JSON list")
                self.assertGreater(len(rows), 0, f"{path.name} must not be empty")
                for idx, row in enumerate(rows):
                    ctx = f"{path.name}[{idx}]"
                    self.assertIsInstance(row, dict, ctx)
                    for req in ("name", "type", "relationship", "description", "url", "locator"):
                        val = row.get(req)
                        self.assertIsInstance(val, str, f"{ctx}.{req} must be str")
                        self.assertTrue(val.strip(), f"{ctx}.{req} must be non-empty")
                    parsed = urlsplit(row["url"])
                    self.assertIn(parsed.scheme, {"http", "https"}, f"{ctx}.url bad scheme")
                    self.assertTrue(parsed.hostname, f"{ctx}.url missing hostname")
                    self.assertIn("date", row, f"{ctx} missing 'date' key")
                    date_val = row["date"]
                    if date_val is not None:
                        self.assertIsInstance(date_val, str, f"{ctx}.date must be str or None")
                        self.assertTrue(date_val.strip(), f"{ctx}.date must not be empty string")

                    is_new_file = path.name in NEW_REQUIRED_STATUS_FILES or path.name not in BASELINE_BATCH_FILES
                    is_new_pub_svc = (
                        path.name == "public_services.json"
                        and (row["name"], row["url"]) not in BASELINE_PUBLIC_SERVICES_RECORDS
                    )
                    if is_new_file or is_new_pub_svc:
                        self.assertIn(row.get("status"), VALID_STATUSES, f"{ctx} requires explicit valid status")
                    elif "status" in row and row["status"] is not None:
                        self.assertIn(row["status"], VALID_STATUSES, f"{ctx}.status invalid")

                    _validate_ecosystem_hooks(row.get("ecosystem_hooks"), ctx)

    def test_public_services_search_log(self):
        self.assertTrue(SEARCH_LOG.exists(), f"Missing {SEARCH_LOG}")
        log = json.loads(SEARCH_LOG.read_text())
        self.assertIsInstance(log.get("targets"), list)
        by_target = {t.get("target"): t for t in log["targets"] if isinstance(t, dict)}
        for target_name in MANDATORY_R1_TARGETS:
            with self.subTest(target=target_name):
                self.assertIn(target_name, by_target, f"Missing mandatory target {target_name}")
                entry = by_target[target_name]
                self.assertIn(entry.get("outcome"), {"verified_records", "zero_findings", "lead_only"})
                queries = entry.get("queries_checked")
                self.assertIsInstance(queries, list)
                self.assertGreaterEqual(len(queries), 1)
                for q in queries:
                    self.assertIsInstance(q, dict)
                    self.assertTrue(str(q.get("query") or "").strip())
                    self.assertTrue(str(q.get("source_checked") or "").strip())
                    self.assertTrue(str(q.get("result_summary") or "").strip())

    def test_layer2_enrichment_overlay_valid(self):
        self.assertTrue(LAYER2_OVERLAY.exists(), f"Missing {LAYER2_OVERLAY}")
        rules = json.loads(LAYER2_OVERLAY.read_text())
        self.assertIsInstance(rules, list)
        self.assertGreater(len(rules), 0)
        for idx, rule in enumerate(rules):
            ctx = f"layer2_overlay[{idx}]"
            self.assertIsInstance(rule, dict, ctx)
            match = rule.get("match")
            self.assertIsInstance(match, dict, ctx)
            self.assertTrue(str(match.get("name") or "").strip(), f"{ctx}.match.name required")
            _validate_ecosystem_hooks(rule.get("ecosystem_hooks"), ctx)


class TestAffiliationsBuildAndOutput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proc = subprocess.run(
            [sys.executable, str(GRAPH_DIR / "build_affiliations.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        cls.data = json.loads(OUTPUT_JSON.read_text()) if OUTPUT_JSON.exists() else {}

    def test_build_command_succeeds_and_reports_zero_collisions(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)
        self.assertIn("organizations", self.proc.stdout)
        self.assertIn("0 identifier collisions", self.proc.stdout.lower())

    def test_top_level_schema_and_growth_over_baseline(self):
        meta = self.data.get("meta")
        self.assertIsInstance(meta, dict, "affiliations.json must include top-level 'meta'")
        self.assertEqual(meta.get("schema_version"), "2.0")
        counts = meta.get("counts") or {}
        self.assertEqual(counts.get("identifier_collisions"), 0)
        for key in ("organizations", "claims", "countries", "by_status", "by_best_status", "by_type", "layer2"):
            self.assertIn(key, counts, f"meta.counts missing {key}")
        vocab = meta.get("schema_vocab") or {}
        for key in ("domains", "works", "districts", "sub_units", "categories"):
            self.assertIn(key, vocab, f"meta.schema_vocab missing {key}")
        self.assertIn("search_log_summary", meta)

        orgs = self.data.get("organizations") or []
        total_claims = sum(len(o.get("claims") or []) for o in orgs)
        self.assertGreater(len(orgs), 1261)
        self.assertGreater(total_claims, 1539)
        self.assertEqual(counts.get("organizations"), len(orgs))
        self.assertEqual(counts.get("claims"), total_claims)

    def test_zero_id_and_ror_collisions(self):
        orgs = self.data.get("organizations") or []
        seen_org_ids = set()
        ror_to_orgs = defaultdict(set)
        oa_to_orgs = defaultdict(set)
        for org in orgs:
            oid = org["id"]
            self.assertNotIn(oid, seen_org_ids, f"Duplicate org id: {oid}")
            seen_org_ids.add(oid)
            for ident in org.get("identifiers") or []:
                ror_to_orgs[ident].add(oid)
            for oa in org.get("openalex_institutions") or []:
                oa_to_orgs[oa].add(oid)
        ror_collisions = {k: sorted(v) for k, v in ror_to_orgs.items() if len(v) > 1}
        oa_collisions = {k: sorted(v) for k, v in oa_to_orgs.items() if len(v) > 1}
        self.assertEqual(ror_collisions, {})
        self.assertEqual(oa_collisions, {})

    def test_baseline_identifiers_and_urls_preserved(self):
        orgs = self.data.get("organizations") or []
        all_identifiers = {ident for o in orgs for ident in (o.get("identifiers") or [])}
        all_claim_urls = {c.get("url") for o in orgs for c in (o.get("claims") or [])}

        expected_rors = set()
        expected_urls = set()
        for fname in BASELINE_BATCH_FILES:
            path = BATCHES_DIR / fname
            if not path.exists():
                continue
            for row in json.loads(path.read_text()):
                if row.get("organization_id"):
                    expected_rors.add(row["organization_id"])
                if row.get("url"):
                    expected_urls.add(row["url"])

        missing_rors = sorted(expected_rors - all_identifiers)
        missing_urls = sorted(expected_urls - all_claim_urls)
        self.assertEqual(missing_rors, [], f"Dropped baseline ROR IDs: {missing_rors[:5]}")
        self.assertEqual(missing_urls, [], f"Dropped baseline claim URLs: {missing_urls[:5]}")

    def test_scholarly_affiliations_and_layer2_structure(self):
        orgs = self.data.get("organizations") or []
        scholarly_claims_checked = 0
        for org in orgs:
            self.assertIn(org.get("type"), VALID_TYPE_GROUPS)
            self.assertIn(org.get("best_status"), VALID_STATUSES)
            self.assertIsInstance(org.get("categories"), list)
            self.assertIsInstance(org.get("openalex_institutions"), list)
            l2 = org.get("layer2")
            self.assertIsInstance(l2, dict, f"Missing org.layer2 on {org['id']}")
            for key in ("sub_units", "people", "instruments", "kashmir_affiliations", "partner_affiliations"):
                self.assertIsInstance(l2.get(key), list, f"{org['id']}.layer2.{key} must be list")
            self.assertIsInstance(l2.get("lifecycle"), dict)
            self.assertIsInstance(l2.get("ecosystem_hooks"), dict)
            _validate_ecosystem_hooks(l2["ecosystem_hooks"], f"org:{org['id']}")

            for c in org.get("claims") or []:
                self.assertIn(c.get("status"), VALID_STATUSES)
                cl2 = c.get("layer2")
                self.assertIsInstance(cl2, dict, f"Missing claim.layer2 on {org['id']}")
                for key in ("sub_units", "people", "instruments"):
                    self.assertIsInstance(cl2.get(key), list)
                self.assertIsInstance(cl2.get("lifecycle"), dict)
                self.assertIsInstance(cl2.get("ecosystem_hooks"), dict)
                _validate_ecosystem_hooks(cl2["ecosystem_hooks"], f"claim:{org['id']}")
                if c.get("collection") in {"scholarly network", "scholarly expansion"} and c.get("organization_id"):
                    scholarly_claims_checked += 1
                    self.assertTrue(str(c.get("kashmir_affiliation") or "").strip(), org["id"])
                    self.assertTrue(str(c.get("partner_affiliation") or "").strip(), org["id"])
                    self.assertTrue(str(c.get("openalex_institution") or "").strip(), org["id"])

        self.assertGreaterEqual(scholarly_claims_checked, 1000)


class TestEcosystemSeedAndResearchAPI(unittest.TestCase):
    def test_ecosystem_seed_preserves_baseline_and_adds_institutional_links(self):
        seed = json.loads(ECOSYSTEM_SEED.read_text())
        for key in BASELINE_SEED_KEYS:
            self.assertIn(key, seed, f"ecosystem_seed.json missing baseline key {key}")
        summary = seed.get("affiliations_summary")
        self.assertIsInstance(summary, dict)
        for key in ("organizations", "claims", "countries", "by_type", "by_best_status", "layer2_counts"):
            self.assertIn(key, summary, f"affiliations_summary missing {key}")
        self.assertGreater(summary["organizations"], 1261)

        links = seed.get("institutional_links")
        self.assertIsInstance(links, list)
        self.assertGreater(len(links), 0)
        sample = links[0]
        for key in ("org_id", "name", "type", "best_status", "countries", "sub_units",
                    "domains", "works", "districts", "research_lines", "instruments",
                    "lifecycle_status", "directory_url"):
            self.assertIn(key, sample, f"institutional_links item missing {key}")

    def test_research_build_tree_and_line_detail_contract(self):
        self.assertIn("institution_group", research.KINDS)
        tree = research.build_tree()
        for key in ("nodes", "leaves", "counters", "requests"):
            self.assertIn(key, tree)
        counters = tree["counters"]
        for key in BASELINE_COUNTER_KEYS:
            self.assertIn(key, counters, f"counters missing baseline key {key}")
        for key in ("affiliations_orgs", "affiliations_claims", "affiliations_documented", "affiliations_countries"):
            self.assertIn(key, counters, f"counters missing new key {key}")
            self.assertGreater(counters[key], 0)

        group_nodes = [
            n for n in tree["nodes"]
            if n.get("depth") == 2 and n.get("parent") == "institutions" and n.get("ekind") == "institution_group"
        ]
        self.assertGreater(len(group_nodes), 0, "Expected grouped institution_group nodes under institutions sector")
        for g in group_nodes:
            self.assertEqual(g.get("kind"), "group")
            for key in ("org_type", "count", "tier_counts", "countries", "sample_orgs", "directory_url"):
                self.assertIn(key, g, f"institution_group node missing {key}")
        # Ensure we did not flood the 3D canvas with 1,300+ individual org leaves
        self.assertLess(len(tree["nodes"]), 1200)

        lines_with_connections = 0
        for line_key in list(research.lines().keys()):
            detail = research.line_detail(line_key)
            for key in ("line", "name", "discipline", "outcome", "counts", "items", "people", "programmes", "institutional_connections"):
                self.assertIn(key, detail)
            ic = detail["institutional_connections"]
            self.assertIsInstance(ic, dict)
            self.assertIn("total", ic)
            self.assertIn("items", ic)
            self.assertIn("directory_url", ic)
            if ic["total"] > 0:
                lines_with_connections += 1
        self.assertGreater(lines_with_connections, 0)


if __name__ == "__main__":
    unittest.main()
