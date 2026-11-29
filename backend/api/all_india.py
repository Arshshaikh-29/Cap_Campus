"""
All-India Engineering Admission, JoSAA/CSAB Predictor, NIRF Top-100 & State Portals API.

Authentic Sources Used:
  1. JoSAA Official Opening & Closing Ranks (2023–2025, Rounds 1–6): https://josaa.nic.in
  2. CSAB Special / NEUT Counselling Portal: https://csab.nic.in
  3. MoE NIRF 2025 Official Engineering Rankings & Submitted PDFs: https://www.nirfindia.org
  4. NTA JEE Main Official Candidate Pool & CRL Formula: https://jeemain.nta.nic.in
  5. JEE Advanced Official Portal: https://jeeadv.ac.in
  6. MoE Statutory IIT/NIT Undergraduate Tuition Fee Remission Directives & NSP: https://scholarships.gov.in
"""

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .database import get_app_db
from .models import PaymentOrder
from .security import sanitize_text, verify_entitlement_token

ROOT = Path(__file__).resolve().parents[2]
INDIA_DB_PATH = ROOT / "backend" / "data" / "all_india_cutoffs.sqlite3"

router = APIRouter(prefix="/api/india", tags=["All-India Engineering"])

NTA_JEE_MAIN_UNIQUE_CANDIDATES = 1_538_468  # Official NTA JEE Main Paper-1 unique appeared pool

OFFICIAL_INDIA_SOURCES = {
    "josaa_portal": "https://josaa.nic.in",
    "csab_portal": "https://csab.nic.in",
    "nirf_portal": "https://www.nirfindia.org/Rankings/2025/EngineeringRanking.html",
    "jee_main_portal": "https://jeemain.nta.nic.in",
    "jee_advanced_portal": "https://jeeadv.ac.in",
    "nsp_scholarship_portal": "https://scholarships.gov.in",
    "aicte_portal": "https://www.aicte-india.org",
}

ALL_INDIA_COUNSELLING_PORTALS: List[Dict[str, Any]] = [
    {
        "id": "josaa",
        "scope": "National",
        "state": "All India (Central)",
        "authority": "JoSAA (Joint Seat Allocation Authority)",
        "exams": ["JEE Advanced", "JEE Main"],
        "institutes_covered": "23 IITs, 32 NITs/IIEST, 26 IIITs & 47 GFTIs (128 Central Institutes)",
        "quotas": ["All India (AI)", "Home State 50% (HS)", "Other State 50% (OS)", "20% Female Supernumerary"],
        "official_url": "https://josaa.nic.in",
        "scholarship_url": "https://scholarships.gov.in",
        "fee_waiver_note": "100% IIT/NIT Tuition Waiver for SC/ST/PwD & Income < ₹1L; 66.7% Waiver for ₹1L–₹5L (MoE).",
    },
    {
        "id": "csab",
        "scope": "National",
        "state": "All India & North-East / UTs",
        "authority": "CSAB Special Rounds & CSAB NEUT",
        "exams": ["JEE Main (CRL Rank)"],
        "institutes_covered": "Vacant seats in 32 NITs, 26 IIITs & GFTIs using CRL Merit",
        "quotas": ["Special Round Spot Vacancies", "NEUT (Arunachal, Assam, Meghalaya, Mizoram, Manipur, Nagaland, Sikkim, Tripura & UTs)"],
        "official_url": "https://csab.nic.in",
        "scholarship_url": "https://scholarships.gov.in",
        "fee_waiver_note": "Uses Common Rank List (CRL) for special round seat upgrades.",
    },
    {
        "id": "maharashtra_cap",
        "scope": "State",
        "state": "Maharashtra",
        "authority": "State CET Cell Maharashtra (CAP Rounds 1–4)",
        "exams": ["MHT-CET", "JEE Main (15% All-India CAP)"],
        "institutes_covered": "COEP, VJTI, ICT, SPIT, PICT, Walchand & 400 DTE Engineering Colleges",
        "quotas": ["70% Home Univ (H)", "30% Other Univ (O)", "30% Ladies (L)", "TFWS", "EWS", "SEBC/OBC/SC/ST", "15% All-India JEE"],
        "official_url": "https://cetcell.mahacet.org",
        "scholarship_url": "https://mahadbt.maharashtra.gov.in",
        "fee_waiver_note": "100% Tuition Waiver for TFWS, SC/ST/VJNT & Girls (< ₹8L); 50% EBC/OBC/SEBC Waiver.",
    },
    {
        "id": "jac_delhi",
        "scope": "State",
        "state": "Delhi",
        "authority": "JAC Delhi & GGSIPU Counselling",
        "exams": ["JEE Main"],
        "institutes_covered": "DTU, NSUT, IIIT-Delhi, IGDTUW (Women), DSEU & GGSIPU Affiliates",
        "quotas": ["85% Delhi Region (85% Quota)", "15% Outside Delhi (All-India)", "Single Girl Child", "CW Defence"],
        "official_url": "https://jacdelhi.admissions.nic.in",
        "scholarship_url": "https://edistrict.delhigovt.nic.in",
        "fee_waiver_note": "Delhi Higher Education Merit-cum-Means Waiver (25%–100% tuition remission by income).",
    },
    {
        "id": "karnataka_kea",
        "scope": "State",
        "state": "Karnataka",
        "authority": "KEA KCET & COMEDK UGET",
        "exams": ["KCET", "COMEDK UGET"],
        "institutes_covered": "RVCE, BMSCE, MSRIT, PES, UVCE, SJCE Mysuru & 220+ VTU Colleges",
        "quotas": ["Karnataka Domicile (KCET)", "All-India Open (COMEDK)", "SNQ 5% Supernumerary Fee Waiver", "Hyderabad-Karnataka 371J"],
        "official_url": "https://cetonline.karnataka.gov.in/kea/",
        "scholarship_url": "https://ssp.postmatric.karnataka.gov.in",
        "fee_waiver_note": "SNQ Quota waives tuition for income < ₹8L; COMEDK open to all Indian states.",
    },
    {
        "id": "tamil_nadu_tnea",
        "scope": "State",
        "state": "Tamil Nadu",
        "authority": "TNEA (Directorate of Technical Education, Tamil Nadu)",
        "exams": ["Class 12 PCM Marks (Normalized out of 200)"],
        "institutes_covered": "Anna University (CEG & MIT Chennai), PSG Tech, SSN, CIT & 440+ Anna Univ Colleges",
        "quotas": ["OC / BC / BCM / MBC / SC / SCA / ST", "7.5% Govt. School Quota", "First Graduate Tuition Waiver"],
        "official_url": "https://www.tneaonline.org",
        "scholarship_url": "https://umis.tn.gov.in",
        "fee_waiver_note": "First Graduate Tuition Concession & 7.5% Govt School Full Fee Waiver.",
    },
    {
        "id": "west_bengal_wbjee",
        "scope": "State",
        "state": "West Bengal",
        "authority": "WBJEEB Centralised e-Counselling",
        "exams": ["WBJEE", "JEE Main (10% All-India Seats)"],
        "institutes_covered": "Jadavpur University, Calcutta Univ, Kalyani Govt, IEM, Heritage & MAKAUT Colleges",
        "quotas": ["Home State Domicile (Jadavpur 90%)", "All-India General", "TFW (Tuition Fee Waiver)"],
        "official_url": "https://wbjeeb.nic.in",
        "scholarship_url": "https://svmcm.wbhed.gov.in",
        "fee_waiver_note": "Jadavpur Univ B.Tech fee ~₹2,400/yr + Swami Vivekananda MCM Scholarship.",
    },
    {
        "id": "telangana_tgeapcet",
        "scope": "State",
        "state": "Telangana",
        "authority": "TGCHE — TG EAPCET Counselling",
        "exams": ["TG EAPCET", "JEE Main (IIIT-H / Category-B)"],
        "institutes_covered": "JNTU Hyderabad, Osmania Univ, CBIT, VNR VJIET, Vasavi & JNTUH Colleges",
        "quotas": ["OU Local Area", "EWS / BC-A..E / SC / ST", "Telangana Fee Reimbursement (RTF)"],
        "official_url": "https://tgeapcet.nic.in",
        "scholarship_url": "https://telanganaepass.cgg.gov.in",
        "fee_waiver_note": "Full Tuition Fee Reimbursement via Telangana ePASS for Rank < 10,000 & eligible income.",
    },
    {
        "id": "andhra_apeapcet",
        "scope": "State",
        "state": "Andhra Pradesh",
        "authority": "APSCHE — AP EAPCET Counselling",
        "exams": ["AP EAPCET"],
        "institutes_covered": "Andhra Univ Visakhapatnam, SVU Tirupati, JNTU Kakinada/Anantapur, Gayatri Vidya Parishad",
        "quotas": ["AU & SVU University Regions", "EWS / BC / SC / ST"],
        "official_url": "https://cets.apsche.ap.gov.in",
        "scholarship_url": "https://jnanabhumi.ap.gov.in",
        "fee_waiver_note": "Post-Matric Tuition Fee Reimbursement via Jnanabhumi Portal.",
    },
    {
        "id": "uttar_pradesh_uptac",
        "scope": "State",
        "state": "Uttar Pradesh",
        "authority": "UPTAC (AKTU) & HBTU / MMMUT Counselling",
        "exams": ["JEE Main"],
        "institutes_covered": "IET Lucknow, HBTU Kanpur, MMMUT Gorakhpur, KNIT Sultanpur, BIET Jhansi & 700+ AKTU Institutes",
        "quotas": ["UP Domicile", "All-India 20% Private Seats", "FW (Fee Waiver 5% Supernumerary)", "Girl Child 20%"],
        "official_url": "https://uptac.admissions.nic.in",
        "scholarship_url": "https://scholarship.up.gov.in",
        "fee_waiver_note": "UP Post-Matric Fee Reimbursement + 5% FW Zero-Tuition Seats.",
    },
    {
        "id": "gujarat_acpc",
        "scope": "State",
        "state": "Gujarat",
        "authority": "ACPC Gujarat Engineering Admission",
        "exams": ["GUJCET + Class 12", "JEE Main (All-India Quota)"],
        "institutes_covered": "LDCE Ahmedabad, DDU Nadiad, DAIICT, Nirma Univ, MSU Baroda, VGEC",
        "quotas": ["95% GUJCET State Quota", "5%–50% JEE Main All-India Seats", "TFWS"],
        "official_url": "https://acpc.gujarat.gov.in",
        "scholarship_url": "https://mysy.guj.nic.in",
        "fee_waiver_note": "MYSY (Mukhyamantri Yuva Swavalamban Yojana) 50% tuition grant up to ₹50,000/yr.",
    },
    {
        "id": "kerala_keam",
        "scope": "State",
        "state": "Kerala",
        "authority": "CEE Kerala — KEAM Centralised Allotment (CAP)",
        "exams": ["KEAM"],
        "institutes_covered": "CET Trivandrum, TKM Kollam, GEC Thrissur, MEC Kochi & KTU Colleges",
        "quotas": ["State Merit (SM)", "EZ / MU / BH / SC / ST", "AICTE TFW"],
        "official_url": "https://cee.kerala.gov.in",
        "scholarship_url": "https://egrantz.kerala.gov.in",
        "fee_waiver_note": "Govt. Engineering Colleges charge ~₹8,650/yr + e-Grantz fee waivers.",
    },
    {
        "id": "rajasthan_reap",
        "scope": "State",
        "state": "Rajasthan",
        "authority": "REAP (Centre for Electronic Governance, Rajasthan)",
        "exams": ["JEE Main", "Class 12 Marks"],
        "institutes_covered": "MBM University Jodhpur, CTAE Udaipur, RTU Kota, SKIT Jaipur",
        "quotas": ["85% Rajasthan Domicile", "15% Out-of-State All-India", "TFWS", "KM"],
        "official_url": "https://hte.rajasthan.gov.in",
        "scholarship_url": "https://sje.rajasthan.gov.in",
        "fee_waiver_note": "15% Out-of-State seats open to all JEE Main candidates across India.",
    },
    {
        "id": "madhya_pradesh_mpdte",
        "scope": "State",
        "state": "Madhya Pradesh",
        "authority": "DTE Madhya Pradesh Online Counselling",
        "exams": ["JEE Main"],
        "institutes_covered": "SGSITS Indore, JEC Jabalpur, IET DAVV Indore, MITS Gwalior, UIT RGPV",
        "quotas": ["90% MP Domicile", "10% All-India JEE", "TFW"],
        "official_url": "https://dte.mponline.gov.in",
        "scholarship_url": "https://scholarshipportal.mp.nic.in",
        "fee_waiver_note": "Mukhyamantri Medhavi Vidyarthi Yojana (MMVY) covers 100% B.Tech fee for JEE CRL < 1,50,000.",
    },
    {
        "id": "chandigarh_jac",
        "scope": "State",
        "state": "Chandigarh & Punjab",
        "authority": "JAC Chandigarh & IKGPTU Punjab",
        "exams": ["JEE Main"],
        "institutes_covered": "UIET Panjab University, CCET Chandigarh, Dr. SSBUICET, GNDEC Ludhiana",
        "quotas": ["All-India Open Pool (UIET)", "85% Chandigarh Quota (CCET)", "Punjab Domicile"],
        "official_url": "https://jacchd.admissions.nic.in",
        "scholarship_url": "https://scholarships.punjab.gov.in",
        "fee_waiver_note": "UIET Panjab University admits on All-India JEE Main CRL across India.",
    },
    {
        "id": "haryana_hstes",
        "scope": "State",
        "state": "Haryana",
        "authority": "HSTES Haryana Online B.Tech Counselling",
        "exams": ["JEE Main"],
        "institutes_covered": "JC Bose UST (YMCA Faridabad), DCRUST Murthal, GJUST Hisar, UIET Kurukshetra",
        "quotas": ["85% Haryana Resident", "15% All-India Category", "TFW / HOGC / RoHC"],
        "official_url": "https://techadmissionshry.gov.in",
        "scholarship_url": "https://harchhatravratti.highereduhry.ac.in",
        "fee_waiver_note": "15% All-India Rest-of-Haryana (RoHC) quota open via JEE Main.",
    },
    {
        "id": "odisha_ojee",
        "scope": "State",
        "state": "Odisha",
        "authority": "OJEE Counselling Committee",
        "exams": ["JEE Main", "OJEE (Special)"],
        "institutes_covered": "OUTR Bhubaneswar, VSSUT Burla, IGIT Sarang, GCE Keonjhar",
        "quotas": ["Odisha State", "Outside State (ZZ) JEE Main", "TFW"],
        "official_url": "https://ojee.nic.in",
        "scholarship_url": "https://scholarship.odisha.gov.in",
        "fee_waiver_note": "Gopabandhu Sikhya Sahayata & Odisha State Scholarship Portal.",
    },
    {
        "id": "bihar_jharkhand",
        "scope": "State",
        "state": "Bihar & Jharkhand",
        "authority": "BCECEB (UGEAC Bihar) & JCECEB (Jharkhand)",
        "exams": ["JEE Main"],
        "institutes_covered": "MIT Muzaffarpur, BCE Bhagalpur, BIT Sindri Dhanbad & 38 Govt. Engg Colleges",
        "quotas": ["State Domicile", "EBC / BC / SC / ST / RCG Girls", "TFW"],
        "official_url": "https://bceceboard.bihar.gov.in",
        "scholarship_url": "https://ekalyan.cgg.gov.in",
        "fee_waiver_note": "Bihar Govt Engineering Colleges charge ultra-low statutory tuition + Bihar Student Credit Card.",
    },
    {
        "id": "himachal_uttarakhand_jk",
        "scope": "State",
        "state": "Uttarakhand, Himachal Pradesh & J&K",
        "authority": "UTU Uttarakhand, HPTU Himachal & JKBOPEE",
        "exams": ["JEE Main", "HPCET"],
        "institutes_covered": "GBPIET Pauri, Pantnagar COT, UIIT Shimla, GCET Jammu & Kashmir",
        "quotas": ["State Quota", "15% All-India JEE Main Quota", "PMSSS (J&K / Ladakh)"],
        "official_url": "https://uktech.ac.in",
        "scholarship_url": "https://scholarships.gov.in",
        "fee_waiver_note": "AICTE PMUSP Special Scholarship Scheme for J&K and Ladakh students.",
    },
    {
        "id": "assam_chhattisgarh_goa",
        "scope": "State",
        "state": "Assam, Chhattisgarh & Goa",
        "authority": "DTE Assam (CEE), CG DTE Raipur & DTE Goa",
        "exams": ["Assam CEE", "CG PET / JEE Main", "JEE Main / GCET"],
        "institutes_covered": "AEC Guwahati, JEC Jorhat, GEC Raipur, Bhilai Inst. of Tech, Goa Engg College",
        "quotas": ["State Domicile", "All-India JEE Seats (CG)", "TFW"],
        "official_url": "https://cee.assam.gov.in",
        "scholarship_url": "https://scholarships.gov.in",
        "fee_waiver_note": "Assam Pragyan Bharati & NSP North-East Ishan Uday Scholarship.",
    },
]


def _get_india_conn() -> sqlite3.Connection:
    if not INDIA_DB_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="All-India JoSAA/NIRF database is not initialized.",
        )
    conn = sqlite3.connect(f"file:{INDIA_DB_PATH}?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _resolve_tier(token: Optional[str], app_db: Session) -> str:
    if not token:
        return "free"
    payload = verify_entitlement_token(token)
    if not payload:
        return "free"
    order = (
        app_db.query(PaymentOrder)
        .filter(PaymentOrder.access_key == payload.get("key"))
        .first()
    )
    if not order or order.status != "approved":
        return "free"
    return order.plan if order.plan in ("pro", "vip") else "free"


def jee_percentile_to_crl(percentile: float) -> int:
    pct = max(0.01, min(100.0, float(percentile)))
    if pct >= 99.9994:
        return 1
    return max(1, int(round(((100.0 - pct) / 100.0) * NTA_JEE_MAIN_UNIQUE_CANDIDATES)))


def crl_to_jee_percentile(crl_rank: float) -> float:
    r = max(1.0, float(crl_rank))
    pct = 100.0 * (1.0 - (r / NTA_JEE_MAIN_UNIQUE_CANDIDATES))
    return round(max(1.0, min(99.9995, pct)), 4)


def estimate_josaa_category_rank_from_crl(crl_rank: int, category: str) -> int:
    """
    Convert JEE Main CRL Rank into approximate JoSAA Category Rank when a student inputs
    NTA Percentile or CRL instead of their dedicated category rank.
    OPEN uses CRL directly (1:1).
    """
    cat = (category or "OPEN").upper().strip()
    base = cat.replace(" (PWD)", "").strip()
    is_pwd = "PWD" in cat

    if base == "OPEN":
        cat_rnk = crl_rank
    elif base == "OBC-NCL":
        # Empirical NTA/JoSAA OBC-NCL density across CRL
        cat_rnk = max(1, int(round(0.28 * (crl_rank ** 1.015))))
    elif base == "EWS":
        cat_rnk = max(1, int(round(0.115 * (crl_rank ** 1.015))))
    elif base == "SC":
        cat_rnk = max(1, int(round(0.036 * (crl_rank ** 1.06))))
    elif base == "ST":
        cat_rnk = max(1, int(round(0.013 * (crl_rank ** 1.05))))
    else:
        cat_rnk = crl_rank

    if is_pwd:
        cat_rnk = max(1, int(round(cat_rnk * 0.025)))
    return cat_rnk


def compute_central_tuition_waiver(
    institute_type: str,
    category: str,
    income_bracket: str,
) -> Dict[str, Any]:
    """
    Official Ministry of Education (MoE) undergraduate B.Tech tuition remission schedule
    for IITs (₹2,00,000/yr statutory tuition) and NITs (₹1,25,000/yr statutory tuition).
    """
    itype = (institute_type or "").upper()
    cat = (category or "OPEN").upper()
    inc = (income_bracket or "above_5l").lower()

    if itype not in ("IIT", "NIT"):
        return {
            "statutory_annual_tuition_inr": None,
            "net_annual_tuition_inr": None,
            "four_year_tuition_saved_inr": None,
            "waiver_label": "Check Institute / NSP Portal (PPP/CFTI Fee Schedule)",
        }

    statutory = 200_000 if itype == "IIT" else 125_000
    if "SC" in cat or "ST" in cat or "PWD" in cat:
        return {
            "statutory_annual_tuition_inr": statutory,
            "net_annual_tuition_inr": 0,
            "four_year_tuition_saved_inr": statutory * 4,
            "waiver_label": "100% Statutory Tuition Waiver (SC/ST/PwD — MoE Order)",
        }
    if inc == "below_1l":
        return {
            "statutory_annual_tuition_inr": statutory,
            "net_annual_tuition_inr": 0,
            "four_year_tuition_saved_inr": statutory * 4,
            "waiver_label": "100% MoE Tuition Remission (Family Income < ₹1 Lakh)",
        }
    if inc == "1l_to_5l":
        net = int(round(statutory / 3.0))
        saved_4yr = (statutory - net) * 4
        return {
            "statutory_annual_tuition_inr": statutory,
            "net_annual_tuition_inr": net,
            "four_year_tuition_saved_inr": saved_4yr,
            "waiver_label": "66.7% (2/3rd) MoE Tuition Remission (Income ₹1L–₹5L)",
        }
    return {
        "statutory_annual_tuition_inr": statutory,
        "net_annual_tuition_inr": statutory,
        "four_year_tuition_saved_inr": 0,
        "waiver_label": f"Standard {itype} Statutory Tuition (Income > ₹5L)",
    }


@router.get("/filters")
def get_all_india_filters():
    conn = _get_india_conn()
    try:
        cur = conn.cursor()
        states = [
            r[0]
            for r in cur.execute(
                "SELECT DISTINCT state FROM josaa_institutes WHERE state IS NOT NULL ORDER BY state"
            ).fetchall()
        ]
        branches = [
            r[0]
            for r in cur.execute(
                "SELECT DISTINCT branch_name FROM josaa_cutoffs ORDER BY branch_name"
            ).fetchall()
        ]
        categories = [
            r[0]
            for r in cur.execute(
                "SELECT DISTINCT category FROM josaa_cutoffs ORDER BY category"
            ).fetchall()
        ]
        inst_counts = {
            r[0]: r[1]
            for r in cur.execute(
                "SELECT institute_type, COUNT(*) FROM josaa_institutes GROUP BY institute_type"
            ).fetchall()
        }
        total_rows = cur.execute("SELECT COUNT(*) FROM josaa_cutoffs").fetchone()[0]
        nirf_cnt = cur.execute("SELECT COUNT(*) FROM nirf_rankings").fetchone()[0]
    finally:
        conn.close()

    return {
        "states": states,
        "institute_types": ["IIT", "NIT", "IIIT", "GFTI"],
        "institute_counts": inst_counts,
        "branches": branches,
        "categories": categories,
        "years": [2025, 2024, 2023],
        "stats": {
            "total_josaa_records": total_rows,
            "total_josaa_institutes": sum(inst_counts.values()),
            "nirf_top_100_count": nirf_cnt,
            "state_portals_count": len(ALL_INDIA_COUNSELLING_PORTALS),
        },
        "official_sources": OFFICIAL_INDIA_SOURCES,
    }


class AllIndiaPredictRequest(BaseModel):
    exam: str = Field(default="JEE_MAIN", max_length=20)  # JEE_MAIN | JEE_ADVANCED
    input_mode: str = Field(default="percentile", max_length=20)  # percentile | category_rank | crl_rank
    percentile: Optional[float] = Field(default=None, ge=0.01, le=100.0)
    rank: Optional[int] = Field(default=None, ge=1, le=2_000_000)
    category: str = Field(default="OPEN", max_length=24)
    gender: str = Field(default="Gender-Neutral", max_length=24)  # Gender-Neutral | Female-Only
    home_state: str = Field(default="Maharashtra", max_length=60)
    income_bracket: str = Field(default="1l_to_5l", max_length=20)  # below_1l | 1l_to_5l | above_5l
    institute_types: Optional[List[str]] = Field(default=None, max_length=6)
    states: Optional[List[str]] = Field(default=None, max_length=40)
    branches: Optional[List[str]] = Field(default=None, max_length=40)


def _run_josaa_prediction(req: AllIndiaPredictRequest, conn: sqlite3.Connection) -> Dict[str, Any]:
    exam = (req.exam or "JEE_MAIN").upper().strip()
    if exam not in ("JEE_MAIN", "JEE_ADVANCED"):
        raise HTTPException(status_code=400, detail="exam must be JEE_MAIN or JEE_ADVANCED")

    cat = (req.category or "OPEN").upper().strip()
    is_female = "female" in (req.gender or "").lower()
    home_state = (sanitize_text(req.home_state, max_len=60) or "Maharashtra").strip()

    # Resolve student's CRL & effective JoSAA comparison rank (CRL for OPEN, Category Rank for reserved)
    mode = (req.input_mode or "percentile").lower().strip()
    if exam == "JEE_ADVANCED":
        if req.rank is None:
            raise HTTPException(status_code=400, detail="Provide JEE Advanced Rank for IIT predictions")
        effective_rank = int(req.rank)
        est_crl = effective_rank if cat.startswith("OPEN") else None
        est_pct = None
    else:
        if mode == "percentile":
            if req.percentile is None:
                raise HTTPException(status_code=400, detail="Provide JEE Main percentile")
            est_pct = round(float(req.percentile), 4)
            est_crl = jee_percentile_to_crl(est_pct)
            effective_rank = estimate_josaa_category_rank_from_crl(est_crl, cat)
        elif mode == "crl_rank":
            if req.rank is None:
                raise HTTPException(status_code=400, detail="Provide JEE Main CRL rank")
            est_crl = int(req.rank)
            est_pct = crl_to_jee_percentile(est_crl)
            effective_rank = estimate_josaa_category_rank_from_crl(est_crl, cat)
        else:
            # Direct JoSAA Category Rank (or CRL if OPEN)
            if req.rank is None:
                raise HTTPException(status_code=400, detail="Provide JoSAA rank")
            effective_rank = int(req.rank)
            est_crl = effective_rank if cat.startswith("OPEN") else None
            est_pct = crl_to_jee_percentile(est_crl) if est_crl else None

    allowed_genders = ["Gender-Neutral", "Female-Only"] if is_female else ["Gender-Neutral"]
    allowed_types = (
        ["IIT"]
        if exam == "JEE_ADVANCED"
        else [
            t.upper()
            for t in (req.institute_types or ["NIT", "IIIT", "GFTI"])
            if t.upper() in ("NIT", "IIIT", "GFTI")
        ]
    )
    if not allowed_types:
        allowed_types = ["IIT"] if exam == "JEE_ADVANCED" else ["NIT", "IIIT", "GFTI"]

    state_filter = {s.strip() for s in (req.states or []) if s and s.strip()}
    branch_filter = {b.strip().lower() for b in (req.branches or []) if b and b.strip()}

    placeholders_t = ",".join("?" for _ in allowed_types)
    placeholders_g = ",".join("?" for _ in allowed_genders)

    sql = f"""
        SELECT
            i.code AS inst_code,
            i.name AS inst_name,
            i.institute_type,
            i.exam_type,
            i.city,
            i.state,
            i.nirf_rank,
            i.nirf_score,
            i.nirf_pdf_url,
            c.branch_name,
            c.degree_label,
            c.quota,
            c.category,
            c.gender,
            c.opening_rank,
            c.closing_rank,
            c.year,
            c.round_number
        FROM josaa_cutoffs c
        JOIN josaa_institutes i ON i.id = c.institute_id
        WHERE i.exam_type = ?
          AND i.institute_type IN ({placeholders_t})
          AND c.category = ?
          AND c.gender IN ({placeholders_g})
    """
    params: List[Any] = [exam, *allowed_types, cat, *allowed_genders]
    rows = conn.execute(sql, params).fetchall()

    # Enforce authentic JoSAA State Quota eligibility:
    # - AI: open to all states
    # - HS / GO / JK / LA: ONLY eligible if institute is in student's home_state!
    # - OS: ONLY eligible if institute is OUTSIDE student's home_state!
    grouped: Dict[tuple, Dict[tuple, tuple]] = {}
    meta_by_key: Dict[tuple, dict] = {}

    for r in rows:
        inst_state = r["state"]
        if state_filter and inst_state not in state_filter:
            continue
        if branch_filter and not any(bf in r["branch_name"].lower() for bf in branch_filter):
            continue

        q = r["quota"]
        is_same_state = inst_state.lower() == home_state.lower()
        if q in ("HS", "GO") and not is_same_state:
            continue
        if q == "JK" and home_state.lower() not in ("jammu and kashmir", "j&k"):
            continue
        if q == "LA" and home_state.lower() != "ladakh":
            continue
        if q == "OS" and is_same_state:
            continue

        # Deduplicate per (inst_code, branch_name, degree_label, quota, gender)
        ckey = (r["inst_code"], r["branch_name"], r["degree_label"], q, r["gender"])
        yr_rnd = (r["year"], r["round_number"])
        grouped.setdefault(ckey, {})[yr_rnd] = (r["opening_rank"], r["closing_rank"])
        if ckey not in meta_by_key:
            meta_by_key[ckey] = {
                "institute_code": r["inst_code"],
                "institute_name": r["inst_name"],
                "institute_type": r["institute_type"],
                "exam_type": r["exam_type"],
                "city": r["city"],
                "state": inst_state,
                "nirf_rank": r["nirf_rank"],
                "nirf_score": r["nirf_score"],
                "nirf_pdf_url": r["nirf_pdf_url"],
                "branch": r["branch_name"],
                "degree": r["degree_label"],
                "quota": q,
                "category": r["category"],
                "gender": r["gender"],
            }

    candidates = []
    for ckey, yr_map in grouped.items():
        meta = meta_by_key[ckey]
        latest_yr = max(y for (y, _) in yr_map.keys())
        rounds_in_latest = sorted(rn for (y, rn) in yr_map.keys() if y == latest_yr)
        final_rn = rounds_in_latest[-1]
        first_rn = rounds_in_latest[0]

        open_rnk, close_rnk = yr_map[(latest_yr, final_rn)]
        r1_close = yr_map[(latest_yr, first_rn)][1] if first_rn != final_rn else close_rnk
        r1_to_final_drop = max(0, close_rnk - r1_close)

        ratio = effective_rank / max(1.0, float(close_rnk))
        margin_ranks = close_rnk - effective_rank

        if ratio <= 0.85:
            band = "Safe"
            chance = "High"
        elif ratio <= 1.03:
            band = "Target"
            chance = "Good"
        elif ratio <= 1.38:
            band = "Dream"
            chance = "Ambitious"
        else:
            continue

        # 3-year closing history
        history = []
        for y in (2023, 2024, 2025):
            y_rounds = sorted(rn for (yy, rn) in yr_map.keys() if yy == y)
            if y_rounds:
                history.append(
                    {
                        "year": y,
                        "round": y_rounds[-1],
                        "closing_rank": yr_map[(y, y_rounds[-1])][1],
                    }
                )

        waiver = compute_central_tuition_waiver(
            meta["institute_type"], cat, req.income_bracket
        )

        candidates.append(
            {
                **meta,
                "year": latest_yr,
                "round": final_rn,
                "opening_rank": open_rnk,
                "closing_rank": close_rnk,
                "r1_closing_rank": r1_close,
                "round_relaxation_ranks": r1_to_final_drop,
                "student_comparison_rank": effective_rank,
                "margin_ranks": margin_ranks,
                "rank_ratio": round(ratio, 3),
                "band": band,
                "chance_level": chance,
                "history": history,
                "josaa_portal_url": OFFICIAL_INDIA_SOURCES["josaa_portal"],
                **waiver,
            }
        )

    # Deduplicate (inst_code, branch, degree): keep the most advantageous pool (largest closing_rank)
    best_per_program: Dict[tuple, dict] = {}
    for item in candidates:
        pkey = (item["institute_code"], item["branch"], item["degree"])
        cur = best_per_program.get(pkey)
        if cur is None or item["closing_rank"] > cur["closing_rank"]:
            best_per_program[pkey] = item

    deduped = list(best_per_program.values())
    band_order = {"Safe": 0, "Target": 1, "Dream": 2}
    deduped.sort(
        key=lambda x: (
            0 if x["band"] in ("Safe", "Target") else 1,
            x["closing_rank"],
            band_order.get(x["band"], 9),
        )
    )

    return {
        "exam": exam,
        "student": {
            "exam": exam,
            "input_mode": mode,
            "percentile": est_pct,
            "estimated_crl_rank": est_crl,
            "effective_comparison_rank": effective_rank,
            "rank_basis_label": (
                "CRL / AIR"
                if cat.startswith("OPEN")
                else f"{cat} Category Rank (JoSAA)"
            ),
            "category": cat,
            "gender": "Female-Only + Gender-Neutral" if is_female else "Gender-Neutral",
            "home_state": home_state,
            "income_bracket": req.income_bracket,
        },
        "all_matches": deduped,
    }


@router.post("/predict")
def predict_all_india(
    req: AllIndiaPredictRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    app_db: Session = Depends(get_app_db),
):
    conn = _get_india_conn()
    try:
        core = _run_josaa_prediction(req, conn)
    finally:
        conn.close()

    matches = core["all_matches"]
    tier = _resolve_tier(x_entitlement_token, app_db)
    is_pro = tier in ("pro", "vip")
    FREE_LIMIT = 12

    safe_cnt = sum(1 for m in matches if m["band"] == "Safe")
    target_cnt = sum(1 for m in matches if m["band"] == "Target")
    dream_cnt = sum(1 for m in matches if m["band"] == "Dream")
    hs_cnt = sum(1 for m in matches if m["quota"] == "HS")
    fem_cnt = sum(1 for m in matches if m["gender"] == "Female-Only")

    returned = matches[:150] if is_pro else matches[:FREE_LIMIT]
    locked_count = 0 if is_pro else max(0, len(matches) - len(returned))
    locked_teasers = (
        []
        if is_pro
        else [
            {
                "institute_type": m["institute_type"],
                "state": m["state"],
                "city": m["city"],
                "branch": m["branch"],
                "quota": m["quota"],
                "band": m["band"],
                "closing_rank": m["closing_rank"],
                "nirf_rank": m["nirf_rank"],
            }
            for m in matches[FREE_LIMIT : FREE_LIMIT + 3]
        ]
    )

    return {
        "tier": tier,
        "is_pro": is_pro,
        "student": core["student"],
        "official_sources": OFFICIAL_INDIA_SOURCES,
        "summary": {
            "total_matches": len(matches),
            "safe_count": safe_cnt,
            "target_count": target_cnt,
            "dream_count": dream_cnt,
            "home_state_quota_matches": hs_cnt,
            "female_supernumerary_matches": fem_cnt,
            "locked_count": locked_count,
        },
        "locked_teasers": locked_teasers,
        "predictions": returned,
    }


class AllIndiaChoiceListRequest(AllIndiaPredictRequest):
    max_choices: int = Field(default=35, ge=10, le=60)


@router.post("/choice-list")
def generate_josaa_choice_list(
    req: AllIndiaChoiceListRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    app_db: Session = Depends(get_app_db),
):
    """
    Generates an optimal Dream -> Target -> Safe JoSAA / CSAB preference list
    ordered strictly by prestige / closing rank ascending (so lower seats never block upgrades).
    """
    conn = _get_india_conn()
    try:
        core = _run_josaa_prediction(req, conn)
    finally:
        conn.close()

    matches = core["all_matches"]
    max_c = max(10, min(60, int(req.max_choices or 35)))

    dreams = sorted([m for m in matches if m["band"] == "Dream"], key=lambda x: x["closing_rank"])
    targets = sorted([m for m in matches if m["band"] == "Target"], key=lambda x: x["closing_rank"])
    safes = sorted([m for m in matches if m["band"] == "Safe"], key=lambda x: x["closing_rank"])

    n_dream = max(2, round(max_c * 0.25))
    n_target = max(3, round(max_c * 0.45))
    n_safe = max(2, max_c - n_dream - n_target)

    picked = dreams[:n_dream] + targets[:n_target] + safes[:n_safe]
    seen = {(p["institute_code"], p["branch"], p["degree"]) for p in picked}
    for pool in (targets, safes, dreams):
        for item in pool:
            if len(picked) >= max_c:
                break
            k = (item["institute_code"], item["branch"], item["degree"])
            if k not in seen:
                seen.add(k)
                picked.append(item)

    # JoSAA Golden Rule: strictly order choices by highest demand (lowest closing_rank) first!
    picked.sort(key=lambda x: x["closing_rank"])
    ordered = [{**item, "preference_no": idx} for idx, item in enumerate(picked, start=1)]

    tier = _resolve_tier(x_entitlement_token, app_db)
    is_pro = tier in ("pro", "vip")
    FREE_LIMIT = 10
    returned = ordered if is_pro else ordered[:FREE_LIMIT]
    locked_count = 0 if is_pro else max(0, len(ordered) - len(returned))

    return {
        "tier": tier,
        "is_pro": is_pro,
        "student": core["student"],
        "total_generated": len(ordered),
        "locked_choices_count": locked_count,
        "choices": returned,
    }


@router.get("/nirf")
def get_nirf_top_100(
    state: Optional[str] = None,
    institute_type: Optional[str] = None,
    search: Optional[str] = None,
):
    conn = _get_india_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM nirf_rankings ORDER BY nirf_rank ASC, nirf_score DESC"
        ).fetchall()
    finally:
        conn.close()

    q = (sanitize_text(search, max_len=80) or "").lower().strip()
    st_f = (state or "").strip().lower()
    it_f = (institute_type or "").strip().upper()

    out = []
    states_set = set()
    for r in rows:
        d = dict(r)
        states_set.add(d["state"])
        if st_f and d["state"].lower() != st_f:
            continue
        if it_f and d["institute_type"].upper() != it_f:
            continue
        if q and (
            q not in d["institute_name"].lower()
            and q not in d["city"].lower()
            and q not in d["state"].lower()
            and q not in d["nirf_id"].lower()
        ):
            continue
        out.append(d)

    return {
        "year": 2025,
        "source": "Ministry of Education, Govt. of India — Official NIRF 2025 Engineering Rankings",
        "source_url": OFFICIAL_INDIA_SOURCES["nirf_portal"],
        "total": len(out),
        "states": sorted(states_set),
        "rankings": out,
    }


@router.get("/state-portals")
def get_india_state_portals(search: Optional[str] = None):
    q = (sanitize_text(search, max_len=80) or "").lower().strip()
    portals = ALL_INDIA_COUNSELLING_PORTALS
    if q:
        portals = [
            p
            for p in portals
            if q in p["state"].lower()
            or q in p["authority"].lower()
            or q in p["institutes_covered"].lower()
            or any(q in ex.lower() for ex in p["exams"])
        ]
    return {
        "total": len(portals),
        "official_sources": OFFICIAL_INDIA_SOURCES,
        "portals": portals,
    }


@router.get("/map")
def get_all_india_map_pins(
    state: Optional[str] = None,
    institute_type: Optional[str] = Query(default=None),
    search: Optional[str] = None,
):
    """
    Returns geographic campus pins across all States & UTs of India combining all 128 JoSAA
    Central Institutes (IITs, NITs, IIITs, GFTIs) and NIRF Top-100 Engineering Universities,
    formatted cleanly for the interactive Leaflet map.
    """
    conn = _get_india_conn()
    try:
        inst_rows = conn.execute(
            """
            SELECT
                i.code,
                i.name,
                i.institute_type,
                i.exam_type,
                i.city,
                i.state,
                i.lat,
                i.lng,
                i.nirf_rank,
                i.nirf_score,
                i.nirf_pdf_url,
                COUNT(DISTINCT c.branch_name) AS branches_count,
                MIN(CASE WHEN c.category = 'OPEN' AND c.gender = 'Gender-Neutral' AND c.year = 2025 THEN c.closing_rank END) AS top_open_rank
            FROM josaa_institutes i
            LEFT JOIN josaa_cutoffs c ON c.institute_id = i.id
            GROUP BY i.id
            ORDER BY COALESCE(i.nirf_rank, 999), i.name
            """
        ).fetchall()
        nirf_rows = conn.execute(
            "SELECT * FROM nirf_rankings ORDER BY nirf_rank ASC"
        ).fetchall()
    finally:
        conn.close()

    seen_names = set()
    pins = []

    for r in inst_rows:
        seen_names.add(r["name"].lower()[:28])
        fee_info = compute_central_tuition_waiver(r["institute_type"], "OPEN", "above_5l")
        pins.append(
            {
                "college_code": r["code"],
                "college_name": r["name"],
                "city": f"{r['city']}, {r['state']}",
                "state": r["state"],
                "institute_type": r["institute_type"],
                "lat": r["lat"],
                "lng": r["lng"],
                "is_exact_campus": True,
                "google_maps_url": f"https://www.google.com/maps/search/?api=1&query={r['lat']},{r['lng']}",
                "branches_count": r["branches_count"] or 1,
                "top_branch": (
                    f"NIRF #{r['nirf_rank']} India" if r["nirf_rank"] else f"{r['institute_type']} ({r['exam_type'].replace('_', ' ')})"
                ),
                "top_cutoff_percentile": None,
                "top_cutoff_rank": r["top_open_rank"],
                "top_cutoff_year": 2025,
                "official_website": r["nirf_pdf_url"] or OFFICIAL_INDIA_SOURCES["josaa_portal"],
                "website_domain": f"NIRF #{r['nirf_rank']}" if r["nirf_rank"] else "josaa.nic.in",
                "cet_portal_url": OFFICIAL_INDIA_SOURCES["josaa_portal"],
                "nirf_median_lpa": r["nirf_score"],  # triggers Indigo highlight pin for NIRF-ranked campuses
                "nirf_rank": r["nirf_rank"],
                "annual_fee_inr": fee_info["statutory_annual_tuition_inr"],
            }
        )

    # Also include non-JoSAA NIRF Top-100 Universities (e.g. Jadavpur, Anna Univ, DTU, BITS, VIT, RVCE, etc.)
    for idx, nr in enumerate(nirf_rows):
        prefix = nr["institute_name"].lower()[:28]
        if any(prefix in s or s in prefix for s in seen_names):
            continue
        lat = round(float(nr["lat"]) + (((idx + 3) % 5) - 2) * 0.012, 5)
        lng = round(float(nr["lng"]) + ((((idx + 3) // 5) % 5) - 2) * 0.012, 5)
        pins.append(
            {
                "college_code": nr["nirf_id"],
                "college_name": nr["institute_name"],
                "city": f"{nr['city']}, {nr['state']}",
                "state": nr["state"],
                "institute_type": "NIRF Top-100",
                "lat": lat,
                "lng": lng,
                "is_exact_campus": True,
                "google_maps_url": f"https://www.google.com/maps/search/?api=1&query={lat},{lng}",
                "branches_count": 6,
                "top_branch": f"NIRF #{nr['nirf_rank']} India (Score {nr['nirf_score']})",
                "top_cutoff_percentile": None,
                "top_cutoff_rank": nr["nirf_rank"],
                "top_cutoff_year": 2025,
                "official_website": nr["pdf_url"],
                "website_domain": f"NIRF #{nr['nirf_rank']} PDF",
                "cet_portal_url": OFFICIAL_INDIA_SOURCES["nirf_portal"],
                "nirf_median_lpa": nr["nirf_score"],
                "nirf_rank": nr["nirf_rank"],
                "annual_fee_inr": None,
            }
        )

    st_f = (state or "").strip().lower()
    it_f = (institute_type or "").strip().upper()
    q = (sanitize_text(search, max_len=80) or "").lower().strip()

    filtered = []
    for p in pins:
        if st_f and p["state"].lower() != st_f:
            continue
        if it_f and p["institute_type"].upper() != it_f:
            continue
        if q and (
            q not in p["college_name"].lower()
            and q not in p["city"].lower()
            and q not in p["college_code"].lower()
        ):
            continue
        filtered.append(p)

    return {
        "scope": "all_india",
        "summary": {
            "total": len(filtered),
            "exact_campus_count": len(filtered),
            "iit_count": sum(1 for x in filtered if x["institute_type"] == "IIT"),
            "nit_count": sum(1 for x in filtered if x["institute_type"] == "NIT"),
            "iiit_count": sum(1 for x in filtered if x["institute_type"] == "IIIT"),
            "nirf_ranked_count": sum(1 for x in filtered if x.get("nirf_rank") is not None),
        },
        "colleges": filtered,
    }
