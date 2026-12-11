"""
CAP Compass AI Counsellor & Full-Website Knowledge Engine.

Provides an intelligent, grounded AI chatbot with live real-time access to 100%
of the CAP Compass platform data:
  1. All 400 Maharashtra CAP Engineering Colleges & 198,336 verified 2023-2026 cutoffs
     (packages, NIRF median/average/highest LPA, recruiters, FRA/Govt fees, ROI,
      GPS locations & Google Maps links, official websites, CET Cell links,
      2026-27 sanctioned intake & ACAP/ILS/TFWS seat matrix).
  2. Live MHT-CET Percentile / Rank Prediction, Comparison, Betterment & Rank Conversion.
  3. All-India Engineering Hub: 130 JoSAA Institutes (23 IITs, 32 NITs, 26 IIITs, 47 GFTIs),
     67,442 JoSAA cutoffs, MoE NIRF 2025 Top-100 Rankings & PDFs, MoE Tuition Waivers,
     and all 28 States & UTs Engineering Counselling Portals.
  4. All 25 Engineering Branches & 8-Semester AICTE/SPPU/MU Syllabi + Statewide Intake.
  5. Complete CAP Counselling Guide, Category & Choice Code Decoders, Document Checklists,
     Maharashtra MahaDBT / Girls / TFWS Scholarships, Platform Tools, Plans & Contact Info.

Operates in Hybrid Mode:
  - Always retrieves live verified facts from the local databases & catalogs first (zero hallucinations).
  - If GEMINI_API_KEY, GROQ_API_KEY, or OPENAI_API_KEY is configured in `.env`, optionally
    synthesizes a conversational LLM answer strictly grounded in the retrieved verified facts.
  - Works 100% out-of-the-box with zero external API keys via its rich built-in RAG engine.
"""

from __future__ import annotations

import difflib
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from .all_india import (
    ALL_INDIA_COUNSELLING_PORTALS,
    AllIndiaPredictRequest,
    NTA_JEE_MAIN_UNIQUE_CANDIDATES,
    OFFICIAL_INDIA_SOURCES,
    _get_india_conn,
    _run_josaa_prediction,
    compute_central_tuition_waiver,
    crl_to_jee_percentile,
    estimate_josaa_category_rank_from_crl,
    jee_percentile_to_crl,
)
from .branch_catalog import (
    BRANCH_CATALOG,
    OFFICIAL_CURRICULUM_SOURCES,
    get_branch_profile,
    match_branch_slug,
)
from .college_insights import (
    FRA_PORTAL_URL,
    MAHADBT_PORTAL_URL,
    MAHARASHTRA_CONCESSIONS,
    NIRF_PORTAL_URL,
    VERIFIED_COLLEGE_INSIGHTS,
    get_college_insights,
    get_college_insights_summary,
)
from .college_locations import CITY_COORDS, LOCALITY_COORDS, get_college_location
from .college_websites import get_college_links
from .database import get_app_db, get_db
from .models import AIChatUsage, CollegeRecord, PaymentOrder
from .rank_scale import get_rank_scale
from .pro_strategy import (
    _build_course_trajectories,
    _compute_mh_net_fee,
    _logistic_prob,
)
from .seat_matrix import (
    ACAP_VACANCY_PDF_URL,
    BROCHURE_2026_PDF_URL,
    SEAT_MATRIX_PDF_URL,
    _load_matrix,
    get_college_seat_matrix,
    get_college_seat_summary,
    get_statewide_branch_intake_stats,
)
from .security import (
    extract_authenticated_user_email,
    get_client_ip,
    resolve_verified_entitlement_tier,
    sanitize_text,
    verify_entitlement_token,
)

router = APIRouter(prefix="/api/ai", tags=["AI Counsellor"])

IST = timezone(timedelta(hours=5, minutes=30))

DAILY_QUOTAS: Dict[str, Dict[str, Any]] = {
    "free": {
        "tier_label": "Starter Free",
        "tokens": 3_000,
        "messages": 8,
        "max_input_chars": 400,
        "max_output_tokens": 450,
        "max_history_turns": 4,
    },
    "pro": {
        "tier_label": "CAP Pro Pass",
        "tokens": 75_000,
        "messages": 150,
        "max_input_chars": 1500,
        "max_output_tokens": 1400,
        "max_history_turns": 12,
    },
    "vip": {
        "tier_label": "Counselling VIP",
        "tokens": 200_000,
        "messages": 400,
        "max_input_chars": 1500,
        "max_output_tokens": 2000,
        "max_history_turns": 16,
    },
}

# Popular abbreviations / aliases -> verified DTE college_code
MH_COLLEGE_ALIASES: Dict[str, str] = {
    "coep": "6006",
    "coep pune": "6006",
    "coep tech": "6006",
    "college of engineering pune": "6006",
    "16006": "6006",
    "vjti": "3012",
    "vjti mumbai": "3012",
    "veermata jijabai": "3012",
    "spit": "3215",
    "spit mumbai": "3215",
    "sardar patel institute of technology": "3215",
    "spce": "3014",
    "spce mumbai": "3014",
    "sardar patel college of engineering": "3014",
    "pict": "6271",
    "pict pune": "6271",
    "pune institute of computer technology": "6271",
    "ict": "3036",
    "ict mumbai": "3036",
    "udct": "3036",
    "institute of chemical technology": "3036",
    "cummins": "6276",
    "cummins pune": "6276",
    "mksss": "6276",
    "walchand": "6007",
    "wce": "6007",
    "wce sangli": "6007",
    "walchand sangli": "6007",
    "dj sanghvi": "3199",
    "djsce": "3199",
    "dwarkadas": "3199",
    "dj": "3199",
    "vit pune": "6273",
    "vishwakarma institute of technology": "6273",
    "viit": "6289",
    "viit pune": "6289",
    "pccoe": "6175",
    "pccoe pune": "6175",
    "pimpri chinchwad": "6175",
    "pccoer": "6822",
    "pccoer ravet": "6822",
    "vesit": "3185",
    "vesit mumbai": "3185",
    "vivekanand chembur": "3185",
    "tsec": "3182",
    "thadomal": "3182",
    "thadomal shahani": "3182",
    "crce": "3184",
    "fr crce": "3184",
    "fr agnel bandra": "3184",
    "father agnel bandra": "3184",
    "fcrit": "3197",
    "fr agnel vashi": "3197",
    "father agnel vashi": "3197",
    "kjsit": "3209",
    "kj somaiya": "3209",
    "somaiya": "3209",
    "somaiya sion": "3209",
    "vit mumbai": "3139",
    "vidyalankar": "3139",
    "vit wadala": "3139",
    "tcet": "3176",
    "thakur": "3176",
    "thakur college": "3176",
    "sfit": "3204",
    "st francis": "3204",
    "dbit": "3208",
    "don bosco": "3208",
    "sakec": "3148",
    "shah and anchor": "3148",
    "shah anchor": "3148",
    "xie": "3214",
    "xavier": "3214",
    "sies": "3211",
    "sies gst": "3211",
    "sies nerul": "3211",
    "pillai": "3207",
    "pce panvel": "3207",
    "bvcoe": "3189",
    "bvcoe navi mumbai": "3189",
    "bharati vidyapeeth kharghar": "3189",
    "terna": "3190",
    "terna nerul": "3190",
    "dmce": "3187",
    "datta meghe": "3187",
    "rgit": "3135",
    "rajiv gandhi": "3135",
    "apsit": "3475",
    "ap shah": "3475",
    "umit": "3035",
    "sndt": "3035",
    "dbatu": "3033",
    "rcoem": "4115",
    "ramdeobaba": "4115",
    "rbu nagpur": "4115",
    "ycce": "4167",
    "ycce nagpur": "4167",
    "ghrce": "4116",
    "raisoni nagpur": "4116",
    "pallotti": "4174",
    "st vincent pallotti": "4174",
    "gcoen": "4025",
    "govt nagpur": "4025",
    "geca": "2008",
    "govt aurangabad": "2008",
    "govt sambhajinagar": "2008",
    "sggs": "2020",
    "sggs nanded": "2020",
    "gcoea": "1002",
    "govt amravati": "1002",
    "ssgmce": "1101",
    "shegaon": "1101",
    "gcoej": "5004",
    "govt jalgaon": "5004",
    "kk wagh": "5121",
    "kkwagh": "5121",
    "sanjivani": "5160",
    "amrutvahini": "5162",
    "gcoeara": "6004",
    "avasari": "6004",
    "gcoek": "6005",
    "gce karad": "6005",
    "govt karad": "6005",
    "dypcoe": "6272",
    "dypcoe akurdi": "6272",
    "dy patil akurdi": "6272",
    "dypiemr": "6802",
    "dypit": "6207",
    "dy patil pimpri": "6207",
    "dit pimpri": "6207",
    "rscoe": "6141",
    "jspm rscoe": "6141",
    "jspm tathawade": "6141",
    "mitaoe": "6146",
    "mit alandi": "6146",
    "pvg": "6274",
    "pvg pune": "6274",
    "pvgcoet": "6274",
    "aissms": "6278",
    "aissms coe": "6278",
    "aissms ioit": "6282",
    "ioit": "6282",
    "modern coe": "6139",
    "pes modern": "6139",
    "mmcoe": "6156",
    "sinhgad": "6177",
    "scoe": "6177",
    "scoe vadgaon": "6177",
    "i2it": "6754",
    "isquareit": "6754",
    "rit sangli": "6214",
    "rit islampur": "6214",
    "kit kolhapur": "6267",
    "kitcoek": "6267",
    "dkte": "6222",
    "wit solapur": "6265",
    "walchand solapur": "6265",
    "zeal": "6298",
    "atharva": "3203",
    "mgm kamothe": "3175",
    "sandip": "5109",
    "skncoe": "6178",
    "kjsce": "3209",
    "frcrce": "3184",
    "vjti matunga": "3012",
    "coep shivajinagar": "6006",
    "spit andheri": "3215",
    "pict dhankawadi": "6271",
    "vit bibwewadi": "6273",
    "pccoe nigdi": "6175",
    "cummins karvenagar": "6276",
    "walchand college": "6007",
    "dy patil": "6272",
    "jspm": "6141",
}

# Popular All-India JoSAA / NIRF aliases
INDIA_INSTITUTE_ALIASES: Dict[str, str] = {
    "iitb": "Indian Institute of Technology Bombay",
    "iit bombay": "Indian Institute of Technology Bombay",
    "iit mumbai": "Indian Institute of Technology Bombay",
    "iitd": "Indian Institute of Technology Delhi",
    "iit delhi": "Indian Institute of Technology Delhi",
    "iitm": "Indian Institute of Technology Madras",
    "iit madras": "Indian Institute of Technology Madras",
    "iit chennai": "Indian Institute of Technology Madras",
    "iitk": "Indian Institute of Technology Kanpur",
    "iit kanpur": "Indian Institute of Technology Kanpur",
    "iitkgp": "Indian Institute of Technology Kharagpur",
    "iit kharagpur": "Indian Institute of Technology Kharagpur",
    "iitr": "Indian Institute of Technology Roorkee",
    "iit roorkee": "Indian Institute of Technology Roorkee",
    "iitg": "Indian Institute of Technology Guwahati",
    "iit guwahati": "Indian Institute of Technology Guwahati",
    "iith": "Indian Institute of Technology Hyderabad",
    "iit hyderabad": "Indian Institute of Technology Hyderabad",
    "iit bhu": "Indian Institute of Technology (BHU) Varanasi",
    "iit varanasi": "Indian Institute of Technology (BHU) Varanasi",
    "iit indore": "Indian Institute of Technology Indore",
    "iit ism": "Indian Institute of Technology (ISM) Dhanbad",
    "ism dhanbad": "Indian Institute of Technology (ISM) Dhanbad",
    "iit patna": "Indian Institute of Technology Patna",
    "iit gandhinagar": "Indian Institute of Technology Gandhinagar",
    "iit ropar": "Indian Institute of Technology Ropar",
    "iit jodhpur": "Indian Institute of Technology Jodhpur",
    "iit mandi": "Indian Institute of Technology Mandi",
    "iit bhubaneswar": "Indian Institute of Technology Bhubaneswar",
    "iit tirupati": "Indian Institute of Technology Tirupati",
    "iit dharwad": "Indian Institute of Technology Dharwad",
    "iit palakkad": "Indian Institute of Technology Palakkad",
    "iit bhilai": "Indian Institute of Technology Bhilai",
    "iit goa": "Indian Institute of Technology Goa",
    "iit jammu": "Indian Institute of Technology Jammu",
    "vnit": "Visvesvaraya National Institute of Technology, Nagpur",
    "vnit nagpur": "Visvesvaraya National Institute of Technology, Nagpur",
    "nit nagpur": "Visvesvaraya National Institute of Technology, Nagpur",
    "nitt": "National Institute of Technology, Tiruchirappalli",
    "nit trichy": "National Institute of Technology, Tiruchirappalli",
    "nitk": "National Institute of Technology Karnataka, Surathkal",
    "nit surathkal": "National Institute of Technology Karnataka, Surathkal",
    "nitw": "National Institute of Technology, Warangal",
    "nit warangal": "National Institute of Technology, Warangal",
    "nit rourkela": "National Institute of Technology, Rourkela",
    "nitr": "National Institute of Technology, Rourkela",
    "mnnit": "Motilal Nehru National Institute of Technology Allahabad",
    "nit allahabad": "Motilal Nehru National Institute of Technology Allahabad",
    "mnit": "Malaviya National Institute of Technology Jaipur",
    "nit jaipur": "Malaviya National Institute of Technology Jaipur",
    "nit calicut": "National Institute of Technology Calicut",
    "nitc": "National Institute of Technology Calicut",
    "svnit": "Sardar Vallabhbhai National Institute of Technology, Surat",
    "nit surat": "Sardar Vallabhbhai National Institute of Technology, Surat",
    "nit kurukshetra": "National Institute of Technology, Kurukshetra",
    "nit durgapur": "National Institute of Technology Durgapur",
    "nit silchar": "National Institute of Technology, Silchar",
    "nit jamshedpur": "National Institute of Technology, Jamshedpur",
    "nit bhopal": "Maulana Azad National Institute of Technology Bhopal",
    "manit": "Maulana Azad National Institute of Technology Bhopal",
    "nit delhi": "National Institute of Technology Delhi",
    "nit hamirpur": "National Institute of Technology Hamirpur",
    "nit jalandhar": "Dr. B R Ambedkar National Institute of Technology, Jalandhar",
    "nit raipur": "National Institute of Technology Raipur",
    "nit patna": "National Institute of Technology Patna",
    "iiita": "Indian Institute of Information Technology, Allahabad",
    "iiit allahabad": "Indian Institute of Information Technology, Allahabad",
    "iiit pune": "Indian Institute of Information Technology (IIIT) Pune",
    "iiit nagpur": "Indian Institute of Information Technology (IIIT) Nagpur",
    "iiit gwalior": "Atal Bihari Vajpayee Indian Institute of Information Technology & Management Gwalior",
    "iiit lucknow": "Indian Institute of Information Technology, Lucknow",
    "iiit jabalpur": "Pt. Dwarka Prasad Mishra Indian Institute of Information Technology, Design & Manufacture Jabalpur",
    "iiit bangalore": "International Institute of Information Technology Bangalore",
    "iiit hyderabad": "International Institute of Information Technology Hyderabad",
    "iiit delhi": "Indraprastha Institute of Information Technology",
    "bits pilani": "Birla Institute of Technology & Science -Pilani",
    "vit vellore": "Vellore Institute of Technology",
    "dtu": "Delhi Technological University",
    "nsut": "Netaji Subhas University of Technology",
    "jadavpur": "Jadavpur University",
    "anna university": "Anna University",
    "srm": "S.R.M. Institute of Science and Technology",
}

WEBSITE_TOOLS: List[Dict[str, str]] = [
    {"name": "Pro Strategy Lab & VIP Command Center", "href": "/pro-command", "desc": "Flagship Paid USP: CAP R1→R4 Seat Simulator & Freeze-vs-Float Advisor, ACAP/ILS Spot Sniper with Scholarship Break-Even, JoSAA vs CAP 5-Year Wealth Matrix & Executive Strategy Dossier."},
    {"name": "MHT-CET College Predictor", "href": "/", "desc": "Predict Maharashtra colleges across 198,336 verified 2023-2026 CAP cutoffs by percentile or State Merit Rank, category, cities & branches."},
    {"name": "All-India JoSAA / CSAB & NIRF Hub", "href": "/all-india", "desc": "Predict 23 IITs, 32 NITs, 26 IIITs & 47 GFTIs (67,442 cutoffs), explore MoE NIRF 2025 Top-100 PDFs, and browse all 28 States/UTs counselling portals."},
    {"name": "Smart Option Form & Mistake Auditor", "href": "/option-form", "desc": "Auto-generate an optimal Dream → Target → Safe CAP preference list with TFWS codes and detect fatal ordering blunders."},
    {"name": "Multi-Quota & TFWS Seat Unlocker", "href": "/quota-optimizer", "desc": "Scan Home University (70%), Other University (30%), Ladies (30%), EWS, TFWS, and Minority pools to find easier entry routes."},
    {"name": "CAP Betterment & Spot-Round Radar", "href": "/betterment", "desc": "Track Round 1 → Round 4 cutoff drops and identify Spot (ACAP) / ILS targets."},
    {"name": "Smart Scholarship, Budget & ROI Finder", "href": "/roi-finder", "desc": "Calculate net 4-year B.Tech fees after MahaDBT/OBC/EWS/Girls 100%/TFWS waivers and compare NIRF median salary payback."},
    {"name": "What-If Score Simulator", "href": "/what-if", "desc": "Simulate ±0.5 / ±1 / ±2 percentile shifts to see colleges unlocked or at risk."},
    {"name": "Interactive College Map", "href": "/map", "desc": "Explore all 400 Maharashtra campuses + All-India IIT/NIT/NIRF campuses on a live map with exact GPS & Google Maps directions."},
    {"name": "College Explorer", "href": "/explorer", "desc": "Search and browse all 400 verified DTE Maharashtra institutes with full profiles, fees, placements, seat matrices & cutoffs."},
    {"name": "Branches, 8-Semester Syllabus & ACAP Seats", "href": "/branches", "desc": "Compare all 25 engineering branches, full 8-semester AICTE/SPPU/MU syllabi, GATE papers, salaries, 2026-27 seat intake & ACAP spot vacancies."},
    {"name": "Side-by-Side College Compare", "href": "/compare", "desc": "Compare up to 4 colleges across fees, NIRF median/highest packages, ROI, intake, and category cutoffs."},
    {"name": "Multi-Year Cutoff Analytics", "href": "/analytics", "desc": "Visualize 2023-2026 Round 1-4 cutoff trajectories and category/branch comparisons."},
    {"name": "Rank & Percentile Calculator", "href": "/rank-calculator", "desc": "Convert MHT-CET marks & percentile ↔ 2023-2026 State Merit Rank."},
    {"name": "CAP Guide & Document Checklist", "href": "/cap-guide", "desc": "Interactive category-specific document checklist, 7-step CAP process, Freeze vs Betterment rules, and DTE choice code decoder."},
    {"name": "Plans & Pricing", "href": "/pricing", "desc": "Starter Free (₹0), CAP Pro Pass (₹199 one-time), and Counselling VIP + 1-on-1 Review (₹499 one-time)."},
    {"name": "AI Counsellor (Full Screen)", "href": "/ai-chat", "desc": "Dedicated full-screen AI assistant with access to every college, package, fee, location, cutoff, syllabus, and counselling guide."},
    {"name": "About CAP Compass", "href": "/about", "desc": "Platform overview, verified government sources, creator Arsh Shaikh, and WhatsApp support desk (+91 9920627188)."},
]

CATEGORY_GUIDE: Dict[str, str] = {
    "GOPENS": "General OPEN – State Level (Autonomous / Govt / Minority open seats)",
    "GOPENH": "General OPEN – Home University 70% Quota (students from same university region)",
    "GOPENO": "General OPEN – Other Than Home University 30% Quota",
    "LOPENS": "Ladies OPEN – State Level (30% horizontal ladies reservation)",
    "LOPENH": "Ladies OPEN – Home University",
    "LOPENO": "Ladies OPEN – Other Than Home University",
    "GOBCS": "General OBC – State Level (requires Non-Creamy Layer & Caste Validity)",
    "GOBCH": "General OBC – Home University",
    "GOBCO": "General OBC – Other Than Home University",
    "LOBCS": "Ladies OBC – State Level",
    "GSEBCS": "General SEBC (Maratha Reservation) – State Level",
    "LSEBCS": "Ladies SEBC – State Level",
    "GSCS": "General SC – State Level",
    "LSCS": "Ladies SC – State Level",
    "GSTS": "General ST – State Level",
    "LSTS": "Ladies ST – State Level",
    "GVJS": "General VJ/DT(A) – State Level",
    "GNT1S": "General NT-1 (NT-B) – State Level",
    "GNT2S": "General NT-2 (NT-C) – State Level",
    "GNT3S": "General NT-3 (NT-D) – State Level",
    "EWS": "Economically Weaker Section (10% supernumerary, family income < ₹8 Lakh)",
    "TFWS": "Tuition Fee Waiver Scheme (5% supernumerary, 100% tuition waiver, family income < ₹8 Lakh, choice code ends with 'T')",
    "MI": "Minority Quota (51% seats in Linguistic/Religious Minority colleges: Gujarati, Sindhi, Christian, Hindi, Jain, Tamil, Malayalam)",
    "DEFOPENS": "Defence Personnel Quota – OPEN",
    "PWDOPENS": "Persons with Disability (PwD) – OPEN",
    "ORPHAN": "Orphan Quota (1% institutional reservation)",
}

CAP_DOCUMENTS: Dict[str, List[str]] = {
    "ALL": [
        "MHT-CET / JEE Main Score Card",
        "SSC (Class 10) Marksheet (also proof of Date of Birth)",
        "HSC (Class 12) Marksheet (PCM aggregate)",
        "School / College Leaving Certificate (LC / TC)",
        "Maharashtra Domicile Certificate (or Birth Certificate / School LC showing birthplace in Maharashtra)",
        "Indian Nationality Certificate (or Passport / Domicile mentioning Indian)",
        "Aadhaar Card & Passport-size Photograph + Signature",
    ],
    "OBC": [
        "Caste Certificate",
        "Caste Validity Certificate (or valid receipt as permitted by CET Cell)",
        "Non-Creamy Layer (NCL) Certificate valid for current financial year (Central format issued on/after April 1 for JoSAA)",
    ],
    "SEBC": ["SEBC Caste Certificate", "Caste Validity Certificate", "Valid Non-Creamy Layer (NCL) Certificate"],
    "SC_ST": ["Caste Certificate", "Caste Validity Certificate (No NCL required for SC/ST)"],
    "VJNT": ["VJ/NT Caste Certificate", "Caste Validity Certificate", "Valid Non-Creamy Layer (NCL) Certificate"],
    "EWS": ["EWS Eligibility Certificate issued on/after April 1st (Central format for JoSAA)", "Family Income Certificate (< ₹8 Lakh from Tahsildar)"],
    "TFWS": ["Family Income Certificate from Tahsildar (Annual income < ₹8 Lakh)"],
    "MINORITY": ["Minority Community Declaration / Proforma-O or LC mentioning Religion/Mother Tongue"],
    "PWD": ["Disability Certificate (UDID / Civil Surgeon / Medical Board — >= 40% benchmark disability)"],
    "DEFENCE": ["Defence Service Certificate (Proforma C/D/E) of Parent/Guardian"],
}

CAP_STEPS = [
    ("1. Online Registration & Fee Payment", "Register on cetcell.mahacet.org, enter academic/category details, and pay registration fee."),
    ("2. Document Upload & Scrutiny", "Choose E-Scrutiny (online) or Physical Scrutiny at a Facilitation Centre (FC) to get documents verified."),
    ("3. Provisional Merit List & Grievances", "Verify your State Merit Rank, All-India Rank, and category. Raise grievances before the deadline."),
    ("4. Final Merit List", "Final State Merit Number is published — use this rank in CAP Compass for highest accuracy."),
    ("5. CAP Round Option Form Filling", "Fill & confirm ordered 9/10-digit Choice Codes (Dream → Target → Safe). Unconfirmed forms are skipped!"),
    ("6. Seat Allotment, Freeze/Betterment & Reporting", "Check allotment, pay ₹1,000 Seat Acceptance Fee, choose Freeze or Not-Freeze (Betterment), and report if frozen."),
    ("7. Subsequent CAP Rounds, 20% ILS & ACAP Spot Rounds", "Upgrade through CAP Rounds II–IV; remaining vacancies are filled via institute-level (ILS) & Against-CAP (ACAP) merit rounds."),
]

# ---------------------------------------------------------------------------
# FAST IN-MEMORY INDEX CACHE (Built once lazily from SQLite + JSON)
# ---------------------------------------------------------------------------
_INDEX_LOCK = threading.Lock()
_INDEX_CACHE: Optional[Dict[str, Any]] = None
_BUNDLE_LOCK = threading.Lock()
_BUNDLE_CACHE: Dict[Tuple[str, str], Dict[str, Any]] = {}
_BUNDLE_CACHE_MAX = 512

_STOP_WORDS = {
    "the", "of", "and", "in", "for", "to", "a", "an", "is", "are", "was", "what",
    "which", "who", "how", "where", "when", "tell", "me", "about", "give", "show",
    "details", "detail", "info", "information", "all", "everything", "college",
    "colleges", "engineering", "institute", "technology", "university", "package",
    "packages", "placement", "placements", "salary", "fees", "fee", "location",
    "address", "map", "cutoff", "cutoffs", "rank", "percentile", "branch", "branches",
    "best", "top", "good", "vs", "or", "compare", "comparison", "with", "at", "my",
    "can", "i", "get", "for", "from", "please", "pls", "maharashtra", "india",
    "campus", "seats", "intake", "website", "link", "links", "highest", "average",
    "median", "lowest", "roi", "society", "trust", "education", "educational",
    "shri", "dr", "smt", "prof", "sanstha", "mandal", "charitable", "pratishthan",
    "foundation", "group", "autonomous", "management", "research", "science",
}


def _norm_text(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def _load_index(db: Session) -> Dict[str, Any]:
    global _INDEX_CACHE
    if _INDEX_CACHE is not None:
        return _INDEX_CACHE
    with _INDEX_LOCK:
        if _INDEX_CACHE is not None:
            return _INDEX_CACHE

        # 1. Load all Maharashtra colleges
        rows = (
            db.query(
                CollegeRecord.college_code,
                CollegeRecord.college_name,
                CollegeRecord.city,
            )
            .distinct()
            .all()
        )
        mh_colleges: Dict[str, Dict[str, Any]] = {}
        cities_set = set()
        for code, name, city in rows:
            if not code or not name:
                continue
            code_s = str(code).strip()
            city_s = str(city or "").strip()
            if city_s and city_s != "Unknown":
                cities_set.add(city_s)
            if code_s not in mh_colleges or len(name) > len(mh_colleges[code_s]["college_name"]):
                norm_n = _norm_text(name)
                tokens = {t for t in norm_n.split() if len(t) >= 3 and t not in _STOP_WORDS}
                mh_colleges[code_s] = {
                    "college_code": code_s,
                    "college_name": name.strip(),
                    "city": city_s,
                    "norm_name": norm_n,
                    "tokens": tokens,
                }

        total_mh_records = db.query(func.count(CollegeRecord.id)).scalar() or 0
        mh_branches = sorted(
            {
                r[0]
                for r in db.query(CollegeRecord.branch_name)
                .distinct()
                .filter(CollegeRecord.branch_name.isnot(None))
                .all()
            }
        )

        # 2. Load JoSAA & NIRF index
        josaa_insts: List[Dict[str, Any]] = []
        nirf_insts: List[Dict[str, Any]] = []
        total_josaa_records = 0
        india_states = set()
        try:
            conn = _get_india_conn()
            try:
                for r in conn.execute(
                    "SELECT id, code, name, institute_type, exam_type, city, state, lat, lng, nirf_rank, nirf_score, nirf_pdf_url FROM josaa_institutes"
                ).fetchall():
                    d = dict(r)
                    d["norm_name"] = _norm_text(d["name"])
                    d["tokens"] = {t for t in d["norm_name"].split() if len(t) >= 3 and t not in _STOP_WORDS}
                    josaa_insts.append(d)
                    if d.get("state"):
                        india_states.add(d["state"])
                for r in conn.execute(
                    "SELECT nirf_id, nirf_rank, institute_name, institute_type, city, state, nirf_score, lat, lng, pdf_url FROM nirf_rankings ORDER BY nirf_rank ASC"
                ).fetchall():
                    d = dict(r)
                    d["norm_name"] = _norm_text(d["institute_name"])
                    d["tokens"] = {t for t in d["norm_name"].split() if len(t) >= 3 and t not in _STOP_WORDS}
                    nirf_insts.append(d)
                total_josaa_records = conn.execute("SELECT COUNT(*) FROM josaa_cutoffs").fetchone()[0]
            finally:
                conn.close()
        except Exception:
            pass

        sm = _load_matrix()
        sm_colleges = sm.get("colleges", {})
        total_intake_2026 = sum(
            int(v.get("total_sanctioned_intake") or 0) for v in sm_colleges.values()
        )
        total_acap_2026 = sum(
            int(v.get("total_acap_vacant_seats") or 0) for v in sm_colleges.values()
        )

        recruiter_map: Dict[str, List[str]] = {}
        recruiter_display: Dict[str, str] = {}
        for c_code, ins_entry in VERIFIED_COLLEGE_INSIGHTS.items():
            if c_code not in mh_colleges:
                continue
            for rec_name in ins_entry.get("top_recruiters") or []:
                rn_key = _norm_text(rec_name)
                if not rn_key:
                    continue
                recruiter_display.setdefault(rn_key, rec_name)
                if c_code not in recruiter_map.setdefault(rn_key, []):
                    recruiter_map[rn_key].append(c_code)
        for rn_key in recruiter_map:
            recruiter_map[rn_key].sort(
                key=lambda c: -float(VERIFIED_COLLEGE_INSIGHTS[c].get("nirf_median_lpa") or 0.0)
            )

        _INDEX_CACHE = {
            "mh_colleges": mh_colleges,
            "mh_cities": sorted(cities_set),
            "mh_branches": mh_branches,
            "total_mh_records": int(total_mh_records),
            "josaa_insts": josaa_insts,
            "nirf_insts": nirf_insts,
            "total_josaa_records": int(total_josaa_records),
            "india_states": sorted(india_states),
            "seat_matrix_colleges_count": len(sm_colleges),
            "seat_matrix_courses_count": len(sm.get("courses", {})),
            "seat_matrix_total_intake": int(total_intake_2026),
            "seat_matrix_total_acap": int(total_acap_2026),
            "recruiter_map": recruiter_map,
            "recruiter_display": recruiter_display,
        }
        return _INDEX_CACHE


# ---------------------------------------------------------------------------
# ENTITY EXTRACTION HELPERS
# ---------------------------------------------------------------------------
def _fmt_inr(amount: Optional[int]) -> str:
    if amount is None:
        return "N/A"
    s = str(int(round(amount)))
    if len(s) <= 3:
        return f"₹{s}"
    last3 = s[-3:]
    rest = s[:-3]
    parts = []
    while len(rest) > 2:
        parts.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        parts.append(rest)
    return "₹" + ",".join(reversed(parts)) + "," + last3


def _extract_mh_colleges(text: str, index: Dict[str, Any], max_hits: int = 4) -> List[str]:
    """Identify up to `max_hits` Maharashtra DTE college codes referenced in `text`."""
    norm = _norm_text(text)
    if not norm:
        return []
    padded = f" {norm} "
    found: List[Tuple[int, str]] = []  # (position_or_score, code)
    seen = set()

    # 1. Explicit 4/5-digit DTE codes (avoid years 2020-2029 and ranks >= 10000 unless exact code match)
    for m in re.finditer(r"\b(\d{4,5})\b", text):
        raw_c = m.group(1)
        if raw_c in ("2020", "2021", "2022", "2023", "2024", "2025", "2026", "2027", "2028"):
            continue
        code = "6006" if raw_c == "16006" else ("4005" if raw_c == "14005" else raw_c)
        if code in index["mh_colleges"] and code not in seen:
            # Make sure it wasn't preceded by "rank" / "fee" / "seats" / "rs"
            before = text[max(0, m.start() - 18) : m.start()].lower()
            if not re.search(r"(rank|air|crl|rs|₹|inr|fee|under|below|above|seats?|intake)\s*#?$", before):
                seen.add(code)
                found.append((m.start(), code))

    # 2. Exact alias matching (longest aliases first so "vit pune" beats "vit")
    sorted_aliases = sorted(MH_COLLEGE_ALIASES.items(), key=lambda kv: -len(kv[0]))
    for alias, code in sorted_aliases:
        if code in seen or code not in index["mh_colleges"]:
            continue
        needle = f" {alias} "
        pos = padded.find(needle)
        if pos != -1:
            # Disambiguate "vit" alone -> default VIT Pune (6273) unless vellore or mumbai/wadala mentioned
            if alias == "vit" and ("vellore" in norm or "mumbai" in norm or "wadala" in norm):
                continue
            if alias == "dj" and "sanghvi" not in norm and "college" not in norm and "mumbai" not in norm:
                continue
            seen.add(code)
            found.append((pos, code))

    # Special standalone "vit" handling when user asks "vit" without pune/mumbai/vellore
    if " vit " in padded and "vellore" not in norm and "6273" not in seen and "3139" not in seen:
        code = "3139" if ("mumbai" in norm or "wadala" in norm) else "6273"
        seen.add(code)
        found.append((padded.find(" vit "), code))

    # 3. Token-overlap fuzzy matching against all 400 official college names
    if len(found) < max_hits:
        q_tokens = {t for t in norm.split() if len(t) >= 3 and t not in _STOP_WORDS}
        # Strip pure city/locality names, All-India names & common branch words so
        # "Colleges near Akurdi" or "IIT Bombay" never false-match an unrelated MH college
        city_tokens = {t for c in index["mh_cities"] for t in _norm_text(c).split()}
        city_tokens.update(t for kw, _ in LOCALITY_COORDS for t in kw.split())
        city_tokens.update(
            {
                "bombay", "delhi", "madras", "chennai", "kanpur", "kharagpur", "roorkee",
                "guwahati", "hyderabad", "varanasi", "bhu", "indore", "dhanbad", "patna",
                "gandhinagar", "ropar", "jodhpur", "mandi", "bhubaneswar", "tirupati",
                "dharwad", "palakkad", "bhilai", "goa", "jammu", "trichy", "tiruchirappalli",
                "surathkal", "warangal", "rourkela", "allahabad", "jaipur", "calicut",
                "surat", "kurukshetra", "durgapur", "silchar", "jamshedpur", "bhopal",
                "hamirpur", "jalandhar", "raipur", "gwalior", "lucknow", "jabalpur",
                "bangalore", "bengaluru", "pilani", "vellore", "kolkata", "bits", "srm",
                "jadavpur", "anna", "dtu", "nsut", "rvce", "bmsce", "msrit",
            }
        )
        branch_noise = {
            "computer", "cse", "aiml", "aids", "data", "artificial", "intelligence",
            "mechanical", "civil", "electrical", "electronics", "entc", "ece", "chemical",
            "vlsi", "robotics", "automation", "information", "cyber", "security", "ai", "ml",
            "open", "obc", "sebc", "ews", "tfws", "ladies", "girls", "female", "male",
            "women", "womens", "only", "gopens", "lopens", "gobcs", "gscs", "gsts",
            "minority", "autonomous", "govt", "government", "private", "aided", "best",
            "top", "good", "list", "show", "fees", "fee", "package", "placement", "salary",
            "highest", "average", "median", "location", "cutoff", "round", "cap", "spot",
            "acap", "ils", "josaa", "csab", "nirf", "iit", "nit", "iiit", "gfti", "jee",
            "cet", "mht", "syllabus", "semester", "hostel", "review", "reviews", "campus",
            "distance", "near", "around", "scholarship", "waiver", "document", "documents",
            "pricing", "plan", "pro", "vip", "compare", "better", "state", "states", "portal",
            "portals", "counselling", "counseling", "karnataka", "kcet", "comedk", "tnea",
            "wbjee", "eapcet", "uptac", "acpc", "keam", "reap", "hstes", "ojee",
        }
        distinctive = q_tokens - city_tokens - branch_noise
        if distinctive:
            scored: List[Tuple[float, str]] = []
            for code, meta in index["mh_colleges"].items():
                if code in seen:
                    continue
                col_tokens = meta["tokens"] - city_tokens
                if not col_tokens:
                    continue
                overlap = distinctive & col_tokens
                if not overlap:
                    continue
                # Score by overlap count + fraction of college tokens matched + verified boost
                ratio = len(overlap) / max(1, min(len(distinctive), len(col_tokens)))
                score = len(overlap) * 2.0 + ratio * 2.5 + (0.6 if code in VERIFIED_COLLEGE_INSIGHTS else 0.0)
                if len(overlap) >= 2 or (len(overlap) == 1 and len(next(iter(overlap))) >= 6 and ratio >= 0.45):
                    scored.append((score, code))
            scored.sort(key=lambda x: -x[0])
            for _, code in scored[: max_hits - len(found)]:
                seen.add(code)
                found.append((10_000, code))

        # 4. Typo-tolerant fuzzy alias recovery (e.g. "coepp", "walchnd", "cumins", "thadmal")
        if not found and distinctive:
            alias_keys = [k for k in MH_COLLEGE_ALIASES.keys() if len(k) >= 4 and not k.isdigit()]
            words = [w for w in norm.split() if len(w) >= 4 and w not in _STOP_WORDS and w not in branch_noise and w not in city_tokens]
            cands = list(words)
            for i in range(len(words) - 1):
                cands.append(f"{words[i]} {words[i + 1]}")
            for cand in cands:
                matches = difflib.get_close_matches(cand, alias_keys, n=1, cutoff=0.82)
                if matches and matches[0][0] == cand[0]:
                    f_code = MH_COLLEGE_ALIASES[matches[0]]
                    if f_code in index["mh_colleges"] and f_code not in seen:
                        seen.add(f_code)
                        found.append((12_000 + norm.find(cand.split()[0]), f_code))
                        if len(found) >= max_hits:
                            break

    found.sort(key=lambda x: x[0])
    return [c for _, c in found[:max_hits]]


def _extract_india_institutes(text: str, index: Dict[str, Any], max_hits: int = 4) -> List[Dict[str, Any]]:
    """Identify JoSAA or NIRF Top-100 All-India institutes mentioned in `text`."""
    norm = _norm_text(text)
    if not norm:
        return []
    padded = f" {norm} "
    hits: List[Dict[str, Any]] = []
    seen_names = set()

    # Check alias table first
    for alias, target_name in sorted(INDIA_INSTITUTE_ALIASES.items(), key=lambda kv: -len(kv[0])):
        if f" {alias} " in padded:
            # Find in josaa_insts first, else nirf_insts
            t_low = target_name.lower()
            match_j = next((j for j in index["josaa_insts"] if t_low in j["name"].lower()), None)
            if match_j and match_j["name"] not in seen_names:
                seen_names.add(match_j["name"])
                hits.append({"source": "josaa", **match_j})
                continue
            match_n = next((n for n in index["nirf_insts"] if t_low in n["institute_name"].lower()), None)
            if match_n and match_n["institute_name"] not in seen_names:
                seen_names.add(match_n["institute_name"])
                hits.append({"source": "nirf", **match_n})

    # Direct pattern like "iit <city>", "nit <city>", "iiit <city>"
    for m in re.finditer(r"\b(iit|nit|iiit)\s+([a-z]{3,16})\b", norm):
        itype, place = m.group(1).upper(), m.group(2)
        for j in index["josaa_insts"]:
            if j["institute_type"] == itype and (
                place in j["norm_name"]
                or place in _norm_text(j["city"])
                or bool(difflib.get_close_matches(place, [w for w in j["norm_name"].split() if len(w) >= 4], n=1, cutoff=0.80))
            ):
                if j["name"] not in seen_names:
                    seen_names.add(j["name"])
                    hits.append({"source": "josaa", **j})
                    break

    # Fuzzy alias recovery for typos like "vnit nagpr", "bits pilni"
    if not hits and re.search(r"\b(iit|nit|iiit|vnit|mnit|nitk|bits|dtu|nsut|jadavpur)\b", norm):
        ind_keys = [k for k in INDIA_INSTITUTE_ALIASES.keys() if len(k) >= 4]
        toks = norm.split()
        bigrams = [f"{toks[i]} {toks[i + 1]}" for i in range(len(toks) - 1)] + [t for t in toks if len(t) >= 4]
        for bg in bigrams:
            close = difflib.get_close_matches(bg, ind_keys, n=1, cutoff=0.82)
            if close and close[0][0] == bg[0]:
                t_low = INDIA_INSTITUTE_ALIASES[close[0]].lower()
                match_j = next((j for j in index["josaa_insts"] if t_low in j["name"].lower()), None)
                if match_j and match_j["name"] not in seen_names:
                    seen_names.add(match_j["name"])
                    hits.append({"source": "josaa", **match_j})
                    break

    return hits[:max_hits]


def _extract_cities_and_localities(text: str, index: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    norm = _norm_text(text)
    padded = f" {norm} "
    cities: List[str] = []
    localities: List[str] = []

    # Handle Aurangabad -> Chhatrapati Sambhajinagar & Ahmednagar -> Ahilyanagar aliases
    if " aurangabad " in padded or " sambhajinagar " in padded:
        cities.append("Chhatrapati Sambhajinagar")
    if " ahmednagar " in padded or " ahilyanagar " in padded:
        cities.append("Ahilyanagar")
    if " osmanabad " in padded or " dharashiv " in padded:
        cities.append("Dharashiv")
    if " navi mumbai " in padded:
        cities.append("Navi Mumbai")

    for c in index["mh_cities"]:
        cn = _norm_text(c)
        if not cn or cn == "maharashtra":
            continue
        if f" {cn} " in padded and c not in cities:
            # Avoid matching "Mumbai" if user only said "Navi Mumbai"
            if c == "Mumbai" and "navi mumbai" in norm and norm.replace("navi mumbai", "").find("mumbai") == -1:
                continue
            cities.append(c)

    for kw, _ in LOCALITY_COORDS:
        if f" {kw} " in padded and kw not in localities:
            localities.append(kw)

    return cities, localities


def _extract_branch_query(text: str) -> Tuple[Optional[str], List[str]]:
    """
    Returns (canonical_branch_slug, matching_mh_branch_keywords) if user mentions a branch.
    """
    low = (text or "").lower()
    patterns: List[Tuple[str, str, List[str]]] = [
        (r"\b(ai\s*&?\s*ds|aids|artificial intelligence and data science|data science)\b", "ai-and-data-science", ["Artificial Intelligence and Data Science", "Artificial Intelligence (AI) and Data Science", "Data Science"]),
        (r"\b(ai\s*&?\s*ml|aiml|machine learning|cse[\s\-]*aiml)\b", "ai-and-machine-learning", ["Artificial Intelligence and Machine Learning", "Computer Science and Engineering (Artificial Intelligence and Machine Learning)", "Computer Science and Engineering(Artificial Intelligence and Machine Learning)"]),
        (r"\b(cyber\s*security|blockchain|iot|internet of things)\b", "cyber-security-iot-blockchain", ["Cyber Security", "Internet of Things"]),
        (r"\b(csbs|business systems|computer science and design|csd)\b", "cs-business-and-design", ["Computer Science and Business Systems", "Computer Science and Design"]),
        (r"\b(vlsi|semiconductor|chip design)\b", "vlsi-design-and-technology", ["VLSI"]),
        (r"\b(ecs|ecm|electronics and computer)\b", "electronics-and-computer-engineering", ["Electronics and Computer Engineering", "Electronics and Computer Science"]),
        (r"\b(entc|e&tc|ece|electronics and telecommunication|telecommunication)\b", "electronics-and-telecommunication", ["Electronics and Telecommunication Engg"]),
        (r"\b(information technology|\bit\b(?=\s+(branch|cutoff|cutoffs|syllabus|seats|intake|colleges|in|at|for|vs|or))|\b(cs|cse)\s*/\s*it\b|\bvs\s+it\b|\bfor\s+it\b)\b", "information-technology", ["Information Technology"]),
        (r"\b(computer engineering|computer science|\bcse\b|\bcs\b|\bce\b(?=\s+(branch|cutoff|vs|syllabus)))\b", "computer-science-engineering", ["Computer Engineering", "Computer Science and Engineering"]),
        (r"\b(electrical|eee|\bee\b(?=\s+(branch|cutoff|syllabus|vs)))\b", "electrical-engineering", ["Electrical Engineering"]),
        (r"\b(robotics|mechatronics|automation and robotics)\b", "robotics-automation-mechatronics", ["Automation and Robotics", "Robotics and Automation", "Mechatronics Engineering"]),
        (r"\b(mechanical|mech)\b", "mechanical-engineering", ["Mechanical Engineering"]),
        (r"\b(civil engineering|\bcivil\b)\b", "civil-engineering", ["Civil Engineering"]),
        (r"\b(chemical engineering|\bchemical\b|petrochemical)\b", "chemical-and-petrochemical", ["Chemical Engineering"]),
        (r"\b(instrumentation)\b", "instrumentation-and-control", ["Instrumentation and Control Engineering", "Instrumentation Engineering"]),
        (r"\b(aerospace|aeronautical)\b", "aerospace-and-aeronautical", ["Aeronautical Engineering"]),
        (r"\b(automobile|automotive)\b", "automobile-engineering", ["Automobile Engineering"]),
        (r"\b(biotech|biotechnology|biomedical)\b", "biotech-and-biomedical", ["Bio Technology", "Bio Medical Engineering"]),
        (r"\b(metallurg|materials)\b", "metallurgical-and-materials", ["Metallurgy and Material Technology"]),
        (r"\b(production engineering|industrial engineering)\b", "production-and-industrial", ["Production Engineering"]),
        (r"\b(mathematics and computing|\bmnc\b)\b", "mathematics-and-computing", ["Mathematics"]),
        (r"\b(textile|mining|agricultural|fire)\b", "textile-mining-agri-fire", ["Textile Technology"]),
        (r"\b(architecture|b\.?arch)\b", "architecture-and-planning", []),
        (r"\b(engineering physics)\b", "engineering-physics-and-sciences", []),
    ]
    for pat, slug, mh_names in patterns:
        if re.search(pat, low):
            return slug, mh_names
    return None, []


def _extract_all_branch_slugs(text: str) -> List[str]:
    low = (text or "").lower()
    checks = [
        (r"\b(computer science|computer engineering|\bcse\b|\bcs\b)\b", "computer-science-engineering"),
        (r"\b(information technology|\bit\b(?=\s+(vs|or|branch|cutoff|syllabus|and|\?|$)))\b", "information-technology"),
        (r"\b(ai\s*&?\s*ds|aids|data science)\b", "ai-and-data-science"),
        (r"\b(ai\s*&?\s*ml|aiml|machine learning)\b", "ai-and-machine-learning"),
        (r"\b(cyber\s*security|iot|blockchain)\b", "cyber-security-iot-blockchain"),
        (r"\b(entc|e&tc|ece|telecommunication)\b", "electronics-and-telecommunication"),
        (r"\b(ecs|ecm|electronics and computer)\b", "electronics-and-computer-engineering"),
        (r"\b(vlsi)\b", "vlsi-design-and-technology"),
        (r"\b(electrical|eee)\b", "electrical-engineering"),
        (r"\b(mechanical|mech)\b", "mechanical-engineering"),
        (r"\b(robotics|mechatronics)\b", "robotics-automation-mechatronics"),
        (r"\b(civil)\b", "civil-engineering"),
        (r"\b(chemical)\b", "chemical-and-petrochemical"),
        (r"\b(instrumentation)\b", "instrumentation-and-control"),
        (r"\b(aerospace|aeronautical)\b", "aerospace-and-aeronautical"),
    ]
    out: List[str] = []
    for pat, slug in checks:
        if re.search(pat, low) and slug not in out:
            out.append(slug)
    return out


def _extract_mh_category(text: str, default: str = "GOPENS") -> str:
    up = (text or "").upper()
    # Direct exact CAP category code
    exact = re.search(
        r"\b(GOPENS|GOPENH|GOPENO|LOPENS|LOPENH|LOPENO|GOBCS|GOBCH|GOBCO|LOBCS|LOBCH|LOBCO|"
        r"GSEBCS|GSEBCH|GSEBCO|LSEBCS|LSEBCH|LSEBCO|GSCS|GSCH|GSCO|LSCS|LSCH|LSCO|"
        r"GSTS|GSTH|GSTO|LSTS|LSTH|LSTO|GVJS|GVJH|GVJO|LVJS|LVJH|LVJO|"
        r"GNT1S|GNT1H|GNT1O|LNT1S|LNT1H|LNT1O|GNT2S|GNT2H|GNT2O|LNT2S|LNT2H|LNT2O|"
        r"GNT3S|GNT3H|GNT3O|LNT3S|LNT3H|LNT3O|EWS|TFWS|MI|ORPHAN|DEFOPENS|PWDOPENS)\b",
        up,
    )
    if exact:
        return exact.group(1)

    low = (text or "").lower()
    if re.search(r"\btfws\b", low):
        return "TFWS"
    if re.search(r"\bews\b", low):
        return "EWS"
    if re.search(r"\b(minority|gujarati|sindhi|christian|hindi|jain|tamil|malayalam)\s+(quota|seat|seats|cutoff|category)?\b", low):
        return "MI"
    if re.search(r"\borphan\b", low):
        return "ORPHAN"

    is_ladies = bool(re.search(r"\b(ladies|lady|female|girl|girls|women|woman)\b", low))
    is_def = bool(re.search(r"\b(defence|defense)\b", low))
    is_pwd = bool(re.search(r"\b(pwd|disabled|disability)\b", low))
    suffix = "H" if re.search(r"\bhome\s*univ", low) else ("O" if re.search(r"\bother\s*(than\s*)?home\s*univ", low) else "S")

    caste = "OPEN"
    if re.search(r"\bobc\b", low):
        caste = "OBC"
    elif re.search(r"\b(sebc|maratha)\b", low):
        caste = "SEBC"
    elif re.search(r"\bnt[\s\-]?1\b|\bnt[\s\-]?b\b", low):
        caste = "NT1"
    elif re.search(r"\bnt[\s\-]?2\b|\bnt[\s\-]?c\b", low):
        caste = "NT2"
    elif re.search(r"\bnt[\s\-]?3\b|\bnt[\s\-]?d\b", low):
        caste = "NT3"
    elif re.search(r"\b(vj|vjnt|dt)\b", low):
        caste = "VJ"
    elif re.search(r"\bsc\b", low):
        caste = "SC"
    elif re.search(r"\bst\b", low):
        caste = "ST"
    elif re.search(r"\b(open|general|gen)\b", low):
        caste = "OPEN"
    else:
        if not (is_ladies or is_def or is_pwd):
            return default

    if is_pwd:
        return f"PWD{caste}S"
    if is_def:
        return f"DEF{caste}S"
    prefix = "L" if is_ladies else "G"
    return f"{prefix}{caste}{suffix}"


def _extract_josaa_category(text: str) -> str:
    low = (text or "").lower()
    if "obc" in low:
        return "OBC-NCL"
    if "ews" in low:
        return "EWS"
    if re.search(r"\bsc\b", low):
        return "SC"
    if re.search(r"\bst\b", low):
        return "ST"
    return "OPEN"


_PCM_MARKS_ANCHORS: List[Tuple[float, float]] = [
    (200.0, 100.00),
    (175.0, 99.90),
    (160.0, 99.65),
    (150.0, 99.30),
    (140.0, 98.80),
    (130.0, 98.05),
    (120.0, 97.00),
    (110.0, 95.60),
    (100.0, 93.80),
    (90.0, 91.00),
    (80.0, 86.50),
    (70.0, 79.00),
    (60.0, 68.00),
    (50.0, 52.00),
    (35.0, 25.00),
    (0.0, 1.00),
]


def _marks_to_percentile_est(marks: float) -> float:
    m = max(0.0, min(200.0, float(marks)))
    for i in range(len(_PCM_MARKS_ANCHORS) - 1):
        m_hi, p_hi = _PCM_MARKS_ANCHORS[i]
        m_lo, p_lo = _PCM_MARKS_ANCHORS[i + 1]
        if m >= m_lo:
            if m_hi == m_lo:
                return p_hi
            ratio = (m - m_lo) / (m_hi - m_lo)
            return round(p_lo + ratio * (p_hi - p_lo), 2)
    return 1.0


def _extract_marks(text: str) -> Optional[float]:
    low = (text or "").lower()
    m = re.search(r"\b(\d{2,3}(?:\.\d+)?)\s*(?:marks?\b|/200\b|out\s+of\s+200\b)", low)
    if m:
        val = float(m.group(1))
        if 15.0 <= val <= 200.0:
            return val
    return None


def _extract_score(text: str) -> Tuple[Optional[float], Optional[int]]:
    """
    Extract (percentile, rank) from natural language text.
    Supports: '98.5 percentile', '98.5%ile', '98.5%', 'got 96.4', 'rank 12000', '12.5k rank', 'air 2500', '145 marks'.
    """
    low = (text or "").lower()
    pct: Optional[float] = None
    rnk: Optional[int] = None

    for m_pct in re.finditer(r"(\d{1,2}(?:\.\d{1,4})?|100(?:\.0+)?)\s*(%ile|percentile|%|\bpct\b)", low):
        val = float(m_pct.group(1))
        unit = m_pct.group(2)
        after = low[m_pct.end() : m_pct.end() + 30]
        # Ignore percentages that refer to fee waivers, quotas, or seat shares (e.g. "100% fee waiver", "20% ILS", "70% home")
        if unit == "%" and re.match(
            r"^\s*(?:tuition|fee|fees|waiver|scholarship|reimbursement|quota|reservation|seats?|ils|home|other|ladies|girls|female|discount|off|supernumerary|identical|placement)",
            after,
        ):
            continue
        if 1.0 <= val <= 100.0:
            pct = val
            break

    # Catch "scored 97.4" / "at 96.5" / "with 94.2" when no % sign
    if pct is None:
        m_ctx_pct = re.search(r"(?:at|with|got|scored|score|have|is)\s+(\d{2}\.\d{1,4})\b", low)
        if m_ctx_pct:
            val = float(m_ctx_pct.group(1))
            if 20.0 <= val <= 100.0:
                pct = val

    # Rank patterns: "rank 12000", "rank 12,500", "rank 15k", "15000 rank", "air 2400", "crl 25000"
    m_rnk = re.search(
        r"(?:rank|merit\s*rank|air|crl)\s*(?:is|of|=|:|#)?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(k)?\b",
        low,
    )
    if not m_rnk:
        m_rnk = re.search(r"\b(\d+(?:,\d+)*(?:\.\d+)?)\s*(k)?\s*(?:rank|merit\s*rank|air|crl)\b", low)
    if m_rnk:
        num = float(m_rnk.group(1).replace(",", ""))
        if m_rnk.group(2) == "k":
            num *= 1000
        if 1 <= num <= 1_600_000:
            rnk = int(round(num))

    if pct is None and rnk is None:
        marks_val = _extract_marks(text)
        if marks_val is not None:
            pct = _marks_to_percentile_est(marks_val)

    return pct, rnk


# ---------------------------------------------------------------------------
# STRUCTURED DATA BUILDERS (100% Grounded in Live Databases + Fast LRU Cache)
# ---------------------------------------------------------------------------
def _build_mh_college_bundle(code: str, db: Session, index: Dict[str, Any], category: str = "GOPENS") -> Optional[Dict[str, Any]]:
    norm_cat = (category or "GOPENS").upper().strip()
    cache_key = (code, norm_cat)
    with _BUNDLE_LOCK:
        cached = _BUNDLE_CACHE.get(cache_key)
    if cached is not None:
        return dict(cached)

    meta = index["mh_colleges"].get(code)
    if not meta:
        return None
    name = meta["college_name"]
    city = meta["city"]
    loc = get_college_location(code, name, city)
    links = get_college_links(code)
    insights = get_college_insights(code)
    seat_sum = get_college_seat_summary(code)
    seat_mat = get_college_seat_matrix(code)

    # Fetch top branches & latest cutoffs for requested category (fallback to GOPENS/LOPENS/MI)
    cat_prefs = [category]
    if category != "GOPENS":
        cat_prefs.extend(["GOPENS", "GOPENH", "GOPENO", "LOPENS", "MI"])
    else:
        cat_prefs.extend(["GOPENH", "GOPENO", "LOPENS", "MI"])

    recs = (
        db.query(
            CollegeRecord.branch_name,
            CollegeRecord.category,
            CollegeRecord.year,
            CollegeRecord.round_number,
            CollegeRecord.percentile,
            CollegeRecord.merit_rank,
            CollegeRecord.stage,
            CollegeRecord.choice_code,
        )
        .filter(CollegeRecord.college_code == code, CollegeRecord.percentile.isnot(None))
        .all()
    )

    all_branches = sorted({r.branch_name for r in recs if r.branch_name})
    all_cats = {r.category for r in recs if r.category}
    is_autonomous = bool({"GOPENS", "LOPENS"} & all_cats)
    is_minority = "MI" in all_cats
    is_womens = code in {"3035", "4304", "6276", "6285", "6938", "16372"}

    cat_prio = {c: i for i, c in enumerate(cat_prefs)}
    scale = get_rank_scale(db)

    # Best (latest year, closing round, primary stage) cutoff per branch
    branch_cutoffs: Dict[str, Dict[str, Any]] = {}
    branch_r1_r4: Dict[str, Dict[int, float]] = {}

    for r in recs:
        if r.category not in cat_prio:
            continue
        cp = cat_prio[r.category]
        st = 0 if r.stage in ("I", "MH") else 1
        score_key = (cp, st, -int(r.year or 0), -int(r.round_number or 0), float(r.percentile))
        cur = branch_cutoffs.get(r.branch_name)
        if cur is None or score_key < cur["_key"]:
            rnk = r.merit_rank
            if rnk is None or not scale.is_consistent(r.year, r.percentile, rnk):
                rnk = scale.pct_to_rank(r.year, r.percentile)
            branch_cutoffs[r.branch_name] = {
                "_key": score_key,
                "branch": r.branch_name,
                "category": r.category,
                "year": r.year,
                "round": r.round_number,
                "percentile": round(float(r.percentile), 2),
                "merit_rank": int(round(rnk)) if rnk else None,
                "choice_code": r.choice_code,
            }
        # Track round-wise drops for latest year of best category
        if cp == 0 and st == 0 and r.year in (2025, 2026):
            rmap = branch_r1_r4.setdefault(r.branch_name, {})
            rn = int(r.round_number or 1)
            if rn not in rmap or r.percentile < rmap[rn]:
                rmap[rn] = round(float(r.percentile), 2)

    sorted_cutoffs = sorted(
        [{k: v for k, v in v.items() if k != "_key"} for v in branch_cutoffs.values()],
        key=lambda x: -(x["percentile"] or 0),
    )

    # Check if also in NIRF 2025
    nirf_hit = None
    norm_n = _norm_text(name)
    for nr in index["nirf_insts"]:
        if (code == "6006" and "coep" in nr["norm_name"]) or (
            code == "3036" and "institute of chemical technology" in nr["norm_name"] and "mumbai" in nr["city"].lower()
        ) or (code == "3012" and "veermata jijabai" in nr["norm_name"]) or (
            nr["norm_name"][:25] in norm_n
        ):
            nirf_hit = nr
            break

    bundle_out = {
        "college_code": code,
        "college_name": name,
        "city": city,
        "location": loc,
        "links": links,
        "insights": insights,
        "seat_summary": seat_sum,
        "seat_matrix": seat_mat,
        "is_autonomous": is_autonomous,
        "is_minority": is_minority,
        "is_womens": is_womens,
        "branches": all_branches,
        "branch_cutoffs": sorted_cutoffs,
        "round_drops": branch_r1_r4,
        "nirf": nirf_hit,
    }
    with _BUNDLE_LOCK:
        if len(_BUNDLE_CACHE) >= _BUNDLE_CACHE_MAX:
            _BUNDLE_CACHE.pop(next(iter(_BUNDLE_CACHE)))
        _BUNDLE_CACHE[cache_key] = bundle_out
    return dict(bundle_out)


def _mh_college_card(bundle: Dict[str, Any]) -> Dict[str, Any]:
    ins = bundle["insights"]
    pl = ins.get("placements") or {}
    fe = ins.get("fees") or {}
    roi = ins.get("roi") or {}
    loc = bundle["location"]
    ss = bundle["seat_summary"]
    top_cut = bundle["branch_cutoffs"][0] if bundle["branch_cutoffs"] else None

    return {
        "type": "college",
        "code": bundle["college_code"],
        "title": bundle["college_name"],
        "subtitle": f"DTE {bundle['college_code']} • {bundle['city']}"
        + (f" • {ss.get('official_status')}" if ss.get("official_status") else ""),
        "href": f"/college/{bundle['college_code']}",
        "google_maps_url": loc.get("google_maps_url"),
        "official_website": bundle["links"].get("official_website"),
        "metrics": [
            {"label": "NIRF Median", "value": f"₹{pl['nirf_median_lpa']} LPA"} if pl.get("nirf_median_lpa") else None,
            {"label": "Highest Pkg", "value": f"₹{pl['highest_lpa']} LPA"} if pl.get("highest_lpa") else None,
            {"label": "Annual Fee", "value": _fmt_inr(fe.get("annual_open_inr"))} if fe.get("annual_open_inr") else None,
            {"label": "ROI", "value": f"{roi['payback_years']} yr ({roi['roi_tier']})"} if roi.get("payback_years") else None,
            {"label": "2026 Intake", "value": f"{ss['total_intake']} seats"} if ss.get("total_intake") else None,
            {
                "label": f"Top Cutoff ({top_cut['category']})",
                "value": f"{top_cut['percentile']}%ile",
            }
            if top_cut
            else None,
        ],
    }


def _clean_card(card: Dict[str, Any]) -> Dict[str, Any]:
    card["metrics"] = [m for m in (card.get("metrics") or []) if m is not None]
    return card


def _format_mh_college_response(
    bundle: Dict[str, Any],
    user_text: str,
    requested_cat: str,
    branch_slug: Optional[str],
    branch_keywords: List[str],
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    code = bundle["college_code"]
    name = bundle["college_name"]
    city = bundle["city"]
    loc = bundle["location"]
    links = bundle["links"]
    ins = bundle["insights"]
    pl = ins.get("placements")
    fe = ins.get("fees")
    roi = ins.get("roi")
    ss = bundle["seat_summary"]
    sm = bundle["seat_matrix"]
    low = user_text.lower()

    tags = []
    if ss.get("official_status"):
        tags.append(ss["official_status"])
    elif bundle["is_autonomous"]:
        tags.append("Autonomous")
    if bundle["is_minority"]:
        tags.append("Minority Institute")
    if bundle["is_womens"]:
        tags.append("Women-Only Campus")
    if bundle.get("nirf"):
        tags.append(f"NIRF 2025 #{bundle['nirf']['nirf_rank']} India")

    lines = [
        f"### {name} (`DTE {code}`)",
        f"**City:** {city}"
        + (f" • **Region:** {ss['dte_region']}" if ss.get("dte_region") else "")
        + (f" • **Status:** {' · '.join(tags)}" if tags else ""),
        "",
    ]

    # 1. Placements & Packages
    lines.append("#### Placements & Packages")
    if pl:
        avg_str = f"**₹{pl['average_lpa']} LPA**" if pl.get("average_lpa") else "N/A"
        lines.append(
            f"- **NIRF Median Package:** **₹{pl['nirf_median_lpa']} LPA** | **Average Package:** {avg_str} | **Highest Package:** **₹{pl['highest_lpa']} LPA**"
        )
        lines.append(f"- **Placement Rate:** {pl['placement_rate']}")
        if pl.get("top_recruiters"):
            lines.append(f"- **Top Recruiters:** {', '.join(pl['top_recruiters'])}")
        if pl.get("note"):
            lines.append(f"- *Insight:* {pl['note']}")
    else:
        lines.append(
            f"- Verified NIRF/T&P package metrics are not yet archived for DTE `{code}` in our verified insights table (we never fabricate synthetic numbers). Verify official reports via [NIRF Portal]({NIRF_PORTAL_URL})"
            + (f" or the [Official College Website]({links['official_website']})." if links.get("official_website") else ".")
        )
    lines.append("")

    # 2. Fees, Concessions & ROI
    lines.append("#### Fees, Scholarships & ROI")
    if fe:
        lines.append(
            f"- **Annual Open Fee:** **{_fmt_inr(fe['annual_open_inr'])} / yr** ({fe['fee_range_label']}) • **4-Year Estimate:** {_fmt_inr(fe['four_year_estimate_inr'])}"
        )
        lines.append(f"- **Institute Type:** {fe['institute_type']} *(Source: {fe['source_label']})*")
        if roi and roi.get("payback_years"):
            lines.append(
                f"- **ROI Verdict:** **{roi['roi_tier']}** — ~**{roi['payback_years']} years** fee payback based on NIRF median salary."
            )
        is_fem_q = bool(re.search(r"\b(girl|girls|female|ladies|women)\b", low)) or requested_cat.startswith("L")
        inc_low_q = not bool(re.search(r"(?:above|over|>)\s*8\s*(?:l|lakh|lakhs)", low))
        if is_fem_q or requested_cat != "GOPENS" or any(k in low for k in ("net fee", "scholarship", "waiver", "mahadbt", "tfws", "obc", "ews", "sc", "st")):
            net_yr, scheme_lbl = _compute_mh_net_fee(
                int(fe["annual_open_inr"]),
                requested_cat,
                "female" if is_fem_q else "male",
                inc_low_q,
            )
            saved_4yr = max(0, (int(fe["annual_open_inr"]) - net_yr) * 4)
            lines.append(
                f"- **Your Estimated Net Payable Fee (`{requested_cat}`{' • Female' if is_fem_q else ''}):** **{_fmt_inr(net_yr)} / yr** (**{_fmt_inr(net_yr * 4)}** over 4 years — saves **{_fmt_inr(saved_4yr)}** via *{scheme_lbl}*)."
            )
    else:
        lines.append(
            f"- Official fee circulars can be verified on the [Maharashtra FRA Portal]({FRA_PORTAL_URL})"
            + (f" or [CET Cell Institute Summary]({links['cet_portal_url']})." if links.get("cet_portal_url") else ".")
        )
    lines.append(
        "- **Applicable Maharashtra Waivers (MahaDBT):** OBC/EWS/SEBC/EBC get **50% tuition reimbursement** (< ₹8L income); **Girls (OBC/EWS/SEBC/EBC < ₹8L)**, **TFWS**, and **SC/ST/VJNT/SBC** receive **100% Tuition Waiver**."
    )
    lines.append("")

    # 3. Location, Coordinates & Official Links
    lines.append("#### Location & Official Links")
    coord_label = "Exact Verified Campus GPS" if loc.get("is_exact_campus") else "City/Locality GPS"
    lines.append(
        f"- **Location:** {city}, Maharashtra (`{loc['lat']}, {loc['lng']}` — {coord_label})"
    )
    link_parts = [f"[Google Maps Directions]({loc['google_maps_url']})"]
    if links.get("official_website"):
        link_parts.append(f"[Official Website]({links['official_website']})")
    if links.get("cet_portal_url"):
        link_parts.append(f"[CET Cell Institute Page]({links['cet_portal_url']})")
    lines.append(f"- **Direct Links:** {' • '.join(link_parts)}")
    lines.append("")

    # 4. 2026-27 Seat Matrix & ACAP Spot Vacancies
    if ss.get("total_intake"):
        lines.append("#### 2026–27 Official Seat Matrix & ACAP Spot Vacancies")
        lines.append(
            f"- **Total Sanctioned Intake:** **{ss['total_intake']} seats** across **{len(sm.get('courses') or [])} courses** | **CAP Seats:** {ss['total_cap_seats']} | **20% ILS Seats:** {ss['total_ils_seats']} | **TFWS Seats:** {ss['total_tfws_seats']} | **Post-CAP ACAP Vacant:** {ss['total_acap_vacant_seats']}"
        )
        courses = sm.get("courses") or []
        if courses and any(k in low for k in ("seat", "intake", "acap", "spot", "ils", "tfws", "matrix", "all", "everything", "detail")):
            lines.append("")
            lines.append("| Branch | Choice Code | Intake | CAP | ILS | TFWS | ACAP Vacant |")
            lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
            for crs in courses[:10]:
                lines.append(
                    f"| {crs['branch_name']} | `{crs['choice_code']}` | {crs['sanctioned_intake']} | {crs['cap_seats']} | {crs['ils_seats']} | {crs['tfws_seats']} | {crs['acap_vacant_seats']} |"
                )
        lines.append("")

    # 5. Cutoffs (filtered by branch if user asked for a specific branch)
    cutoffs = bundle["branch_cutoffs"]
    if branch_keywords or branch_slug:
        matched_cuts = [
            c
            for c in cutoffs
            if any(kw.lower() in c["branch"].lower() for kw in branch_keywords)
            or (branch_slug and match_branch_slug(c["branch"]) == branch_slug)
        ]
        if matched_cuts:
            cutoffs = matched_cuts

    if cutoffs:
        lines.append(f"#### Latest CAP Cutoffs (Requested: `{requested_cat}`)")
        lines.append("| Branch | Category | Latest %ile | Est. Rank | Year / Round |")
        lines.append("| :--- | :---: | :---: | :---: | :---: |")
        for c in cutoffs[:10]:
            rk = f"#{c['merit_rank']:,}" if c.get("merit_rank") else "—"
            lines.append(
                f"| {c['branch']} | `{c['category']}` | **{c['percentile']:.2f}%** | {rk} | {c['year']} R{c['round']} |"
            )

    reply = "\n".join(lines)
    cards = [_clean_card(_mh_college_card(bundle))]
    nav_links = [
        {"label": f"Open Full {code} Profile", "href": f"/college/{code}"},
        {"label": "View on College Map", "href": "/map"},
        {"label": "Compare with Other Colleges", "href": f"/compare?colleges={code}"},
        {"label": "Multi-Year Cutoff Trends", "href": "/analytics"},
    ]
    follow_ups = [
        f"Compare {name.split(',')[0][:26]} with VJTI & COEP" if code not in ("6006", "3012") else "Compare COEP vs VJTI vs SPIT",
        f"Show {code} cutoffs for OBC and TFWS",
        f"Top colleges in {city} with highest packages",
        f"What colleges can I get at 97 percentile {requested_cat} in {city}?",
    ]
    return reply, cards, nav_links, follow_ups


def _format_mh_comparison(
    codes: List[str], db: Session, index: Dict[str, Any], requested_cat: str
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    bundles = []
    for c in codes[:4]:
        b = _build_mh_college_bundle(c, db, index, requested_cat)
        if b:
            bundles.append(b)
    if not bundles:
        return "I couldn't locate those colleges in the Maharashtra CAP database.", [], [], []

    def short_label(b: Dict[str, Any]) -> str:
        n = b["college_name"].split(",")[0]
        return (n[:26] + "…") if len(n) > 27 else n

    headers = [f"{short_label(b)} (`{b['college_code']}`)" for b in bundles]
    lines = [
        f"### Side-by-Side Comparison ({requested_cat})",
        "",
        "| Metric | " + " | ".join(headers) + " |",
        "| :--- | " + " | ".join([":---:"] * len(bundles)) + " |",
    ]

    def row(label: str, vals: List[str]):
        lines.append(f"| **{label}** | " + " | ".join(vals) + " |")

    row("City", [b["city"] for b in bundles])
    row(
        "Type",
        [
            (b["insights"].get("fees") or {}).get("institute_type")
            or b["seat_summary"].get("official_status")
            or ("Autonomous" if b["is_autonomous"] else "Affiliated")
            for b in bundles
        ],
    )
    row(
        "Annual Open Fee",
        [
            _fmt_inr((b["insights"].get("fees") or {}).get("annual_open_inr"))
            for b in bundles
        ],
    )
    row(
        "NIRF Median Pkg",
        [
            f"₹{(b['insights'].get('placements') or {}).get('nirf_median_lpa')} LPA"
            if (b["insights"].get("placements") or {}).get("nirf_median_lpa")
            else "Check NIRF"
            for b in bundles
        ],
    )
    row(
        "Average Pkg",
        [
            f"₹{(b['insights'].get('placements') or {}).get('average_lpa')} LPA"
            if (b["insights"].get("placements") or {}).get("average_lpa")
            else "—"
            for b in bundles
        ],
    )
    row(
        "Highest Pkg",
        [
            f"₹{(b['insights'].get('placements') or {}).get('highest_lpa')} LPA"
            if (b["insights"].get("placements") or {}).get("highest_lpa")
            else "—"
            for b in bundles
        ],
    )
    row(
        "ROI Payback",
        [
            f"{(b['insights'].get('roi') or {}).get('payback_years')} yr"
            if (b["insights"].get("roi") or {}).get("payback_years")
            else "—"
            for b in bundles
        ],
    )
    row(
        "2026 Total Intake",
        [
            f"{b['seat_summary']['total_intake']}" if b["seat_summary"].get("total_intake") else "—"
            for b in bundles
        ],
    )

    # Top CS/IT or highest branch cutoff
    cs_vals = []
    for b in bundles:
        cs_hit = next(
            (c for c in b["branch_cutoffs"] if "computer" in c["branch"].lower()),
            b["branch_cutoffs"][0] if b["branch_cutoffs"] else None,
        )
        cs_vals.append(f"{cs_hit['percentile']:.2f}% ({cs_hit['branch'][:14]})" if cs_hit else "—")
    row("Top / CS Cutoff", cs_vals)

    row(
        "Top Recruiters",
        [
            ", ".join(((b["insights"].get("placements") or {}).get("top_recruiters") or [])[:3]) or "—"
            for b in bundles
        ],
    )

    # Objective verdict
    with_med = [b for b in bundles if (b["insights"].get("placements") or {}).get("nirf_median_lpa")]
    with_roi = [b for b in bundles if (b["insights"].get("roi") or {}).get("payback_years")]
    lines.append("")
    lines.append("#### Quick Verdict")
    if with_med:
        best_pkg = max(with_med, key=lambda b: b["insights"]["placements"]["nirf_median_lpa"])
        lines.append(
            f"- **Highest Median Package:** **{best_pkg['college_name']}** (`₹{best_pkg['insights']['placements']['nirf_median_lpa']} LPA` NIRF median, `₹{best_pkg['insights']['placements']['highest_lpa']} LPA` highest)."
        )
    if with_roi:
        best_roi = min(with_roi, key=lambda b: b["insights"]["roi"]["payback_years"])
        lines.append(
            f"- **Best Fee-to-Package ROI:** **{best_roi['college_name']}** (`{best_roi['insights']['roi']['payback_years']} yrs` payback, {_fmt_inr(best_roi['insights']['fees']['annual_open_inr'])}/yr)."
        )

    cards = [_clean_card(_mh_college_card(b)) for b in bundles]
    joined = ",".join(b["college_code"] for b in bundles)
    nav_links = [
        {"label": "Open Interactive Compare Page", "href": f"/compare?colleges={joined}"},
        {"label": "Check Net Fees & Scholarships", "href": "/roi-finder"},
    ]
    follow_ups = [
        f"Show full branch-wise seat matrix for {bundles[0]['college_code']}",
        f"What percentile is needed for {short_label(bundles[0])} CS in OBC?",
        "Show best ROI engineering colleges in Maharashtra",
    ]
    return "\n".join(lines), cards, nav_links, follow_ups


def _handle_mhtcet_prediction(
    pct: Optional[float],
    rnk: Optional[int],
    cat: str,
    cities: List[str],
    branch_keywords: List[str],
    db: Session,
    index: Dict[str, Any],
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    from .main import PredictionRequest, predict_colleges

    matched_branches: List[str] = []
    if branch_keywords:
        for b in index["mh_branches"]:
            if any(kw.lower() in b.lower() for kw in branch_keywords):
                matched_branches.append(b)

    req = PredictionRequest(
        percentile=pct,
        rank=float(rnk) if (rnk is not None and pct is None) else None,
        category=cat,
        cities=cities if cities else None,
        branches=matched_branches[:30] if matched_branches else None,
    )
    res = predict_colleges(req, db)
    preds = res.get("predictions") or []
    student = res.get("student") or {}

    within = [p for p in preds if p["prediction_category"] == "Historically Within Range"]
    moderate = [p for p in preds if p["prediction_category"] == "Moderate"]
    ambitious = [p for p in preds if p["prediction_category"] == "Ambitious"]

    filter_desc = []
    if cities:
        filter_desc.append(f"Cities: **{', '.join(cities)}**")
    if branch_keywords:
        filter_desc.append(f"Branch focus: **{branch_keywords[0]}**")
    filter_str = (" • " + " • ".join(filter_desc)) if filter_desc else ""

    lines = [
        f"### MHT-CET College Predictions (`{cat}`)",
        f"**Profile:** **{student.get('percentile', pct):.2f}%ile** ↔ Est. **2026 State Merit Rank #{int(round(student.get('rank') or 0)):,}**{filter_str}",
        f"**Matches Found:** **{len(within)}** Within Range (Safe) • **{len(moderate)}** Moderate (Target) • **{len(ambitious)}** Ambitious (Dream)",
        "",
    ]

    # Pick diverse top colleges (dedupe college_code for compact high-value overview)
    def pick_top(items: List[dict], limit: int) -> List[dict]:
        seen_c = set()
        out = []
        for it in items:
            if it["college_code"] not in seen_c:
                seen_c.add(it["college_code"])
                out.append(it)
            if len(out) >= limit:
                break
        return out

    show_rows = pick_top(within, 6) + pick_top(moderate, 4) + pick_top(ambitious, 3)
    if show_rows:
        lines.append("| Band | College (DTE) | City | Branch | Cutoff %ile | Median / Highest | Annual Fee |")
        lines.append("| :---: | :--- | :--- | :--- | :---: | :---: | :---: |")
        for p in show_rows:
            band_tag = (
                "Safe"
                if p["prediction_category"] == "Historically Within Range"
                else ("Target" if p["prediction_category"] == "Moderate" else "Dream")
            )
            pkg = (
                f"₹{p['nirf_median_lpa']}L / ₹{p['highest_lpa']}L"
                if p.get("nirf_median_lpa")
                else "—"
            )
            fee = _fmt_inr(p.get("annual_fee_inr")) if p.get("annual_fee_inr") else "—"
            cname = p["college_name"].split(",")[0][:30]
            lines.append(
                f"| **{band_tag}** | [{cname}](/college/{p['college_code']}) (`{p['college_code']}`) | {p['city']} | {p['branch'][:24]} | **{p['historical_percentile']:.2f}%** | {pkg} | {fee} |"
            )
    else:
        lines.append(
            "No exact matches found for that combination — try broadening your city/branch filter or opening the full MHT-CET Predictor."
        )

    cards = []
    for p in pick_top(within or preds, 3):
        b = _build_mh_college_bundle(p["college_code"], db, index, cat)
        if b:
            cards.append(_clean_card(_mh_college_card(b)))

    nav_links = [
        {"label": "Open Full MHT-CET Predictor", "href": "/?start=1"},
        {"label": "Auto-Build 60-Choice Option Form", "href": "/option-form"},
        {"label": "Check Betterment R1→R4 Drops", "href": "/betterment"},
        {"label": "Unlock Multi-Quota & TFWS", "href": "/quota-optimizer"},
    ]
    follow_ups = [
        f"Show top ROI colleges for {student.get('percentile', pct):.1f} percentile {cat}",
        "Explain how to order Dream, Target & Safe choices in Option Form",
        "What documents do I need for CAP verification?",
    ]
    return "\n".join(lines), cards, nav_links, follow_ups


def _handle_india_institute_lookup(
    inst_hits: List[Dict[str, Any]], user_text: str, index: Dict[str, Any]
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    cat = _extract_josaa_category(user_text)
    conn = _get_india_conn()
    lines: List[str] = []
    cards: List[Dict[str, Any]] = []

    try:
        for hit in inst_hits[:3]:
            if hit["source"] == "josaa":
                name = hit["name"]
                code = hit["code"]
                itype = hit["institute_type"]
                waiver_std = compute_central_tuition_waiver(itype, "OPEN", "above_5l")
                waiver_mid = compute_central_tuition_waiver(itype, "OPEN", "1l_to_5l")
                gmaps = f"https://www.google.com/maps/search/?api=1&query={hit['lat']},{hit['lng']}"

                lines.append(f"### {name} (`{code}`)")
                lines.append(
                    f"**Type:** {itype} ({hit['exam_type'].replace('_', ' ')}) • **Location:** {hit['city']}, {hit['state']}"
                    + (f" • **MoE NIRF 2025:** **#{hit['nirf_rank']}** (Score `{hit['nirf_score']}`)" if hit.get("nirf_rank") else "")
                )
                lines.append(
                    f"- **Coordinates & Map:** `{hit['lat']}, {hit['lng']}` • [Google Maps]({gmaps})"
                    + (f" • [Official NIRF 2025 PDF]({hit['nirf_pdf_url']})" if hit.get("nirf_pdf_url") else "")
                    + f" • [JoSAA Portal]({OFFICIAL_INDIA_SOURCES['josaa_portal']})"
                )
                if waiver_std.get("statutory_annual_tuition_inr"):
                    lines.append(
                        f"- **Statutory Tuition ({itype}):** **{_fmt_inr(waiver_std['statutory_annual_tuition_inr'])}/yr** (Income > ₹5L) | **{_fmt_inr(waiver_mid['net_annual_tuition_inr'])}/yr** (₹1L–₹5L, 66.7% MoE Waiver) | **₹0 Tuition** (SC/ST/PwD or Income < ₹1L)."
                    )

                # Fetch latest 2025/2024 closing ranks
                rows = conn.execute(
                    """
                    SELECT branch_name, degree_label, quota, opening_rank, closing_rank, year, round_number
                    FROM josaa_cutoffs
                    WHERE institute_id = ? AND category = ? AND gender = 'Gender-Neutral'
                    ORDER BY year DESC, round_number DESC, closing_rank ASC
                    """,
                    (hit["id"], cat),
                ).fetchall()
                seen_br = set()
                top_rows = []
                for r in rows:
                    key = (r["branch_name"], r["quota"])
                    if key not in seen_br:
                        seen_br.add(key)
                        top_rows.append(dict(r))
                    if len(top_rows) >= 10:
                        break
                if top_rows:
                    lines.append("")
                    lines.append(f"#### Latest JoSAA Closing Ranks (`{cat}` • Gender-Neutral)")
                    lines.append("| Branch | Quota | Opening Rank | Closing Rank | Year / Round |")
                    lines.append("| :--- | :---: | :---: | :---: | :---: |")
                    for r in top_rows:
                        lines.append(
                            f"| {r['branch_name'][:38]} | `{r['quota']}` | #{r['opening_rank']:,} | **#{r['closing_rank']:,}** | {r['year']} R{r['round_number']} |"
                        )
                lines.append("")

                cards.append(
                    _clean_card(
                        {
                            "type": "josaa_institute",
                            "code": code,
                            "title": name,
                            "subtitle": f"{itype} • {hit['city']}, {hit['state']}",
                            "href": "/all-india",
                            "google_maps_url": gmaps,
                            "official_website": hit.get("nirf_pdf_url") or OFFICIAL_INDIA_SOURCES["josaa_portal"],
                            "metrics": [
                                {"label": "NIRF 2025", "value": f"#{hit['nirf_rank']}"} if hit.get("nirf_rank") else None,
                                {"label": "Exam", "value": hit["exam_type"].replace("_", " ")},
                                {
                                    "label": "Tuition",
                                    "value": _fmt_inr(waiver_std["statutory_annual_tuition_inr"]),
                                }
                                if waiver_std.get("statutory_annual_tuition_inr")
                                else None,
                                {
                                    "label": f"Top Close ({cat})",
                                    "value": f"#{top_rows[0]['closing_rank']:,}",
                                }
                                if top_rows
                                else None,
                            ],
                        }
                    )
                )
            else:
                # Non-JoSAA NIRF Top-100 University (e.g., BITS Pilani, VIT Vellore, DTU, Jadavpur)
                gmaps = f"https://www.google.com/maps/search/?api=1&query={hit['lat']},{hit['lng']}"
                lines.append(f"### {hit['institute_name']} (`{hit['nirf_id']}`)")
                lines.append(
                    f"- **MoE NIRF 2025 Engineering Rank:** **#{hit['nirf_rank']} in India** (Score `{hit['nirf_score']}`)"
                )
                lines.append(
                    f"- **Location:** {hit['city']}, {hit['state']} (`{hit['lat']}, {hit['lng']}`) • [Google Maps]({gmaps}) • [Official NIRF 2025 PDF]({hit['pdf_url']})"
                )
                lines.append("")
                cards.append(
                    _clean_card(
                        {
                            "type": "josaa_institute",
                            "code": hit["nirf_id"],
                            "title": hit["institute_name"],
                            "subtitle": f"NIRF #{hit['nirf_rank']} • {hit['city']}, {hit['state']}",
                            "href": "/all-india",
                            "google_maps_url": gmaps,
                            "official_website": hit["pdf_url"],
                            "metrics": [
                                {"label": "NIRF Rank", "value": f"#{hit['nirf_rank']}"},
                                {"label": "NIRF Score", "value": f"{hit['nirf_score']}"},
                            ],
                        }
                    )
                )
    finally:
        conn.close()

    nav_links = [
        {"label": "Open All-India JoSAA & NIRF Hub", "href": "/all-india"},
        {"label": "All-India Interactive Map", "href": "/map"},
    ]
    follow_ups = [
        "What NITs or IIITs can I get at 98.5 percentile JEE Main?",
        "Show MoE NIRF 2025 Top 15 Engineering Colleges",
        "Explain IIT & NIT tuition fee waivers for income under ₹5 Lakh",
    ]
    return "\n".join(lines), cards, nav_links, follow_ups


def _handle_josaa_prediction(
    user_text: str, pct: Optional[float], rnk: Optional[int], index: Dict[str, Any]
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    low = user_text.lower()
    is_adv = "advanced" in low or "iit" in low and pct is None
    cat = _extract_josaa_category(user_text)
    gender = "Female-Only" if re.search(r"\b(female|girl|girls|ladies|women)\b", low) else "Gender-Neutral"
    home_state = "Maharashtra"
    for st in index["india_states"]:
        if st.lower() in low:
            home_state = st
            break

    inst_types = None
    if not is_adv:
        picked_t = [t for t in ("NIT", "IIIT", "GFTI") if re.search(rf"\b{t.lower()}s?\b", low)]
        if picked_t:
            inst_types = picked_t

    _, branch_kws = _extract_branch_query(user_text)
    req = AllIndiaPredictRequest(
        exam="JEE_ADVANCED" if is_adv else "JEE_MAIN",
        input_mode="percentile" if (not is_adv and pct is not None) else ("crl_rank" if (not is_adv and cat == "OPEN") else "category_rank"),
        percentile=pct if not is_adv else None,
        rank=rnk if (is_adv or pct is None) else None,
        category=cat,
        gender=gender,
        home_state=home_state,
        institute_types=inst_types,
        branches=branch_kws[:5] if branch_kws else None,
    )
    conn = _get_india_conn()
    try:
        core = _run_josaa_prediction(req, conn)
    finally:
        conn.close()

    matches = core["all_matches"]
    stu = core["student"]
    safe = [m for m in matches if m["band"] == "Safe"]
    target = [m for m in matches if m["band"] == "Target"]
    dream = [m for m in matches if m["band"] == "Dream"]

    lines = [
        f"### All-India JoSAA Predictions ({stu['exam'].replace('_', ' ')} • `{cat}`)",
        f"**Home State:** {home_state} • **Gender Pool:** {stu['gender']}"
        + (f" • **Percentile:** {stu['percentile']}%" if stu.get("percentile") else "")
        + (f" • **Est. CRL:** #{stu['estimated_crl_rank']:,}" if stu.get("estimated_crl_rank") else "")
        + f" • **Comparison Rank:** #{stu['effective_comparison_rank']:,}",
        f"**Matches:** **{len(safe)}** Safe • **{len(target)}** Target • **{len(dream)}** Dream",
        "",
    ]

    show = (safe[:6] + target[:4] + dream[:3])[:12]
    if show:
        lines.append("| Band | Institute | Location | Branch | Quota | Closing Rank | NIRF |")
        lines.append("| :---: | :--- | :--- | :--- | :---: | :---: | :---: |")
        for m in show:
            nirf = f"#{m['nirf_rank']}" if m.get("nirf_rank") else "—"
            lines.append(
                f"| **{m['band']}** | {m['institute_name'][:32]} | {m['city']}, {m['state'][:10]} | {m['branch'][:24]} | `{m['quota']}` | **#{m['closing_rank']:,}** | {nirf} |"
            )
    else:
        lines.append("No JoSAA institutes matched within reach for this rank/filter — consider CSAB Special Rounds or State Engineering Portals!")

    nav_links = [
        {"label": "Open All-India JoSAA Hub", "href": "/all-india"},
        {"label": "Check 28 States Portals", "href": "/all-india"},
    ]
    follow_ups = [
        "Show JoSAA / IIT / NIT tuition fee waiver rules",
        "Tell me about VNIT Nagpur cutoffs and NIRF rank",
        "Compare Maharashtra CAP colleges vs NITs",
    ]
    return "\n".join(lines), [], nav_links, follow_ups


def _handle_nirf_rankings(user_text: str, index: Dict[str, Any]) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    low = user_text.lower()
    state_f = next((st for st in index["india_states"] if st.lower() in low), None)
    type_f = next((t for t in ("IIT", "NIT", "IIIT", "GFTI") if re.search(rf"\b{t.lower()}s?\b", low)), None)
    rows = index["nirf_insts"]
    if state_f:
        rows = [r for r in rows if r["state"].lower() == state_f.lower()]
    if type_f:
        rows = [r for r in rows if r["institute_type"].upper() == type_f]

    m_top = re.search(r"\btop\s+(\d{1,2})\b", low)
    limit = min(25, max(5, int(m_top.group(1)))) if m_top else 15

    title_sfx = []
    if type_f:
        title_sfx.append(type_f + "s")
    if state_f:
        title_sfx.append(f"in {state_f}")
    sfx = (" — " + " ".join(title_sfx)) if title_sfx else ""

    lines = [
        f"### MoE NIRF 2025 Engineering Rankings{sfx}",
        f"Showing top **{min(limit, len(rows))}** of **{len(rows)}** matching institutes *(Source: [nirfindia.org]({OFFICIAL_INDIA_SOURCES['nirf_portal']}))*:",
        "",
        "| NIRF Rank | Institute | Type | Location | Score | Official PDF |",
        "| :---: | :--- | :---: | :--- | :---: | :---: |",
    ]
    for r in rows[:limit]:
        lines.append(
            f"| **#{r['nirf_rank']}** | {r['institute_name']} | `{r['institute_type']}` | {r['city']}, {r['state']} | `{r['nirf_score']}` | [PDF]({r['pdf_url']}) |"
        )
    nav_links = [
        {"label": "Explore Full NIRF 2025 Top-100", "href": "/all-india"},
        {"label": "View All-India Campus Map", "href": "/map"},
    ]
    follow_ups = [
        "Tell me about IIT Bombay cutoffs and fees",
        "Show NIRF 2025 ranked colleges in Maharashtra",
        "What NITs can I get at 98 percentile JEE Main?",
    ]
    return "\n".join(lines), [], nav_links, follow_ups


def _handle_leaderboard(
    kind: str, cities: List[str], localities: List[str], user_text: str, db: Session, index: Dict[str, Any]
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    """
    kind in: 'packages', 'roi', 'low_fees', 'govt', 'womens', 'minority', 'city_colleges', 'spot_vacancies'
    """
    low = user_text.lower()
    if kind == "spot_vacancies":
        sm = _load_matrix()
        mode_ils = "ils" in low and "acap" not in low and "spot" not in low
        items = []
        for ch, crs in sm.get("courses", {}).items():
            if ch.endswith("T"):
                continue
            code = crs["college_code"]
            col = index["mh_colleges"].get(code)
            if not col:
                continue
            if cities and col["city"] not in cities:
                continue
            seats = int(crs.get("ils_seats" if mode_ils else "acap_vacant_seats") or 0)
            if seats <= 0:
                continue
            items.append((seats, code, col["college_name"], col["city"], crs))
        items.sort(key=lambda x: (-x[0], x[2]))
        label = "20% ILS Quota Seats" if mode_ils else "Post-CAP-IV ACAP Spot Vacant Seats"
        lines = [
            f"### 2026–27 Official {label}" + (f" in {', '.join(cities)}" if cities else " (Maharashtra)"),
            f"Found **{len(items):,}** courses with available seats *(Source: [State CET Cell ACAP Vacancy PDF]({ACAP_VACANCY_PDF_URL}))*:",
            "",
            "| College (DTE) | City | Branch | Choice Code | Intake | ACAP Vacant | ILS Seats |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
        ]
        for _, code, cname, city, crs in items[:14]:
            lines.append(
                f"| [{cname.split(',')[0][:28]}](/college/{code}) (`{code}`) | {city} | {crs['branch_name'][:24]} | `{crs['choice_code']}` | {crs['sanctioned_intake']} | **{crs['acap_vacant_seats']}** | {crs['ils_seats']} |"
            )
        return (
            "\n".join(lines),
            [],
            [
                {"label": "Browse Live ACAP & ILS Tracker", "href": "/branches?tab=spot"},
                {"label": "Open Betterment & Spot Radar", "href": "/betterment"},
            ],
            [
                "Explain CAP vs 20% ILS vs ACAP Spot Round",
                "Show top colleges in Pune with highest packages",
                "Tell me about SPIT 2026 seat matrix",
            ],
        )

    # Filter Maharashtra colleges
    pool: List[Dict[str, Any]] = []
    for code, meta in index["mh_colleges"].items():
        if cities and meta["city"] not in cities:
            continue
        if localities and not any(loc in meta["norm_name"] for loc in localities):
            continue
        raw_ins = VERIFIED_COLLEGE_INSIGHTS.get(code)
        ss = get_college_seat_summary(code)
        if kind == "govt":
            itype = (raw_ins or {}).get("institute_type", "") + " " + (ss.get("official_status") or "") + " " + meta["college_name"]
            if not any(k in itype.lower() for k in ("government", "govt", "technological university", "state-funded")):
                continue
        elif kind == "womens":
            if code not in {"3035", "4304", "6276", "6285", "6938", "16372"} and "women" not in meta["norm_name"]:
                continue
        elif kind == "minority":
            itype = (raw_ins or {}).get("institute_type", "") + " " + (ss.get("official_status") or "")
            if "minority" not in itype.lower():
                continue
            for mkw in ("gujarati", "sindhi", "christian", "hindi", "jain", "tamil", "malayalam", "muslim"):
                if mkw in low and mkw not in itype.lower():
                    break
            else:
                pass
            if any(mkw in low for mkw in ("gujarati", "sindhi", "christian", "hindi", "jain", "tamil", "malayalam")):
                if not any(mkw in itype.lower() for mkw in ("gujarati", "sindhi", "christian", "hindi", "jain", "tamil", "malayalam") if mkw in low):
                    continue
        elif kind in ("packages", "roi", "low_fees") and not raw_ins:
            continue

        payback = None
        if raw_ins and raw_ins["nirf_median_lpa"] > 0:
            payback = round((raw_ins["annual_open_inr"] * 4) / (raw_ins["nirf_median_lpa"] * 100_000), 2)
        pool.append(
            {
                **meta,
                "ins": raw_ins,
                "ss": ss,
                "payback": payback,
            }
        )

    if kind == "packages":
        by_highest = "highest" in low and "median" not in low and "average" not in low
        pool.sort(key=lambda x: -(x["ins"]["highest_lpa"] if by_highest else x["ins"]["nirf_median_lpa"]))
        heading = "Top Placement & Package Engineering Colleges"
    elif kind == "roi":
        pool.sort(key=lambda x: (x["payback"] if x["payback"] is not None else 99, -x["ins"]["nirf_median_lpa"]))
        heading = "Best ROI Engineering Colleges (Fastest Fee Payback)"
    elif kind == "low_fees":
        pool.sort(key=lambda x: (x["ins"]["annual_open_inr"], -x["ins"]["nirf_median_lpa"]))
        heading = "Lowest-Fee Verified Engineering Colleges"
    elif kind == "govt":
        pool.sort(key=lambda x: (0 if x["ins"] else 1, -((x["ins"] or {}).get("nirf_median_lpa") or 0), x["college_name"]))
        heading = "Government & Govt-Aided Engineering Colleges"
    elif kind == "womens":
        pool.sort(key=lambda x: (0 if x["ins"] else 1, -((x["ins"] or {}).get("nirf_median_lpa") or 0), x["college_name"]))
        heading = "Women-Only Engineering Colleges in Maharashtra"
    elif kind == "minority":
        pool.sort(key=lambda x: (0 if x["ins"] else 1, -((x["ins"] or {}).get("nirf_median_lpa") or 0), x["college_name"]))
        heading = "Minority Quota Engineering Colleges"
    else:
        pool.sort(
            key=lambda x: (
                0 if x["ins"] else 1,
                -((x["ins"] or {}).get("nirf_median_lpa") or 0),
                -(x["ss"].get("total_intake") or 0),
                x["college_name"],
            )
        )
        loc_title = ", ".join(cities or [l.title() for l in localities])
        heading = f"Engineering Colleges in {loc_title}" if loc_title else "Top Maharashtra Engineering Colleges"

    where_tag = f" ({', '.join(cities)})" if (cities and kind != "city_colleges") else ""
    lines = [
        f"### {heading}{where_tag}",
        f"Found **{len(pool)}** verified institutes in CAP Compass:",
        "",
        "| College (DTE) | City | NIRF Median | Highest Pkg | Annual Fee | ROI Payback | 2026 Intake |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for item in pool[:14]:
        ins = item["ins"] or {}
        med = f"**₹{ins['nirf_median_lpa']}L**" if ins.get("nirf_median_lpa") else "—"
        hi = f"₹{ins['highest_lpa']}L" if ins.get("highest_lpa") else "—"
        fee = _fmt_inr(ins.get("annual_open_inr")) if ins.get("annual_open_inr") else "Check FRA"
        pb = f"{item['payback']} yr" if item["payback"] is not None else "—"
        intake = f"{item['ss']['total_intake']}" if item["ss"].get("total_intake") else "—"
        cname = item["college_name"].split(",")[0][:30]
        lines.append(
            f"| [{cname}](/college/{item['college_code']}) (`{item['college_code']}`) | {item['city']} | {med} | {hi} | {fee} | {pb} | {intake} |"
        )

    cards = []
    for item in pool[:3]:
        b = _build_mh_college_bundle(item["college_code"], db, index)
        if b:
            cards.append(_clean_card(_mh_college_card(b)))

    nav_links = [
        {"label": "Open ROI & Net Fee Finder", "href": "/roi-finder"},
        {"label": "Explore on Interactive Map", "href": "/map"},
        {"label": "Browse All 400 Colleges", "href": "/explorer"},
    ]
    follow_ups = [
        f"Tell me everything about {pool[0]['college_code']}" if pool else "Tell me about COEP",
        f"Compare {pool[0]['college_code']} vs {pool[1]['college_code']}" if len(pool) >= 2 else "Compare COEP vs VJTI",
        "Explain Maharashtra MahaDBT & Girls 100% Tuition Fee Waiver",
    ]
    return "\n".join(lines), cards, nav_links, follow_ups


def _handle_branch_syllabus(
    slugs: List[str], user_text: str
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    stats = get_statewide_branch_intake_stats()
    low = user_text.lower()

    if not slugs:
        # Overview of all 25 branches
        lines = [
            f"### Engineering Branches & 8-Semester Syllabus Encyclopedia ({len(BRANCH_CATALOG)} Branches)",
            "Every branch in CAP Compass includes AICTE/SPPU/MU/DBATU 8-semester subjects, labs, GATE papers, salary bands, and live 2026–27 Maharashtra seat intake:",
            "",
            "| Branch | Code | Domain | Entry Salary | MH Colleges | 2026 Intake |",
            "| :--- | :---: | :--- | :--- | :---: | :---: |",
        ]
        for b in BRANCH_CATALOG[:16]:
            st = stats.get(b["slug"], {})
            lines.append(
                f"| {b['title'][:34]} | `{b['short_code']}` | {b['domain_group']} | {b['salary_bands_india']['entry_lpa'][:24]} | {st.get('mhtcet_colleges_count', 0)} | {st.get('total_sanctioned_intake', 0):,} |"
            )
        return (
            "\n".join(lines),
            [],
            [{"label": "Explore All 25 Branches & Syllabi", "href": "/branches"}],
            [
                "Compare Computer Engineering vs IT vs AI & DS",
                "Show 8-semester syllabus for AI & Data Science",
                "Tell me about VLSI branch scope, salary & recruiters",
            ],
        )

    # Compare 2+ branches
    if len(slugs) >= 2 and any(k in low for k in ("vs", "compare", "difference", "better", "between")):
        profs = [get_branch_profile(s) for s in slugs[:3]]
        profs = [p for p in profs if p]
        lines = [
            "### Branch Comparison: " + " vs ".join(p["short_code"] for p in profs),
            "",
            "| Attribute | " + " | ".join(p["short_code"] for p in profs) + " |",
            "| :--- | " + " | ".join([":---"] * len(profs)) + " |",
            "| **Difficulty** | " + " | ".join(p["difficulty_level"] for p in profs) + " |",
            "| **Coding / Math / HW** | " + " | ".join(f"{p['workload_split']['coding_pct']}% / {p['workload_split']['math_pct']}% / {p['workload_split']['hardware_labs_pct']}%" for p in profs) + " |",
            "| **GATE Papers** | " + " | ".join(", ".join(p["gate_papers"][:2]) for p in profs) + " |",
            "| **Entry Salary** | " + " | ".join(p["salary_bands_india"]["entry_lpa"] for p in profs) + " |",
            "| **2026 MH Seats** | " + " | ".join(f"{stats.get(p['slug'], {}).get('total_sanctioned_intake', 0):,} ({stats.get(p['slug'], {}).get('mhtcet_colleges_count', 0)} colleges)" for p in profs) + " |",
            "",
        ]
        for p in profs:
            lines.append(f"- **{p['title']}:** {p['sibling_difference']}")
        return (
            "\n".join(lines),
            [],
            [{"label": "Open Interactive Branch Comparator", "href": "/branches"}],
            [f"Show 8-semester syllabus for {profs[0]['short_code']}", "Top colleges for Computer Engineering in Pune"],
        )

    # Single branch deep-dive
    prof = get_branch_profile(slugs[0])
    if not prof:
        return "I couldn't find that engineering branch.", [], [], []
    st = stats.get(prof["slug"], {})
    wl = prof["workload_split"]
    lines = [
        f"### {prof['title']} (`{prof['short_code']}`)",
        f"**Domain:** {prof['domain_group']} • **Difficulty:** {prof['difficulty_level']} • **Credits:** {prof['aicte_credits']}",
        "",
        prof["overview"],
        "",
        f"**Key Distinction:** {prof['sibling_difference']}",
        "",
        "#### Career, Salary & Statewide 2026–27 Seats",
        f"- **Workload Split:** Coding `{wl['coding_pct']}%` • Math `{wl['math_pct']}%` • Hardware/Labs `{wl['hardware_labs_pct']}%` • Core Design `{wl['core_design_pct']}%`",
        f"- **Entry Salary:** {prof['salary_bands_india']['entry_lpa']} | **Mid-Career:** {prof['salary_bands_india']['mid_career_lpa']}",
        f"- **GATE Papers:** {', '.join(prof['gate_papers'])} | **PSU / Govt Scope:** {prof['salary_bands_india']['psu_govt_scope']}",
        f"- **Top Recruiters:** {', '.join(prof['top_recruiters'])}",
        f"- **Tools & Tech:** {', '.join(prof['tools_and_technologies'])}",
    ]
    if st.get("total_sanctioned_intake"):
        lines.append(
            f"- **Maharashtra 2026–27 Intake:** **{st['total_sanctioned_intake']:,} seats** across **{st['mhtcet_colleges_count']} colleges** (TFWS: {st['total_tfws_seats']:,} • ACAP Vacant: {st['total_acap_vacant_seats']:,})"
        )
    lines.append("")
    lines.append("#### 8-Semester Syllabus Overview (AICTE / SPPU / MU Aligned)")
    for sem in prof["syllabus_semesters"]:
        subjs = ", ".join(sem["subjects"][:4])
        lines.append(f"- **Sem {sem['sem']} ({sem['title'].split('—')[-1].strip()}):** {subjs}")

    card = _clean_card(
        {
            "type": "branch",
            "code": prof["short_code"],
            "title": prof["title"],
            "subtitle": f"{prof['domain_group']} • {prof['difficulty_level']} Difficulty",
            "href": "/branches",
            "metrics": [
                {"label": "Coding Focus", "value": f"{wl['coding_pct']}%"},
                {"label": "MH Colleges", "value": str(st.get("mhtcet_colleges_count", "—"))},
                {"label": "2026 Seats", "value": f"{st.get('total_sanctioned_intake', 0):,}"},
                {"label": "GATE", "value": prof["gate_papers"][0].split("(")[0].strip()},
            ],
        }
    )
    return (
        "\n".join(lines),
        [card],
        [
            {"label": "Explore Full 8-Sem Syllabus & Labs", "href": "/branches"},
            {"label": "Predict Colleges for This Branch", "href": "/?start=1"},
        ],
        [
            f"Best colleges in Pune for {prof['short_code']}",
            "Compare Computer Engineering vs IT vs AI & DS",
            f"What colleges can I get at 96 percentile GOPENS for {prof['short_code']}?",
        ],
    )


def _handle_rank_conversion(pct: Optional[float], rnk: Optional[int], user_text: str, db: Session) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    low = user_text.lower()
    if "jee" in low or "crl" in low or "josaa" in low:
        if pct is not None:
            crl = jee_percentile_to_crl(pct)
            obc = estimate_josaa_category_rank_from_crl(crl, "OBC-NCL")
            ews = estimate_josaa_category_rank_from_crl(crl, "EWS")
            sc = estimate_josaa_category_rank_from_crl(crl, "SC")
            st = estimate_josaa_category_rank_from_crl(crl, "ST")
            lines = [
                f"### JEE Main Percentile → Estimated CRL & Category Ranks (`{pct}%ile`)",
                f"Based on NTA's official unique appeared candidate pool of **{NTA_JEE_MAIN_UNIQUE_CANDIDATES:,}** candidates:",
                "",
                "| Rank Type | Estimated Rank |",
                "| :--- | :---: |",
                f"| **Common Rank List (CRL / OPEN)** | **#{crl:,}** |",
                f"| **OBC-NCL Category Rank** | **#{obc:,}** |",
                f"| **GEN-EWS Category Rank** | **#{ews:,}** |",
                f"| **SC Category Rank** | **#{sc:,}** |",
                f"| **ST Category Rank** | **#{st:,}** |",
            ]
            return (
                "\n".join(lines),
                [],
                [{"label": "Predict NITs / IIITs in All-India Hub", "href": "/all-india"}],
                [f"What NITs or IIITs can I get at {pct} percentile JEE Main?", "Show top 10 NIRF engineering colleges"],
            )
        if rnk is not None:
            est_pct = crl_to_jee_percentile(rnk)
            return (
                f"### JEE Main CRL Rank `#{rnk:,}` → Estimated Percentile\n- **Estimated JEE Main Percentile:** **~{est_pct:.4f}%ile** (Pool: {NTA_JEE_MAIN_UNIQUE_CANDIDATES:,} unique candidates).",
                [],
                [{"label": "Open All-India JoSAA Predictor", "href": "/all-india"}],
                [f"What NITs can I get at rank {rnk} JEE Main?"],
            )

    scale = get_rank_scale(db)
    lines = ["### MHT-CET Percentile ↔ State Merit Rank Conversion (Verified 2023–2026 Scale)", ""]
    if pct is not None:
        lines.append(f"For **{pct:.4f}%ile**:")
        lines.append("")
        lines.append("| CAP Year | Estimated State Merit Rank |")
        lines.append("| :---: | :---: |")
        for y in scale.years:
            lines.append(f"| **{y}** | **#{int(round(scale.pct_to_rank(y, pct))):,}** |")
        follow = [
            f"What colleges can I get at {pct} percentile GOPENS in Pune?",
            f"What colleges can I get at {pct} percentile OBC in Mumbai?",
        ]
    else:
        lines.append(f"For **State Merit Rank #{rnk:,}**:")
        lines.append("")
        lines.append("| CAP Year | Equivalent Percentile |")
        lines.append("| :---: | :---: |")
        for y in scale.years:
            lines.append(f"| **{y}** | **{scale.rank_to_pct(y, rnk):.4f}%ile** |")
        follow = [f"What colleges can I get at rank {rnk} GOPENS in Pune?"]

    return (
        "\n".join(lines),
        [],
        [
            {"label": "Open Marks & Rank Calculator", "href": "/rank-calculator"},
            {"label": "Launch MHT-CET Predictor", "href": "/?start=1"},
        ],
        follow,
    )


def _handle_state_portals(user_text: str) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    low = user_text.lower()
    matched = [
        p
        for p in ALL_INDIA_COUNSELLING_PORTALS
        if p["state"].lower() in low
        or any(w in low for w in _norm_text(p["state"]).split() if len(w) >= 4)
        or any(ex.lower() in low for ex in p["exams"])
        or any(tok in low for tok in ("jac delhi", "kcet", "comedk", "tnea", "wbjee", "eapcet", "uptac", "acpc", "keam", "reap", "hstes", "ojee", "csab", "josaa") if tok in (p["authority"].lower() + " " + " ".join(p["exams"]).lower()))
    ]
    show = matched if matched else ALL_INDIA_COUNSELLING_PORTALS[:12]
    lines = [
        "### All-India & 28 States Engineering Counselling Portals",
        "",
        "| State / Scope | Counselling Authority | Exams Accepted | Top Institutes | Official Portal |",
        "| :--- | :--- | :--- | :--- | :---: |",
    ]
    for p in show:
        lines.append(
            f"| **{p['state']}** | {p['authority']} | {', '.join(p['exams'])} | {p['institutes_covered'][:42]} | [Portal]({p['official_url']}) |"
        )
    if matched:
        lines.append("")
        for p in matched[:3]:
            lines.append(f"- **{p['state']} Fee Waiver / Scholarship:** {p['fee_waiver_note']} ([Scholarship Portal]({p['scholarship_url']}))")
    return (
        "\n".join(lines),
        [],
        [{"label": "View All 28 States Directory", "href": "/all-india"}],
        ["Show NIRF 2025 Top 15 Engineering Colleges", "Tell me about Maharashtra CAP rounds & documents"],
    )


def _extract_recruiters(text: str, index: Dict[str, Any]) -> List[str]:
    norm_q = f" {_norm_text(text)} "
    rec_map: Dict[str, List[str]] = index.get("recruiter_map", {})
    if not rec_map:
        return []

    found: List[str] = []

    def _add(k: str) -> None:
        if k in rec_map and k not in found:
            found.append(k)

    if any(tag in norm_q for tag in (" faang ", " maang ", " big tech ")):
        for k in ("google", "microsoft", "amazon", "oracle", "phonepe"):
            _add(k)

    alias_pairs = [
        ("jp morgan", "jpmorgan chase"),
        ("jpmorgan", "jpmorgan chase"),
        ("de shaw", "d e shaw"),
        ("deshaw", "d e shaw"),
        ("goldman", "goldman sachs"),
        ("morgan stanley", "morgan stanley"),
        ("deutsche", "deutsche bank"),
        ("texas instruments", "texas instruments"),
        ("bajaj auto", "bajaj auto"),
    ]
    for phrase, target in alias_pairs:
        if f" {phrase} " in norm_q:
            _add(target)

    ambiguous_short = {"tata", "abb", "l t"}
    for rn_key in sorted(rec_map.keys(), key=len, reverse=True):
        if len(rn_key) < 3 or rn_key in ambiguous_short:
            continue
        if f" {rn_key} " in norm_q:
            _add(rn_key)

    return found[:5]


def _handle_recruiter_search(
    rec_keys: List[str],
    cities: List[str],
    db: Session,
    index: Dict[str, Any],
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    rec_map: Dict[str, List[str]] = index.get("recruiter_map", {})
    rec_disp: Dict[str, str] = index.get("recruiter_display", {})
    labels = [rec_disp.get(k, k.title()) for k in rec_keys]

    matched_codes: List[str] = []
    code_matched_recs: Dict[str, List[str]] = {}
    for k in rec_keys:
        disp = rec_disp.get(k, k.title())
        for code in rec_map.get(k, []):
            meta = index["mh_colleges"].get(code)
            if not meta:
                continue
            if cities and meta["city"].lower() not in {c.lower() for c in cities}:
                continue
            if code not in matched_codes:
                matched_codes.append(code)
            code_matched_recs.setdefault(code, []).append(disp)

    matched_codes.sort(
        key=lambda c: (
            -len(code_matched_recs.get(c, [])),
            -float((VERIFIED_COLLEGE_INSIGHTS.get(c) or {}).get("nirf_median_lpa") or 0.0),
            -float((VERIFIED_COLLEGE_INSIGHTS.get(c) or {}).get("highest_lpa") or 0.0),
        )
    )

    city_note = f" in **{', '.join(cities)}**" if cities else " across **Maharashtra**"
    lines = [
        f"### Verified Campus Placements for {', '.join(labels)}{city_note}",
        f"Indexed from official **NIRF 2025 & Training/Placement Office (TPO) filings** ({len(matched_codes)} verified Maharashtra campuses matched):",
        "",
    ]

    if not matched_codes:
        lines.append(
            f"No verified campus records matched **{', '.join(labels)}**{city_note}. Try removing the city filter or checking top placement leaders across Mumbai and Pune."
        )
        return (
            "\n".join(lines),
            [],
            [{"label": "Open ROI & Placement Finder", "href": "/roi-finder"}],
            [
                "Show highest package engineering colleges in Maharashtra",
                "Which colleges have Goldman Sachs and PhonePe placements?",
                "Compare COEP vs VJTI vs SPIT vs PICT",
            ],
        )

    lines.extend(
        [
            "| College | City | NIRF Median CTC | Highest CTC | Open Fee / Yr | Placement Rate | Key Verified Recruiters |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        ]
    )
    for code in matched_codes[:12]:
        meta = index["mh_colleges"][code]
        ins = VERIFIED_COLLEGE_INSIGHTS.get(code) or {}
        cname = meta["college_name"].split(",")[0][:30]
        med = f"**₹{ins['nirf_median_lpa']}L**" if ins.get("nirf_median_lpa") else "—"
        hi = f"₹{ins['highest_lpa']}L" if ins.get("highest_lpa") else "—"
        fee = _fmt_inr(ins.get("annual_open_inr")) if ins.get("annual_open_inr") else "—"
        pr = f"{ins['placement_rate_pct']}%" if ins.get("placement_rate_pct") else "—"
        recs = ", ".join((ins.get("top_recruiters") or [])[:4])
        lines.append(
            f"| [{cname}](/college/{code}) (`{code}`) | {meta['city']} | {med} | {hi} | {fee} | {pr} | {recs} |"
        )

    cards: List[Dict[str, Any]] = []
    for code in matched_codes[:3]:
        b = _build_mh_college_bundle(code, db, index)
        if b:
            cards.append(_clean_card(_mh_college_card(b)))

    nav_links = [
        {"label": "Open ROI & Net Fee Finder", "href": "/roi-finder"},
        {"label": "Compare Top Campuses", "href": "/compare"},
        {"label": "Pro Strategy Lab", "href": "/pro-command"},
    ]
    follow_ups = [
        f"Compare {matched_codes[0]} vs {matched_codes[1]} placements, fees & cutoffs"
        if len(matched_codes) >= 2
        else f"Tell me everything about {matched_codes[0]}",
        f"What percentile is needed for CS at {matched_codes[0]}?",
        "Show best ROI engineering colleges in Maharashtra",
    ]
    return "\n".join(lines), cards, nav_links, follow_ups


def _handle_freeze_vs_float(
    pct: Optional[float],
    rnk: Optional[int],
    cat: str,
    user_text: str,
    allotted_code: Optional[str],
    cities: List[str],
    branch_kws: List[str],
    db: Session,
    index: Dict[str, Any],
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    scale = get_rank_scale(db)
    assumed_score = False
    if pct is None and rnk is None:
        stu_pct = 97.0
        stu_rnk = int(round(scale.pct_to_rank(scale.latest_year, stu_pct)))
        assumed_score = True
    else:
        stu_pct = pct if pct is not None else scale.rank_to_pct(scale.latest_year, rnk)
        stu_rnk = int(round(rnk if rnk is not None else scale.pct_to_rank(scale.latest_year, stu_pct)))

    low = user_text.lower()
    is_female = bool(re.search(r"\b(girl|female|ladies|woman|women|daughter)\b", low)) or cat.upper().startswith("L")
    courses, latest_year, _ = _build_course_trajectories(
        db,
        req_cat=cat,
        gender="female" if is_female else "male",
        income_below_8l=True,
        cities=cities or None,
    )

    def _quality(c: Dict[str, Any]) -> float:
        return float(c.get("nirf_median_lpa") or 0.0) * 1.8 + float(c["r1_percentile"])

    baseline: Optional[Dict[str, Any]] = None
    if allotted_code:
        cand_allotted = [c for c in courses if c["college_code"] == allotted_code]
        if branch_kws:
            br_filt = [c for c in cand_allotted if any(kw.lower() in c["branch"].lower() for kw in branch_kws)]
            if br_filt:
                cand_allotted = br_filt
        if cand_allotted:
            cand_allotted.sort(key=lambda c: abs(float(c["r1_percentile"]) - stu_pct))
            baseline = cand_allotted[0]

    if baseline is None and courses:
        realistic = [
            c for c in courses if _logistic_prob(stu_rnk, c["r1_rank"], c["sigma"]) >= 52.0
        ]
        if branch_kws:
            br_real = [c for c in realistic if any(kw.lower() in c["branch"].lower() for kw in branch_kws)]
            if br_real:
                realistic = br_real
        if realistic:
            realistic.sort(key=_quality, reverse=True)
            baseline = realistic[0]

    base_q = _quality(baseline) if baseline else (stu_pct - 0.5)
    upgrades: List[Tuple[float, Dict[str, Any]]] = []
    for c in courses:
        if baseline and c["college_code"] == baseline["college_code"] and c["branch"] == baseline["branch"]:
            continue
        if branch_kws and not any(kw.lower() in c["branch"].lower() for kw in branch_kws):
            continue
        if _quality(c) <= base_q + 0.30:
            continue
        p_r4 = _logistic_prob(stu_rnk, c["r4_rank"], c["sigma"])
        if 10.0 <= p_r4 <= 94.0:
            upgrades.append((p_r4, c))

    upgrades.sort(key=lambda x: (-_quality(x[1]) * (0.45 + x[0] / 100.0), -x[0]))
    seen_col_br = set()
    top_upgrades: List[Tuple[float, Dict[str, Any]]] = []
    for prob, c in upgrades:
        key = (c["college_code"], c["branch"])
        if key in seen_col_br:
            continue
        seen_col_br.add(key)
        top_upgrades.append((prob, c))
        if len(top_upgrades) >= 6:
            break

    miss_prod = 1.0
    for prob, _ in top_upgrades[:5]:
        miss_prod *= (1.0 - min(0.85, prob / 100.0))
    combined_upgrade_prob = round((1.0 - miss_prod) * 100.0, 1) if top_upgrades else 6.0

    if combined_upgrade_prob >= 55.0:
        verdict = "FLOAT (BETTERMENT) STRONGLY RECOMMENDED"
        rationale = "High empirical Round 1 → Round 4 cutoff relaxation gives you strong upgrade momentum while keeping your current allotment 100% protected."
    elif combined_upgrade_prob >= 22.0:
        verdict = "CALCULATED FLOAT (HOLD SEAT & COMPETE IN R2–R4)"
        rationale = "Selecting 'Not Freeze (Betterment)' after paying the ₹1,000 Seat Acceptance Fee carries zero downside — you only lose your current seat if a higher preference is allotted."
    else:
        verdict = "FREEZE OR SELECTIVE DREAM-ONLY FLOAT"
        rationale = "Your current seat is already near the top ceiling for your rank band; only float if you place strictly dream campuses above it."

    score_badge = (
        f"**{stu_pct:.2f}%ile** (Est. Rank **#{stu_rnk:,}**)"
        + (" *(baseline estimate — reply with your exact %ile to refine)*" if assumed_score else "")
    )
    lines = [
        f"### CAP Freeze vs Float Decision Analysis — **{verdict}**",
        f"- **Profile:** {score_badge} • **Category:** `{cat}` • **Combined R2→R4 Upgrade Probability:** **{combined_upgrade_prob:.1f}%**",
    ]
    if baseline:
        b_med = f" • Median **₹{baseline['nirf_median_lpa']}L**" if baseline.get("nirf_median_lpa") else ""
        lines.append(
            f"- **Current / R1 Anchor Seat:** **{baseline['college_name'].split(',')[0]}** (`{baseline['college_code']}`) — *{baseline['branch']}* (R1 `{baseline['r1_percentile']:.2f}%` → R4 `{baseline['r4_percentile']:.2f}%`{b_med})"
        )
    lines.append(f"- **Strategic Verdict:** {rationale}")
    lines.append(
        "- **Critical Rule:** Never put a backup choice *above* your current seat in Round 2/3, and remember Preference **#1 auto-freezes** if allotted."
    )
    lines.append("")

    if top_upgrades:
        lines.extend(
            [
                f"#### Strictly Superior Betterment Targets (CAP {latest_year} R1 → R4 Trajectory)",
                "| Upgrade College & Branch | R1 → R4 Cutoff | R4 Upgrade Odds | Median CTC | Est. Net Fee / Yr |",
                "| :--- | :---: | :---: | :---: | :---: |",
            ]
        )
        for prob, c in top_upgrades:
            cname = c["college_name"].split(",")[0][:26]
            med = f"₹{c['nirf_median_lpa']}L" if c.get("nirf_median_lpa") else "—"
            nf = _fmt_inr(c.get("net_annual_fee_inr")) if c.get("net_annual_fee_inr") else "Check FRA"
            tfws_tag = " *(TFWS)*" if c.get("is_tfws") else ""
            lines.append(
                f"| [{cname}](/college/{c['college_code']}) — {c['branch'][:24]}{tfws_tag} | `{c['r1_percentile']:.2f}%` → **`{c['r4_percentile']:.2f}%`** | **{prob:.1f}%** | {med} | {nf} |"
            )

    cards: List[Dict[str, Any]] = []
    card_codes: List[str] = []
    if baseline:
        card_codes.append(baseline["college_code"])
    for _, c in top_upgrades:
        if c["college_code"] not in card_codes:
            card_codes.append(c["college_code"])
        if len(card_codes) >= 3:
            break
    for code in card_codes[:3]:
        b = _build_mh_college_bundle(code, db, index, cat)
        if b:
            cards.append(_clean_card(_mh_college_card(b)))

    nav_links = [
        {"label": "Open Pro R1→R4 Round Simulator", "href": "/pro-command"},
        {"label": "Check Betterment Cutoff Drops", "href": "/betterment"},
        {"label": "Build Zero-Mistake Option Form", "href": "/option-form"},
    ]
    follow_ups = [
        f"What are my ACAP spot round chances at {stu_pct:.1f} percentile {cat}?",
        f"What colleges can I get at {stu_pct:.1f} percentile {cat} in Pune?",
        "Explain CAP Auto-Freeze, Betterment fee & Round 1 to 4 rules",
    ]
    return "\n".join(lines), cards, nav_links, follow_ups


def _handle_acap_ils_sniper_chat(
    pct: Optional[float],
    rnk: Optional[int],
    cat: str,
    user_text: str,
    cities: List[str],
    branch_kws: List[str],
    db: Session,
    index: Dict[str, Any],
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    scale = get_rank_scale(db)
    stu_pct = pct if pct is not None else scale.rank_to_pct(scale.latest_year, rnk)
    stu_rnk = int(round(rnk if rnk is not None else scale.pct_to_rank(scale.latest_year, stu_pct)))

    low = user_text.lower()
    is_female = bool(re.search(r"\b(girl|female|ladies|woman|women|daughter)\b", low)) or cat.upper().startswith("L")
    gender_str = "female" if is_female else "male"

    courses, _, _ = _build_course_trajectories(
        db,
        req_cat=cat,
        gender=gender_str,
        income_below_8l=True,
        cities=cities or None,
    )

    cap_realistic = [
        c
        for c in courses
        if _logistic_prob(stu_rnk, c["r4_rank"], c["sigma"]) >= 55.0
        and c.get("nirf_median_lpa")
    ]
    cap_realistic.sort(
        key=lambda c: (float(c.get("nirf_median_lpa") or 0.0), float(c["r4_percentile"])),
        reverse=True,
    )
    cap_anchor = cap_realistic[0] if cap_realistic else None
    base_4yr_fee = int(cap_anchor["four_year_net_fee_inr"]) if (cap_anchor and cap_anchor.get("four_year_net_fee_inr")) else 260000
    base_lpa = float(cap_anchor["nirf_median_lpa"]) if (cap_anchor and cap_anchor.get("nirf_median_lpa")) else 5.5

    snipe_rows: List[Tuple[float, Dict[str, Any], float, float, int, float, str]] = []
    seen_keys = set()
    for c in courses:
        if c.get("is_tfws"):
            continue
        key = (c["college_code"], c["branch"])
        if key in seen_keys:
            continue
        acap_seats = int(c.get("acap_vacant_seats") or 0)
        ils_seats = int(c.get("ils_seats") or 0)
        if acap_seats + ils_seats <= 0:
            continue
        if branch_kws and not any(kw.lower() in c["branch"].lower() for kw in branch_kws):
            continue

        ins = VERIFIED_COLLEGE_INSIGHTS.get(c["college_code"])
        cand_lpa = float(ins["nirf_median_lpa"]) if (ins and ins.get("nirf_median_lpa")) else 0.0
        if cand_lpa <= base_lpa and float(c["r1_percentile"]) <= stu_pct + 0.2:
            continue

        expansion = 1.38 + min(0.62, (acap_seats * 1.4 + ils_seats * 0.8) / 160.0)
        spot_rank = max(float(c["r4_rank"]) + 250.0, float(c["r4_rank"]) * expansion)
        spot_pct = scale.rank_to_pct(scale.latest_year, spot_rank)
        spot_prob = _logistic_prob(stu_rnk, spot_rank, float(c["sigma"]) + 0.06)
        if spot_prob < 8.0:
            continue

        seen_keys.add(key)
        open_4yr = int(ins["annual_open_inr"]) * 4 if (ins and ins.get("annual_open_inr")) else base_4yr_fee
        extra_cost = max(0, open_4yr - base_4yr_fee)
        lpa_gain = round(cand_lpa - base_lpa, 2) if cand_lpa > 0 else 0.0

        if lpa_gain > 0.4 and extra_cost <= 0:
            roi_tag = "HIGH ROI SNIPE"
        elif lpa_gain > 0.5:
            be_months = int(round((extra_cost / (lpa_gain * 100000.0)) * 12.0))
            roi_tag = f"Payback ~{be_months} mo" if be_months <= 24 else f"Long Payback ({be_months} mo)"
        else:
            roi_tag = "Keep CAP Waiver" if extra_cost > 150000 else "Moderate Spot Backup"

        rank_score = (cand_lpa * 1.6 + float(c["r1_percentile"]) * 0.35) * (0.35 + spot_prob / 100.0)
        snipe_rows.append((rank_score, c, spot_pct, spot_prob, extra_cost, lpa_gain, roi_tag))

    snipe_rows.sort(key=lambda x: -x[0])
    top_snipes = snipe_rows[:8]

    city_label = f" in **{', '.join(cities)}**" if cities else ""
    lines = [
        f"### 2026–27 ACAP Spot & 20% ILS Sniper Analysis{city_label}",
        f"- **Your Score:** **{stu_pct:.2f}%ile** (Rank **#{stu_rnk:,}**) • **Category:** `{cat}`",
    ]
    if cap_anchor:
        lines.append(
            f"- **CAP Scholarship Baseline:** **{cap_anchor['college_name'].split(',')[0]}** (*{cap_anchor['branch'][:28]}*) — 4-Yr Net Fee **{_fmt_inr(base_4yr_fee)}** ({cap_anchor.get('fee_scheme') or 'CAP Fee'}) • Median **₹{base_lpa}L**"
        )
    lines.append(
        "- **Scholarship Forfeiture Warning:** ACAP Spot & 20% ILS admissions **do not receive MahaDBT category/EBC/Girls tuition waivers** (full standard Open fee applies). Only snipe when median package gain pays back the forfeited scholarship quickly."
    )
    lines.append("")

    if top_snipes:
        lines.extend(
            [
                "| Target College & Branch | 2026 ACAP / ILS Seats | Est. Spot Cutoff & Odds | Extra 4-Yr Cost | Package Gain | Break-Even Verdict |",
                "| :--- | :---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for _, c, s_pct, s_prob, extra_cost, lpa_gain, roi_tag in top_snipes:
            cname = c["college_name"].split(",")[0][:24]
            seats_txt = f"**{int(c.get('acap_vacant_seats') or 0)}** ACAP / {int(c.get('ils_seats') or 0)} ILS"
            gain_txt = f"+₹{lpa_gain:.1f}L/yr" if lpa_gain > 0 else "—"
            extra_txt = f"+{_fmt_inr(extra_cost)}" if extra_cost > 0 else "₹0 extra"
            lines.append(
                f"| [{cname}](/college/{c['college_code']}) — {c['branch'][:22]} | {seats_txt} | ~`{s_pct:.2f}%` (**{s_prob:.0f}%**) | {extra_txt} | {gain_txt} | **{roi_tag}** |"
            )
    else:
        lines.append(
            "No higher-tier ACAP/ILS targets matched that exact filter — try removing city/branch restrictions or opening the full **Pro Strategy Lab**."
        )

    cards: List[Dict[str, Any]] = []
    seen_c = set()
    for _, c, *_ in top_snipes:
        if c["college_code"] in seen_c:
            continue
        seen_c.add(c["college_code"])
        b = _build_mh_college_bundle(c["college_code"], db, index, cat)
        if b:
            cards.append(_clean_card(_mh_college_card(b)))
        if len(cards) >= 3:
            break

    nav_links = [
        {"label": "Open ACAP/ILS Sniper in Pro Lab", "href": "/pro-command"},
        {"label": "View All 42,842 ACAP Vacant Seats", "href": "/betterment"},
        {"label": "Calculate Net Fee & Waivers", "href": "/roi-finder"},
    ]
    follow_ups = [
        f"Should I freeze or float at {stu_pct:.1f} percentile {cat}?",
        f"What CAP Round 1 colleges can I get at {stu_pct:.1f} percentile {cat}?",
        "Explain difference between CAP rounds, ACAP spot round, and 20% ILS seats",
    ]
    return "\n".join(lines), cards, nav_links, follow_ups


def _format_cross_board_comparison(
    mh_codes: List[str],
    india_hits: List[Dict[str, Any]],
    user_text: str,
    cat: str,
    db: Session,
    index: Dict[str, Any],
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    mh_bundles = [b for code in mh_codes[:2] if (b := _build_mh_college_bundle(code, db, index, cat))]
    j_items = india_hits[:2]

    conn = _get_india_conn()
    j_cs_ranks: Dict[str, str] = {}
    try:
        for hit in j_items:
            if hit.get("source") == "josaa":
                row = conn.execute(
                    """
                    SELECT branch_name, closing_rank, quota, year
                    FROM josaa_cutoffs
                    WHERE institute_id = ? AND category = 'OPEN' AND gender = 'Gender-Neutral'
                    ORDER BY year DESC, round_number DESC, closing_rank ASC
                    LIMIT 1
                    """,
                    (hit["id"],),
                ).fetchone()
                if row:
                    j_cs_ranks[hit["code"]] = f"CRL **#{row['closing_rank']:,}** (`{row['quota']}`, {row['year']})"
    finally:
        conn.close()

    col_headers: List[str] = []
    board_row: List[str] = []
    nirf_row: List[str] = []
    fee_row: List[str] = []
    waiver_row: List[str] = []
    pkg_row: List[str] = []
    cutoff_row: List[str] = []
    cards: List[Dict[str, Any]] = []

    for hit in j_items:
        title = (hit.get("name") or hit.get("institute_name") or "Institute").split(",")[0][:26]
        itype = hit.get("institute_type") or "Central"
        col_headers.append(f"{title} ({itype})")
        board_row.append(f"JoSAA / CSAB ({(hit.get('exam_type') or 'JEE').replace('_', ' ')})")
        nirf_row.append(f"**#{hit['nirf_rank']}**" if hit.get("nirf_rank") else "—")
        w_std = compute_central_tuition_waiver(itype, "OPEN", "above_5l")
        w_mid = compute_central_tuition_waiver(itype, "OPEN", "1l_to_5l")
        fee_row.append(
            f"**{_fmt_inr(w_std['statutory_annual_tuition_inr'])}/yr** tuition"
            if w_std.get("statutory_annual_tuition_inr")
            else "Statutory MoE Fee"
        )
        waiver_row.append(
            f"₹0 (<₹1L or SC/ST) • {_fmt_inr(w_mid.get('net_annual_tuition_inr'))}/yr (₹1L–5L)"
            if w_mid.get("net_annual_tuition_inr")
            else "MoE Income Waiver"
        )
        pkg_row.append("Check NIRF 2025 PDF")
        cutoff_row.append(j_cs_ranks.get(hit.get("code", ""), "JoSAA CRL Rank"))
        gmaps = f"https://www.google.com/maps/search/?api=1&query={hit.get('lat')},{hit.get('lng')}"
        cards.append(
            _clean_card(
                {
                    "type": "josaa_institute",
                    "code": hit.get("code") or hit.get("nirf_id") or "JOSAA",
                    "title": hit.get("name") or hit.get("institute_name"),
                    "subtitle": f"{itype} • {hit.get('city')}, {hit.get('state')}",
                    "href": "/all-india",
                    "google_maps_url": gmaps,
                    "official_website": hit.get("nirf_pdf_url") or hit.get("pdf_url") or OFFICIAL_INDIA_SOURCES["josaa_portal"],
                    "metrics": [
                        {"label": "NIRF 2025", "value": f"#{hit['nirf_rank']}"} if hit.get("nirf_rank") else None,
                        {"label": "Board", "value": "JoSAA / JEE"},
                    ],
                }
            )
        )

    for b in mh_bundles:
        ins = b["insights"] or {}
        col_headers.append(f"{b['college_name'].split(',')[0][:24]} (`{b['college_code']}`)")
        board_row.append("Maharashtra CAP (MHT-CET / JEE AI)")
        nirf_row.append(f"**#{b['nirf']['nirf_rank']}**" if b.get("nirf") else "State Tier-1")
        fee_row.append(f"**{_fmt_inr(ins.get('annual_open_inr'))}/yr**" if ins.get("annual_open_inr") else "FRA Approved")
        if ins.get("annual_open_inr"):
            ebc_net, _ = _compute_mh_net_fee(ins["annual_open_inr"], "GOBCS", "male", True)
            girl_net, _ = _compute_mh_net_fee(ins["annual_open_inr"], "LOPENS", "female", True)
            waiver_row.append(f"EBC/OBC: {_fmt_inr(ebc_net)}/yr • Girls/TFWS: {_fmt_inr(girl_net)}/yr")
        else:
            waiver_row.append("MahaDBT 50%–100% Tuition Waiver")
        pkg_row.append(
            f"**₹{ins['nirf_median_lpa']}L** med / ₹{ins.get('highest_lpa', '—')}L max"
            if ins.get("nirf_median_lpa")
            else "—"
        )
        top_cut = b["branch_cutoffs"][0] if b["branch_cutoffs"] else None
        cutoff_row.append(
            f"**{top_cut['percentile']:.2f}%ile** (`{top_cut['category']}`)" if top_cut else "—"
        )
        cards.append(_clean_card(_mh_college_card(b)))

    lines = [
        "### Cross-Board Comparison: All-India JoSAA vs Maharashtra CAP",
        "",
        "| Parameter | " + " | ".join(col_headers) + " |",
        "| :--- | " + " | ".join([":---"] * len(col_headers)) + " |",
        "| **Counselling & Exam** | " + " | ".join(board_row) + " |",
        "| **MoE NIRF 2025 Rank** | " + " | ".join(nirf_row) + " |",
        "| **Standard Annual Fee** | " + " | ".join(fee_row) + " |",
        "| **Scholarship / Net Fee** | " + " | ".join(waiver_row) + " |",
        "| **Verified Placements** | " + " | ".join(pkg_row) + " |",
        "| **Top Closing Cutoff** | " + " | ".join(cutoff_row) + " |",
        "",
        "- **5-Year Wealth Arbitrage Tip:** Compare your **4-year net fee + hostel outlay** against **first-year median CTC** across both JoSAA (MoE income waivers) and Maharashtra CAP (TFWS / Girls 100% / EBC 50% waivers) inside the **[Pro Strategy Lab](/pro-command)**.",
    ]

    nav_links = [
        {"label": "JoSAA vs CAP 5-Yr Wealth Matrix", "href": "/pro-command"},
        {"label": "All-India JoSAA Predictor", "href": "/all-india"},
        {"label": "Maharashtra College Comparator", "href": "/compare"},
    ]
    follow_ups = [
        f"Tell me everything about {mh_bundles[0]['college_code']} cutoffs & placements" if mh_bundles else "Tell me about COEP Pune",
        "Explain Central MoE vs Maharashtra MahaDBT tuition waivers",
        "Show NIRF 2025 Top 15 Engineering Institutes in India",
    ]
    return "\n".join(lines), cards[:4], nav_links, follow_ups


def _handle_cap_guide_or_scholarships(user_text: str) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    low = user_text.lower()
    lines: List[str] = []

    want_scholar = any(k in low for k in ("scholarship", "waiver", "concession", "mahadbt", "ebc", "girls", "tuition", "fee waiver", "tfws"))
    want_docs = any(k in low for k in ("document", "documents", "checklist", "certificate", "ncl", "domicile", "validity", "scrutiny"))
    want_codes = any(k in low for k in ("gopens", "gopenh", "gopeno", "lopens", "category code", "choice code", "suffix", "quota", "minority"))
    want_process = any(k in low for k in ("freeze", "float", "betterment", "cap round", "process", "step", "how does cap", "ils", "acap", "spot round"))

    if not (want_scholar or want_docs or want_codes or want_process):
        want_process = True
        want_scholar = True

    if want_scholar:
        lines.append("### Engineering Scholarships & Fee Waivers (Maharashtra & Central MoE)")
        lines.append("#### Maharashtra State (MahaDBT & CET Cell)")
        for c in MAHARASHTRA_CONCESSIONS:
            lines.append(f"- **{c['category']}:** {c['benefit']}")
        lines.append(f"- **Official Portals:** [MahaDBT Portal]({MAHADBT_PORTAL_URL}) • [Maharashtra FRA Fee Circulars]({FRA_PORTAL_URL}) • [PM-Vidyalaxmi Education Loans](https://pmvidyalaxmi.co.in)")
        lines.append("")
        lines.append("#### All-India IITs & NITs (Ministry of Education Statutory Remission)")
        lines.append("- **100% Tuition Waiver:** SC / ST / PwD students OR General/OBC/EWS families with annual income **< ₹1 Lakh**.")
        lines.append("- **66.7% (2/3rd) Tuition Waiver:** Families with annual income **₹1 Lakh – ₹5 Lakh** (pay only ~₹66,667/yr at IITs or ~₹41,667/yr at NITs).")
        lines.append(f"- **National Portal:** [National Scholarship Portal (NSP)]({OFFICIAL_INDIA_SOURCES['nsp_scholarship_portal']})")
        lines.append("")

    if want_docs:
        lines.append("### CAP Counselling Document Checklist")
        lines.append("**Mandatory for All Candidates:**")
        for d in CAP_DOCUMENTS["ALL"]:
            lines.append(f"- {d}")
        for grp, label in [
            ("OBC", "OBC"),
            ("SEBC", "SEBC"),
            ("SC_ST", "SC / ST"),
            ("VJNT", "VJ / NT-1 / NT-2 / NT-3"),
            ("EWS", "EWS"),
            ("TFWS", "TFWS"),
            ("MINORITY", "Minority"),
            ("PWD", "PwD"),
            ("DEFENCE", "Defence"),
        ]:
            if grp.lower() in low or label.lower() in low or not any(
                k in low for k in ("obc", "sebc", "sc", "st", "vj", "nt", "ews", "tfws", "minority", "pwd", "def")
            ):
                if grp in ("OBC", "EWS", "TFWS", "SC_ST") or grp.lower() in low:
                    lines.append(f"\n**Additional for {label}:**")
                    for d in CAP_DOCUMENTS[grp]:
                        lines.append(f"- {d}")
        lines.append("")

    if want_codes:
        lines.append("### Maharashtra CAP Category & DTE Choice Code Decoder")
        lines.append("**Common Category Codes:**")
        for code in ("GOPENS", "GOPENH", "GOPENO", "LOPENS", "GOBCS", "GSEBCS", "GSCS", "GSTS", "EWS", "TFWS", "MI"):
            lines.append(f"- **`{code}`:** {CATEGORY_GUIDE[code]}")
        lines.append("")
        lines.append("**9/10-Digit DTE Choice Code Suffixes:**")
        lines.append("- **`...T` (TFWS):** 100% Tuition Fee Waiver (5% supernumerary, family income < ₹8L).")
        lines.append("- **`...F` (Female):** Dedicated women-only course/division.")
        lines.append("- **`...L` (Language):** Marathi regional-language instruction division.")
        lines.append("- **`...K` / `...U`:** Konkan region seats (`K`) or Un-Aided division (`U`).")
        lines.append("")

    if want_process:
        lines.append("### MHT-CET CAP Counselling Process & Rules")
        for title, body in CAP_STEPS:
            lines.append(f"- **{title}:** {body}")
        lines.append("")
        lines.append("**Freeze vs Betterment (Not Freeze) & Rounds:**")
        lines.append("- **Freeze:** Accept your allotted seat permanently and exit subsequent CAP rounds.")
        lines.append("- **Betterment (Not Freeze):** Hold your allotted seat (after paying ₹1,000 Seat Acceptance Fee) while competing for higher preferences in later CAP rounds.")
        lines.append("- **Auto-Freeze Warning:** If your **1st preference** is allotted in Round 1, it **auto-freezes** — only put true Dream/top choices at #1!")
        lines.append("- **CAP vs 20% ILS vs ACAP:** CAP Rounds I–IV give full MahaDBT scholarship eligibility; 20% ILS seats are filled by colleges on merit at standard fees; ACAP (Spot Rounds) fill vacant CAP seats transparently after CAP Round IV.")

    return (
        "\n".join(lines),
        [],
        [
            {"label": "Open Interactive Document Checklist", "href": "/cap-guide"},
            {"label": "Calculate Net Fees & Waivers", "href": "/roi-finder"},
            {"label": "Scan Multi-Quota & TFWS Pools", "href": "/quota-optimizer"},
        ],
        [
            "Show best ROI engineering colleges in Maharashtra",
            "What colleges can I get at 95 percentile OBC in Pune?",
            "Show 2026 ACAP spot vacant seats in Pune",
        ],
    )


def _handle_platform_pricing_about(user_text: str, index: Dict[str, Any]) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, str]], List[str]]:
    low = user_text.lower()
    want_pricing = any(k in low for k in ("price", "pricing", "plan", "plans", "pro", "vip", "pay", "payment", "gpay", "razorpay", "cost", "subscription", "upgrade"))

    lines = []
    if want_pricing:
        lines.extend(
            [
                "### CAP Compass Plans & Pricing (One-Time Season Pass)",
                "",
                "| Plan | Price | Validity | What's Included |",
                "| :--- | :---: | :--- | :--- |",
                "| **Starter Free** | **₹0** | Always Free | Top 12 All-India JoSAA & MHT-CET predictions, NIRF 2025 Top-100, 28 State Portals, Top 10 Option Form preview, 2-college Compare, **AI Counsellor (3,000 tokens/day • 8 msgs)**, College Map, Explorer & 25-Branch Syllabus |",
                "| **CAP Pro Pass** *(Most Popular)* | **₹199** | Full 2026 Season (R1–R4 + Spot) | Unlimited JoSAA + MHT-CET predictions, **Pro Strategy Lab** (R1→R4 Simulator & Freeze/Float Advisor, ACAP/ILS Spot Sniper & Scholarship Break-Even, JoSAA vs CAP 5-Year Wealth Matrix & Printable PDF Dossier), **AI Counsellor Pro (75,000 tokens/day — 25× more!)**, 60-choice Option Form + Mistake Auditor & TFWS codes, Multi-Quota Unlocker, Full Betterment & Spot Radar, 4-college Compare, CSV/PDF exports |",
                "| **Counselling VIP + 1-on-1** | **₹499** | Full Season + Personal Mentor | Everything in Pro + **1-Click VIP Personal Mentor WhatsApp Dossier Dispatch**, **AI Counsellor VIP (200,000 tokens/day)**, 1-on-1 Option Form Audit, Priority WhatsApp/Call support (R1–R4), Spot/ACAP & ILS strategy, custom TFWS/Girls/EWS/Minority optimization |",
                "",
                "- **Payment Options:** Instant online unlock via Razorpay (UPI / GPay / PhonePe / Paytm / Cards) OR Google Pay to **`9920627188`**.",
                "- **WhatsApp Support Desk:** [+91 9920627188](https://wa.me/919920627188)",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "### Welcome to CAP Compass — Complete Engineering Admission Intelligence",
                f"Built by **Arsh Shaikh**, CAP Compass combines **{index['total_mh_records']:,} official Maharashtra MHT-CET CAP cutoff records** (400 colleges, 2023–2026), **{index['total_josaa_records']:,} official JoSAA cutoffs** (130 IITs/NITs/IIITs/GFTIs), **MoE NIRF 2025 Top-100**, **2026–27 Official Seat Matrix** ({index['seat_matrix_courses_count']:,} courses across {index['seat_matrix_colleges_count']} colleges), **25 Engineering Branch Syllabi**, and **28 States/UTs Counselling Portals**.",
                "",
                "#### All Tools & Pages Available on CAP Compass",
            ]
        )
        for t in WEBSITE_TOOLS:
            lines.append(f"- **[{t['name']}]({t['href']}):** {t['desc']}")
        lines.extend(
            [
                "",
                "- **Creator:** Arsh Shaikh • **WhatsApp Support:** [+91 9920627188](https://wa.me/919920627188)",
            ]
        )

    return (
        "\n".join(lines),
        [],
        [
            {"label": "View Plans & Pricing", "href": "/pricing"},
            {"label": "Launch MHT-CET Predictor", "href": "/?start=1"},
            {"label": "All-India JoSAA Hub", "href": "/all-india"},
            {"label": "About CAP Compass", "href": "/about"},
        ],
        [
            "Tell me everything about COEP Pune (fees, package, location, cutoffs)",
            "What colleges can I get at 97 percentile GOPENS in Pune?",
            "Show highest package engineering colleges in Maharashtra",
            "Compare Computer Engineering vs IT vs AI & DS",
        ],
    )


# ---------------------------------------------------------------------------
# OPTIONAL EXTERNAL LLM SYNTHESIS (Strictly Grounded in Retrieved Facts)
# ---------------------------------------------------------------------------
def _detect_llm_provider() -> Optional[Tuple[str, str]]:
    if os.environ.get("GEMINI_API_KEY", "").strip():
        return ("gemini", os.environ.get("GEMINI_MODEL", "gemini-2.0-flash").strip())
    if os.environ.get("GROQ_API_KEY", "").strip():
        return ("groq", os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile").strip())
    if os.environ.get("OPENAI_API_KEY", "").strip():
        return ("openai", os.environ.get("OPENAI_MODEL", "gpt-4o-mini").strip())
    return None


def _synthesize_with_llm(
    user_message: str,
    grounded_context: str,
    history: List[Dict[str, str]],
    max_output_tokens: int = 1200,
) -> Optional[Tuple[str, int, int]]:
    """
    If an optional LLM API key (GEMINI_API_KEY / GROQ_API_KEY / OPENAI_API_KEY) is set,
    produce a natural conversational reply strictly grounded in `grounded_context`.
    Returns (reply_text, prompt_tokens, completion_tokens) or None on fallback.
    """
    provider_info = _detect_llm_provider()
    if not provider_info:
        return None
    provider, model = provider_info

    system_prompt = (
        "You are CAP Compass AI Counsellor, the official admission intelligence assistant for CAP Compass "
        "(built by Arsh Shaikh).\n"
        "CRITICAL GROUNDING & ACCURACY RULES:\n"
        "1. Answer using ONLY the VERIFIED LIVE PLATFORM DATA provided below. NEVER invent, extrapolate, or guess "
        "college fees, placement packages, cutoff percentiles/ranks, seat counts, coordinates, or URLs.\n"
        "2. Start with a crisp 1-2 sentence executive takeaway answering the student's exact question, then preserve "
        "exact figures (₹ fees, net scholarship fees, LPA packages, %ile cutoffs, CRL/State ranks, DTE codes, "
        "2026–27 intake & ACAP seats) in clean Markdown tables and bullet points.\n"
        "3. Preserve internal Markdown links (such as `/college/6006` or `/pro-command`) and remind students that "
        "historical cutoffs are decision intelligence rather than a guaranteed allotment.\n\n"
        "=== VERIFIED LIVE PLATFORM DATA ===\n"
        f"{grounded_context[:13500]}"
    )

    trimmed_hist = [
        {"role": h["role"], "content": h["content"][:800]}
        for h in history[-6:]
        if h.get("role") in ("user", "assistant") and h.get("content")
    ]

    try:
        if provider == "gemini":
            api_key = os.environ["GEMINI_API_KEY"].strip()
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            contents = []
            for h in trimmed_hist:
                contents.append(
                    {
                        "role": "model" if h["role"] == "assistant" else "user",
                        "parts": [{"text": h["content"]}],
                    }
                )
            contents.append({"role": "user", "parts": [{"text": user_message}]})
            payload = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.25, "maxOutputTokens": int(max_output_tokens)},
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=14) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            cands = data.get("candidates") or []
            if not cands:
                return None
            parts = (cands[0].get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts).strip()
            usage = data.get("usageMetadata") or {}
            if text:
                return (
                    text,
                    int(usage.get("promptTokenCount") or 400),
                    int(usage.get("candidatesTokenCount") or 300),
                )
            return None

        # OpenAI-compatible (Groq or OpenAI)
        if provider == "groq":
            api_key = os.environ["GROQ_API_KEY"].strip()
            url = "https://api.groq.com/openai/v1/chat/completions"
        else:
            api_key = os.environ["OPENAI_API_KEY"].strip()
            url = "https://api.openai.com/v1/chat/completions"

        messages = [{"role": "system", "content": system_prompt}, *trimmed_hist, {"role": "user", "content": user_message}]
        payload = {"model": model, "messages": messages, "temperature": 0.25, "max_tokens": int(max_output_tokens)}
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=14) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        choices = data.get("choices") or []
        if not choices:
            return None
        text = ((choices[0].get("message") or {}).get("content") or "").strip()
        usage = data.get("usage") or {}
        if text:
            return (
                text,
                int(usage.get("prompt_tokens") or 400),
                int(usage.get("completion_tokens") or 300),
            )
    except Exception:
        return None
    return None


# ---------------------------------------------------------------------------
# DAILY QUOTA LEDGER (Backed by AIChatUsage in App DB)
# ---------------------------------------------------------------------------
def _today_ist() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d")


def _resolve_actor(
    request: Request,
    authorization: Optional[str],
    x_entitlement_token: Optional[str],
    app_db: Session,
) -> Tuple[str, str]:
    tier = resolve_verified_entitlement_tier(x_entitlement_token, app_db, authorization)
    email = extract_authenticated_user_email(authorization, app_db)
    # If signed-in Google user owns an approved Pro/VIP pass on the server, honor it automatically
    if email and tier == "free":
        try:
            approved = (
                app_db.query(PaymentOrder)
                .filter(
                    func.lower(PaymentOrder.email) == email,
                    PaymentOrder.status == "approved",
                )
                .order_by(desc(PaymentOrder.id))
                .first()
            )
            if approved and approved.plan in ("pro", "vip"):
                tier = approved.plan
        except Exception:
            pass

    if email:
        return f"user:{email}", tier
    if tier in ("pro", "vip") and x_entitlement_token:
        payload = verify_entitlement_token(x_entitlement_token)
        if payload and payload.get("key"):
            return f"key:{payload['key']}", tier
    ip = get_client_ip(request)
    return f"ip:{ip}", tier


def _get_quota_snapshot(
    actor_key: str,
    tier: str,
    app_db: Session,
    last_prompt_tokens: Optional[int] = None,
    last_completion_tokens: Optional[int] = None,
) -> Dict[str, Any]:
    today = _today_ist()
    norm_tier = tier if tier in DAILY_QUOTAS else "free"
    limits = DAILY_QUOTAS[norm_tier]
    row = (
        app_db.query(AIChatUsage)
        .filter(AIChatUsage.actor_key == actor_key, AIChatUsage.usage_date == today)
        .first()
    )
    used_msgs = int(row.messages_count) if row else 0
    used_toks = int(row.tokens_used) if row else 0
    tok_limit = int(limits["tokens"])
    tok_rem = max(0, tok_limit - used_toks)
    pct_used = round(min(100.0, (used_toks / max(1, tok_limit)) * 100.0), 1)
    is_pro = norm_tier in ("pro", "vip")

    snap: Dict[str, Any] = {
        "date": today,
        "resets_at": "00:00 IST",
        "tier": norm_tier,
        "tier_label": limits["tier_label"],
        "is_pro": is_pro,
        "messages_used": used_msgs,
        "messages_limit": int(limits["messages"]),
        "messages_remaining": max(0, int(limits["messages"]) - used_msgs),
        "tokens_used": used_toks,
        "tokens_limit": tok_limit,
        "tokens_remaining": tok_rem,
        "tokens_percent_used": pct_used,
        "max_input_chars": int(limits["max_input_chars"]),
        "max_output_tokens": int(limits["max_output_tokens"]),
        "max_history_turns": int(limits["max_history_turns"]),
        "pro_tokens_limit": int(DAILY_QUOTAS["pro"]["tokens"]),
        "vip_tokens_limit": int(DAILY_QUOTAS["vip"]["tokens"]),
        "free_tokens_limit": int(DAILY_QUOTAS["free"]["tokens"]),
    }
    if last_prompt_tokens is not None and last_completion_tokens is not None:
        snap["last_prompt_tokens"] = int(last_prompt_tokens)
        snap["last_completion_tokens"] = int(last_completion_tokens)
        snap["last_message_tokens"] = int(last_prompt_tokens + last_completion_tokens)
    return snap


def _record_usage(
    actor_key: str,
    tier: str,
    prompt_tokens: int,
    completion_tokens: int,
    app_db: Session,
) -> Dict[str, Any]:
    today = _today_ist()
    try:
        row = (
            app_db.query(AIChatUsage)
            .filter(AIChatUsage.actor_key == actor_key, AIChatUsage.usage_date == today)
            .first()
        )
        if not row:
            row = AIChatUsage(
                actor_key=actor_key,
                usage_date=today,
                plan_tier=tier,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                tokens_used=prompt_tokens + completion_tokens,
                messages_count=1,
            )
            app_db.add(row)
        else:
            row.plan_tier = tier
            row.prompt_tokens = int(row.prompt_tokens or 0) + prompt_tokens
            row.completion_tokens = int(row.completion_tokens or 0) + completion_tokens
            row.tokens_used = int(row.tokens_used or 0) + prompt_tokens + completion_tokens
            row.messages_count = int(row.messages_count or 0) + 1
            row.updated_at = datetime.now(timezone.utc)
        app_db.commit()
    except Exception:
        try:
            app_db.rollback()
        except Exception:
            pass
    return _get_quota_snapshot(
        actor_key,
        tier,
        app_db,
        last_prompt_tokens=prompt_tokens,
        last_completion_tokens=completion_tokens,
    )


# ---------------------------------------------------------------------------
# PYDANTIC SCHEMAS & ROUTES
# ---------------------------------------------------------------------------
class ChatHistoryItem(BaseModel):
    role: str = Field(..., max_length=16)
    content: str = Field(..., max_length=3000)


class ChatPageContext(BaseModel):
    current_page: Optional[str] = Field(default=None, max_length=120)
    college_code: Optional[str] = Field(default=None, max_length=12)
    saved_score: Optional[float] = None
    saved_input_type: Optional[str] = Field(default=None, max_length=20)
    saved_category: Optional[str] = Field(default=None, max_length=24)


class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500)
    history: List[ChatHistoryItem] = Field(default_factory=list, max_length=16)
    context: Optional[ChatPageContext] = None


@router.get("/status")
@router.get("/quota")
def get_ai_status_and_quota(
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
    index = _load_index(db)
    actor_key, tier = _resolve_actor(request, authorization, x_entitlement_token, app_db)
    quota = _get_quota_snapshot(actor_key, tier, app_db)
    llm_info = _detect_llm_provider()

    return {
        "status": "ready",
        "mode": "hybrid_llm" if llm_info else "local_rag",
        "llm_provider": llm_info[0] if llm_info else "built-in-rag",
        "quota": quota,
        "knowledge_base": {
            "maharashtra_colleges": len(index["mh_colleges"]),
            "maharashtra_cutoff_records": index["total_mh_records"],
            "verified_placement_fee_profiles": len(VERIFIED_COLLEGE_INSIGHTS),
            "verified_recruiters_indexed": len(index["recruiter_map"]),
            "seat_matrix_courses_2026": index["seat_matrix_courses_count"],
            "seat_matrix_total_intake_2026": index["seat_matrix_total_intake"],
            "seat_matrix_total_acap_2026": index["seat_matrix_total_acap"],
            "josaa_central_institutes": len(index["josaa_insts"]),
            "josaa_cutoff_records": index["total_josaa_records"],
            "nirf_2025_rankings": len(index["nirf_insts"]),
            "state_counselling_portals": len(ALL_INDIA_COUNSELLING_PORTALS),
            "branch_syllabi": len(BRANCH_CATALOG),
            "platform_tools": len(WEBSITE_TOOLS),
        },
        "suggested_prompts": [
            "Tell me everything about COEP Pune (fees, package, location, cutoffs)",
            "Compare VJTI vs SPIT vs PICT placements, fees & ROI",
            "What colleges can I get at 97.5 percentile GOPENS in Pune for CS?",
            "Highest package & best ROI engineering colleges in Maharashtra",
            "Tell me about IIT Bombay & VNIT Nagpur NIRF rank and cutoffs",
            "Compare Computer Engineering vs IT vs AI & DS 8-sem syllabus",
            "Explain Maharashtra Girls 100% fee waiver, TFWS & CAP documents",
            "Show 2026 ACAP spot round vacant seats in Pune",
        ],
    }


@router.post("/chat")
def ai_counsellor_chat(
    req: AIChatRequest,
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
    t0 = time.perf_counter()
    raw_msg = sanitize_text(req.message, max_len=1500)
    if not raw_msg:
        raise HTTPException(status_code=400, detail="Please enter a non-empty question.")

    actor_key, tier = _resolve_actor(request, authorization, x_entitlement_token, app_db)
    limits = DAILY_QUOTAS.get(tier, DAILY_QUOTAS["free"])
    quota_before = _get_quota_snapshot(actor_key, tier, app_db)

    if len(raw_msg) > int(limits["max_input_chars"]):
        raise HTTPException(
            status_code=400,
            detail=(
                f"{limits['tier_label']} prompts are limited to {limits['max_input_chars']} characters "
                f"(yours is {len(raw_msg)}). "
                + (
                    "Shorten your question or upgrade to CAP Pro (₹199) for 1,500-character prompts & 75,000 daily tokens!"
                    if tier == "free"
                    else "Please shorten your message to under 1,500 characters."
                )
            ),
        )

    enforce_quota = (
        os.environ.get("CAP_ENFORCE_AI_QUOTA") == "1"
        or os.environ.get("CAP_DISABLE_RATE_LIMIT") != "1"
    )
    if enforce_quota and (
        quota_before["tokens_remaining"] <= 0 or quota_before["messages_remaining"] <= 0
    ):
        reason = (
            f"Daily {limits['tier_label']} AI token limit reached "
            f"({quota_before['tokens_used']:,} / {quota_before['tokens_limit']:,} tokens used today)."
            if quota_before["tokens_remaining"] <= 0
            else f"Daily {limits['tier_label']} AI message limit reached "
            f"({quota_before['messages_used']} / {quota_before['messages_limit']} messages used today)."
        )
        upgrade_hint = (
            f" Upgrade to CAP Pro (₹199) to unlock {DAILY_QUOTAS['pro']['tokens']:,} tokens/day "
            f"(25× larger budget) & {DAILY_QUOTAS['pro']['messages']} daily messages, or wait until 00:00 IST reset."
            if tier == "free"
            else " Your daily quota resets automatically at 00:00 IST."
        )
        return JSONResponse(
            status_code=429,
            content={
                "detail": reason + upgrade_hint,
                "code": "ai_token_limit_reached",
                "tier": tier,
                "is_pro": tier in ("pro", "vip"),
                "upgrade_recommended": tier == "free",
                "quota": quota_before,
            },
        )

    effective_history = req.history[-int(limits["max_history_turns"]) :]

    index = _load_index(db)
    low = raw_msg.lower()

    # Resolve saved profile defaults from context
    ctx_cat = (req.context.saved_category if req.context and req.context.saved_category else "GOPENS")
    requested_cat = _extract_mh_category(raw_msg, default=ctx_cat)
    pct, rnk = _extract_score(raw_msg)
    cities, localities = _extract_cities_and_localities(raw_msg, index)
    branch_slug, branch_kws = _extract_branch_query(raw_msg)
    all_branch_slugs = _extract_all_branch_slugs(raw_msg)

    mh_codes = _extract_mh_colleges(raw_msg, index, max_hits=4)
    india_hits = _extract_india_institutes(raw_msg, index, max_hits=4)
    rec_hits = _extract_recruiters(raw_msg, index)

    # Multi-turn pronoun / page-context resolution ("what about its fees?", "location here?", "compare them")
    pronoun_followup = bool(
        re.search(
            r"\b(it|its|this college|that college|here|this institute|this campus|their|them|fees\??|package\??|packages\??|location\??|cutoff\??|cutoffs\??|seats\??|intake\??|recruiters\??|website\??|map\??)\b",
            low,
        )
    )
    if not mh_codes and not india_hits and pronoun_followup:
        # 1. Check current college page context first
        if req.context and req.context.college_code:
            cc = "6006" if req.context.college_code == "16006" else req.context.college_code
            if cc in index["mh_colleges"]:
                mh_codes = [cc]
        # 2. Otherwise inspect recent history (newest first, bounded by tier history window)
        if not mh_codes and not india_hits and effective_history:
            for h in reversed(effective_history):
                hc = _extract_mh_colleges(h.content, index, max_hits=2)
                if hc:
                    mh_codes = hc
                    break
                hi = _extract_india_institutes(h.content, index, max_hits=2)
                if hi:
                    india_hits = hi
                    break

    # Multi-turn student score/category memory ("What about Mumbai?", "Can I get VJTI?", "Should I freeze or float?")
    score_followup_trigger = (
        (
            not mh_codes
            and not india_hits
            and bool(
                re.search(
                    r"\b(what about|how about|and in|and for|instead|can i get|my chances|chances|predict|eligible|my score|spot\s*round|acap|ils|freeze|float|betterment)\b",
                    low,
                )
            )
        )
        or (
            bool(mh_codes)
            and bool(
                re.search(
                    r"\b(can i get|will i get|my chances|my score|am i eligible|should i freeze|should i float|freeze\s*(?:or|vs\.?|versus)\s*float|allotted)\b",
                    low,
                )
            )
        )
    )
    if pct is None and rnk is None and score_followup_trigger:
        for h in reversed(effective_history):
            if h.role != "user":
                continue
            h_pct, h_rnk = _extract_score(h.content)
            if h_pct is not None or h_rnk is not None:
                pct, rnk = h_pct, h_rnk
                if requested_cat == ctx_cat:
                    requested_cat = _extract_mh_category(h.content, default=requested_cat)
                if not branch_slug and not branch_kws:
                    b_s, b_k = _extract_branch_query(h.content)
                    if b_s or b_k:
                        branch_slug, branch_kws = b_s, b_k
                break
        if pct is None and rnk is None and req.context and req.context.saved_score:
            if (req.context.saved_input_type or "").lower() == "rank":
                rnk = int(round(req.context.saved_score))
            else:
                pct = float(req.context.saved_score)

    # Intent routing priority
    intent = "general"
    reply = ""
    cards: List[Dict[str, Any]] = []
    nav_links: List[Dict[str, str]] = []
    follow_ups: List[str] = []

    is_greeting = bool(
        re.match(r"^(hi|hello|hey|hii|namaste|good morning|good evening|good afternoon|yo|help|start)[\s!?.]*$", low)
    )
    is_compare = bool(re.search(r"\b(vs|versus|compare|comparison|better than|or)\b", low))
    is_freeze_float_live = bool(
        re.search(
            r"\b(freeze\s*(?:or|vs\.?|versus)\s*float|should\s+i\s+(?:freeze|float)|got\s+allotted|allotted)\b",
            low,
        )
    ) and (pct is not None or rnk is not None or bool(mh_codes))
    is_josaa_query = bool(
        re.search(r"\b(josaa|csab|jee\s*main|jee\s*adv|jee\s*advanced|\biit\b|\biits\b|\bnit\b|\bnits\b|\biiit\b|\biiits\b|\bgfti\b|\bgftis\b)\b", low)
    )
    is_nirf_query = bool(re.search(r"\bnirf\b", low)) and not mh_codes and not india_hits
    is_convert_query = (pct is not None or rnk is not None) and bool(
        re.search(r"\b(convert|equivalent|what\s+rank|what\s+percentile|my\s+rank|rank\s+for|percentile\s+for|crl\s+for)\b", low)
    ) and not re.search(r"\b(college|colleges|get|predict|suggest|nit|iit|iiit|pune|mumbai|cs|cse|branch)\b", low)
    is_predict_query = (pct is not None or rnk is not None) and (
        bool(re.search(r"\b(predict|college|colleges|get|suggest|eligible|chance|chances|seat|seats|can i|which|list|best|top|option|nit|iit|iiit)\b", low))
        or bool(cities)
        or bool(branch_slug)
        or not mh_codes
    )
    is_spot_query = bool(re.search(r"\b(acap|spot\s*round|vacant\s*seats?|vacancy|vacancies|ils\s*seats?)\b", low)) and not mh_codes
    is_syllabus_query = bool(re.search(r"\b(syllabus|semester|semesters|curriculum|subjects|gate\s*paper|branch\s*comparison|all\s*branches|engineering\s*branches)\b", low)) or (
        len(all_branch_slugs) >= 2 and is_compare and not mh_codes and not india_hits
    )
    is_state_portal_query = bool(
        re.search(r"\b(state\s*portal|28\s*states|kcet|comedk|jac\s*delhi|tnea|wbjee|eapcet|uptac|acpc|keam|reap|hstes|ojee|karnataka|tamil\s*nadu|west\s*bengal|telangana|andhra|gujarat|kerala|rajasthan|madhya\s*pradesh|uttar\s*pradesh|haryana|odisha|bihar|jharkhand|chandigarh|punjab)\b", low)
    ) and not india_hits and not is_nirf_query
    is_pricing_about_query = bool(
        re.search(r"\b(pricing|price|pro\s*pass|vip\s*pass|upgrade|gpay|razorpay|subscription|who\s*made|who\s*built|creator|arsh|whatsapp|contact|about\s*(cap\s*compass|this\s*website|this\s*platform)|features|what\s*can\s*you\s*do|all\s*tools)\b", low)
    ) and not mh_codes and not india_hits
    is_guide_query = bool(
        re.search(r"\b(document|documents|checklist|freeze|betterment|not\s*freeze|cap\s*round|cap\s*process|scholarship|mahadbt|fee\s*waiver|girls\s*waiver|choice\s*code\s*suffix|category\s*code|what\s*(is|does)\s*(gopens|gopenh|gopeno|lopens|tfws|ews|mi|sebc))\b", low)
    ) and not mh_codes and not india_hits

    # Dispatch cleanly
    if is_greeting:
        intent = "greeting"
        reply, cards, nav_links, follow_ups = _handle_platform_pricing_about("about features", index)
        reply = (
            "Hello! I'm the **CAP Compass AI Counsellor** — connected live to **every single college, package, fee, GPS location, 2023–2026 cutoff, 2026–27 seat matrix, JoSAA/NIRF record, and 8-semester syllabus** on this website.\n\n"
            + reply
        )
    elif is_freeze_float_live:
        intent = "freeze_vs_float"
        reply, cards, nav_links, follow_ups = _handle_freeze_vs_float(
            pct,
            rnk,
            requested_cat,
            raw_msg,
            mh_codes[0] if mh_codes else None,
            cities,
            branch_kws,
            db,
            index,
        )
    elif is_compare and mh_codes and india_hits:
        intent = "cross_board_compare"
        reply, cards, nav_links, follow_ups = _format_cross_board_comparison(
            mh_codes, india_hits, raw_msg, requested_cat, db, index
        )
    elif rec_hits and not mh_codes and not india_hits and pct is None and rnk is None:
        intent = "recruiter_search"
        reply, cards, nav_links, follow_ups = _handle_recruiter_search(rec_hits, cities, db, index)
    elif is_spot_query and (pct is not None or rnk is not None):
        intent = "acap_ils_sniper"
        reply, cards, nav_links, follow_ups = _handle_acap_ils_sniper_chat(
            pct, rnk, requested_cat, raw_msg, cities, branch_kws, db, index
        )
    elif india_hits and not (is_predict_query and (pct is not None or rnk is not None)) and (is_josaa_query or not mh_codes):
        intent = "josaa_institute_detail"
        reply, cards, nav_links, follow_ups = _handle_india_institute_lookup(india_hits, raw_msg, index)
    elif len(mh_codes) >= 2 and is_compare:
        intent = "college_compare"
        reply, cards, nav_links, follow_ups = _format_mh_comparison(mh_codes, db, index, requested_cat)
    elif len(mh_codes) == 1 and (pct is not None or rnk is not None):
        intent = "college_chance"
        b = _build_mh_college_bundle(mh_codes[0], db, index, requested_cat)
        if b:
            scale = get_rank_scale(db)
            stu_pct = pct if pct is not None else scale.rank_to_pct(scale.latest_year, rnk)
            stu_rnk = rnk if rnk is not None else int(round(scale.pct_to_rank(scale.latest_year, pct)))
            base_reply, cards, nav_links, follow_ups = _format_mh_college_response(
                b, raw_msg, requested_cat, branch_slug, branch_kws
            )
            # Prepend personalized branch-by-branch eligibility verdict for this specific college
            verdict_lines = [
                f"### Your Admission Chances at {b['college_name']} (`DTE {b['college_code']}`)",
                f"**Your Score:** **{stu_pct:.2f}%ile** (Est. 2026 State Merit Rank **#{stu_rnk:,}**) • **Category:** `{requested_cat}`",
                "",
                "| Branch | Latest Cutoff (`" + requested_cat + "` / Fallback) | Margin | Chance Verdict |",
                "| :--- | :---: | :---: | :---: |",
            ]
            cuts = b["branch_cutoffs"]
            if branch_kws or branch_slug:
                filt = [
                    c for c in cuts
                    if any(kw.lower() in c["branch"].lower() for kw in branch_kws)
                    or (branch_slug and match_branch_slug(c["branch"]) == branch_slug)
                ]
                if filt:
                    # Show requested branch first, then other branches for backup context
                    cuts = filt + [c for c in cuts if c not in filt][:5]
            for c in cuts[:10]:
                diff = round(stu_pct - c["percentile"], 2)
                if diff >= 0.0:
                    verdict = "Safe / Within Range"
                elif diff >= -0.6:
                    verdict = "Borderline / Target"
                elif diff >= -2.0:
                    verdict = "Ambitious / Betterment"
                else:
                    verdict = "Reach (Below Cutoff)"
                sign = "+" if diff >= 0 else ""
                verdict_lines.append(
                    f"| {c['branch']} | **{c['percentile']:.2f}%** (`{c['category']}`) | `{sign}{diff:.2f}%` | **{verdict}** |"
                )
            verdict_lines.append("")
            reply = "\n".join(verdict_lines) + "\n" + base_reply
            follow_ups = [
                f"What other colleges can I get at {stu_pct:.1f} percentile {requested_cat} in {b['city']}?",
                f"Compare {b['college_code']} with top colleges in {b['city']}",
                "Check Betterment R1 to R4 cutoff drops",
            ]
    elif mh_codes and not (is_predict_query and (pct is not None or rnk is not None)):
        intent = "college_detail"
        if len(mh_codes) >= 2:
            reply, cards, nav_links, follow_ups = _format_mh_comparison(mh_codes, db, index, requested_cat)
        else:
            b = _build_mh_college_bundle(mh_codes[0], db, index, requested_cat)
            if b:
                reply, cards, nav_links, follow_ups = _format_mh_college_response(
                    b, raw_msg, requested_cat, branch_slug, branch_kws
                )
    elif india_hits and not (is_predict_query and (pct is not None or rnk is not None)):
        intent = "josaa_institute_detail"
        reply, cards, nav_links, follow_ups = _handle_india_institute_lookup(india_hits, raw_msg, index)
    elif is_convert_query:
        intent = "rank_convert"
        reply, cards, nav_links, follow_ups = _handle_rank_conversion(pct, rnk, raw_msg, db)
    elif is_predict_query and is_josaa_query:
        intent = "josaa_predict"
        reply, cards, nav_links, follow_ups = _handle_josaa_prediction(raw_msg, pct, rnk, index)
    elif is_predict_query:
        intent = "mhtcet_predict"
        reply, cards, nav_links, follow_ups = _handle_mhtcet_prediction(
            pct, rnk, requested_cat, cities, branch_kws, db, index
        )
    elif is_nirf_query:
        intent = "nirf_ranking"
        reply, cards, nav_links, follow_ups = _handle_nirf_rankings(raw_msg, index)
    elif is_spot_query:
        intent = "spot_vacancies"
        reply, cards, nav_links, follow_ups = _handle_leaderboard("spot_vacancies", cities, localities, raw_msg, db, index)
    elif is_syllabus_query:
        intent = "branch_syllabus"
        reply, cards, nav_links, follow_ups = _handle_branch_syllabus(all_branch_slugs or ([branch_slug] if branch_slug else []), raw_msg)
    elif is_state_portal_query:
        intent = "state_portals"
        reply, cards, nav_links, follow_ups = _handle_state_portals(raw_msg)
    elif is_guide_query:
        intent = "cap_guide"
        reply, cards, nav_links, follow_ups = _handle_cap_guide_or_scholarships(raw_msg)
    elif is_pricing_about_query:
        intent = "pricing_platform"
        reply, cards, nav_links, follow_ups = _handle_platform_pricing_about(raw_msg, index)
    elif re.search(r"\b(roi|payback|return on investment|value for money)\b", low):
        intent = "best_roi"
        reply, cards, nav_links, follow_ups = _handle_leaderboard("roi", cities, localities, raw_msg, db, index)
    elif re.search(r"\b(lowest\s*fee|low\s*fee|cheap|affordable|budget)\b", low):
        intent = "low_fees"
        reply, cards, nav_links, follow_ups = _handle_leaderboard("low_fees", cities, localities, raw_msg, db, index)
    elif re.search(r"\b(highest\s*package|best\s*package|best\s*placement|top\s*placement|packages?|placements?|salary)\b", low):
        intent = "top_packages"
        reply, cards, nav_links, follow_ups = _handle_leaderboard("packages", cities, localities, raw_msg, db, index)
    elif re.search(r"\b(women|women's|womens|girls|ladies)\s*(?:only)?\s*(?:engineering\s+)?(college|colleges|campus|campuses|institutes?)\b", low):
        intent = "womens_colleges"
        reply, cards, nav_links, follow_ups = _handle_leaderboard("womens", cities, localities, raw_msg, db, index)
    elif re.search(r"\b(minority|gujarati|sindhi|christian|hindi|jain|tamil|malayalam)\b", low):
        intent = "minority_colleges"
        reply, cards, nav_links, follow_ups = _handle_leaderboard("minority", cities, localities, raw_msg, db, index)
    elif re.search(r"\b(govt|government)\s*(?:aided|autonomous)?\s*(?:engineering\s+)?(college|colleges|institutes?)\b", low):
        intent = "govt_colleges"
        reply, cards, nav_links, follow_ups = _handle_leaderboard("govt", cities, localities, raw_msg, db, index)
    elif cities or localities:
        intent = "city_colleges"
        reply, cards, nav_links, follow_ups = _handle_leaderboard("city_colleges", cities, localities, raw_msg, db, index)
    elif branch_slug:
        intent = "branch_syllabus"
        reply, cards, nav_links, follow_ups = _handle_branch_syllabus([branch_slug], raw_msg)
    elif is_josaa_query:
        intent = "nirf_ranking"
        reply, cards, nav_links, follow_ups = _handle_nirf_rankings(raw_msg, index)
    else:
        # Broad keyword search across Maharashtra colleges, JoSAA institutes & branches
        intent = "general_search"
        q_norm = _norm_text(raw_msg)
        q_tokens = [t for t in q_norm.split() if len(t) >= 3 and t not in _STOP_WORDS]
        matched_mh = []
        if q_tokens:
            for code, meta in index["mh_colleges"].items():
                score = sum(1 for t in q_tokens if t in meta["norm_name"] or t in meta["city"].lower())
                if score > 0:
                    matched_mh.append((score, 1 if code in VERIFIED_COLLEGE_INSIGHTS else 0, code))
            matched_mh.sort(key=lambda x: (-x[0], -x[1]))

        if matched_mh:
            b = _build_mh_college_bundle(matched_mh[0][2], db, index, requested_cat)
            if b:
                reply, cards, nav_links, follow_ups = _format_mh_college_response(
                    b, raw_msg, requested_cat, branch_slug, branch_kws
                )
        if not reply:
            reply, cards, nav_links, follow_ups = _handle_platform_pricing_about("about", index)
            reply = (
                f"I searched across all **{len(index['mh_colleges'])} Maharashtra colleges**, **{len(index['josaa_insts'])} JoSAA institutes**, **100 NIRF rankings**, and **25 engineering branches** for *\"{raw_msg}\"*. "
                "Try mentioning a specific college name/code (e.g. `COEP`, `VJTI`, `SPIT`, `PICT`, `IIT Bombay`, `VNIT`), city (`Pune`, `Mumbai`, `Nagpur`), percentile/rank (e.g. `97.5 percentile OBC Pune CS`), or topic (`packages`, `ROI`, `syllabus`, `scholarships`, `documents`).\n\n"
                + reply
            )

    # Optional external LLM synthesis strictly grounded in our live retrieved reply
    mode = "local_rag"
    hist_chars = sum(len(h.content) for h in effective_history)
    prompt_tokens = max(45, (len(raw_msg) + hist_chars) // 4 + 75)
    completion_tokens = max(
        80,
        min(int(limits["max_output_tokens"]), len(reply) // 4 + 40),
    )
    if _detect_llm_provider() is not None and intent not in ("greeting",):
        llm_res = _synthesize_with_llm(
            raw_msg,
            reply,
            [{"role": h.role, "content": h.content} for h in effective_history],
            max_output_tokens=int(limits["max_output_tokens"]),
        )
        if llm_res:
            reply, prompt_tokens, completion_tokens = llm_res
            mode = "hybrid_llm"

    quota_after = _record_usage(actor_key, tier, prompt_tokens, completion_tokens, app_db)
    latency_ms = max(1, int(round((time.perf_counter() - t0) * 1000)))

    sources: List[str] = []
    if intent in (
        "college_detail",
        "college_compare",
        "college_chance",
        "mhtcet_predict",
        "freeze_vs_float",
        "acap_ils_sniper",
        "cross_board_compare",
        "best_roi",
        "low_fees",
        "top_packages",
        "womens_colleges",
        "minority_colleges",
        "govt_colleges",
        "city_colleges",
        "rank_convert",
    ):
        sources.append("State CET Cell CAP Cutoffs (2023–2026 • 198,336 records)")
    if intent in (
        "college_detail",
        "college_compare",
        "college_chance",
        "spot_vacancies",
        "acap_ils_sniper",
        "freeze_vs_float",
    ):
        sources.append("A.Y. 2026–27 Official Seat Matrix & ACAP Vacancy PDF")
    if intent in (
        "college_detail",
        "college_compare",
        "college_chance",
        "recruiter_search",
        "best_roi",
        "low_fees",
        "top_packages",
        "acap_ils_sniper",
        "cross_board_compare",
    ):
        sources.append("MoE NIRF 2025 & FRA Verified Fee/Placement Filings")
    if intent in ("josaa_institute_detail", "josaa_predict", "nirf_ranking", "cross_board_compare"):
        sources.append("JoSAA / CSAB Official Cutoffs (67,442 records • 130 institutes)")
    if intent == "branch_syllabus":
        sources.append("AICTE / SPPU / MU / DBATU 8-Semester Curriculum Catalog")
    if intent in ("cap_guide", "acap_ils_sniper", "cross_board_compare"):
        sources.append("MahaDBT & Maharashtra Higher/Technical Education GRs")
    if intent == "state_portals":
        sources.append("Official 28 States/UTs Engineering Counselling Directory")
    if not sources:
        sources.append("CAP Compass Verified Live Admission Knowledge Base")

    return {
        "reply": reply,
        "mode": mode,
        "intent": intent,
        "tier": tier,
        "is_pro": tier in ("pro", "vip"),
        "cards": cards,
        "links": nav_links,
        "follow_ups": follow_ups[:4],
        "sources": sources,
        "latency_ms": latency_ms,
        "confidence": "hybrid_llm" if mode == "hybrid_llm" else "verified_rag",
        "quota": quota_after,
    }
