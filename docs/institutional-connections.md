# SKUAST-Kashmir institutional connections

Open **Explore institutional connections** on the local ecosystem map (`/affiliations.html`). Search by an organization's name, alias, sub-unit, named person, instrument, or evidence wording. The directory exposes separate source entries when different records show different activities, instruments, or dates.

The directory (`graph/web/affiliations.json`, schema version `2.0`) currently indexes **1,347 organizations** and **1,673 evidence entries** across **85 countries**, with **0 identifier collisions** (zero duplicate `id`s, zero ROR collisions, and zero OpenAlex institution collisions).

## Evidence tiers and current counts

| Evidence tier | Claims | Best-tier organizations | Scope |
|---|---:|---:|---|
| **Documented** | 522 | 301 | Explicit activity, agreements, statutory/regulatory approvals, procurement or banking roles, extension broadcasts, events, and claims verified against primary documents or contemporaneous public reporting. |
| **Indexed** | 1,032 | 991 | OpenAlex author affiliations requiring a recognizable SKUAST-Kashmir affiliation and a separate co-author affiliation naming the outside institution. |
| **Listed** | 113 | 50 | Organizations named on public university lists or the prior local archive without separate primary activity evidence. |
| **Lead** | 6 | 5 | Sourced exploratory discussions, proposals, or ambiguous mentions preserved for follow-up. |
| **Total** | **1,673** | **1,347** | **0 identifier collisions across 85 countries** |

Breakdown by grouped organization type (`meta.counts.by_type`):

- **University, college or school**: 830
- **Research institute or lab**: 151
- **Government or public body**: 139
- **Company or firm**: 136
- **Association or nonprofit**: 60
- **Other**: 23
- **International organization**: 8

## Source coverage, resumed sweeps, and limits

- **University and partner records (`university_records.json`, 73 records)**: MoU disclosures, annual and ranking reports, signed documents, consortium rosters, and partner announcements, selectively incorporating the 87-row local archive. The older collaborations page returns a shell without its historical list, so those entries remain **Listed** unless separate evidence supports a more specific activity.
- **Government and extension (`government_extension.json`, 59 records)**: Central and territorial agencies, ICAR units, programme records, PIB releases, KVK and extension releases, official project reports, and sponsored-project records. A funder's name is never inferred from a programme title alone.
- **Industry and civic (`industry.json`, 89 records; `civic_partner_records.json`, 40 records)**: Companies, incubated businesses, technology licensing, campus recruitment, visits, schools, NGOs, health events, and festivals.
- **Resumed `public_services` sweep (`public_services.json`, 28 records; `graph/data/public_services_search_log.json`)**: Resumed coverage of public service, library/publisher, broadcaster, and international targets, logging explicit search outcomes for all 10 mandatory targets (`All India Radio`, `Doordarshan`, `Prasar Bharati`, `Thomson Reuters`, `Elsevier`, `British Council`, `UNDP`, `FAO`, `UNICEF`, `UNESCO`). Five targets yielded 12 verified new records (`All India Radio`: 1, `Doordarshan`: 4, `Elsevier`: 2, `UNDP`: 2, `FAO`: 3) and five returned `zero_findings` after multi-query checks (`Prasar Bharati`, `Thomson Reuters`, `British Council`, `UNICEF`, `UNESCO`).
  - **Strict media scoping rule**: Broadcasters (`All India Radio` / `Akashvani Srinagar`, `Doordarshan` / `DD Kashir`, `Prasar Bharati`) are included **only** for formal farmer/public education, agricultural extension broadcasts (such as *Kisan Vani*, *Krishi Darshan*, or *#FARM2CITY*), MoUs, editorial-cum-censor authorization boards, or joint programmes with SKUAST-K. Routine news coverage, convocation reports, and SKUAST-Jammu broadcasts are excluded.
- **Regulatory, statutory & accreditation (`regulatory_accreditation.json`, 18 records)**: Statutory approvals, councils, accreditation boards, and compliance bodies (including NAAC, UGC, VCI, CCSEA/CPCSEA, NABL, BIS, DSIR, and WDRA).
- **Procurement, tenders & finance (`procurement_finance.json`, 52 records)**: GeM/JK-Tenders procurement awardees, laboratory equipment and civil contractors, and banking/insurance/risk-management partners (including J&K Bank, SBI, and Agriculture Insurance Company of India Limited / KESAR Cell).
- **Historical & press disclosures (`historical_press_disclosures.json`, 43 records)**: Joint PIB, DIPR-J&K, and university press disclosures, historical annual-report items, and corroborating records for previously `Listed`/`Lead` organizations.
- **Scholarly co-authorship (`scholarly_network.json`, 470 records; `scholarly_expansion.json`, 570 records)**: Extracted from 7,067 eligible DOI-bearing OpenAlex records (5,362 passing work screening: DOI-bearing, ≤45 authors, non-correction/retraction, matched SKUAST-Kashmir raw affiliation string). `SKUAST-Jammu` is distinct from `SKUAST-Kashmir` and appears as a counterparty.
- **Limits**: The directory is a public evidence inventory. Internal agreements, unaired outreach, missing annual reports, and offline records remain outside public coverage.

## Layer-1 / Layer-2 schema and enrichment

`graph/build_affiliations.py` normalizes all staged batches in `graph/data/affiliations/*.json`, applies audited `ALIASES` and per-record `aliases` merges across batches, validates `ecosystem_hooks` against `graph/schema.py` (`DOMAINS`, `WORK_BY_KEY`, `DISTRICTS`), and applies the Layer-2 curation overlay `graph/data/affiliations_layer2_enrichment.json` (failing loudly if any overlay rule matches zero organizations or claims).

- **Layer-1 (`organizations[]`)**: Preserves `id`, `name`, `type`, `claims`, `aliases`, `identifiers` (ROR), `countries`, and adds `best_status`, `categories` (13 controlled categories), and `openalex_institutions`.
- **Preserved scholarly affiliation metadata (per claim)**: `kashmir_affiliation`, `partner_affiliation`, `openalex_institution`, `organization_id`, `country`, and `source_layer` are retained on claims rather than dropped during build.
- **Layer-2 (`org.layer2` & `claim.layer2`)**:
  - `sub_units` (**994** orgs, **154** unique SKUAST-K sub-units): faculties, divisions, colleges, KVKs, research stations, centres, libraries, directorates, and cells extracted deterministically from `kashmir_affiliation` strings, `ecosystem_seed.json`, or staged/overlay metadata.
  - `people` (**105** orgs): explicitly named SKUAST-K and partner individuals with role and affiliation.
  - `instruments` (**208** orgs): formal MoUs, agreements, circulars, orders, tenders, awards, certificates, schemes, licenses, and programmes.
  - `lifecycle`: `earliest_date`, `latest_date`, `statuses`, and `primary_status` (`active`, `historical`, `expired`, `lead`, `unknown`).
  - `ecosystem_hooks` (**1,136** orgs): validated `domains`, `works`, `districts`, and derived `research_lines`.
  - `kashmir_affiliations` (**1,031** orgs) & `partner_affiliations`: deduplicated raw affiliation strings.

## Ecosystem graph integration and UI controls

- **Pipeline & API integration**:
  - `graph/merge.py` folds `graph/web/affiliations.json` into `graph/ecosystem_seed.json`, preserving all baseline keys while adding `affiliations_summary` and `institutional_links`.
  - `graph/research.py` checks file `mtime` on `ecosystem_seed.json` and `affiliations.json`, registers `"institution_group": "Institutional network"` in `KINDS`, emits grouped `institution_group` summary nodes under `SECTORS["institutions"]` (avoiding 1,300+ ungrouped canvas leaves), adds `affiliations_orgs`, `affiliations_claims`, `affiliations_documented`, and `affiliations_countries` to `counters`, and appends `institutional_connections` to `line_detail(line_key)`.
  - `graph/serve.py` exposes `GET /api/affiliations/summary` alongside `/api/schema`, `/api/tree`, `/api/line/{key}`, and `/api/ask`.
- **Directory UI (`graph/web/affiliations.html`)**:
  - Defaults to a decluttered grouped view (`#groupBy="type"`, `#layerMode="all"`) with all `<details class="group-bucket">` summaries collapsed until opened or filtered, paginated at `PAGE_SIZE = 24`.
  - Supports `#layerMode` (`all`, `layer1` compact mode hiding Layer-2 chips and `.raw-affiliations`, `layer2` pivoted entity index grouped by sub-unit, person, instrument, and ecosystem hooks), `#groupBy` (`type`, `status`, `lifecycle`, `subunit`, `domain`, `country`, `flat`), collapsible `#advanced-filters` (`#category`, `#lifecycle`, `#subunit`, `#domain`, `#work`, `#district`, `#country`, `#reset-filters`, `#expand-all`, `#collapse-all`), and URL query deep-link hydration (`?q=`, `?type=`, `?status=`, `?category=`, `?lifecycle=`, `?subunit=`, `?domain=`, `?work=`, `?district=`, `?country=`, `?groupBy=`, `?layerMode=`).
- **3D ecosystem map (`graph/web/index.html`, `app.js`, `graph.js`, `style.css`)**:
  - Registers `institution_group` (`hex`, `accent`) in `GLYPH` and the interactive legend, handles sector and group clicks directly from `TREE.nodes` / `TREE.leaves` without triggering `/api/line/...` 404s, provides `#layer-controls` to toggle axes (`Research lines`, `Funding & markets`, `Institutional network`) and `Compact branches`, and renders `institutional_connections` in a collapsible `<details>` block inside `#branch`.

## Maintenance

1. Add reviewed batches under `graph/data/affiliations/` with required fields `name`, `type`, `relationship`, `description`, `url`, `locator`, `date` (`null` when unknown), and explicit `status` (`Documented`, `Indexed`, `Listed`, `Lead`). Keep non-batch logs and overlays (such as `public_services_search_log.json` and `affiliations_layer2_enrichment.json`) in `graph/data/`, outside `graph/data/affiliations/`.
2. Rebuild `graph/web/affiliations.json` and `graph/ecosystem_seed.json` from `/home/hash/Hub/Projects/koi-skuast`:
   - `python3 graph/build_affiliations.py`
   - `./venv/bin/python3 graph/merge.py --apply`
3. Verify pipeline and live UI suites:
   - `./venv/bin/python3 -m unittest tests/test_pipeline.py tests/test_ui_live.py -v`
