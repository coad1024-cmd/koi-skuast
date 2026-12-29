"""Build the searchable public affiliations directory from sourced claims.

Run with Python 3 from any directory. The collaboration archive and each
researched batch remain separate so a claim can be audited at its source.
"""
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import ecosystem as eco_mod
import schema

DATA = HERE / "data"
BATCHES = DATA / "affiliations"
SEARCH_LOG = DATA / "public_services_search_log.json"
LAYER2_OVERLAY = DATA / "affiliations_layer2_enrichment.json"
SEED_FILE = HERE / "ecosystem_seed.json"
OUTPUT = HERE / "web" / "affiliations.json"

VALID_STATUSES = ("Documented", "Indexed", "Listed", "Lead")
STATUS_RANK = {s: i for i, s in enumerate(VALID_STATUSES)}
LIFECYCLE_RANK = {"active": 0, "historical": 1, "expired": 2, "lead": 3, "unknown": 4}

TYPE_GROUPS = {
    "University, college or school": ("university", "college", "school", "academic institution"),
    "Research institute or lab": ("research institute", "research lab", "research center", "research centre", "laboratory", "lab"),
    "Government or public body": ("government", "government department", "government body", "ministry", "agency", "public body", "public institution", "public agency", "statutory body", "funder", "government agency"),
    "Company or firm": ("company", "firm", "industry", "bank", "corporation", "business", "startup"),
    "Association or nonprofit": ("association", "nonprofit", "non-profit", "ngo", "trust", "foundation", "society", "cooperative"),
    "International organization": ("international organization", "intergovernmental organization"),
}

# Variants linked by a spelled-out source name or an unambiguous acronym.
# Distinct campuses, subsidiaries, and departments retain their own records.
ALIASES = {
    "Indian Council of Agricultural Research (ICAR)": ["ICAR", "Indian Council of Agricultural Research"],
    "Centre for Development of Advanced Computing (C-DAC), Kolkata": ["C-DAC Kolkata", "C-DAC, Kolkata", "CDAC Kolkata", "Centre for Development of Advanced Computing, Kolkata", "Centre for Development of Advanced Computing (C-DAC) Kolkata", "Centre for Development of Advanced Computing, Kolkata (C-DAC Kolkata)"],
    "Ministry of Electronics and Information Technology (MeitY)": ["MeitY", "Ministry of Electronics and Information Technology"],
    "Council of Scientific and Industrial Research (CSIR)": ["CSIR", "Council of Scientific and Industrial Research"],
    "National Bank for Agriculture and Rural Development (NABARD)": ["NABARD", "National Bank for Agriculture and Rural Development"],
    "Indian Institute of Technology Kanpur": ["IIT Kanpur", "Indian Institute of Technology (IIT) Kanpur", "Indian Institute of Technology, Kanpur"],
    "Indian Institute of Technology Kharagpur": ["IIT Kharagpur", "Indian Institute of Technology (IIT) Kharagpur", "Indian Institute of Technology, Kharagpur"],
    "Indian Institute of Technology Ropar": ["IIT Ropar", "Indian Institute of Technology (IIT) Ropar", "Indian Institute of Technology, Ropar"],
    "Indian Institute of Technology Bombay": ["IIT Bombay", "IIT Mumbai"],
    "Indian Institute of Management Jammu": ["IIM Jammu", "Indian Institute of Management (IIM) Jammu", "Indian Institute of Management, Jammu"],
    "ICAR–Central Institute of Temperate Horticulture": ["CITH", "ICAR-CITH", "ICAR – Central Institute of Temperate Horticulture", "ICAR - Central Institute of Temperate Horticulture", "ICAR, Central Institute of Temperate Horticulture, Srinagar", "Central Institute of Temperate Horticulture", "Central Institute of Temperate Horticulture (CITH)", "ICAR–Central Institute of Temperate Horticulture (CITH)"],
    "ICAR–Central Institute of Post-Harvest Engineering and Technology": ["ICAR-CIPHET", "ICAR-CIPHET Ludhiana", "ICAR–Central Institute of Post-Harvest Engineering and Technology (CIPHET)", "ICAR-Central Institute of Post Harvest Engineering and Technology (CIPHET)", "Central Institute of Post-Harvest Engineering and Technology"],
    "ICAR–National Institute of Agricultural Economics and Policy Research": ["ICAR-NIAP", "ICAR–National Institute of Agricultural Economics and Policy Research (NIAP)"],
    "India Meteorological Department (IMD)": ["India Meteorological Department", "Indian Meteorological Department", "Indian Metrological Department, Ministry of Earth Sciences", "IMD"],
    "University of Kashmir": ["Kashmir University", "Kashmir University (University of Kashmir)"],
    "SKUAST-Jammu": ["Sher-e-Kashmir University of Agricultural Sciences and Technology of Jammu", "Sher-e-Kashmir University of Agricultural Sciences and Technology of Jammu (SKUAST-Jammu)", "SKUAST Jammu", "SKUAST-J"],
    "J&K Fruit and Vegetable Processing and Integrated Cold Chain Association": ["Jammu and Kashmir Fruit and Vegetable Processing and integrated Cold Chain Association.", "J and K Fruit and Vegetable Processing and Integrated Cold Chain Association, Lassipora Pulwama", "Jammu and Kashmir Fruit and Vegetable Processing and Integrated Cold Chain Association"],
    "Jammu and Kashmir Khadi and Village Industries Board": ["Khadi and village Industries Board (KVIB), Jammu and Kashmir", "KVIB (Khadi and Village Industries Board)", "J&K Khadi and Village Industries Board", "Jammu and Kashmir Khadi and Village Industries Board (J&K KVIB)"],
    "National Institute of Agricultural Extension Management (MANAGE)": ["MANAGE", "MANAGE Hyderabad", "National Institute of Agricultural Extension Management"],
    "Islamic University of Science and Technology (IUST)": ["Islamic University of Science and Technology", "Islamic University of Science and Technology, Kashmir", "IUST", "IUST Awantipora"],
    "National Institute of Technology Srinagar": ["National Institute of Technology, Srinagar", "NIT Srinagar", "National Institute of Technology (NIT) Srinagar"],
    "University of Guelph": ["University of Guelph 50 Stone Road E, Guelph, ON, N1G 2W1, Canada", "University of Guelph, Canada"],
    "Western Sydney University": ["Western Sydney University Australia", "Western Sydney University, Australia"],
    "Kansas State University": ["Kansas State University USA", "Kansas State University, USA"],
    "Indian Institute of Packaging": ["Indian Institute of Packaging, Mumbai", "Indian Institute of Packaging (IIP), Mumbai", "Indian Institute of Packaging (IIP)"],
    "The Grassroots Institute": ["Grassroots Institute, Montreal Canada", "The Grassroots Institute, Canada", "Grassroots Institute"],
    "Biotech Consortium India Limited": ["Biotech Consortium India Limited, New Delhi", "Biotech Consortium India Ltd, New Delhi", "Biotech Consortium India Limited (BCIL)"],
    "Selçuk University": ["Selcuk University, Turkey", "Selcuk University"],
    "Vytautas Magnus University": ["Vytautus Magnus University, Lithuania", "Vytautas Magnus University, Lithuania"],
    "Agricultural and Processed Food Products Export Development Authority (APEDA)": ["Agricultural and Processed Food Products Export development Authority (APEDA)", "APEDA"],
    "Seven Star Fruits Private Limited": ["Seven Star Fruits Private limited, Mumbai", "Seven Star Fruits Pvt Ltd, Jalgaon", "Seven Star Fruits Pvt. Ltd."],
    "Ayurvet Limited": ["Ayurvet Ltd, Ghaziabad"],
    "Jammu and Kashmir Bank": ["J&K Bank", "Jammu & Kashmir Bank"],
    "National Cooperative Development Corporation": ["National Cooperative Development Cooperation, New Delhi", "National Cooperative Development Corporation (NCDC)", "NCDC"],
    "Bhabha Atomic Research Centre": ["Baba Atomic Research Centre, Mumbai", "Bhabha Atomic Research Centre (BARC)", "BARC"],
    "National Committee on Plasticulture Applications in Horticulture": ["National Commission on Plasticulture Applications in Horticulture (NCPAH)", "National Committee on Plasticulture Applications in Horticulture (NCPAH)", "NCPAH"],
    "BIRAC": ["Biotechnology Industry Research Assistance Council", "Biotechnology Industry Research Assistance Council (BIRAC)"],
    "Department of Science and Technology, Government of India (DST)": ["DST", "Department of Science and Technology (DST)", "Department of Science and Technology, Government of India"],
    "Department of Biotechnology (DBT)": ["DBT", "Department of Biotechnology", "Department of Biotechnology (DBT), Government of India", "Department of Biotechnology, Government of India (DBT)"],
    "Ministry of Agriculture and Farmers Welfare": ["Ministry of Agriculture and Farmers Welfare, Government of India"],
    "National Institute of Food Technology Entrepreneurship and Management, Kundli (NIFTEM-K)": ["NIFTEM-K", "National Institute of Food Technology, Entrepreneurship and Management, Kundli (NIFTEM-K)", "National Institute of Food Technology Entrepreneurship and Management"],
    "Multi-Tech Engineering Private Limited": ["Multi-Tech Engineering, Srinagar", "M/S Multitech Engineering, Insustrial Estates Srinagar"],
    "Government Degree College Sopore": ["Govt. Degree College Sopore"],
    "Integral University": ["Integral University, Lucknow"],
    "Tricho Agronica Private Limited": ["Tricho Agronica Pvt. Ltd."],
    "Essentiv LLC": ["Essentive-LLC"],
    "Central Agricultural University, Imphal": ["Central Agricultural University"],
    "Baba Ghulam Shah Badshah University, Rajouri": ["Baba Ghulam Shah Badshah University"],
    "CSIR–Indian Institute of Integrative Medicine, Jammu": ["Indian Institute of Integrative Medicine", "CSIR-Indian Institute of Integrative Medicine, Jammu"],
    "ICAR–Indian Agricultural Research Institute": ["Indian Agricultural Research Institute", "ICAR-IARI"],
    "ICAR–National Academy of Agricultural Research Management (NAARM)": ["National Academy of Agricultural Research Management", "ICAR-NAARM"],
    "Sant Longowal Institute of Engineering and Technology (SLIET)": ["Sant Longowal Institute of Engineering and Technology", "SLIET"],
    "University of Agricultural Sciences, Dharwad": ["University of Agricultural Sciences, Dharwad, Karnataka"],
    "Indian Council of Medical Research (ICMR)": ["Indian Council of Medical Research", "ICMR"],
    "Indian Council of Social Science Research (ICSSR)": ["Indian Council of Social Science Research", "ICSSR"],
    "CSIR Indian Institute of Chemical Technology, Hyderabad": ["Indian Institute of Chemical Technology", "CSIR-Indian Institute of Chemical Technology, Hyderabad"],
    "International Maize and Wheat Improvement Center (CIMMYT)": ["International Maize and Wheat Improvement Center", "CIMMYT"],
    "ICAR–National Bureau of Fish Genetic Resources": ["National Bureau of Fish Genetic Resources", "ICAR-NBFGR"],
    "Technology information, Forecasting and Assessment Council (TIFAC)": ["Technology Information, Forecasting and Assessment Council", "TIFAC"],
    # Audited M1–M4 cross-batch merges and reviewed acronyms
    "Indian Farmers Fertiliser Cooperative Limited (IFFCO)": ["Indian Farmers Fertiliser Cooperative Limited", "IFFCO"],
    "International Crops Research Institute for the Semi-Arid Tropics": ["International Crops Research Institute for the Semi-Arid Tropics (ICRISAT)", "ICRISAT"],
    "International Rice Research Institute": ["International Rice Research Institute (IRRI)", "IRRI"],
    "Jammu and Kashmir Entrepreneurship Development Institute (JKEDI)": ["Jammu and Kashmir Entrepreneurship Development Institute", "JKEDI"],
    "Assam Agricultural University": ["AAU Jorhat"],
    "Chaudhary Sarwan Kumar Himachal Pradesh Krishi Vishvavidyalaya": ["CSKHPKV Palampur"],
    "Indian Grassland and Fodder Research Institute": ["ICAR-IGFRI", "ICAR–Indian Grassland and Fodder Research Institute"],
    "National Bureau of Animal Genetic Resources": ["ICAR-NBAGR", "ICAR–National Bureau of Animal Genetic Resources"],
    "University of Buffalo, USA": ["University at Buffalo"],
    "All India Radio": ["AIR", "AIR Srinagar", "Akashvani", "Akashvani Srinagar", "CBS Akashvani Srinagar"],
    "Doordarshan": ["DD Kashir", "DD Kashmir", "Doordarshan Kendra Srinagar", "Doordarshan Srinagar", "Krishi Darshan"],
    "Food and Agriculture Organization of the United Nations (FAO)": ["FAO", "FAO GSP", "FAO Global Soil Partnership"],
    "United Nations Development Programme (UNDP)": ["UNDP", "UNDP/UNV", "United Nations Volunteers (UNV)"],
    "Elsevier": ["Elsevier B.V.", "ScienceDirect"],
    "Consortium for e-Resources in Agriculture (CeRA)": ["CeRA", "CeRA (ICAR-DKMA)"],
    "One Nation One Subscription (ONOS)": ["ONOS"],
    "University Grants Commission (UGC)": ["UGC", "University Grants Commission"],
    "National Assessment and Accreditation Council (NAAC)": ["NAAC", "National Assessment and Accreditation Council"],
    "National Accreditation Board for Testing and Calibration Laboratories (NABL)": ["NABL", "National Accreditation Board for Testing and Calibration Laboratories"],
    "Bureau of Indian Standards (BIS)": ["BIS", "Bureau of Indian Standards"],
    "Veterinary Council of India (VCI)": ["VCI", "Veterinary Council of India"],
    "Committee for Control and Supervision of Experiments on Animals (CCSEA)": ["CCSEA", "CPCSEA", "Committee for the Purpose of Control and Supervision of Experiments on Animals (CPCSEA)"],
    "Department of Scientific and Industrial Research (DSIR)": ["DSIR", "Department of Scientific and Industrial Research"],
    "Indian Space Research Organisation (ISRO)": ["ISRO"],
    "Warehousing Development and Regulatory Authority (WDRA)": ["WDRA"],
    "Agriculture Insurance Company of India Limited (AIC)": ["AIC", "AIC of India", "Agriculture Insurance Company of India Limited"],
    "Government e-Marketplace (GeM)": ["GeM", "GeM Portal"],
    "Jammu and Kashmir Science, Technology and Innovation Council (JKSTIC)": ["JKSTIC"],
    "Mission YUVA, Government of Jammu and Kashmir": ["Mission YUVA", "Mission Youth, Jammu and Kashmir"],
}

FUNDERS = {
    "Government of J&K - Department of Science & Technology, G of J&K": ("J&K Department of Science and Technology", "government"),
    "Department of Science & Technology, GoI (DST)": ("Department of Science and Technology, Government of India (DST)", "government"),
    "Department of Biotechnology, GoI (DBT)": ("Department of Biotechnology (DBT)", "government"),
    "Department of Biotechnology (DBT), GoI": ("Department of Biotechnology (DBT)", "government"),
    "Science & Engineering Research Board (SERB)": ("Science and Engineering Research Board (SERB)", "government"),
    "Government of J&K - National Bank for Agriculture and Rural Development (NABARD)": ("NABARD", "government"),
    "National Bee Board, Ministry of Agriculture, Deptt. of Agriculture and Cooperation, New Delhi": ("National Bee Board", "government"),
    "G. B. Pant Institute of Himalayan Environment and Development (GBPIHED) under National Mission on Himalayan Studies": ("G.B. Pant National Institute of Himalayan Environment", "research institute"),
    "National Medicinal Plants Board, Ministry of AYUSH, New Delhi": ("National Medicinal Plants Board", "government"),
    "Protection of Plant Varieties and Farmers Rights Authority, Ministry of Agriculture, Deptt. of Agriculture and Cooperation, New Delhi": ("Protection of Plant Varieties and Farmers’ Rights Authority", "government"),
    "Indian Council of Social Science Research (ICSSR)": ("Indian Council of Social Science Research (ICSSR)", "government"),
    "Ministry of Food Processing Industries (GoI)": ("Ministry of Food Processing Industries", "government"),
    "ICAR - National Bureau of Fish Genetic Resources (NBFGR)": ("ICAR–National Bureau of Fish Genetic Resources", "research institute"),
    "National Fisheries Development Board (NFDB), GoI": ("National Fisheries Development Board", "government"),
    "ICAR - Indian Agriculture Research Institute (IARI)": ("ICAR–Indian Agricultural Research Institute", "research institute"),
    "Ministry of Earth Sciences, India Meteorological Department": ("India Meteorological Department", "government"),
    "Indian Council of Medical Research": ("Indian Council of Medical Research (ICMR)", "government"),
    "Defence Research & Development Organisation HQ (DRDO)": ("Defence Research and Development Organisation (DRDO)", "government"),
    "Ministry of Agriculture and Farmers Welfare (GoI)": ("Ministry of Agriculture and Farmers Welfare", "government"),
    "Students Research Projects - Department of Biotechnology, Government of India": ("Department of Biotechnology (DBT)", "government"),
    "Students Research Projects - Centre for Scientific & Industrial Research (CSIR)": ("CSIR", "research institute"),
    "Government of J&K - Jhelum Tawi Flood Recovery Project (JTFRP)": ("Government of Jammu and Kashmir", "government"),
    "Government of J&K - Rashtriya Krishi Vikas Yojana (RKVY)": ("Government of Jammu and Kashmir", "government"),
    "Government of J&K - Department of Wildlife Protection (CAMPA) (with note: '& Additional funding sought from MOEF')": ("J&K Department of Wildlife Protection", "government"),
}

# Conservative mapping from schema.py domains/works to ecosystem.py research lines
WORK_TO_LINES = {
    "spray-contracting": ["farm-machinery", "disease-mgmt"],
    "scab-advisory": ["disease-mgmt"],
    "pruning-crew": ["orchard-mgmt"],
    "pest-scouting": ["insect-pest"],
    "hail-net-install": ["protected-cultivation"],
    "pollination-service": ["orchard-mgmt", "apiculture"],
    "orchard-rejuvenation": ["orchard-mgmt"],
    "rootstock-supply": ["rootstock"],
    "nursery-plants": ["rootstock"],
    "nursery-certification": ["rootstock"],
    "tissue-culture": ["tissue-culture"],
    "seed-supply": ["rootstock"],
    "ca-storage": ["postharvest"],
    "cold-storage": ["postharvest"],
    "grading-packing": ["postharvest"],
    "packhouse-service": ["postharvest"],
    "walnut-processing": ["walnut-nuts", "processing"],
    "saffron-processing": ["medicinal-plants", "processing"],
    "fruit-drying": ["processing"],
    "soil-testing": ["soil-fertility"],
    "residue-testing": ["food-quality"],
    "water-testing": ["irrigation"],
    "micro-irrigation": ["irrigation"],
    "borewell-lift": ["irrigation"],
    "ai-breeding": ["animal-health"],
    "vet-service": ["animal-health"],
    "wool-grading": ["sheep-goat"],
    "feed-supply": ["animal-nutrition"],
    "fish-seed": ["poultry-fish"],
    "apeda-registration": ["extension-adoption"],
    "fssai-licensing": ["food-quality", "extension-adoption"],
    "gi-certification": ["cultivar", "extension-adoption"],
    "organic-certification": ["extension-adoption"],
    "market-linkage": ["extension-adoption"],
    "transport-logistics": ["postharvest", "extension-adoption"],
    "crop-insurance-survey": ["extension-adoption"],
    "loan-dpr": ["extension-adoption"],
    "subsidy-application": ["extension-adoption"],
    "fpo-formation": ["extension-adoption"],
}

DOMAIN_TO_LINES = {
    "orchard-health": ["disease-mgmt", "insect-pest", "orchard-mgmt", "biopesticide"],
    "planting-material": ["rootstock", "tissue-culture", "cultivar"],
    "postharvest": ["postharvest", "processing", "walnut-nuts"],
    "soil-water": ["soil-fertility", "irrigation", "food-quality"],
    "livestock-fibre": ["sheep-goat", "dairy-cattle", "poultry-fish", "animal-health", "animal-nutrition"],
    "market-compliance": ["extension-adoption", "food-quality"],
    "finance-risk": ["extension-adoption"],
}

# Conservative patterns for SKUAST-K units in kashmir_affiliation strings
FACULTY_PATTERNS = [
    (re.compile(r"\b(?:Faculty\s+of\s+Agriculture|\bFoA\b)", re.I),
     {"name": "Faculty Of Agriculture", "kind": "faculty", "district": "baramulla"}),
    (re.compile(r"\b(?:Faculty\s+of\s+Horticulture|\bFoH\b)", re.I),
     {"name": "Faculty Of Horticulture", "kind": "faculty", "district": "srinagar"}),
    (re.compile(r"\b(?:Faculty\s+of\s+Veterinary\s+Sciences?(?:\s*(?:&|and)\s*Animal\s+Husbandry)?|\bFVSc(?:\s*&\s*AH)?\b)", re.I),
     {"name": "Faculty Of Veterinary Sciences & Animal Husbandry", "kind": "faculty", "district": "ganderbal"}),
    (re.compile(r"\b(?:Faculty\s+of\s+Fisheries|\bFoFy\b)", re.I),
     {"name": "Faculty Of Fisheries", "kind": "faculty", "district": "ganderbal"}),
    (re.compile(r"\b(?:Faculty\s+of\s+Forestry|\bFoF\b)", re.I),
     {"name": "Faculty Of Forestry", "kind": "faculty", "district": "ganderbal"}),
    (re.compile(r"\b(?:College\s+of\s+Agricultural\s+Engineering(?:\s*(?:&|and)\s*Technology)?|\bCAE(?:&|and)?T\b|\bCoAET\b)", re.I),
     {"name": "College Of Agricultural Engineering And Technology", "kind": "college", "district": "srinagar"}),
    (re.compile(r"\b(?:College\s+of\s+Temperate\s+Sericulture|\bCoTS\b|\bCOTS\b)", re.I),
     {"name": "College Of Temperate Sericulture", "kind": "college", "district": "baramulla"}),
]

STATION_UNIT_PATTERNS = [
    (re.compile(r"\b(?:Mountain\s+Research\s+Centre\s+for\s+Field\s+Crops|\bMRCFC\b)", re.I),
     {"name": "Mountain Research Centre for Field Crops, Khudwani", "kind": "station", "district": "kulgam"}, ["cultivar", "soil-fertility"]),
    (re.compile(r"\b(?:Saffron\s+Research\s+Station|\bSRS\b,?\s*Pampore)", re.I),
     {"name": "Saffron Research Station, Pampore", "kind": "station", "district": "pulwama"}, ["medicinal-plants"]),
    (re.compile(r"\bAmbri\s+Apple\s+Research\s+Centre\b", re.I),
     {"name": "Ambri Apple Research Centre, Balpora", "kind": "station", "district": "shopian"}, ["cultivar", "orchard-mgmt"]),
    (re.compile(r"\b(?:Dryland\s*\(?Karewa\)?\s*Agriculture\s+Research\s+Station|\bDARS\b)", re.I),
     {"name": "Dryland (Karewa) Agriculture Research Station, Budgam", "kind": "station", "district": "budgam"}, ["irrigation", "soil-fertility"]),
    (re.compile(r"\b(?:High\s+Mountain\s+Arid\s+Agriculture\s+Research\s+Institute|\bHMAARI\b)", re.I),
     {"name": "High Mountain Arid Agriculture Research Institute (HMAARI), Leh", "kind": "station", "district": "leh"}, []),
    (re.compile(r"\bHighland\s+Agriculture\s+Research\s+and\s+Extension\s+Station\b", re.I),
     {"name": "Highland Agriculture Research and Extension Station, Zanaskar", "kind": "station", "district": "kargil"}, []),
    (re.compile(r"\bHighland\s+Pastoral\s+Systems\s+Research\s+and\s+Extension\s+Station\b", re.I),
     {"name": "Highland Pastoral Systems Research and Extension Station, Nyoma", "kind": "station", "district": "leh"}, ["sheep-goat", "dairy-cattle"]),
    (re.compile(r"\bKargil\s+Apricot\s+Research\s+Centre\b", re.I),
     {"name": "Kargil Apricot Research Centre, Kargil", "kind": "station", "district": "kargil"}, ["cultivar", "postharvest"]),
    (re.compile(r"\bMountain\s+Agriculture\s+Research\s+and\s+Extension\s+Station\b.*\bGurez\b", re.I),
     {"name": "Mountain Agriculture Research and Extension Station, Gurez", "kind": "station", "district": "bandipora"}, []),
    (re.compile(r"\bMountain\s+Agriculture\s+Research\s+and\s+Extension\s+Station\b.*\bKargil\b", re.I),
     {"name": "Mountain Agriculture Research and Extension Station, Kargil", "kind": "station", "district": "kargil"}, []),
    (re.compile(r"\bMountain\s+Crop\s+Research\s+Station\b.*\bLarnoo\b", re.I),
     {"name": "Mountain Crop Research Station, Larnoo", "kind": "station", "district": "anantnag"}, []),
    (re.compile(r"\bMountain\s+Crop\s+Research\s+Station\b.*\bSagam\b", re.I),
     {"name": "Mountain Crop Research Station, Sagam", "kind": "station", "district": "anantnag"}, []),
    (re.compile(r"\b(?:Mountain\s+Livestock\s+Research\s+Institute|\bMLRI\b)", re.I),
     {"name": "Mountain Livestock Research Institute, Manasbal", "kind": "station", "district": "ganderbal"}, ["sheep-goat", "dairy-cattle"]),
    (re.compile(r"\b(?:Mountain\s+Research\s+Centre\s+for\s+Sheep\s+and\s+Goat|\bMRCSG\b)", re.I),
     {"name": "Mountain Research Centre for Sheep and Goat, Shuhama", "kind": "station", "district": "ganderbal"}, ["sheep-goat"]),
    (re.compile(r"\b(?:\bRCRQA\b|Residue\s+(?:Control|Centre)\s+(?:and|for)\s+(?:Quality|Residue))", re.I),
     {"name": "RCRQA — Residue Control and Quality Assurance Centre", "kind": "centre", "district": "srinagar"}, ["food-quality"]),
    (re.compile(r"\b(?:\bRTCPPPM\b|Pollination\s+Centre)\b", re.I),
     {"name": "RTCPPPM — Pollination Centre", "kind": "centre", "district": "srinagar"}, ["orchard-mgmt"]),
    (re.compile(r"\b(?:\bSKIIE\b|Innovation,\s*Incubation\s+and\s+Entrepreneurship)\b", re.I),
     {"name": "SKUAST-K Innovation, Incubation and Entrepreneurship (SKIIE) Centre", "kind": "centre", "district": "srinagar"}, ["extension-adoption"]),
    (re.compile(r"\bRuTAG\b", re.I),
     {"name": "RuTAG 2.0 Centre, SKUAST-Kashmir", "kind": "centre", "district": "srinagar"}, ["farm-machinery", "extension-adoption"]),
    (re.compile(r"\bInstitute\s+of\s+Business\s+and\s+Policy\s+Research\b", re.I),
     {"name": "Institute of Business and Policy Research", "kind": "centre", "district": "srinagar"}, ["extension-adoption"]),
    (re.compile(r"\bCentre\s+of\s+Excellence\s+on\s+Herbal\s+Technology\b", re.I),
     {"name": "Centre of Excellence on Herbal Technology", "kind": "centre", "district": "ganderbal"}, ["medicinal-plants"]),
    (re.compile(r"\b(?:CAIML|Centre\s+for\s+Artificial\s+Intelligence\s+and\s+Machine\s+Learning)\b", re.I),
     {"name": "Centre for Artificial Intelligence and Machine Learning (CAIML)", "kind": "centre", "district": "srinagar"}, ["remote-sensing"]),
]

KVK_DISTRICTS = {
    "srinagar": ("KVK Srinagar", "srinagar"),
    "ganderbal": ("KVK Ganderbal", "ganderbal"),
    "malangpora": ("KVK Malangpora (Pulwama)", "pulwama"),
    "pulwama": ("KVK Malangpora (Pulwama)", "pulwama"),
    "anantnag": ("KVK Anantnag", "anantnag"),
    "budgam": ("KVK Budgam", "budgam"),
    "shopian": ("KVK Shopian", "shopian"),
    "bandipora": ("KVK Bandipora", "bandipora"),
    "kupwara": ("KVK Kupwara", "kupwara"),
    "kulgam": ("KVK Kulgam", "kulgam"),
    "kargil": ("KVK Kargil", "kargil"),
    "leh": ("KVK Leh", "leh"),
    "nyoma": ("KVK Nyoma", "leh"),
}

PLACE_DISTRICT = {
    "shalimar": "srinagar",
    "srinagar": "srinagar",
    "wadura": "baramulla",
    "sopore": "baramulla",
    "mirgund": "baramulla",
    "baramulla": "baramulla",
    "shuhama": "ganderbal",
    "rangil": "ganderbal",
    "benhama": "ganderbal",
    "manasbal": "ganderbal",
    "safapora": "ganderbal",
    "ganderbal": "ganderbal",
    "khudwani": "kulgam",
    "kulgam": "kulgam",
    "pampore": "pulwama",
    "malangpora": "pulwama",
    "pulwama": "pulwama",
    "budgam": "budgam",
    "larnoo": "anantnag",
    "sagam": "anantnag",
    "anantnag": "anantnag",
    "balpora": "shopian",
    "shopian": "shopian",
    "gurez": "bandipora",
    "bandipora": "bandipora",
    "kupwara": "kupwara",
    "leh": "leh",
    "nyoma": "leh",
    "kargil": "kargil",
    "zanskar": "kargil",
    "zanaskar": "kargil",
}

SKUAST_MARKER_RE = re.compile(
    r"\b(skuast|sher[- ]?e[- ]?kashmir|shalimar|wadura|shuhama|rangil|benhama|"
    r"khudwani|pampore|manasbal|mirgund|hmaari|mrcfc|kvk|krishi vigyan)\b",
    re.I,
)
DIVISION_RE = re.compile(
    r"\b(?:Division|Department|School)\s+of\s+"
    r"([A-Za-z][A-Za-z0-9\s,&/\-]{2,65}?)"
    r"(?=\s*(?:,|;|\(|SKUAST|Sher[- ]?e[- ]?Kashmir|Faculty|College|Shalimar|"
    r"Wadura|Shuhama|Rangil|Benhama|Srinagar|Kashmir|Jammu|India|$))",
    re.I,
)


def key(value):
    punctuation = str.maketrans("‐‑‒–—−’", "------'")
    ascii_text = unicodedata.normalize("NFKD", value.translate(punctuation)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", ascii_text.lower().replace("&", " and ")).strip()


CANONICAL = {
    key(name): canonical
    for canonical, aliases in ALIASES.items()
    for name in [canonical, *aliases]
}


def canonical_name(raw_name):
    cleaned = str(raw_name or "").strip()
    return CANONICAL.get(key(cleaned), cleaned)


def classify(name):
    if re.search(r"\b(bank|private|pvt|ltd|limited|m/s|herbals|agrisense)\b", name, re.I):
        return "company"
    if re.search(r"\b(authority|department|directorate|board|government|council|commission)\b", name, re.I):
        return "government"
    if re.search(r"\b(association|foundation|trust|grassroots)\b", name, re.I):
        return "association"
    if re.search(r"\b(research|biological sciences|CITH|ICAR|BARC|CSIR)\b", name, re.I):
        return "research institute"
    if re.search(r"\b(university|college|IIT|engineering|vidyapith|technology, (ropar|srinagar))\b", name, re.I):
        return "university"
    return "other"


def make_claim(name, kind, relationship, description, url, locator, date=None, status="Documented", **extra):
    out = dict(name=name, type=kind, relationship=relationship, description=description,
               url=url, locator=locator, date=date, status=status)
    out.update(extra)
    return out


def _parse_period(period):
    p = (period or "").strip()
    if not p or p in {"--", "-", "NA", "N/A"}:
        return {"start_date": None, "end_date": None, "status": "unknown"}
    m_from = re.match(r"from\s+(\d{4}(?:[-–]\d{2,4})?)", p, re.I)
    if m_from:
        return {"start_date": m_from.group(1), "end_date": None, "status": "active"}
    m_span = re.match(r"(\d{4})\s*[-–]\s*(\d{2,4})", p)
    if m_span:
        return {"start_date": m_span.group(1), "end_date": m_span.group(2), "status": "unknown"}
    return {"start_date": p, "end_date": None, "status": "unknown"}


def _extract_pi(pi_text):
    pi = re.sub(r"\s+", " ", (pi_text or "")).strip()
    if not pi or pi in {"--", "-", "NA", "N/A"}:
        return []
    # Only treat as a named individual if prefixed with an academic/honorific title
    if re.match(r"^(Dr\.?|Prof\.?|Mr\.?|Ms\.?|Mrs\.?|Er\.?)\s+[A-Za-z]", pi):
        parts = [x.strip() for x in pi.split(",", 1)]
        return [{"name": parts[0], "role": parts[1] if len(parts) > 1 and parts[1] else "PI", "affiliation": "SKUAST-K"}]
    return []


def archived_claims():
    archive = json.loads((DATA / "collaborations.json").read_text())
    split_names = {
        "Department of Wildlife protection, Jammu and Kashmir and National Center For Biological Sciences, Banglore":
            ["J&K Department of Wildlife Protection", "National Centre for Biological Sciences"],
        "National biodiversity Authority, SKUAST-Jammu": ["National Biodiversity Authority", "SKUAST-Jammu"],
        "Department of Agriculture & National Seed Corporation": ["National Seeds Corporation"],
        "Indian Council of Agricultural Research (ICAR) and the Government of J&K (State Share)":
            ["ICAR", "Government of Jammu and Kashmir"],
        "M/S Tricho Agronica Pvt. Ltd., MRIIRS, Sector-43, Aravali Hills, Faridabad, Haryana, 121005":
            ["Tricho Agronica Pvt. Ltd."],
    }
    for item in archive["collaborations"]:
        raw, detail, url = (item[k] for k in ("partner", "detail", "source"))
        if detail.startswith("PRESENT IN PAGE SOURCE BUT NOT DISPLAYED") or "as OCR'd" in raw:
            continue
        names = split_names.get(raw, [raw])
        if detail.startswith("Listed under heading"):
            locator = detail.split("'.", 1)[0].partition("'")[2]
            description = ("The university’s archived listing names this organization under collaborations "
                           "and MoUs initiated. Its entry gives no signing date or scope.")
            relationship, status = "Collaboration listing", "Listed"
        elif detail.startswith("NAHEP MoU"):
            locator, relationship, status = "NAHEP MoU register, page 1", "MoU register", "Listed"
            description = detail.split("Likely beneficiaries:", 1)[0].split("Source is", 1)[0].strip()
        elif "funding sought" in detail:
            locator, relationship, status = "State-funded projects, row 36", "Funding sought", "Lead"
            description = "The project list records a request for additional funding from the ministry."
        elif "Co-funders" in detail:
            locator, relationship, status = "NAHEP budget, IDP funding shares", "Co-funded programme", "Documented"
            description = "Named as a co-funder of SKUAST-K’s Institutional Development Plan under NAHEP."
        else:
            locator, status = "University project record", "Documented"
            relationship = "Funded programme" if "sponsored project" in detail else "Project involvement"
            description = detail
        for name in names:
            yield make_claim(name, classify(canonical_name(name)), relationship,
                             description, url, locator, date=None, status=status)

    for row in archive["funded_projects"]:
        label = row["funder"]
        if label.startswith(("ICAR - All India Coordinated", "ICAR - Tribal", "ICAR - National Initiative", "ICAR - Scientist")):
            organization = ("ICAR", "government")
        elif label.startswith("Students Research Projects - DST"):
            organization = FUNDERS["Department of Science & Technology, GoI (DST)"]
        else:
            organization = FUNDERS.get(label)
        if organization:
            name, kind = organization
            period_val = (row.get("period") or "").strip() or None
            extra = {
                "people": _extract_pi(row.get("pi")),
                "instruments": [{"kind": "programme", "title": row["name"], "reference": None, "url": row["source"]}],
                "lifecycle": _parse_period(period_val),
                "_funded_project_line": eco_mod.classify(row["name"]),
            }
            yield make_claim(name, kind, "Named in sponsored project register",
                             "The university project register attributes this entry to " + label
                             + ". The entry is titled “" + row["name"] + "”.",
                             row["source"], row["name"], date=period_val, status="Documented", **extra)


def normalized_type(kind, name):
    for group, types in TYPE_GROUPS.items():
        if kind.lower() in (*types, group.lower()):
            return group
    guess = classify(name)
    return next((group for group, types in TYPE_GROUPS.items() if guess in types), "Other")


def claim_status(row):
    if row.get("status") in VALID_STATUSES:
        return row["status"]
    if row.get("source_layer") == "Indexed raw affiliations":
        return "Indexed"
    relationship = row["relationship"].lower()
    if re.search(r"propos|funding sought|planned|lead|invited|announced intent|exploratory", relationship):
        return "Lead"
    if re.search(r"list|register|initiated|mention|unverified", relationship):
        return "Listed"
    return "Documented"


def _validate_ecosystem_hooks(hooks, context):
    if hooks is None:
        return {"domains": [], "works": [], "districts": []}
    if not isinstance(hooks, dict):
        raise ValueError(f"{context}: ecosystem_hooks must be dict or None, got {type(hooks).__name__}")
    domains = []
    for d in hooks.get("domains") or []:
        if d not in schema.DOMAINS:
            raise ValueError(f"{context}: unknown ecosystem domain key {d!r}")
        if d not in domains:
            domains.append(d)
    works = []
    for w in hooks.get("works") or []:
        if w not in schema.WORK_BY_KEY:
            raise ValueError(f"{context}: unknown ecosystem work key {w!r}")
        if w not in works:
            works.append(w)
    districts = []
    for dist in hooks.get("districts") or []:
        if dist not in schema.DISTRICTS:
            raise ValueError(f"{context}: unknown ecosystem district key {dist!r}")
        if dist not in districts:
            districts.append(dist)
    return {"domains": domains, "works": works, "districts": districts}


def _validate_row(row, collection):
    if not isinstance(row, dict):
        raise ValueError(f"Row in {collection} must be a dict")
    for req in ("name", "type", "relationship", "description", "locator"):
        val = row.get(req)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"Missing/empty required field {req!r} in {collection}: {row}")
    url_val = row.get("url")
    if not isinstance(url_val, str) or not url_val.strip():
        raise ValueError(f"Missing/empty required url in {collection}: {row}")
    url = urlsplit(url_val)
    if url.scheme not in {"http", "https"} or not url.hostname:
        raise ValueError(f"Invalid evidence URL in {collection}: {url_val}")
    if "date" not in row:
        raise ValueError(f"Missing 'date' key in {collection}: {row['name']}")
    date_val = row["date"]
    if date_val is not None:
        if not isinstance(date_val, str) or not date_val.strip():
            raise ValueError(f"Invalid 'date' value in {collection}: {date_val!r}")
    if "status" in row and row["status"] is not None:
        if row["status"] not in VALID_STATUSES:
            raise ValueError(f"Invalid status {row['status']!r} in {collection}")
    _validate_ecosystem_hooks(row.get("ecosystem_hooks"), f"{collection}:{row['name']}")


def _normalize_sub_units(items):
    out = []
    seen = set()
    for item in items or []:
        if isinstance(item, str):
            nm = item.strip()
            if not nm:
                continue
            obj = {"name": nm, "kind": "other", "district": None}
        elif isinstance(item, dict):
            nm = str(item.get("name") or "").strip()
            if not nm:
                continue
            dist = item.get("district")
            if dist is not None:
                dist = str(dist).strip().lower() or None
                if dist and dist not in schema.DISTRICTS:
                    raise ValueError(f"Invalid sub_unit district {dist!r} for {nm}")
            obj = {
                "name": nm,
                "kind": str(item.get("kind") or "other").strip() or "other",
                "district": dist,
            }
        else:
            continue
        k = (key(obj["name"]), obj["kind"])
        if k not in seen:
            seen.add(k)
            out.append(obj)
        else:
            # Fill missing district if a later entry provides it
            for existing in out:
                if (key(existing["name"]), existing["kind"]) == k and not existing["district"] and obj["district"]:
                    existing["district"] = obj["district"]
    return out


def _normalize_people(items):
    out = []
    seen = set()
    for item in items or []:
        if isinstance(item, str):
            nm = item.strip()
            if not nm:
                continue
            obj = {"name": nm, "role": None, "affiliation": None}
        elif isinstance(item, dict):
            nm = str(item.get("name") or "").strip()
            if not nm:
                continue
            obj = {
                "name": nm,
                "role": (str(item.get("role")).strip() if item.get("role") else None),
                "affiliation": (str(item.get("affiliation")).strip() if item.get("affiliation") else None),
            }
        else:
            continue
        k = key(obj["name"])
        if k not in seen:
            seen.add(k)
            out.append(obj)
        else:
            for existing in out:
                if key(existing["name"]) == k:
                    if not existing["role"] and obj["role"]:
                        existing["role"] = obj["role"]
                    if not existing["affiliation"] and obj["affiliation"]:
                        existing["affiliation"] = obj["affiliation"]
    return out


def _normalize_instruments(items):
    out = []
    seen = set()
    for item in items or []:
        if isinstance(item, str):
            title = item.strip()
            if not title:
                continue
            obj = {"kind": "other", "title": title, "reference": None, "url": None}
        elif isinstance(item, dict):
            title = str(item.get("title") or "").strip()
            if not title:
                continue
            obj = {
                "kind": str(item.get("kind") or "other").strip() or "other",
                "title": title,
                "reference": (str(item.get("reference")).strip() if item.get("reference") else None),
                "url": (str(item.get("url")).strip() if item.get("url") else None),
            }
        else:
            continue
        k = (obj["kind"].lower(), key(obj["title"]))
        if k not in seen:
            seen.add(k)
            out.append(obj)
        else:
            for existing in out:
                if (existing["kind"].lower(), key(existing["title"])) == k:
                    if not existing["reference"] and obj["reference"]:
                        existing["reference"] = obj["reference"]
                    if not existing["url"] and obj["url"]:
                        existing["url"] = obj["url"]
    return out


def _normalize_lifecycle(lc):
    if not isinstance(lc, dict):
        return {"start_date": None, "end_date": None, "status": "unknown"}
    st = str(lc.get("status") or "unknown").strip().lower()
    if st not in LIFECYCLE_RANK:
        st = "unknown"
    sd = lc.get("start_date")
    ed = lc.get("end_date")
    return {
        "start_date": (str(sd).strip() if sd is not None and str(sd).strip() else None),
        "end_date": (str(ed).strip() if ed is not None and str(ed).strip() else None),
        "status": st,
    }


def _load_known_divisions():
    divs = {}
    if SEED_FILE.exists():
        try:
            seed = json.loads(SEED_FILE.read_text())
            for d in seed.get("divisions") or []:
                nm = str(d.get("name") or "").strip()
                if nm:
                    divs[key(nm)] = nm
            return divs
        except Exception:
            pass
    fdiv = DATA / "faculty_divisions.json"
    if fdiv.exists():
        try:
            doc = json.loads(fdiv.read_text())
            for d in doc.get("divisions") or []:
                nm = str(d.get("name") or "").strip()
                if nm:
                    divs[key(nm)] = nm
        except Exception:
            pass
    return divs


def _extract_from_kashmir_affiliation(text, known_divisions):
    """Conservatively extract SKUAST-K sub-units, districts, and declared lines."""
    raw = (text or "").strip()
    if not raw:
        return [], [], []
    segments = [s.strip() for s in raw.split(";") if s.strip()]
    if len(segments) > 1:
        skuast_segments = [s for s in segments if SKUAST_MARKER_RE.search(s)]
    else:
        skuast_segments = segments if SKUAST_MARKER_RE.search(raw) else []
    if not skuast_segments:
        return [], [], []

    sub_units = []
    districts = []
    lines = []

    for seg in skuast_segments:
        seg_districts = []
        for place, dist in PLACE_DISTRICT.items():
            if re.search(r"\b" + re.escape(place) + r"\b", seg, re.I):
                if dist not in seg_districts:
                    seg_districts.append(dist)
                if dist not in districts:
                    districts.append(dist)

        for pat, unit in FACULTY_PATTERNS:
            if pat.search(seg):
                sub_units.append(dict(unit))

        for pat, unit, unit_lines in STATION_UNIT_PATTERNS:
            if pat.search(seg):
                sub_units.append(dict(unit))
                for ln in unit_lines:
                    if ln not in lines:
                        lines.append(ln)

        if re.search(r"\b(?:Krishi\s+Vigyan\s+Kendra|KVK)\b", seg, re.I):
            for place, (kvk_name, dist) in KVK_DISTRICTS.items():
                if re.search(r"\b" + re.escape(place) + r"\b", seg, re.I):
                    sub_units.append({"name": kvk_name, "kind": "kvk", "district": dist})

        # Fallback district inferred from single matched faculty/station if not explicitly named
        fallback_dist = next((u["district"] for u in sub_units if u.get("district")), None)
        if seg_districts and seg_districts[0] in schema.DISTRICTS:
            div_dist = seg_districts[0]
        else:
            div_dist = fallback_dist

        for m in DIVISION_RE.finditer(seg):
            div_body = re.sub(r"\s+", " ", m.group(1)).strip(" ,.-")
            if not div_body or len(div_body) < 3:
                continue
            dk = key(div_body)
            # Filter out obvious non-division noise
            if any(bad in dk for bad in ("skuast", "sher e kashmir", "university", "india")):
                continue
            canon_div = f"Division of {div_body}"
            if dk in known_divisions:
                # Use canonical capitalization if clean
                known_nm = known_divisions[dk]
                if not known_nm.isupper():
                    canon_div = f"Division of {known_nm}"
            sub_units.append({"name": canon_div, "kind": "division", "district": div_dist})
            ln = eco_mod.classify(div_body)
            if ln and ln not in lines:
                lines.append(ln)

    return _normalize_sub_units(sub_units), districts, lines


def _derive_research_lines(sub_units, instruments, hooks, seeded_line=None):
    lines = []
    if seeded_line and seeded_line in eco_mod.LINE_BY_KEY:
        lines.append(seeded_line)
    for su in sub_units:
        nm = su["name"]
        for pat, _, unit_lines in STATION_UNIT_PATTERNS:
            if pat.search(nm):
                for ln in unit_lines:
                    if ln not in lines:
                        lines.append(ln)
        if su["kind"] == "division":
            ln = eco_mod.classify(nm)
            if ln and ln not in lines:
                lines.append(ln)
    for inst in instruments:
        ln = eco_mod.classify(inst["title"])
        if ln and ln not in lines:
            lines.append(ln)
    for w in hooks.get("works") or []:
        for ln in WORK_TO_LINES.get(w, []):
            if ln not in lines:
                lines.append(ln)
    for d in hooks.get("domains") or []:
        for ln in DOMAIN_TO_LINES.get(d, []):
            if ln not in lines:
                lines.append(ln)
    return lines


def _merge_claim_layer2(base, extra):
    if not extra:
        return base
    if extra.get("category") and not base.get("category"):
        base["category"] = extra["category"]
    base["sub_units"] = _normalize_sub_units((base.get("sub_units") or []) + (extra.get("sub_units") or []))
    base["people"] = _normalize_people((base.get("people") or []) + (extra.get("people") or []))
    base["instruments"] = _normalize_instruments((base.get("instruments") or []) + (extra.get("instruments") or []))

    lc_extra = _normalize_lifecycle(extra.get("lifecycle"))
    lc_base = _normalize_lifecycle(base.get("lifecycle"))
    if lc_base["start_date"] is None and lc_extra["start_date"] is not None:
        lc_base["start_date"] = lc_extra["start_date"]
    if lc_base["end_date"] is None and lc_extra["end_date"] is not None:
        lc_base["end_date"] = lc_extra["end_date"]
    if lc_extra["status"] != "unknown" and (
        lc_base["status"] == "unknown" or LIFECYCLE_RANK[lc_extra["status"]] < LIFECYCLE_RANK[lc_base["status"]]
    ):
        lc_base["status"] = lc_extra["status"]
    base["lifecycle"] = lc_base

    eh_base = base.get("ecosystem_hooks") or {"domains": [], "works": [], "districts": []}
    eh_extra = _validate_ecosystem_hooks(extra.get("ecosystem_hooks"), "layer2_merge")
    for k in ("domains", "works", "districts"):
        for val in eh_extra[k]:
            if val not in eh_base[k]:
                eh_base[k].append(val)
    base["ecosystem_hooks"] = eh_base
    return base


def _load_search_log_summary():
    if not SEARCH_LOG.exists():
        return None
    log = json.loads(SEARCH_LOG.read_text())
    targets = log.get("targets") or []
    by_outcome = Counter(t.get("outcome") for t in targets if isinstance(t, dict))
    return {
        "sweep": log.get("sweep"),
        "checked_on": log.get("checked_on"),
        "total_targets": len(targets),
        "by_outcome": dict(sorted(by_outcome.items())),
        "records_added": sum(int(t.get("records_added") or 0) for t in targets if isinstance(t, dict)),
        "targets": [
            {
                "target": t.get("target"),
                "outcome": t.get("outcome"),
                "records_added": int(t.get("records_added") or 0),
                "queries_count": len(t.get("queries_checked") or []),
            }
            for t in targets if isinstance(t, dict)
        ],
    }


def _date_sort_key(d):
    if not d:
        return (9999, 99, 99, "")
    m = re.search(r"(\d{4})(?:[-/](\d{2})(?:[-/](\d{2}))?)?", str(d))
    if not m:
        return (9999, 99, 99, str(d))
    return (int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0), str(d))


def build():
    known_divisions = _load_known_divisions()
    grouped = defaultdict(list)
    batches = [("University archive", list(archived_claims()))]
    batches += [(path.stem.replace("_", " "), json.loads(path.read_text())) for path in sorted(BATCHES.glob("*.json"))]

    # Track claim index by org key for Layer-2 enrichment overlay matching
    all_records = []
    by_org_key = defaultdict(list)
    for collection, batch in batches:
        for row in batch:
            _validate_row(row, collection)
            canon = canonical_name(row["name"])
            okey = key(canon)
            rec = {"collection": collection, "canon": canon, "okey": okey, "row": row, "overlay_l2": []}
            all_records.append(rec)
            by_org_key[okey].append(rec)

    # Load and apply Layer-2 enrichment overlay; fail loudly on 0-match rules
    org_overlay_l2 = defaultdict(list)
    if LAYER2_OVERLAY.exists():
        overlay_rules = json.loads(LAYER2_OVERLAY.read_text())
        for idx, rule in enumerate(overlay_rules):
            match = rule.get("match") or {}
            m_name = match.get("name")
            if not isinstance(m_name, str) or not m_name.strip():
                raise ValueError(f"Layer-2 enrichment rule[{idx}] missing match.name")
            m_okey = key(canonical_name(m_name))
            m_url = match.get("url")
            m_locator = match.get("locator")
            _validate_ecosystem_hooks(rule.get("ecosystem_hooks"), f"overlay[{idx}]")

            candidates = by_org_key.get(m_okey, [])
            matched = []
            for rec in candidates:
                row = rec["row"]
                if m_url is not None and row.get("url") != m_url:
                    continue
                if m_locator is not None and str(row.get("locator") or "") != str(m_locator):
                    continue
                matched.append(rec)
            if not matched:
                raise ValueError(
                    f"Layer-2 enrichment rule[{idx}] matched 0 records: {match!r}"
                )
            if m_url is None and m_locator is None:
                org_overlay_l2[m_okey].append(rule)
            for rec in matched:
                rec["overlay_l2"].append(rule)

    for rec in all_records:
        grouped[rec["okey"]].append(rec)

    entities = []
    all_countries = set()
    all_sub_units = {}
    all_categories = set()
    status_counts = Counter()
    best_status_counts = Counter()
    type_counts = Counter()
    l2_counts = Counter()

    for identity, entries in grouped.items():
        name = entries[0]["canon"]
        kind = "Other"
        claims = []
        aliases = set(ALIASES.get(name, []))
        seen = {}

        org_sub_units = []
        org_people = []
        org_instruments = []
        org_hooks = {"domains": [], "works": [], "districts": []}
        org_research_lines = []
        org_kashmir_affs = set()
        org_partner_affs = set()
        org_categories = set()
        org_lifecycle_dates = []
        org_lifecycle_statuses = []

        # Apply any org-wide overlay rules
        for rule in org_overlay_l2.get(identity, []):
            if rule.get("category"):
                org_categories.add(rule["category"])

        # Reviewed batches supply more precise entity types than archive heuristics.
        for rec in reversed(entries):
            collection = rec["collection"]
            row = rec["row"]
            aliases.add(row["name"].strip())
            if isinstance(row.get("aliases"), list):
                for al in row["aliases"]:
                    if isinstance(al, str) and al.strip():
                        aliases.add(al.strip())

            if kind == "Other":
                kind = normalized_type(row["type"], name)
            status = claim_status(row)

            fields = {f: row.get(f) for f in ("relationship", "description", "url", "locator", "date")}
            if row.get("publication_url"):
                pub_url = urlsplit(row["publication_url"])
                if pub_url.scheme in {"http", "https"} and pub_url.hostname:
                    fields["publication_url"] = row["publication_url"]
            if row.get("identity_url"):
                id_url = urlsplit(row["identity_url"])
                if id_url.scheme in {"http", "https"} and id_url.hostname:
                    fields["identity_url"] = row["identity_url"]

            for meta_key in ("kashmir_affiliation", "partner_affiliation", "openalex_institution",
                             "organization_id", "country", "source_layer"):
                val = row.get(meta_key)
                if val is not None and str(val).strip():
                    fields[meta_key] = str(val).strip()

            category = row.get("category")
            if not category and collection in {"scholarly network", "scholarly expansion"}:
                category = "scholarly"

            # Build per-claim Layer-2 data (row -> deterministic extraction -> overlay)
            claim_l2 = {
                "category": category,
                "sub_units": _normalize_sub_units(row.get("sub_units")),
                "people": _normalize_people(row.get("people")),
                "instruments": _normalize_instruments(row.get("instruments")),
                "lifecycle": _normalize_lifecycle(row.get("lifecycle")),
                "ecosystem_hooks": _validate_ecosystem_hooks(row.get("ecosystem_hooks"), f"{collection}:{name}"),
            }

            ka_lines = []
            if fields.get("kashmir_affiliation"):
                ka_units, ka_dists, ka_lines = _extract_from_kashmir_affiliation(
                    fields["kashmir_affiliation"], known_divisions
                )
                claim_l2["sub_units"] = _normalize_sub_units(claim_l2["sub_units"] + ka_units)
                for dist in ka_dists:
                    if dist not in claim_l2["ecosystem_hooks"]["districts"]:
                        claim_l2["ecosystem_hooks"]["districts"].append(dist)

            for rule in rec["overlay_l2"]:
                _merge_claim_layer2(claim_l2, rule)

            if claim_l2.get("category"):
                fields["category"] = claim_l2["category"]

            claim_l2_out = {
                "sub_units": claim_l2["sub_units"],
                "people": claim_l2["people"],
                "instruments": claim_l2["instruments"],
                "lifecycle": claim_l2["lifecycle"],
                "ecosystem_hooks": claim_l2["ecosystem_hooks"],
            }

            derived_lines = _derive_research_lines(
                claim_l2_out["sub_units"],
                claim_l2_out["instruments"],
                claim_l2_out["ecosystem_hooks"],
                seeded_line=row.get("_funded_project_line"),
            )
            for ln in ka_lines + derived_lines:
                if ln not in org_research_lines:
                    org_research_lines.append(ln)

            fingerprint = (
                key(row["relationship"]),
                row["url"],
                key(str(row.get("locator") or "")),
                key(row["description"]),
            )
            if fingerprint not in seen:
                claim_obj = dict(fields, status=status, collection=collection, layer2=claim_l2_out)
                seen[fingerprint] = claim_obj
                claims.append(claim_obj)
            else:
                # Merge Layer-2 details even if duplicate claim fingerprint appears
                existing_claim = seen[fingerprint]
                _merge_claim_layer2(existing_claim["layer2"], claim_l2_out)
                if fields.get("category") and not existing_claim.get("category"):
                    existing_claim["category"] = fields["category"]

        # Aggregate org-level Layer-2 fields from deduplicated claims
        for c in claims:
            status_counts[c["status"]] += 1
            if c.get("category"):
                org_categories.add(c["category"])
                all_categories.add(c["category"])
            if c.get("kashmir_affiliation"):
                org_kashmir_affs.add(c["kashmir_affiliation"])
            if c.get("partner_affiliation"):
                org_partner_affs.add(c["partner_affiliation"])
            cl2 = c["layer2"]
            org_sub_units.extend(cl2["sub_units"])
            org_people.extend(cl2["people"])
            org_instruments.extend(cl2["instruments"])
            for k in ("domains", "works", "districts"):
                for val in cl2["ecosystem_hooks"][k]:
                    if val not in org_hooks[k]:
                        org_hooks[k].append(val)
            lc = cl2["lifecycle"]
            if lc["start_date"]:
                org_lifecycle_dates.append(lc["start_date"])
            if lc["end_date"]:
                org_lifecycle_dates.append(lc["end_date"])
            if c.get("date"):
                org_lifecycle_dates.append(c["date"])
            if lc["status"] != "unknown":
                org_lifecycle_statuses.append(lc["status"])

        org_sub_units = _normalize_sub_units(org_sub_units)
        org_people = _normalize_people(org_people)
        org_instruments = _normalize_instruments(org_instruments)

        for su in org_sub_units:
            all_sub_units.setdefault(key(su["name"]), su)
            if su.get("district") and su["district"] not in org_hooks["districts"]:
                org_hooks["districts"].append(su["district"])

        # Re-derive org-level research lines including aggregated units/instruments/hooks
        for ln in _derive_research_lines(org_sub_units, org_instruments, org_hooks):
            if ln not in org_research_lines:
                org_research_lines.append(ln)

        claims.sort(key=lambda c: (STATUS_RANK[c["status"]], c["relationship"]))
        best_status = min((c["status"] for c in claims), key=lambda s: STATUS_RANK[s])
        best_status_counts[best_status] += 1
        type_counts[kind] += 1

        identifiers = sorted({rec["row"]["organization_id"] for rec in entries if rec["row"].get("organization_id")})
        openalex_institutions = sorted({rec["row"]["openalex_institution"] for rec in entries if rec["row"].get("openalex_institution")})
        countries = sorted({rec["row"]["country"] for rec in entries if rec["row"].get("country")})
        all_countries.update(countries)

        unique_lc_statuses = sorted(set(org_lifecycle_statuses), key=lambda s: LIFECYCLE_RANK[s])
        if not unique_lc_statuses:
            unique_lc_statuses = ["unknown"]
        sorted_dates = sorted(set(org_lifecycle_dates), key=_date_sort_key)

        org_layer2 = {
            "sub_units": org_sub_units,
            "people": org_people,
            "instruments": org_instruments,
            "lifecycle": {
                "earliest_date": sorted_dates[0] if sorted_dates else None,
                "latest_date": sorted_dates[-1] if sorted_dates else None,
                "statuses": unique_lc_statuses,
                "primary_status": unique_lc_statuses[0],
            },
            "ecosystem_hooks": {
                "domains": sorted(org_hooks["domains"]),
                "works": sorted(org_hooks["works"]),
                "districts": sorted(org_hooks["districts"]),
                "research_lines": org_research_lines,
            },
            "kashmir_affiliations": sorted(org_kashmir_affs),
            "partner_affiliations": sorted(org_partner_affs),
        }

        if org_sub_units:
            l2_counts["orgs_with_sub_units"] += 1
        if org_people:
            l2_counts["orgs_with_people"] += 1
        if org_instruments:
            l2_counts["orgs_with_instruments"] += 1
        if any(org_layer2["ecosystem_hooks"][k] for k in ("domains", "works", "districts")):
            l2_counts["orgs_with_ecosystem_hooks"] += 1
        if org_kashmir_affs:
            l2_counts["orgs_with_kashmir_affiliations"] += 1

        entities.append(dict(
            id=identity.replace(" ", "-"),
            name=name,
            type=kind,
            best_status=best_status,
            categories=sorted(org_categories),
            claims=claims,
            aliases=sorted(aliases - {name}),
            identifiers=identifiers,
            openalex_institutions=openalex_institutions,
            countries=countries,
            layer2=org_layer2,
        ))

    # Collision assertions across org IDs, ROR IDs, and OpenAlex Institution IDs
    seen_org_ids = set()
    ror_to_orgs = defaultdict(set)
    oa_to_orgs = defaultdict(set)
    for org in entities:
        oid = org["id"]
        if oid in seen_org_ids:
            raise ValueError(f"Duplicate organization id collision: {oid}")
        seen_org_ids.add(oid)
        for ident in org["identifiers"]:
            ror_to_orgs[ident].add(oid)
        for oa in org["openalex_institutions"]:
            oa_to_orgs[oa].add(oid)

    ror_collisions = {k: sorted(v) for k, v in ror_to_orgs.items() if len(v) > 1}
    oa_collisions = {k: sorted(v) for k, v in oa_to_orgs.items() if len(v) > 1}
    total_collisions = len(ror_collisions) + len(oa_collisions)
    if total_collisions:
        raise ValueError(f"Identifier collisions detected: ror={ror_collisions}, oa={oa_collisions}")

    entities.sort(key=lambda item: item["name"].casefold())
    total_claims = sum(len(o["claims"]) for o in entities)

    meta = {
        "schema_version": "2.0",
        "counts": {
            "organizations": len(entities),
            "claims": total_claims,
            "countries": len(all_countries),
            "identifier_collisions": 0,
            "by_status": {s: status_counts.get(s, 0) for s in VALID_STATUSES},
            "by_best_status": {s: best_status_counts.get(s, 0) for s in VALID_STATUSES},
            "by_type": dict(sorted(type_counts.items())),
            "layer2": {
                "orgs_with_sub_units": l2_counts["orgs_with_sub_units"],
                "orgs_with_people": l2_counts["orgs_with_people"],
                "orgs_with_instruments": l2_counts["orgs_with_instruments"],
                "orgs_with_ecosystem_hooks": l2_counts["orgs_with_ecosystem_hooks"],
                "orgs_with_kashmir_affiliations": l2_counts["orgs_with_kashmir_affiliations"],
                "unique_sub_units": len(all_sub_units),
                "unique_categories": len(all_categories),
            },
        },
        "schema_vocab": {
            "domains": dict(schema.DOMAINS),
            "works": dict(schema.WORK_BY_KEY),
            "districts": {k: {"name": v[0], "region": v[1]} for k, v in schema.DISTRICTS.items()},
            "sub_units": sorted(all_sub_units.values(), key=lambda x: x["name"].casefold()),
            "categories": sorted(all_categories),
        },
        "search_log_summary": _load_search_log_summary(),
    }
    return {"meta": meta, "organizations": entities}


if __name__ == "__main__":
    result = build()
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    counts = result["meta"]["counts"]
    print(
        f"{counts['organizations']} organizations, {counts['claims']} evidence entries, "
        f"{counts['countries']} countries, {counts['identifier_collisions']} identifier collisions"
    )
