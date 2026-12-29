# Source register

What the research agent is allowed to read, and what was actually there when checked.
Every row was fetched by hand before being written here. Status is the honest state of
the public record, not an aspiration.

Checked **2026-12-26** unless noted.

## Provider registers

| Source | What it should hold | Status | Finding |
|---|---|---|---|
| `hortikashmir.jk.gov.in/NurseryRegistration.html` | Registered private nurseries, Kashmir, 2025-26 | **partial** | Page returns 200 and publishes an aggregate table: **203 registered nurseries** over 1,637.23 kanals across 9 districts, with budded/grafted and unbudded plant counts. Every per-district PDF and Excel link (18 of them) returns **HTTP 404**, and the master list `Data/NRO/NROFinal 01-12-2026.pdf` also **404s**. Counts are public; names are not. |
| `nnp.nhb.gov.in` — National Nursery Portal | Searchable national nursery directory with registration IDs | **gone** | The whole subdomain returns **HTTP 404**, at `/` and at `/Directory/NurseryDirectory?page=1`. |
| `horticultureportal.com/nursery/` — Jammu division | Departmental nurseries by zone and district | **unreachable** | TLS certificate expired (`ERR_CERT_DATE_INVALID`); times out after 60 s even with certificate errors ignored. Also a `.com`, not a `.gov.in` — treat anything from it as unverified. |
| NITI Aayog, *Roadmap for Horticulture Development in the UT of J&K @ 2047* (April 2026) | Sector baseline | **verified** | Fetched (9.2 MB) and read directly. Holds the counts below. |
| CA store unit list | Named controlled-atmosphere stores | **does not exist** | No unit-by-unit public list found. Only aggregates, plus individual units named in news reports and tender notices. |
| HADP empanelled vendors / `dakshkisan.jk.gov.in` | Vendors a subsidy may be spent with | **unchecked** | Not yet fetched. |
| APEDA exporter register | Exporters holding RCMC | **unchecked** | Not yet fetched. |
| Kisan Khidmat Ghar directory | Block-level service points | **unchecked** | Linked from `hadp.jk.gov.in`; Android and iOS apps exist. |

## Counts that are published (verified from the NITI roadmap PDF)

| Figure | Value | Where |
|---|---|---|
| Government nurseries | 138 — Kashmir 70, Jammu 68; mostly NHB-accredited | line 2934 |
| Registered private nurseries | 316 — Kashmir 290, Jammu 26 | line 2937 |
| CA stores | about 60, all with integrated pack houses and advanced graders | line 3248 |
| CA store capacity | 2.70 lakh tonnes | line 3424 |
| Standalone integrated pack houses | about 5 | line 3249 |
| Registered food processing units | over 2,000 in J&K; only **11%** work on horticulture | line 3256 |
| Apple production | 21.4 lakh MT (2023), of which 9–10 lakh t A-class | line 3245 |

The Kashmir department's own 2025-26 cycle says 203 private nurseries where the NITI
roadmap says 290 for Kashmir. Both are shown; neither is reconciled here.

## The pattern

Across every category checked so far the shape is the same: **counts are published,
named providers are not.** A grower can learn that 124 nurseries are registered in
Kulgam and cannot learn the name of one of them. That is the same gap Symbiocene's
own homepage states for the United States — "no shared record shows who does which
work, where or at what price" — and it is sharper here, because the register exists,
is referenced from the department's own page, and 404s.

This is why the graph has four outcomes rather than Symbiocene's two:

| Outcome | Meaning |
|---|---|
| `answered` | The branch exists and names providers. |
| `counted` | The work and place have published counts but no named providers. |
| `dead-end` | A register for this work and place is announced and does not resolve. |
| `unrecorded` | Nothing found at all. |

A demo that invented firms here would be lying about the one thing worth reporting.

## Rules that create demand

| Rule | Status | Note |
|---|---|---|
| Nursery Registration Act (J&K) | **named, text unverified** | The NITI roadmap refers to "the existing Nursery Act", recommends amending it to align with the Model Seed Act, and states that "Enforcement of Nursery Registration Act is essential". The Act's own text has not been read, so the graph cites it as *named but unverified*. |
| JKCIP component conditions | **verified** | IFAD + GoJK, ₹1,803 cr, 2024-25 to 2030-31, 20 districts, 90 blocks. From `jkcip.jk.gov.in/about/`. |
| HADP scheme structure | **verified** | 29 projects, 171+ schemes. From `hadp.jk.gov.in`. Whether a subsidy requires an empanelled vendor is **unverified**. |
| MeitY sanction 26(1)/2024-ESDA | **verified, amount disputed** | ₹42 cr in press vs ₹421 lakh on CAIML's own projects page. |
| APEDA registration for export | **unverified** | National requirement; primary text not yet read. |
| FSSAI licensing for processing | **unverified** | National requirement; primary text not yet read. |
| MRL limits for export destinations | **unverified** | Destination-specific; not yet read. |
| PMFBY / weather-based crop insurance in J&K | **unverified** | Whether apple is covered, and on what terms, not yet established. |

Any rule not marked **verified** renders in the graph as an explicit "unverified"
branch condition, never as a citation.

## How the agent decides something is a provider

An early run of the agent wrote seven "providers" onto the Kupwara subsidy branch:
`Enterprises Established` (a counter label off the HADP homepage), and six SKUAST-K
course titles off the Daksh Kisan skilling portal. Not one was a firm. They were
deleted, and the extraction was rebuilt.

The agent now registers **only entities KOI's own extractor typed as
`Organization`**, read back from `document_entity_links` after `/documents/ingest`.
The regular expression over page text survives as a tripwire — it is reported so you
can see whether a page *looked* like it named firms — but it can no longer write to
the graph. A regex cannot tell a firm from a course title.

On top of that, organisations matching `NOT_A_PROVIDER` are excluded as the demand
side: department, government, ministry, directorate, council, mission, programme,
scheme, authority, commission, secretariat, informatics, NIC, administration,
committee, union territory. A ministry that funds the work is not a firm that sells
it. On the HADP page that filter removes all three organisations KOI found
(Agriculture Production Department J&K; Government of Jammu & Kashmir; National
Informatics Centre), leaving the honest outcome: `read-but-no-providers-named`.

## Credentials

`/documents/ingest` does not accept the claims service token. It validates a
**session token** against the `session_tokens` table (`api/auth_deps.py:125`), and the
node ships with no login route and no rows in that table. A long-lived local token was
minted directly into the table for `graph@local` and stored in `koi.env` (mode 0600)
as `KOI_GRAPH_SESSION_TOKEN`. The endpoint additionally requires `INGEST_SOURCE_ROOT`
to be set in the node's environment, or it returns HTTP 400 on every call.

## Bug worth reporting upstream

`GET /intents/detail` accepts `asset_offered` and `asset_wanted` as query parameters
and silently ignores them, returning every intent in the group. `GET /intents/`
honours the same parameters correctly. Until it is fixed, `koi.intents()` filters
client-side — without that, a residue-testing request returns a KVK that does no
residue testing.

---

# Correction: the subject was wrong

The first build of this graph mapped a *market* — growers buying spray contracting,
nurseries, cold storage. That was my error, not a brief. The ask was the SKUAST-K
**research** ecosystem: who researches what, what programmes exist, and where the
gaps are. Symbiocene was the template for the mechanics, not for the subject.

The engine was kept — the walkable key, four outcomes, the canvas tree, the KOI
node. The schema and the seed were replaced.

## The tree now

`discipline › research line › evidence kind › item`

Evidence kind is forced by the data. Patents and publications on the SKUAST-K site
carry a developer or an author and **no division**, so a tree shaped
`discipline › line › division › person` would be inventing the attribution.

Outcomes at a research line:

| outcome | meaning |
|---|---|
| answered | output exists and a programme funds it |
| gap | a sanctioned programme pays for it and nothing has been produced |
| no-funder-on-record | output exists, no programme we could reach names the line |
| dark | neither output nor funding |

## What it found

32 research lines across 11 disciplines, from 86 patents, 101 publications, 19
technologies, 29 stations/centres/KVKs and 70 named scientists.

- **7** lines have both output and a funder.
- **1 gap:** *Animal health & reproduction*. ANRF sanctioned ₹68.6 lakh (2025-27)
  for animal identification, behaviour and welfare, and no patent, paper or
  technology on the site sits on that line.
- **2 dark:** *Insect pest management* and *Sericulture & silk* — no output and no
  funder. Sericulture is listed as one of the university's own technology
  categories and holds nothing.
- **22** lines carry output with no funder on record. This is **not** evidence the
  work is unfunded — see below.
- **57 of 206** outputs could not be assigned a research line from their title and
  are left unclassified rather than forced.
- **10 patents sit on human health and nutraceuticals** — castration-resistant
  prostate cancer, a diabetes-care herbal capsule, a hair-growth scalp brush, a
  sanitiser dispenser — at an agricultural university.
- Patent output is concentrated: **Showkat Ahmed Dar holds 9 of 86**, Khalid Z
  Masoodi 6.

## Why "no funder on record" is not "unfunded"

The funding record is broken at the source:

- `hadp.jk.gov.in/projects` returns "Something went wrong!!!". HADP publishes the
  count — 29 projects, 171+ schemes, ₹5,013 cr — and no project list.
- `skuastkashmir.ac.in/ResearchProjects.aspx` reports "Total Research Projects: 2",
  and both are test records: *"Ttesting Title"* by *"mmuneer"* (₹5,500, Submitted)
  and *"Cyber Extension Hub"* by *"Dr. Abc"* (₹500,000, Approved). The funder filter
  offers ICAR, DST, DBT, ICMR, SERB, ICFRI, J&K and Other; none returns a record.

So demand can only be attributed where a funder's own text names a line. Eight
lines could be attributed; the rest are silent. The university does not publish
what it is funded to do.

## One disputed figure, shown unresolved

The MeitY AI centre: press reporting says ₹42 crore over four years across six
institutions. CAIML's own projects page, same title and same principal
investigator, states *"Sanctioned Grant: 421 Lakhs"* — ₹4.21 crore. A tenfold
discrepancy. Both are displayed; neither is resolved.

## Bug found in my own classifier

The research-line patterns were written as stems (`process`, `value add`,
`irrigat`) but anchored with a trailing `\b`, so "Processing" and "Value Addition"
never matched. Fixed; classification went from 113/206 to 149/206. Name
normalisation was also splitting one scientist across two rows
("Khalid Z. Masoodi" / "Khalid Z Masoodi").

---

# Round 2: four parallel crawls, and three of my claims overturned

Four crawlers ran against the site. They corrected me three times; the corrections
are the most valuable thing in this section.

## Correction 1 — the publication total

I reported 247 publications. **The real figure is 241 (240 unique).** I had counted
`<tr>` elements, which includes a header row and a pager row on each of the three
pages: 102 + 102 + 43 = 247, of which 6 are furniture. The site serves 100 records
a page. We previously held 100.

## Correction 2 — "the university does not publish what it is funded to do"

**Wrong.** `ResearchProjects.aspx` is a stub holding two test records, and that part
stands. But the real project lists are published as PDFs linked from the Research
Projects page:

| Source | Projects |
|---|---|
| `ProjectsSponsoredByGovernmentofIndia.pdf` | 102 |
| `StateFundedProjects.pdf` | 36 |
| `AICRPProjects.pdf` | 25 |
| `NahepBudget.pdf` | NAHEP-IDP, ₹3,000 lakh (ICAR 2,500 + State 500) |

**165 named funded projects**, each with a principal investigator and a start
period; 137 carry an amount. Funders: ICAR (AICRP, TSP, NICRA, NBFGR, NFDB, IARI,
ICSSR), DST, DBT, SERB, MoES/IMD, MoFPI, ICMR, PPV&FRA, National Bee Board,
NMPB/AYUSH, DRDO, GBPIHED/NMHS, MoA&FW, RKVY, NABARD, Jhelum Tawi Flood Recovery,
CAMPA, and student schemes (INSPIRE, Women Scientist Scheme-B, CSIR).

Verified independently: `AICRPProjects.pdf` re-downloaded and read with
`pdftotext -layout`; the extraction matches row for row, and the `--` in the budget
column is genuine in the source.

Effect on the analysis:

| | before | after |
|---|---|---|
| lines with output and a funder | 8 | **27** |
| lines with no funder on record | 24 | **5** |
| gaps / dark | 0 / 0 | 0 / 0 |

The five remaining: Human health & nutraceuticals (14 outputs), Molecular methods
& diagnostics (7), Tissue culture & propagation (6), Walnut & nut crops (3),
Nanotechnology formulations (2).

## Correction 3 — where the divisions live

I sent a crawler to `DisplayDivisionPageInformation.aspx?id=500-540` for academic
divisions. Those are Directorate content pages and hold no staff. The real
divisions are at **`DisplayFacultyDivision.aspx?Did=1..69`**, reachable only from
each faculty page's own division list.

**7 faculties, 69 divisions**: Agriculture (9), Veterinary Sciences & Animal
Husbandry (20), Horticulture (13), Fisheries (9), Forestry (6), Agricultural
Engineering & Technology (6), Temperate Sericulture (5). Did=56 (Veterinary
Clinical Medicine) resolves but is linked from no faculty.

## Startups: 21, published as images only

The list sits in a Bootstrap tab on `PublicationDisplay.aspx` that contains 21
`<img>` tags and **zero text** — `innerText` is 42 whitespace characters. The
startups are published solely as JPEG posters at
`img/product/standee innovator{1..21}.jpg`. Poster 22 and 23 return 404, so 21 is
the complete set. This is why every text search missed them.

Labelling is inconsistent: 15 posters say "NAME OF THE STARTUP", 6 say "NAME OF THE
INNOVATION". Only two carry a legal entity suffix — Kashmeer OrganoGreens Private
Limited and Techno Orchard LLP.

Two posters were verified by reading the images directly. Both matched, but poster
20 names a second founder the extraction missed (Dr. Khursheed Hussain, Division of
Vegetable Science). The posters also carry grant records in their ACHIEVEMENTS
blocks (SERB-DST ₹45 lakh; Wellcome Trust/India Alliance ₹158 lakh; DST-SERB
₹50 lakh 2016-2020; RKVY-RAFTAAR) and division affiliations — the attribution the
patent and publication tables lack entirely. A re-read is running.

**No incubation centre exists on the site.** The NAHEP page lists "Enable
Discovery-cum-incubation Centre" as a goal, with no address, staff or cohort. Every
incubator named on the posters is external: AFBIC IIT Kharagpur, Agri Business
Incubator IIT (BHU), ICAR-CTCRI, SINE IIT-Bombay, ICSC-IIC Islamia College Srinagar,
plus RKVY-RAFTAAR and NIDHI PRAYAS.

## Collaborations: 87, and 17 of them are hidden

`DisplayInformation.aspx?id=217` renders 54 partner bullets (9 International, 24
National, 21 Industry). **A further 17 partners sit in the page HTML inside an
`<!-- -->` comment and are never displayed** — Central Silk Board, SKIMS Soura wet
lab, ATGC Biotech (pheromone technology), ICAR-NIASM Baramati, ICAR-NIVEDI,
Softbiotech (foot-rot vaccine), Kashmir Handmade Pashmina Promotion Trust, Craft
Development Institute, KVIB, and others. The last three International bullets are
also duplicated verbatim into the National list.

`NahepMous.pdf` adds 10 MoUs with dates: Western Sydney, Kansas State, IIT Kanpur
(twice — an Innovation & Incubation Centre and a Centre for AI and Machine
Learning), Selcuk University Turkey, Vytautas Magnus Lithuania, The Grassroots
Institute Canada, IIP Mumbai. Image-only scan, read by OCR, every row flagged.

## Dead ends found this round

- All four "Research Centres" — RCRQA, RTCPPPM, NSP, UTP — are placeholders with
  `href="#"`, no target page, no staff, no project list. RCRQA is corroborated
  elsewhere (AINP on Pesticide Residues, ₹40 lakh, Dr Ashraf Alam Wani);
  **UTP appears nowhere else in anything crawled.**
- `DisplayInformation.aspx?id=225` ("University Publications") reads, in full,
  `Under Constructin`.
- `frmDownloadPdf.aspx?FN=A Gist Of Projects Cleared By Apex Committee...pdf` —
  HTTP 500, ASP.NET naming the missing file on disk.
- The HADP 2025 Review PDF is served but is 68 MB; the transfer failed mid-stream
  and its contents are unread.
- 65 of 69 divisions render a "Head of Division" card whose VIEW PROFILE link points
  at `PageUnderConstruction.pdf`. **No division head is named anywhere in the HTML**,
  nor is any dean.

## Not corroborated

JKCIP (IFAD), MeitY and ANRF appear nowhere in this round's crawl. They came from
other sources and are not contradicted — but the MeitY/CAIML link is uncorroborated
here. CAIML appears in the NAHEP MoU table as an IIT Kanpur collaboration with no
funder named.
