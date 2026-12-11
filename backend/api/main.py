import base64
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from datetime import datetime, timezone
from typing import Any, List, Optional
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import asc, desc, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .database import (
    AppDataBase,
    Base,
    app_engine,
    engine,
    ensure_app_schema_migrations,
    get_app_db,
    get_cutoff_db_fingerprint,
    get_db,
    get_storage_info,
)
from .models import (
    CollegeRecord,
    CounsellingLead,
    PaymentOrder,
    RevokedToken,
    SavedOptionForm,
    SecurityAuditLog,
    UserAccount,
)
from .rank_scale import get_rank_scale
from .college_websites import get_college_links
from .college_locations import get_college_location
from .college_insights import (
    FRA_PORTAL_URL,
    MAHADBT_PORTAL_URL,
    NIRF_PORTAL_URL,
    VERIFIED_COLLEGE_INSIGHTS,
    get_college_insights,
    get_college_insights_summary,
)
from .security import (
    ALLOWED_ORIGINS,
    ALLOWED_ORIGIN_REGEX,
    IS_PRODUCTION,
    SecurityMiddleware,
    admin_guard,
    extract_authenticated_user_email,
    get_client_ip,
    get_google_client_id,
    get_razorpay_credentials,
    get_superadmin_emails,
    is_admin_pin_configured,
    is_production_runtime,
    issue_admin_token,
    issue_entitlement_token,
    issue_user_token,
    log_security_event,
    mask_utr,
    resolve_verified_entitlement_tier,
    sanitize_dte_code,
    sanitize_email,
    sanitize_google_avatar_url,
    sanitize_text,
    verify_admin_secret,
    verify_admin_token,
    verify_entitlement_token,
    verify_razorpay_signature,
    verify_razorpay_webhook_signature,
    verify_user_token,
)
from .all_india import router as all_india_router
from .ai_assistant import router as ai_router
from .pro_strategy import router as pro_router
from .mailer import get_email_delivery_status, send_account_status_email
from .branch_catalog import (
    BRANCH_CATALOG,
    OFFICIAL_CURRICULUM_SOURCES,
    get_branch_profile,
    match_branch_slug,
)
from .seat_matrix import (
    ACAP_VACANCY_PDF_URL,
    BROCHURE_2026_PDF_URL,
    SEAT_MATRIX_PDF_URL,
    _load_matrix,
    get_college_seat_matrix,
    get_college_seat_summary,
    get_course_intake,
    get_statewide_branch_intake_stats,
)

Base.metadata.create_all(bind=engine)
AppDataBase.metadata.create_all(bind=app_engine)
ensure_app_schema_migrations()

app = FastAPI(
    title="CAP Compass API",
    version="2.7.0",
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)

GPAY_NUMBER = "9920627188"

PLAN_CATALOG = {
    "pro": {
        "id": "pro",
        "name": "CAP Pro Pass",
        "amount_inr": 199,
        "badge": "Most Popular",
        "validity": "Full 2026 CAP Season (Rounds 1–3 + Spot)",
    },
    "vip": {
        "id": "vip",
        "name": "Counselling VIP + 1-on-1 Review",
        "amount_inr": 499,
        "badge": "Personal Mentor",
        "validity": "Full Season + 1-on-1 Option Form Audit via WhatsApp/Call",
    },
}

app.include_router(all_india_router)
app.include_router(ai_router)
app.include_router(pro_router)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(SecurityMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "X-Admin-Pin",
        "X-Entitlement-Token",
    ],
)


@app.exception_handler(Exception)
async def _safe_unhandled_exception_handler(request: Request, exc: Exception):
    # Never expose internal stack traces, SQL queries, or server file paths to callers
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )

COLLEGE_CODE_ALIASES = {
    "16006": "6006",
    "14005": "4005",
}


def _norm_college_code(code: str) -> str:
    c = str(code or "").strip()
    return COLLEGE_CODE_ALIASES.get(c, c)


# Pydantic Schemas
class PredictionRequest(BaseModel):
    percentile: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rank: Optional[float] = Field(default=None, ge=1.0, le=500000.0)
    category: str = Field(min_length=1, max_length=24)
    gender: Optional[str] = Field(default=None, max_length=12)
    branch: Optional[str] = Field(default=None, max_length=120)
    branches: Optional[List[str]] = Field(default=None, max_length=50)
    city: Optional[str] = Field(default=None, max_length=80)
    cities: Optional[List[str]] = Field(default=None, max_length=50)
    round_number: Optional[int] = Field(default=None, ge=1, le=4)
    exact_only: Optional[bool] = False


class ComparisonRequest(BaseModel):
    college_codes: List[str] = Field(min_length=1, max_length=10)
    category: str = Field(min_length=1, max_length=24)
    round_number: Optional[int] = Field(default=4, ge=1, le=4)
    year: Optional[int] = Field(default=2026, ge=2020, le=2030)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "CAP Compass API",
        "database": get_storage_info(),
    }


_QUERY_CACHE_LOCK = threading.Lock()
_FILTERS_CACHE: dict[str, Any] = {"fp": None, "data": None}
_COL_CITY_CACHE: dict[str, Any] = {"fp": None, "data": None}
_PRED_POOL_CACHE: "OrderedDict[tuple, tuple]" = OrderedDict()
_PRED_POOL_CACHE_MAX = 96
_RADAR_CACHE: "OrderedDict[tuple, tuple]" = OrderedDict()
_RADAR_CACHE_MAX = 64
_QUOTA_CACHE: "OrderedDict[tuple, tuple]" = OrderedDict()
_QUOTA_CACHE_MAX = 64


@app.get("/api/filters")
def get_filters(db: Session = Depends(get_db)):
    fp = get_cutoff_db_fingerprint()
    with _QUERY_CACHE_LOCK:
        if _FILTERS_CACHE["fp"] == fp and _FILTERS_CACHE["data"] is not None:
            return _FILTERS_CACHE["data"]

    cities = [
        r[0]
        for r in db.query(CollegeRecord.city)
        .distinct()
        .filter(CollegeRecord.city != "Unknown", CollegeRecord.city.isnot(None))
        .all()
    ]
    branches = [
        r[0]
        for r in db.query(CollegeRecord.branch_name)
        .distinct()
        .filter(CollegeRecord.branch_name.isnot(None))
        .all()
    ]
    categories = [
        r[0]
        for r in db.query(CollegeRecord.category)
        .distinct()
        .filter(CollegeRecord.category.isnot(None))
        .all()
    ]

    result = {
        "cities": sorted(cities),
        "branches": sorted(branches),
        "categories": sorted(categories),
    }
    with _QUERY_CACHE_LOCK:
        _FILTERS_CACHE["fp"] = fp
        _FILTERS_CACHE["data"] = result
    return result


@app.get("/api/colleges")
def search_colleges(
    search: Optional[str] = None,
    city: Optional[str] = None,
    branch: Optional[str] = None,
    sort_by: Optional[str] = "name",
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    limit = max(1, min(200, int(limit or 50)))
    offset = max(0, min(5000, int(offset or 0)))

    query = db.query(
        CollegeRecord.college_code,
        CollegeRecord.college_name,
        CollegeRecord.city,
    ).distinct()

    if search:
        s = (sanitize_text(search, max_len=100) or "").strip()
        if s:
            norm_s = COLLEGE_CODE_ALIASES.get(s, s)
            query = query.filter(
                or_(
                    CollegeRecord.college_name.ilike(f"%{s}%"),
                    CollegeRecord.college_code.ilike(f"%{s}%"),
                    CollegeRecord.college_code == norm_s,
                    CollegeRecord.city.ilike(f"%{s}%"),
                )
            )
    if city:
        query = query.filter(CollegeRecord.city == city)
    if branch:
        query = query.filter(CollegeRecord.branch_name == branch)

    total = query.count()

    if sort_by == "name_desc":
        query = query.order_by(desc(CollegeRecord.college_name))
    elif sort_by == "code":
        query = query.order_by(asc(CollegeRecord.college_code))
    elif sort_by == "city":
        query = query.order_by(asc(CollegeRecord.city), asc(CollegeRecord.college_name))
    else:
        query = query.order_by(asc(CollegeRecord.college_name))

    colleges = query.offset(offset).limit(limit).all()

    return {
        "total": total,
        "results": [
            {
                "college_code": c[0],
                "college_name": c[1],
                "city": c[2],
                **get_college_links(c[0]),
                **get_college_insights_summary(c[0]),
                **get_college_seat_summary(c[0]),
            }
            for c in colleges
        ],
    }


@app.get("/api/colleges/{college_code}")
def get_college_details(college_code: str, db: Session = Depends(get_db)):
    norm_code = _norm_college_code(college_code)
    college = (
        db.query(CollegeRecord)
        .filter(CollegeRecord.college_code == norm_code)
        .first()
    )
    if not college:
        raise HTTPException(status_code=404, detail="College not found")

    scale = get_rank_scale(db)
    minority_colleges, open_colleges = _get_college_sets(db)

    records = (
        db.query(CollegeRecord)
        .filter(CollegeRecord.college_code == norm_code)
        .order_by(
            desc(CollegeRecord.year),
            asc(CollegeRecord.round_number),
            desc(CollegeRecord.percentile),
        )
        .all()
    )

    # Prefer primary Stage I / MH rows when available for a (branch, category, year, round)
    has_stage1 = {
        (r.branch_name, r.category, r.year, r.round_number)
        for r in records
        if r.stage in ("I", "MH")
    }
    clean_records = []
    for r in records:
        key = (r.branch_name, r.category, r.year, r.round_number)
        if key in has_stage1 and r.stage not in ("I", "MH"):
            continue
        rnk = r.merit_rank
        if r.percentile is not None and (rnk is None or not scale.is_consistent(r.year, r.percentile, rnk)):
            rnk = scale.pct_to_rank(r.year, r.percentile)
        clean_records.append(
            {
                "id": r.id,
                "college_code": r.college_code,
                "college_name": r.college_name,
                "city": r.city,
                "choice_code": r.choice_code,
                "branch_name": r.branch_name,
                "quota_level": r.quota_level,
                "stage": r.stage,
                "category": r.category,
                "merit_rank": rnk,
                "percentile": r.percentile,
                "year": r.year,
                "round_number": r.round_number,
            }
        )

    branches = sorted({r["branch_name"] for r in clean_records if r["branch_name"]})
    categories = sorted({r["category"] for r in clean_records if r["category"]})

    branch_details = []
    for b in branches:
        prof = get_branch_profile(b)
        b_intake = get_course_intake(college.college_code, b)
        branch_details.append(
            {
                "branch_name": b,
                "branch_slug": b_intake.get("branch_slug") or match_branch_slug(b),
                "short_code": prof["short_code"] if prof else None,
                "domain_group": prof["domain_group"] if prof else None,
                "gate_papers": prof["gate_papers"] if prof else [],
                "sanctioned_intake": b_intake.get("sanctioned_intake"),
                "cap_seats": b_intake.get("cap_seats"),
                "ils_seats": b_intake.get("ils_seats"),
                "tfws_seats": b_intake.get("tfws_seats"),
                "tfws_choice_code": b_intake.get("tfws_choice_code"),
                "acap_vacant_seats": b_intake.get("acap_vacant_seats"),
            }
        )

    return {
        "college_code": college.college_code,
        "college_name": college.college_name,
        "city": college.city,
        "location": get_college_location(
            college.college_code, college.college_name, college.city
        ),
        **get_college_links(college.college_code),
        **get_college_insights(college.college_code),
        **get_college_seat_summary(college.college_code),
        "seat_matrix": get_college_seat_matrix(college.college_code),
        "is_autonomous": norm_code in open_colleges,
        "is_minority": norm_code in minority_colleges,
        "branches": branches,
        "branch_details": branch_details,
        "categories": categories,
        "recent_cutoffs": clean_records[:2500],
    }


WOMENS_ONLY_COLLEGES = {"3035", "4304", "6276", "6285", "6938", "16372"}


def _canonical_course_track_key(
    college_code: Optional[str],
    branch_name: Optional[str],
    choice_code: Optional[str],
    req_cat: str = "GOPENS",
) -> str:
    """
    Canonical course identity across years: merges renumbered standard numeric DTE
    choice codes (e.g. 2024 '995' vs 2026 '263' AI&DS) into a single course history
    while keeping distinct seat divisions (L=Language, K=Konkan, U/E=Un-Aided/Shift,
    F=Female, T=TFWS when explicitly requested) separate.
    """
    norm_col = _norm_college_code(str(college_code or ""))
    br = (branch_name or "").strip()
    ch = str(choice_code or "").strip().upper()
    suffix = ch[-1] if ch and ch[-1].isalpha() else ""
    if suffix == "T" and req_cat.upper() != "TFWS":
        suffix = ""
    track = suffix if suffix in ("L", "K", "U", "E", "F", "T") else "STD"
    return f"{norm_col}|{br}|{track}"

_CAT_RE = re.compile(
    r"^(PWDR|DEFR|PWD|DEF|G|L)(OPEN|OBC|SEBC|SC|ST|VJ|NT1|NT2|NT3)([SHO])?$"
)

# 2026 empirical inverse power-law parameters fitted on 15,000+ CAP Stage-I pairs:
# open_gap = inv_a * (basis_gap ** inv_b), open_rnk = basis_rnk * inv_rmult
_BASIS_TO_OPEN_POWER = {
    "TFWS": (1.03, 1.05, 1.15),
    "EWS": (0.44, 1.05, 0.55),
    "DEFOPEN": (0.43, 1.03, 0.55),
}

# 2026 empirical forward power-law parameters:
# target_gap = fwd_a * (open_gap ** fwd_b), target_rnk = open_rnk * fwd_rmult
_OPEN_TO_TARGET_POWER = {
    "OPEN": (1.00, 1.00, 1.00),
    "OBC": (1.23, 0.98, 1.12),
    "SEBC": (1.37, 0.98, 1.15),
    "EWS": (2.56, 0.91, 1.85),
    "NT2": (1.71, 0.89, 1.25),
    "NT3": (1.69, 0.92, 1.25),
    "NT1": (2.28, 0.83, 1.54),
    "VJ": (3.00, 0.76, 1.85),
    "SC": (3.77, 0.70, 2.15),
    "ST": (16.32, 0.42, 6.50),
    "TFWS": (0.98, 0.94, 0.87),
}

_COLLEGE_SETS_CACHE: dict[str, set[str]] = {}


def _get_college_sets(db: Session) -> tuple[set[str], set[str]]:
    if "minority" not in _COLLEGE_SETS_CACHE or not _COLLEGE_SETS_CACHE["minority"]:
        mi_rows = (
            db.query(CollegeRecord.college_code)
            .filter(CollegeRecord.category == "MI")
            .distinct()
            .all()
        )
        open_rows = (
            db.query(CollegeRecord.college_code)
            .filter(CollegeRecord.category.in_(["GOPENS", "LOPENS"]))
            .distinct()
            .all()
        )
        _COLLEGE_SETS_CACHE["minority"] = {r[0] for r in mi_rows if r[0]}
        _COLLEGE_SETS_CACHE["open"] = {r[0] for r in open_rows if r[0]}
    return _COLLEGE_SETS_CACHE["minority"], _COLLEGE_SETS_CACHE["open"]


def _family(base: str, quota_suffix: Optional[str] = None) -> List[str]:
    """
    Seat-type variants of a base category ordered by authentic DTE eligibility:
      - 'O' (Other-Than-Home University 30%): only O and autonomous S (never local-only H!)
      - 'H' (Home University 70%): H first, then autonomous S, then O
      - default / 'S' (State-Level): autonomous S first, then statewide-open O, then H
    """
    sfx = (quota_suffix or "").upper()
    if sfx == "O":
        return [f"{base}O", f"{base}S"]
    if sfx == "H":
        return [f"{base}H", f"{base}S", f"{base}O"]
    return [f"{base}S", f"{base}O", f"{base}H"]


def _direct_family_set(category: str) -> set[str]:
    """Categories that count as a direct (non-estimated) match for the requested category."""
    cat = (category or "GOPENS").upper().strip()
    m = _CAT_RE.match(cat)
    if not m:
        return {cat}
    prefix, caste, suffix = m.groups()
    base = f"{prefix}{caste}"
    if suffix == "O":
        return {f"{base}O", f"{base}S"}
    if suffix == "H":
        return {f"{base}H", f"{base}S"}
    return {f"{base}S", f"{base}O", f"{base}H"}


def _stage_priority(stage: Optional[str]) -> int:
    """Prefer primary Stage I / MH merit cutoffs over Stage VII vacant-conversion outliers."""
    if stage in ("I", "MH"):
        return 0
    if stage and str(stage).startswith("I"):
        return 1
    return 2


def build_category_chain(category: str, include_open_fallback: bool = False) -> List[List[str]]:
    """
    Ordered list of category groups to look up for a student.

    Respects Maharashtra CAP reservation rules:
      - MI (Minority Quota) only matches MI seats.
      - TFWS only matches TFWS seats.
      - General (G...) categories do NOT fall back to Ladies (L...) categories.
      - Ladies (L...) categories check L{caste} then G{caste} (co-ed General seats of same caste).
      - Explicit '...O' (Other Univ) never matches local-only '...H' (Home Univ) seats.
      - Default '...S' checks autonomous '...S' before statewide '...O' before '...H'.
    """
    cat = (category or "GOPENS").upper().strip()
    if cat == "MI":
        return [["MI"]] if not include_open_fallback else [["MI"], _family("GOPEN"), ["TFWS"]]
    if cat == "TFWS":
        return [["TFWS"]] if not include_open_fallback else [["TFWS"], _family("GOPEN")]
    if cat == "EWS":
        chain_ews = [["EWS"]]
        if include_open_fallback:
            chain_ews.append(_family("GOPEN"))
        chain_ews.extend([["TFWS"], _family("DEFOPEN")])
        return chain_ews
    if cat == "ORPHAN":
        return [["ORPHAN"]] if not include_open_fallback else [["ORPHAN"], _family("GOPEN"), ["TFWS"]]

    chain: List[List[str]] = []

    def add(group: List[str]):
        group = [g for g in group if not any(g in existing for existing in chain)]
        if group:
            chain.append(group)

    def add_split_family(base: str, sfx: Optional[str]):
        # Each suffix gets its own priority tier so S/O/H never tie and pick min(percentile) blindly
        for code in _family(base, sfx):
            add([code])

    m = _CAT_RE.match(cat)
    if m:
        prefix, caste, suffix = m.groups()
        add_split_family(f"{prefix}{caste}", suffix)
        if prefix == "L":
            add_split_family(f"G{caste}", suffix)
            if caste == "OPEN" or include_open_fallback:
                add_split_family("LOPEN", suffix)
                add_split_family("GOPEN", suffix)
        elif prefix in ("DEF", "DEFR"):
            if caste != "OPEN":
                add_split_family(f"DEF{caste}", suffix)
                add_split_family("DEFOPEN", suffix)
                add_split_family(f"G{caste}", suffix)
            else:
                add_split_family("GOPEN", suffix)
        elif prefix in ("PWD", "PWDR"):
            if caste != "OPEN":
                add_split_family(f"PWD{caste}", suffix)
                add_split_family("PWDOPEN", suffix)
                add_split_family(f"G{caste}", suffix)
            else:
                add_split_family("GOPEN", suffix)
        else:
            if include_open_fallback and caste != "OPEN":
                add_split_family("GOPEN", suffix)

        add(["TFWS"])
        add(["EWS"])
        add_split_family("DEFOPEN", suffix)
    else:
        add([cat])
        add_split_family("GOPEN", None)
        add(["TFWS"])
        add(["EWS"])

    return chain


def _calibrate_cutoff_for_category(
    requested_cat: str,
    basis_cat: str,
    raw_percentile: Optional[float],
    raw_rank: Optional[float],
    record_year: Optional[int],
    is_minority_college: bool = False,
) -> tuple[Optional[float], Optional[float]]:
    """
    Calibrate historical cutoff when falling back across categories or older merit pools
    using empirical power-law percentile-gap scaling: (100 - cat) = a * (100 - open)^b.
    """
    # NOTE: only the percentile output is used by the endpoints. Rank cutoffs are
    # derived from the calibrated percentile through the data-driven RankScale,
    # which is far more accurate than multiplying ranks by fixed factors.
    pct = raw_percentile
    rnk = raw_rank

    req = (requested_cat or "GOPENS").upper().strip()
    bas = (basis_cat or "GOPENS").upper().strip()
    if req == bas:
        return pct, rnk

    m_req = _CAT_RE.match(req)
    m_bas = _CAT_RE.match(bas)
    req_prefix = m_req.group(1) if m_req else ""
    req_caste = m_req.group(2) if m_req else req
    bas_prefix = m_bas.group(1) if m_bas else ""
    bas_caste = m_bas.group(2) if m_bas else bas

    # Same caste (e.g. LOBCS -> GOBCS or GOBCS -> GOBCH): no caste gap shift needed
    if m_req and m_bas and req_caste == bas_caste and req_prefix in ("G", "L") and bas_prefix in ("G", "L"):
        return pct, rnk

    # If the basis seat is already an Open seat (GOPENS/LOPENS on an autonomous/minority college),
    # the college does not have a separate reserved cutoff for the requested category, so the
    # candidate must compete at the actual Open cutoff without a synthetic discount.
    if bas_caste == "OPEN" and bas_prefix in ("G", "L"):
        return pct, rnk

    # Step 1: Convert non-autonomous State-level proxy (TFWS, EWS, DEFOPEN) to Open-equivalent gap
    open_gap = (100.0 - pct) if pct is not None else None
    open_rnk = rnk

    bas_key = f"{bas_prefix}{bas_caste}" if m_bas else bas
    if bas_key.startswith("DEFR"):
        bas_key = "DEF" + bas_caste
    if bas_key in _BASIS_TO_OPEN_POWER:
        inv_a, inv_b, inv_rmult = _BASIS_TO_OPEN_POWER[bas_key]
        if open_gap is not None:
            open_gap = inv_a * (max(0.02, open_gap) ** inv_b)
        if open_rnk is not None:
            open_rnk = open_rnk * inv_rmult

    if is_minority_college:
        cal_pct = round(min(99.99, max(1.0, 100.0 - open_gap)), 4) if open_gap is not None else None
        cal_rnk = round(max(1.0, open_rnk), 1) if open_rnk is not None else None
        return cal_pct, cal_rnk

    # Step 2: Convert Open-equivalent gap to requested category on non-minority non-autonomous college
    target_key = req_caste if m_req else req
    fwd_a, fwd_b, fwd_rmult = _OPEN_TO_TARGET_POWER.get(target_key, (1.0, 1.0, 1.0))

    target_gap = open_gap
    target_rnk = open_rnk
    if target_gap is not None:
        target_gap = fwd_a * (max(0.02, target_gap) ** fwd_b)
    if target_rnk is not None:
        target_rnk = target_rnk * fwd_rmult

    if req_prefix.startswith("PWD"):
        if target_gap is not None and open_gap is not None:
            target_gap = max(target_gap, 14.0 * (max(0.02, open_gap) ** 0.52))
        if target_rnk is not None:
            target_rnk *= 2.5
    elif req_prefix.startswith("DEF"):
        if target_gap is not None and open_gap is not None:
            target_gap = max(target_gap, 2.6 * (max(0.02, open_gap) ** 0.87))
        if target_rnk is not None:
            target_rnk *= 1.45

    cal_pct = round(min(99.99, max(1.0, 100.0 - target_gap)), 4) if target_gap is not None else None
    cal_rnk = round(max(1.0, target_rnk), 1) if target_rnk is not None else None
    return cal_pct, cal_rnk


def _classify(
    student_rank: float,
    cutoff_rank: float,
    margin_pct: float = 0.0,
    student_pct: float = 0.0,
    history: Optional[List[dict]] = None,
):
    """
    Band a course using rank-ratio physics (prevents flat percentile-margin inflation at 99%ile+)
    combined with multi-year cutoff stability checks.
    """
    ratio = student_rank / max(1.0, cutoff_rank)
    volatile_drop = (
        bool(history)
        and len(history) >= 2
        and (history[-1]["percentile"] < history[-2]["percentile"] - 2.5)
    )

    if ratio <= 1.0 or margin_pct >= 0.0:
        band = "Historically Within Range"
        if volatile_drop:
            chance = "Good"
        elif ratio <= 0.85:
            chance = "High"
        else:
            chance = "Good"
    elif (ratio <= 1.22 and margin_pct >= -3.5) or (margin_pct >= -0.18 and ratio <= 4.0):
        band = "Moderate"
        chance = "Borderline" if (ratio <= 1.12 or margin_pct >= -0.10) else "Low"
    elif (ratio <= 1.55 and margin_pct >= -7.5) or (
        margin_pct >= -0.55 and student_pct >= 99.0
    ):
        band = "Ambitious"
        chance = "Reach"
    else:
        band = None
        chance = "Reach"

    return ratio, band, chance


def _cutoff_ranks(scale, year, eff_pct, raw_pct, raw_rank, is_est):
    """(rank in the record's own year, rank on the latest-year merit list)."""
    trustworthy_raw = (
        not is_est
        and raw_rank is not None
        and scale.is_consistent(year, raw_pct, raw_rank)
    )
    rank_in_year = raw_rank if trustworthy_raw else scale.pct_to_rank(year, eff_pct)
    if trustworthy_raw and year == scale.latest_year:
        rank_latest = raw_rank
    else:
        rank_latest = scale.pct_to_rank(scale.latest_year, eff_pct)
    return rank_in_year, rank_latest


@app.get("/api/convert")
def convert_score(
    percentile: Optional[float] = None,
    rank: Optional[float] = None,
    db: Session = Depends(get_db),
):
    """Estimate State Merit Rank from percentile (or vice versa) for each CAP year."""
    if percentile is None and rank is None:
        raise HTTPException(status_code=400, detail="Provide percentile or rank")
    scale = get_rank_scale(db)
    per_year = []
    by_year = {}
    for y in scale.years:
        if percentile is not None:
            r_est = scale.pct_to_rank(y, percentile)
            per_year.append({"year": y, "percentile": percentile, "rank": r_est})
            by_year[str(y)] = r_est
        else:
            p_est = scale.rank_to_pct(y, rank)
            per_year.append({"year": y, "percentile": p_est, "rank": rank})
            by_year[str(y)] = p_est
    latest = per_year[-1] if per_year else None
    return {
        "input_type": "percentile" if percentile is not None else "rank",
        "latest_year": scale.latest_year,
        "latest": latest,
        "estimated_rank": latest["rank"] if latest else None,
        "estimated_percentile": latest["percentile"] if latest else None,
        "by_year": by_year,
        "per_year": per_year,
    }


def _build_prediction_pool(req: "PredictionRequest", db: Session, scale):
    """
    Score-independent part of prediction: query, dedupe and category-calibrate every
    candidate course once. Reused by /api/predict and the What-If simulator.
    """
    latest_year = scale.latest_year
    req_cat = (req.category or "GOPENS").upper().strip()
    chain = build_category_chain(req_cat, include_open_fallback=False)
    priority = {cat: i for i, group in enumerate(chain) for cat in group}
    requested_family = _direct_family_set(req_cat)

    m_req = _CAT_RE.match(req_cat)
    req_prefix = m_req.group(1) if m_req else ""

    minority_colleges, open_colleges = _get_college_sets(db)

    query = db.query(
        CollegeRecord.choice_code,
        CollegeRecord.college_code,
        CollegeRecord.college_name,
        CollegeRecord.city,
        CollegeRecord.branch_name,
        CollegeRecord.category,
        CollegeRecord.stage,
        CollegeRecord.percentile,
        CollegeRecord.merit_rank,
        CollegeRecord.year,
        CollegeRecord.round_number,
    ).filter(
        CollegeRecord.category.in_(list(priority.keys())),
        CollegeRecord.percentile.isnot(None),
    )

    target_branches = [b.strip() for b in (req.branches or []) if b and b.strip()]
    if req.branch and req.branch.strip() and req.branch.strip() not in target_branches:
        target_branches.append(req.branch.strip())

    target_cities = [c.strip() for c in (req.cities or []) if c and c.strip()]
    if req.city and req.city.strip() and req.city.strip() not in target_cities:
        target_cities.append(req.city.strip())

    if target_branches:
        query = query.filter(CollegeRecord.branch_name.in_(target_branches))
    if target_cities:
        query = query.filter(CollegeRecord.city.in_(target_cities))
    if req.round_number in (1, 2, 3, 4):
        query = query.filter(CollegeRecord.round_number == req.round_number)

    # Exclude women-only colleges & '...F' female-only divisions for General/Male categories
    exclude_female_only = (
        req_prefix in ("G", "DEF", "DEFR", "PWD", "PWDR")
        or (req.gender or "").strip().lower() == "male"
    )
    pool_cache_key = (
        get_cutoff_db_fingerprint(),
        req_cat,
        tuple(sorted(target_branches)),
        tuple(sorted(target_cities)),
        req.round_number if req.round_number in (1, 2, 3, 4) else None,
        bool(req.exact_only),
        bool(exclude_female_only),
    )
    with _QUERY_CACHE_LOCK:
        cached_pool = _PRED_POOL_CACHE.get(pool_cache_key)
        if cached_pool is not None:
            _PRED_POOL_CACHE.move_to_end(pool_cache_key)
            return cached_pool

    if exclude_female_only:
        query = query.filter(~CollegeRecord.college_code.in_(list(WOMENS_ONLY_COLLEGES)))

    # Minority colleges only offer MI, GOPENS, LOPENS, TFWS — no caste, EWS, PWD, DEF or ORPHAN quotas
    if req_cat not in ("GOPENS", "GOPENH", "GOPENO", "LOPENS", "LOPENH", "LOPENO", "MI", "TFWS") and minority_colleges:
        query = query.filter(~CollegeRecord.college_code.in_(list(minority_colleges)))

    proxy_cats = ("TFWS", "EWS", "DEFOPENS", "DEFOPENH", "DEFOPENO")
    best = {}
    # closing percentile per (course, category, year), preferring Stage I / MH rows
    yearly = {}
    for r in query.all():
        if exclude_female_only and (
            _norm_college_code(r.college_code) in WOMENS_ONLY_COLLEGES
            or str(r.choice_code or "").upper().endswith("F")
        ):
            continue
        if r.college_code in open_colleges and r.category in proxy_cats and req_cat not in proxy_cats:
            continue
        key = _canonical_course_track_key(r.college_code, r.branch_name, r.choice_code, req_cat)
        st_prio = _stage_priority(r.stage)

        ykey = (key, r.category, r.year)
        cur = yearly.get(ykey)
        if cur is None or (st_prio, r.percentile) < cur:
            yearly[ykey] = (st_prio, r.percentile)

        # Prefer genuine Stage I/MH cutoffs BEFORE year so Stage VII conversion flukes never override Stage I
        rank_key = (priority[r.category], st_prio, -r.year, r.percentile)
        if key not in best or rank_key < best[key][0]:
            best[key] = (rank_key, r)

    years_available = sorted({y for (_, _, y) in yearly})

    pool = []
    for _, r in best.values():
        is_est = r.category not in requested_family
        if req.exact_only and is_est:
            continue
        is_min = r.college_code in minority_colleges

        def calibrated(pct, r=r, is_est=is_est, is_min=is_min):
            if not is_est:
                return pct
            cal, _ = _calibrate_cutoff_for_category(
                req_cat, r.category, pct, None, r.year, is_minority_college=is_min
            )
            return cal if cal is not None else pct

        eff_pct = calibrated(r.percentile)
        rank_in_year, rank_latest = _cutoff_ranks(
            scale, r.year, eff_pct, r.percentile, r.merit_rank, is_est
        )

        key = _canonical_course_track_key(r.college_code, r.branch_name, r.choice_code, req_cat)
        history = []
        for y in years_available:
            hv = yearly.get((key, r.category, y))
            if hv is None:
                continue
            h_pct = calibrated(hv[1])
            history.append(
                {
                    "year": y,
                    "percentile": round(h_pct, 4),
                    "rank": scale.pct_to_rank(y, h_pct),
                    "rank_latest_scale": scale.pct_to_rank(latest_year, h_pct),
                }
            )
        trend = "stable"
        if len(history) >= 2:
            delta = history[-1]["percentile"] - history[0]["percentile"]
            if delta > 0.5:
                trend = "rising"
            elif delta < -0.5:
                trend = "falling"

        pool.append(
            {
                "r": r,
                "key": key,
                "is_est": is_est,
                "eff_pct_raw": eff_pct,
                "eff_pct": round(eff_pct, 4),
                "rank_in_year": rank_in_year,
                "rank_latest": rank_latest,
                "history": history,
                "trend": trend,
            }
        )
    out_tuple = (req_cat, chain, pool)
    with _QUERY_CACHE_LOCK:
        _PRED_POOL_CACHE[pool_cache_key] = out_tuple
        _PRED_POOL_CACHE.move_to_end(pool_cache_key)
        while len(_PRED_POOL_CACHE) > _PRED_POOL_CACHE_MAX:
            _PRED_POOL_CACHE.popitem(last=False)
    return out_tuple


def _score_prediction_pool(pool, student_pct: float, student_rank: float):
    """Score-dependent part: margins, rank ratio, band and chance for each candidate."""
    scored = []
    for p in pool:
        margin_pct = round(student_pct - p["eff_pct_raw"], 4)
        margin_rank = round(p["rank_latest"] - student_rank)
        ratio, band, chance = _classify(
            student_rank,
            p["rank_latest"],
            margin_pct,
            student_pct=student_pct,
            history=p.get("history"),
        )
        scored.append(
            {
                **p,
                "ratio": ratio,
                "band": band,
                "chance": chance,
                "margin_pct": margin_pct,
                "margin_rank": margin_rank,
            }
        )
    return scored


@app.post("/api/predict")
def predict_colleges(req: PredictionRequest, db: Session = Depends(get_db)):
    if req.percentile is None and req.rank is None:
        raise HTTPException(
            status_code=400, detail="Must provide either percentile or rank"
        )
    if req.percentile is not None and not (0 < req.percentile <= 100):
        raise HTTPException(status_code=400, detail="Percentile must be between 0 and 100")
    if req.rank is not None and req.rank < 1:
        raise HTTPException(status_code=400, detail="Rank must be at least 1")

    scale = get_rank_scale(db)
    latest_year = scale.latest_year
    use_percentile = req.percentile is not None
    student_pct = req.percentile if use_percentile else scale.rank_to_pct(latest_year, req.rank)
    student_rank = req.rank if not use_percentile else scale.pct_to_rank(latest_year, req.percentile)

    req_cat, chain, pool = _build_prediction_pool(req, db, scale)
    candidates = _score_prediction_pool(pool, student_pct, student_rank)

    def to_dict(c, band_override=None):
        r = c["r"]
        return {
            "choice_code": r.choice_code,
            "college_code": r.college_code,
            "college_name": r.college_name,
            "city": r.city,
            "branch": r.branch_name,
            **get_college_links(r.college_code),
            **get_college_insights_summary(r.college_code),
            **get_course_intake(r.college_code, r.branch_name, r.choice_code),
            # cutoff expressed for the requested category
            "historical_percentile": c["eff_pct"],
            "historical_rank": c["rank_latest"],
            "cutoff_rank_in_year": c["rank_in_year"],
            "rank_scale_year": latest_year,
            "raw_percentile": r.percentile,
            "raw_rank": r.merit_rank,
            "student_percentile": student_pct,
            "student_rank": student_rank,
            "input_type": "percentile" if use_percentile else "rank",
            "margin": c["margin_pct"] if use_percentile else c["margin_rank"],
            "margin_percentile": c["margin_pct"],
            "margin_rank": c["margin_rank"],
            "rank_ratio": round(c["ratio"], 3),
            "chance_level": c["chance"],
            "prediction_category": band_override or c["band"],
            "basis_category": r.category,
            "is_estimate": c["is_est"],
            "year": r.year,
            "round": r.round_number,
            "stage": r.stage,
            "history": c["history"],
            "trend": c["trend"],
        }

    results = [to_dict(c) for c in candidates if c["band"]]
    fallback_used = False
    if not results and candidates:
        fallback_used = True
        nearest = sorted(candidates, key=lambda c: c["ratio"])[:25]
        results = [to_dict(c, "Ambitious") for c in nearest]

    band_order = {"Historically Within Range": 0, "Moderate": 1, "Ambitious": 2}
    results.sort(
        key=lambda x: (
            band_order.get(x["prediction_category"], 9),
            1 if str(x.get("choice_code") or "").upper().endswith("L") else 0,
            x["historical_rank"] or float("inf"),
        )
    )

    return {
        "count": len(results),
        "fallback_used": fallback_used,
        "categories_considered": [c for group in chain for c in group],
        "student": {
            "percentile": student_pct,
            "rank": student_rank,
            "student_percentile": student_pct,
            "student_rank": student_rank,
            "input_type": "percentile" if use_percentile else "rank",
            "rank_scale_year": latest_year,
            "category": req_cat,
        },
        "predictions": results,
    }


class WhatIfRequest(BaseModel):
    percentile: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rank: Optional[float] = Field(default=None, ge=1.0, le=500000.0)
    category: str = Field(min_length=1, max_length=24)
    branches: Optional[List[str]] = Field(default=None, max_length=50)
    cities: Optional[List[str]] = Field(default=None, max_length=50)
    round_number: Optional[int] = Field(default=None, ge=1, le=4)
    deltas: Optional[List[float]] = Field(default=None, max_length=9)


@app.post("/api/what-if")
def what_if_simulator(req: WhatIfRequest, db: Session = Depends(get_db)):
    """Score Impact Simulator: how many courses become (un)reachable as the score shifts."""
    if req.percentile is None and req.rank is None:
        raise HTTPException(status_code=400, detail="Must provide either percentile or rank")

    scale = get_rank_scale(db)
    latest_year = scale.latest_year
    base_pct = (
        float(req.percentile)
        if req.percentile is not None
        else float(scale.rank_to_pct(latest_year, req.rank))
    )
    if not (0 < base_pct <= 100):
        raise HTTPException(status_code=400, detail="Percentile must be between 0 and 100")

    deltas = req.deltas or [-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0]
    deltas = sorted({round(max(-10.0, min(10.0, float(d))), 2) for d in deltas} | {0.0})

    # Build + calibrate the candidate pool ONCE, then re-score it at every simulated score
    req_cat, _, pool = _build_prediction_pool(
        PredictionRequest(
            percentile=base_pct,
            category=req.category,
            branches=req.branches,
            cities=req.cities,
            round_number=req.round_number,
        ),
        db,
        scale,
    )

    def slim(c):
        r = c["r"]
        return {
            "college_code": r.college_code,
            "college_name": r.college_name,
            "city": r.city,
            "branch": r.branch_name,
            "choice_code": r.choice_code,
            **get_college_links(r.college_code),
            "historical_percentile": c["eff_pct"],
            "historical_rank": c["rank_latest"],
            "is_estimate": c["is_est"],
        }

    runs = {}
    for d in deltas:
        pct = round(min(100.0, max(0.01, base_pct + d)), 4)
        rank = scale.pct_to_rank(latest_year, pct)
        scored = _score_prediction_pool(pool, pct, rank)
        within = {c["key"]: c for c in scored if c["band"] == "Historically Within Range"}
        moderate = sum(1 for c in scored if c["band"] == "Moderate")
        ambitious = sum(1 for c in scored if c["band"] == "Ambitious")
        runs[d] = (pct, rank, within, moderate, ambitious)

    base_within = runs[0.0][2]
    points = []
    for d in deltas:
        pct, rank, within, moderate, ambitious = runs[d]
        if d > 0:
            changed = [within[k] for k in within.keys() - base_within.keys()]
        elif d < 0:
            changed = [base_within[k] for k in base_within.keys() - within.keys()]
        else:
            changed = []
        changed.sort(key=lambda c: c["rank_latest"] or float("inf"))
        points.append(
            {
                "delta": d,
                "percentile": pct,
                "rank": rank,
                "within_range": len(within),
                "moderate": moderate,
                "ambitious": ambitious,
                "changed_count": len(changed),
                "changed": [slim(c) for c in changed[:12]],
            }
        )

    return {
        "category": req_cat,
        "base_percentile": round(base_pct, 4),
        "base_rank": runs[0.0][1],
        "rank_scale_year": latest_year,
        "total_courses": len(pool),
        "points": points,
    }


def _resolve_entitlement_tier(
    token: Optional[str],
    db: Session,
    authorization: Optional[str] = None,
) -> str:
    """Server-side verification of paid Pro/VIP entitlement token with per-email isolation."""
    return resolve_verified_entitlement_tier(token, db, authorization)


class BettermentRadarRequest(BaseModel):
    percentile: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rank: Optional[float] = Field(default=None, ge=1.0, le=500000.0)
    category: str = Field(min_length=1, max_length=24)
    branches: Optional[List[str]] = Field(default=None, max_length=50)
    cities: Optional[List[str]] = Field(default=None, max_length=50)


@app.post("/api/betterment-radar")
def betterment_radar(
    req: BettermentRadarRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
    """
    CAP Round 1 -> Round 2 -> Round 3 Betterment & Spot-Round Drop Radar.
    Finds colleges that closed ABOVE the student's score in Round 1 but historically
    dropped INTO reach by Round 2/3, plus high-value Spot/ACAP watchlist targets.
    Server-enforces Free preview (Top 5) vs Paid Pro/VIP full access.
    """
    if req.percentile is None and req.rank is None:
        raise HTTPException(status_code=400, detail="Must provide either percentile or rank")

    scale = get_rank_scale(db)
    latest_year = scale.latest_year
    use_pct = req.percentile is not None
    student_pct = (
        float(req.percentile) if use_pct else float(scale.rank_to_pct(latest_year, req.rank))
    )
    student_rank = (
        float(scale.pct_to_rank(latest_year, req.percentile)) if use_pct else float(req.rank)
    )
    if not (0 < student_pct <= 100):
        raise HTTPException(status_code=400, detail="Percentile must be between 0 and 100")

    req_cat = (req.category or "GOPENS").upper().strip()
    chain = build_category_chain(req_cat, include_open_fallback=False)
    priority = {cat: i for i, group in enumerate(chain) for cat in group}
    requested_family = _direct_family_set(req_cat)
    m_req = _CAT_RE.match(req_cat)
    req_prefix = m_req.group(1) if m_req else ""
    minority_colleges, _ = _get_college_sets(db)

    query = db.query(
        CollegeRecord.choice_code,
        CollegeRecord.college_code,
        CollegeRecord.college_name,
        CollegeRecord.city,
        CollegeRecord.branch_name,
        CollegeRecord.category,
        CollegeRecord.stage,
        CollegeRecord.percentile,
        CollegeRecord.year,
        CollegeRecord.round_number,
    ).filter(
        CollegeRecord.category.in_(list(priority.keys())),
        CollegeRecord.percentile.isnot(None),
        CollegeRecord.round_number.in_([1, 2, 3, 4]),
    )

    target_branches = [b.strip() for b in (req.branches or []) if b and b.strip()]
    target_cities = [c.strip() for c in (req.cities or []) if c and c.strip()]
    exclude_female_radar = req_prefix in ("G", "DEF", "DEFR", "PWD", "PWDR")

    radar_cache_key = (
        get_cutoff_db_fingerprint(),
        req_cat,
        tuple(sorted(target_branches)),
        tuple(sorted(target_cities)),
        bool(exclude_female_radar),
    )
    cached_radar = None
    with _QUERY_CACHE_LOCK:
        cached_radar = _RADAR_CACHE.get(radar_cache_key)
        if cached_radar is not None:
            _RADAR_CACHE.move_to_end(radar_cache_key)

    if cached_radar is not None:
        by_course, meta = cached_radar
    else:
        if target_branches:
            query = query.filter(CollegeRecord.branch_name.in_(target_branches))
        if target_cities:
            query = query.filter(CollegeRecord.city.in_(target_cities))
        if exclude_female_radar:
            query = query.filter(~CollegeRecord.college_code.in_(list(WOMENS_ONLY_COLLEGES)))
        if req_cat not in ("GOPENS", "GOPENH", "GOPENO", "LOPENS", "LOPENH", "LOPENO", "MI", "TFWS") and minority_colleges:
            query = query.filter(~CollegeRecord.college_code.in_(list(minority_colleges)))

        # Track closing percentile per (course_key, category, year, round_number) preferring Stage I/MH
        cells = {}
        meta = {}
        meta_yr = {}
        for r in query.all():
            if exclude_female_radar and (
                _norm_college_code(r.college_code) in WOMENS_ONLY_COLLEGES
                or str(r.choice_code or "").upper().endswith("F")
            ):
                continue
            key = _canonical_course_track_key(r.college_code, r.branch_name, r.choice_code, req_cat)
            st_prio = 0 if r.stage in ("I", "MH") else 1
            ckey = (key, r.category, r.year, r.round_number)
            cur = cells.get(ckey)
            if cur is None or (st_prio, r.percentile) < cur:
                cells[ckey] = (st_prio, r.percentile)
            if key not in meta or int(r.year or 0) > meta_yr.get(key, 0):
                meta_yr[key] = int(r.year or 0)
                meta[key] = {
                    "choice_code": r.choice_code,
                    "college_code": r.college_code,
                    "college_name": r.college_name,
                    "city": r.city,
                    "branch": r.branch_name,
                }

        # For each course, pick best (category_priority, -year) that has Round 1 AND at least Round 2 or Round 3
        by_course = {}
        for (key, cat, yr, rnd), (_, pct) in cells.items():
            by_course.setdefault(key, {}).setdefault((priority[cat], -yr, cat, yr), {})[rnd] = pct

        with _QUERY_CACHE_LOCK:
            _RADAR_CACHE[radar_cache_key] = (by_course, meta)
            _RADAR_CACHE.move_to_end(radar_cache_key)
            while len(_RADAR_CACHE) > _RADAR_CACHE_MAX:
                _RADAR_CACHE.popitem(last=False)

    betterment_gems = []
    spot_watchlist = []
    biggest_drops = []

    for key, variants in by_course.items():
        chosen_variant = None
        chosen_rounds = None
        for vkey in sorted(variants.keys()):
            rmap = variants[vkey]
            if 1 in rmap and (4 in rmap or 3 in rmap or 2 in rmap):
                chosen_variant = vkey
                chosen_rounds = rmap
                break
        if not chosen_variant or not chosen_rounds:
            continue

        _, _, basis_cat, yr = chosen_variant
        m = meta[key]
        is_est = basis_cat not in requested_family
        is_min = m["college_code"] in minority_colleges

        def cal(p):
            if p is None:
                return None
            if not is_est:
                return round(float(p), 2)
            cp, _ = _calibrate_cutoff_for_category(
                req_cat, basis_cat, float(p), None, yr, is_minority_college=is_min
            )
            return round(float(cp if cp is not None else p), 2)

        r1 = cal(chosen_rounds.get(1))
        r2 = cal(chosen_rounds.get(2))
        r3 = cal(chosen_rounds.get(3))
        r4 = cal(chosen_rounds.get(4))
        final_pct = r4 if r4 is not None else (r3 if r3 is not None else r2)
        final_round_num = 4 if r4 is not None else (3 if r3 is not None else 2)
        if r1 is None or final_pct is None:
            continue

        drop_pct = round(r1 - final_pct, 2)
        r1_rank = int(round(scale.pct_to_rank(latest_year, r1)))
        final_rank = int(round(scale.pct_to_rank(latest_year, final_pct)))
        rank_relaxation = max(0, final_rank - r1_rank)
        gap_after_r3 = round(student_pct - final_pct, 2)

        row_obj = {
            **m,
            **get_college_links(m["college_code"]),
            **get_college_insights_summary(m["college_code"]),
            **get_course_intake(m["college_code"], m["branch"], m.get("choice_code")),
            "year": yr,
            "basis_category": basis_cat,
            "is_estimate": is_est,
            "r1_percentile": r1,
            "r2_percentile": r2,
            "r3_percentile": r3,
            "r4_percentile": r4,
            "final_round": final_round_num,
            "final_percentile": final_pct,
            "r1_rank": r1_rank,
            "final_rank": final_rank,
            "drop_percentile": drop_pct,
            "rank_relaxation": rank_relaxation,
            "margin_after_r3": gap_after_r3,
        }

        # 1. Betterment Gems: missed R1 cutoff, but dropped into reach (or within 0.35%ile) by R2/R3/R4!
        if r1 > student_pct and final_pct <= student_pct + 0.35 and drop_pct >= 0.05:
            verdict = (
                f"Historically Unlocked by Round {final_round_num} — Do NOT Freeze R1!"
                if final_pct <= student_pct
                else "High-Probability Betterment Target (within 0.35%ile)"
            )
            betterment_gems.append({**row_obj, "verdict": verdict})
        # 2. Spot / ACAP Round Watchlist: just 0.35 to 2.2 %ile above final CAP round closing
        elif 0.35 < (final_pct - student_pct) <= 2.2:
            spot_watchlist.append(
                {
                    **row_obj,
                    "verdict": (
                        f"Missed Round {final_round_num} by {round(final_pct - student_pct, 2)} %ile — Strong Spot / ACAP Target"
                    ),
                }
            )

        # 3. Biggest drops in the student's competitive window (within ±4 %ile)
        if drop_pct >= 0.30 and abs(final_pct - student_pct) <= 4.0:
            biggest_drops.append(
                {
                    **row_obj,
                    "verdict": f"Dropped {drop_pct:.2f} %ile (+{rank_relaxation:,} ranks) from R1 to final round",
                }
            )

    # Sort best colleges first (lowest final closing rank = highest prestige)
    betterment_gems.sort(key=lambda x: (0 if x["margin_after_r3"] >= 0 else 1, x["final_rank"]))
    spot_watchlist.sort(key=lambda x: (abs(x["margin_after_r3"]), x["final_rank"]))
    biggest_drops.sort(key=lambda x: (-x["drop_percentile"], x["final_rank"]))

    tier = _resolve_entitlement_tier(x_entitlement_token, app_db, authorization)
    is_pro = tier in ("pro", "vip")
    FREE_GEMS = 5
    FREE_SPOT = 3
    FREE_DROPS = 5

    max_drop = max((x["drop_percentile"] for x in (betterment_gems + biggest_drops)), default=0.0)
    avg_drop = (
        round(sum(x["drop_percentile"] for x in betterment_gems) / len(betterment_gems), 2)
        if betterment_gems
        else 0.0
    )

    return {
        "tier": tier,
        "is_pro": is_pro,
        "student": {
            "percentile": round(student_pct, 4),
            "rank": round(student_rank),
            "category": req_cat,
            "rank_scale_year": latest_year,
        },
        "summary": {
            "total_betterment_gems": len(betterment_gems),
            "total_spot_watchlist": len(spot_watchlist),
            "total_biggest_drops": len(biggest_drops),
            "avg_gem_drop_percentile": avg_drop,
            "max_drop_percentile": max_drop,
            "locked_betterment_count": 0 if is_pro else max(0, len(betterment_gems) - FREE_GEMS),
            "locked_spot_count": 0 if is_pro else max(0, len(spot_watchlist) - FREE_SPOT),
        },
        "betterment_gems": betterment_gems[:80] if is_pro else betterment_gems[:FREE_GEMS],
        "spot_watchlist": spot_watchlist[:40] if is_pro else spot_watchlist[:FREE_SPOT],
        "biggest_drops": biggest_drops[:40] if is_pro else biggest_drops[:FREE_DROPS],
    }


class ROIFinderRequest(BaseModel):
    percentile: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rank: Optional[float] = Field(default=None, ge=1.0, le=500000.0)
    category: str = Field(min_length=1, max_length=24)
    gender: str = Field(default="male", max_length=12)
    income_below_8l: bool = Field(default=True)
    max_annual_budget_inr: Optional[int] = Field(default=None, ge=0, le=500000)
    branches: Optional[List[str]] = Field(default=None, max_length=50)
    cities: Optional[List[str]] = Field(default=None, max_length=50)


def _compute_maharashtra_net_fee(
    sticker_annual_inr: int,
    category: str,
    gender: str,
    income_below_8l: bool,
) -> tuple[int, str]:
    """
    Estimate net annual payable fee under official Maharashtra Govt / MahaDBT rules.
    Standard FRA/DTE fee split is ~87% Tuition Fee + ~13% Development & Univ. Fee.
    """
    cat = (category or "GOPENS").upper().strip()
    is_female = (gender or "male").strip().lower() == "female" or cat.startswith("L")
    tuition = int(round(sticker_annual_inr * 0.87))
    dev_and_univ = max(4500, sticker_annual_inr - tuition)

    if "SC" in cat and "SEBC" not in cat:
        return min(5000, dev_and_univ), "SC Full Scholarship (MahaDBT)"
    if "ST" in cat and "STATE" not in cat:
        return min(5000, dev_and_univ), "ST Full Scholarship (MahaDBT)"
    if cat == "TFWS":
        return dev_and_univ, "TFWS 100% Tuition Fee Waiver"
    if any(k in cat for k in ("VJ", "NT1", "NT2", "NT3")) and income_below_8l:
        return dev_and_univ, "VJ/NT 100% Tuition Fee Waiver (MahaDBT < ₹8L)"
    if is_female and income_below_8l and (
        any(k in cat for k in ("OPEN", "OBC", "SEBC", "EWS")) or cat == "MI"
    ):
        return dev_and_univ, "Maharashtra Girls 100% Tuition Waiver (< ₹8L GR)"
    if income_below_8l and any(k in cat for k in ("OBC", "SEBC", "EWS", "OPEN")):
        net = int(round(tuition * 0.50)) + dev_and_univ
        scheme = (
            "EBC Rajarshi Shahu 50% Tuition Waiver (< ₹8L)"
            if "OPEN" in cat
            else "OBC/SEBC/EWS 50% Tuition Waiver (MahaDBT < ₹8L)"
        )
        return net, scheme
    return sticker_annual_inr, "Standard CAP Open / Full Fee (No Waiver Applied)"


@app.post("/api/roi-finder")
def roi_budget_finder(
    req: ROIFinderRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
    """
    Smart Scholarship, Net-Fee Budget & ROI Finder.
    Combines real CAP reachability + verified Maharashtra FRA/Govt Fees +
    official MahaDBT/Girls/TFWS waivers + NIRF Median Salaries to rank reachable
    colleges by true net ROI payback. Server-enforces Free preview vs Paid Pro/VIP.
    """
    if req.percentile is None and req.rank is None:
        raise HTTPException(status_code=400, detail="Must provide either percentile or rank")

    pred_res = predict_colleges(
        PredictionRequest(
            percentile=req.percentile,
            rank=req.rank,
            category=req.category,
            branches=req.branches,
            cities=req.cities,
        ),
        db,
    )
    preds = pred_res["predictions"] if not pred_res.get("fallback_used") else []
    tier = _resolve_entitlement_tier(x_entitlement_token, app_db, authorization)
    is_pro = tier in ("pro", "vip")

    # Deduplicate to best reachable branch per college (or keep top matching college+branch combos)
    items = []
    seen = set()
    for p in preds:
        if p["prediction_category"] not in ("Historically Within Range", "Moderate"):
            continue
        code = p["college_code"]
        raw = VERIFIED_COLLEGE_INSIGHTS.get(code)
        if not raw:
            continue
        k = (code, p["branch"])
        if k in seen:
            continue
        seen.add(k)

        sticker_annual = raw["annual_open_inr"]
        net_annual, scheme_label = _compute_maharashtra_net_fee(
            sticker_annual, req.category, req.gender, req.income_below_8l
        )
        if is_pro and req.max_annual_budget_inr is not None and net_annual > req.max_annual_budget_inr:
            continue

        annual_savings = max(0, sticker_annual - net_annual)
        four_yr_sticker = sticker_annual * 4
        four_yr_net = net_annual * 4
        four_yr_savings = annual_savings * 4
        nirf_median_lpa = raw["nirf_median_lpa"]
        payback_years = (
            round(four_yr_net / (nirf_median_lpa * 100_000), 2)
            if nirf_median_lpa > 0
            else 99.0
        )
        roi_multiple = round((nirf_median_lpa * 100_000) / max(1, four_yr_net), 2)

        items.append(
            {
                "college_code": code,
                "college_name": p["college_name"],
                "city": p["city"],
                "branch": p["branch"],
                "branch_slug": p.get("branch_slug"),
                "choice_code": p.get("choice_code"),
                "sanctioned_intake": p.get("sanctioned_intake"),
                "cap_seats": p.get("cap_seats"),
                "ils_seats": p.get("ils_seats"),
                "tfws_seats": p.get("tfws_seats"),
                "acap_vacant_seats": p.get("acap_vacant_seats"),
                "prediction_category": p["prediction_category"],
                "chance_level": p.get("chance_level"),
                "cutoff_percentile": p["historical_percentile"],
                "cutoff_rank": p["historical_rank"],
                "official_website": p.get("official_website"),
                "website_domain": p.get("website_domain"),
                "cet_portal_url": p.get("cet_portal_url"),
                "institute_type": raw["institute_type"],
                "fee_source": (
                    "Maharashtra FRA" if raw["fee_source_type"] == "FRA" else "Govt./Institute Circular"
                ),
                "sticker_annual_fee_inr": sticker_annual,
                "net_annual_fee_inr": net_annual,
                "annual_savings_inr": annual_savings,
                "four_year_sticker_fee_inr": four_yr_sticker,
                "four_year_net_fee_inr": four_yr_net,
                "four_year_savings_inr": four_yr_savings,
                "scheme_applied": scheme_label,
                "nirf_median_lpa": nirf_median_lpa,
                "average_lpa": raw["average_lpa"],
                "highest_lpa": raw["highest_lpa"],
                "net_roi_payback_years": payback_years,
                "roi_multiple": roi_multiple,
            }
        )

    # Rank by best true net ROI payback, then higher NIRF median salary
    items.sort(key=lambda x: (x["net_roi_payback_years"], -x["nirf_median_lpa"]))

    FREE_LIMIT = 5
    _, sample_scheme = _compute_maharashtra_net_fee(
        150000, req.category, req.gender, req.income_below_8l
    )

    return {
        "tier": tier,
        "is_pro": is_pro,
        "student": pred_res["student"],
        "scheme_applied": sample_scheme,
        "sources": {
            "fra_portal_url": FRA_PORTAL_URL,
            "nirf_portal_url": NIRF_PORTAL_URL,
            "mahadbt_portal_url": MAHADBT_PORTAL_URL,
        },
        "summary": {
            "total_matches": len(items),
            "best_payback_years": items[0]["net_roi_payback_years"] if items else None,
            "highest_nirf_median_lpa": max((x["nirf_median_lpa"] for x in items), default=None),
            "max_four_year_savings_inr": max((x["four_year_savings_inr"] for x in items), default=0),
            "locked_count": 0 if is_pro else max(0, len(items) - FREE_LIMIT),
        },
        "results": items[:80] if is_pro else items[:FREE_LIMIT],
    }


@app.post("/api/compare")
def compare_colleges(req: ComparisonRequest, db: Session = Depends(get_db)):
    if len(req.college_codes) > 4:
        raise HTTPException(
            status_code=400, detail="Can compare at most 4 colleges"
        )
    if not req.college_codes:
        return {"comparison": []}

    scale = get_rank_scale(db)
    norm_codes = [_norm_college_code(c) for c in req.college_codes]
    target_year = req.year or scale.latest_year
    target_round = req.round_number or 4
    req_cat = (req.category or "GOPENS").upper().strip()

    chain = build_category_chain(req_cat, include_open_fallback=True)
    priority = {cat: i for i, group in enumerate(chain) for cat in group}
    requested_family = _direct_family_set(req_cat)
    minority_colleges, open_colleges = _get_college_sets(db)

    all_rows = (
        db.query(CollegeRecord)
        .filter(
            CollegeRecord.college_code.in_(norm_codes),
            CollegeRecord.category.in_(list(priority.keys())),
            CollegeRecord.percentile.isnot(None),
        )
        .all()
    )

    proxy_cats = ("TFWS", "EWS", "DEFOPENS", "DEFOPENH", "DEFOPENO")
    best_per_course = {}
    for r in all_rows:
        if r.college_code in open_colleges and r.category in proxy_cats and req_cat not in proxy_cats:
            continue
        key = (r.college_code, r.branch_name)
        cat_prio = priority.get(r.category, 999)
        yr_dist = abs((r.year or 2025) - target_year)
        st_prio = 0 if r.stage in ("I", "MH") else 1
        rn_dist = (
            0
            if r.round_number == target_round
            else (
                target_round - r.round_number
                if r.round_number < target_round
                else 10 + (r.round_number - target_round)
            )
        )
        score = (cat_prio, yr_dist, st_prio, rn_dist, r.percentile)
        if key not in best_per_course or score < best_per_course[key][0]:
            best_per_course[key] = (score, r)

    comparison_out = []
    for (_, _), (_, r) in sorted(
        best_per_course.items(), key=lambda item: (item[0][0], item[0][1])
    ):
        is_est = r.category not in requested_family
        is_min = r.college_code in minority_colleges
        eff_pct = r.percentile
        if is_est:
            cal, _ = _calibrate_cutoff_for_category(
                req_cat, r.category, r.percentile, None, r.year, is_minority_college=is_min
            )
            eff_pct = cal if cal is not None else r.percentile
        rank_in_year, rank_latest = _cutoff_ranks(
            scale, r.year, eff_pct, r.percentile, r.merit_rank, is_est
        )
        comparison_out.append(
            {
                "id": r.id,
                "college_code": r.college_code,
                "college_name": r.college_name,
                "city": r.city,
                "choice_code": r.choice_code,
                "branch_name": r.branch_name,
                **get_college_links(r.college_code),
                **get_college_insights_summary(r.college_code),
                **get_college_seat_summary(r.college_code),
                **get_course_intake(r.college_code, r.branch_name, r.choice_code),
                "category": req_cat,
                "basis_category": r.category,
                "is_estimate": is_est,
                "percentile": round(eff_pct, 4),
                "raw_percentile": r.percentile,
                "merit_rank": rank_in_year,
                "merit_rank_latest_scale": rank_latest,
                "raw_merit_rank": r.merit_rank,
                "year": r.year,
                "round_number": r.round_number,
                "stage": r.stage,
                "quota_level": r.quota_level,
            }
        )

    return {"comparison": comparison_out}


@app.get("/api/analytics/options")
def get_analytics_options(college_code: str, db: Session = Depends(get_db)):
    """Branches recorded for a college with the categories available for each."""
    norm_code = _norm_college_code(college_code)
    college = (
        db.query(CollegeRecord)
        .filter(CollegeRecord.college_code == norm_code)
        .first()
    )
    if not college:
        raise HTTPException(status_code=404, detail="College not found")

    rows = (
        db.query(
            CollegeRecord.branch_name,
            CollegeRecord.category,
            func.count(CollegeRecord.id),
        )
        .filter(CollegeRecord.college_code == norm_code)
        .group_by(CollegeRecord.branch_name, CollegeRecord.category)
        .all()
    )

    branches = {}
    for branch_name, cat, n in rows:
        b = branches.setdefault(
            branch_name, {"name": branch_name, "records": 0, "categories": []}
        )
        b["records"] += n
        b["categories"].append(cat)
    for b in branches.values():
        b["categories"].sort()

    return {
        "college_code": college.college_code,
        "college_name": college.college_name,
        "city": college.city,
        "branches": sorted(branches.values(), key=lambda b: (-b["records"], b["name"])),
    }


def _closing_cells(rows, scale=None):
    """
    Closing cutoff per (category, year, round), preferring primary Stage I/MH rows.
    The closing rank is taken from the same row as the closing (lowest) percentile;
    if that row's rank disagrees with its percentile, the rank is re-derived from
    the year's percentile->rank scale.
    """
    has_stage1 = {
        (r.category, r.year, r.round_number)
        for r in rows
        if r.stage in ("I", "MH")
    }
    picked = {}
    for r in rows:
        key = (r.category, r.year, r.round_number)
        if key in has_stage1 and r.stage not in ("I", "MH"):
            continue
        if r.percentile is None:
            continue
        if key not in picked or r.percentile < picked[key].percentile:
            picked[key] = r

    cells = {}
    for key, r in picked.items():
        rank = r.merit_rank
        if scale is not None and (rank is None or not scale.is_consistent(r.year, r.percentile, rank)):
            rank = scale.pct_to_rank(r.year, r.percentile)
        cells[key] = {"percentile": r.percentile, "merit_rank": rank}
    return cells


def _final_round(cells, category, year):
    """Cell of the last available round for a category in a year."""
    rounds = sorted(rn for (cat, y, rn) in cells if cat == category and y == year)
    return (
        (rounds[-1], cells[(category, year, rounds[-1])])
        if rounds
        else (None, None)
    )


@app.get("/api/analytics/cutoffs")
def get_cutoff_analytics(
    college_code: str,
    branch: str,
    category: str = "GOPENS",
    db: Session = Depends(get_db),
):
    norm_code = _norm_college_code(college_code)
    requested = (category or "GOPENS").upper().strip()
    chain = build_category_chain(requested, include_open_fallback=True)
    requested_family = _direct_family_set(requested)
    scale = get_rank_scale(db)
    minority_colleges, _ = _get_college_sets(db)
    is_min = norm_code in minority_colleges

    rows = (
        db.query(CollegeRecord)
        .filter(
            CollegeRecord.college_code == norm_code,
            CollegeRecord.branch_name == branch,
        )
        .all()
    )
    cells = _closing_cells(rows, scale)
    available = {}
    for cat, _, _ in cells:
        available[cat] = available.get(cat, 0) + 1

    yr_cells = {}
    for (cat, y, rn), vals in cells.items():
        yr_cells.setdefault((y, rn), {})[cat] = vals

    trends = []
    for y, rn in sorted(yr_cells.keys()):
        cats_in_yr = yr_cells[(y, rn)]
        best_cat = None
        best_score = (999, 999)

        for c in cats_in_yr:
            score = None
            for i, group in enumerate(chain):
                if c in group:
                    score = (i, 0 if c == requested else 1)
                    break
            if score is None:
                continue

            if score < best_score:
                best_score = score
                best_cat = c
            elif score == best_score:
                if c == requested:
                    best_cat = c
                elif best_cat is None or available.get(c, 0) > available.get(
                    best_cat, 0
                ):
                    best_cat = c

        if best_cat is None:
            # No seat opened for this category or any Open/TFWS/EWS fallback in this round
            # (e.g. only an unrelated reserved/PWD/Orphan seat remained vacant in CAP Round 3/4).
            continue

        raw_cell = cats_in_yr[best_cat]
        is_est_cell = best_cat not in requested_family
        eff_pct = raw_cell["percentile"]
        if is_est_cell and eff_pct is not None:
            cal_p, _ = _calibrate_cutoff_for_category(
                requested, best_cat, eff_pct, None, y, is_minority_college=is_min
            )
            if cal_p is not None:
                eff_pct = cal_p
        eff_rnk = (
            scale.pct_to_rank(y, eff_pct)
            if is_est_cell and eff_pct is not None
            else raw_cell["merit_rank"]
        )

        trends.append(
            {
                "category": best_cat,
                "year": y,
                "round_number": rn,
                "percentile": eff_pct,
                "merit_rank": eff_rnk,
                "raw_percentile": raw_cell["percentile"],
                "raw_merit_rank": raw_cell["merit_rank"],
                "is_estimate": is_est_cell,
            }
        )

    if trends:
        freq = {}
        for t in trends:
            freq[t["category"]] = freq.get(t["category"], 0) + 1
        basis = max(freq.keys(), key=lambda c: (freq[c], c == trends[-1]["category"]))
    else:
        basis = None

    summary = None
    if trends:
        years = sorted({t["year"] for t in trends})
        finals = {}
        for y in years:
            yr_trends = [t for t in trends if t["year"] == y]
            finals[y] = yr_trends[-1] if yr_trends else None
        latest_year = years[-1]
        latest = finals[latest_year]
        prev = finals[years[-2]] if len(years) > 1 else None

        def delta(a, b, key):
            return (
                round(a[key] - b[key], 4)
                if a and b and a.get(key) is not None and b.get(key) is not None
                else None
            )

        yoy_pct = delta(latest, prev, "percentile")
        yoy_rank = delta(latest, prev, "merit_rank")
        latest_rounds = [t for t in trends if t["year"] == latest_year]
        first_round = latest_rounds[0] if latest_rounds else None
        round_drop_pct = (
            delta(first_round, latest, "percentile")
            if first_round and first_round["round_number"] != latest["round_number"]
            else None
        )

        final_pcts = [
            finals[y]["percentile"]
            for y in years
            if finals[y]["percentile"] is not None
        ]
        steps = [b - a for a, b in zip(final_pcts, final_pcts[1:])]
        avg_step = sum(steps) / len(steps) if steps else 0.0
        volatility = (sum(abs(s) for s in steps) / len(steps)) if steps else 0.5
        trend = "stable"
        if avg_step > 0.5:
            trend = "rising"
        elif avg_step < -0.5:
            trend = "falling"

        outlook = None
        if latest.get("percentile") is not None:
            centre = latest["percentile"] + avg_step
            spread = max(0.5, volatility)
            outlook = {
                "year": latest_year + 1,
                "low": round(max(0.0, centre - spread), 2),
                "high": round(min(100.0, centre + spread), 2),
            }

        pcts = [t["percentile"] for t in trends if t["percentile"] is not None]
        summary = {
            "latest": latest,
            "previous": prev,
            "yoy_percentile_change": yoy_pct,
            "yoy_rank_change": yoy_rank,
            "round_drop_percentile": round_drop_pct,
            "trend": trend,
            "peak_percentile": max(pcts) if pcts else None,
            "lowest_percentile": min(pcts) if pcts else None,
            "years": years,
            "finals": [finals[y] for y in years],
            "outlook": outlook,
        }

    category_comparison = []
    if cells:
        latest_year_all = max(y for (_, y, _) in cells)
        for cat in available:
            rn, cell = _final_round(cells, cat, latest_year_all)
            if cell and cell["percentile"] is not None:
                category_comparison.append(
                    {"category": cat, "round_number": rn, "year": latest_year_all, **cell}
                )
        category_comparison.sort(key=lambda c: -c["percentile"])

    branch_comparison = []
    priority = {cat: i for i, group in enumerate(chain) for cat in group}
    college_rows = (
        db.query(
            CollegeRecord.branch_name,
            CollegeRecord.category,
            CollegeRecord.stage,
            CollegeRecord.year,
            CollegeRecord.round_number,
            CollegeRecord.percentile,
            CollegeRecord.merit_rank,
        )
        .filter(
            CollegeRecord.college_code == norm_code,
            CollegeRecord.category.in_(list(priority.keys())),
            CollegeRecord.percentile.isnot(None),
        )
        .all()
    )
    best = {}
    for r in college_rows:
        st_prio = 0 if r.stage in ("I", "MH") else 1
        key = (priority[r.category], -r.year, st_prio, -r.round_number, r.percentile)
        if r.branch_name not in best or key < best[r.branch_name][0]:
            best[r.branch_name] = (key, r)
    for _, r in best.values():
        is_est_br = r.category not in requested_family
        eff_pct = r.percentile
        if is_est_br and eff_pct is not None:
            cal_p, _ = _calibrate_cutoff_for_category(
                requested, r.category, eff_pct, None, r.year, is_minority_college=is_min
            )
            if cal_p is not None:
                eff_pct = cal_p
        eff_rnk = (
            scale.pct_to_rank(r.year, eff_pct)
            if (is_est_br or r.merit_rank is None or not scale.is_consistent(r.year, r.percentile, r.merit_rank))
            else r.merit_rank
        )
        branch_comparison.append(
            {
                "branch": r.branch_name,
                "category": r.category,
                "year": r.year,
                "round_number": r.round_number,
                "percentile": eff_pct,
                "merit_rank": eff_rnk,
                "is_estimate": is_est_br,
            }
        )
    branch_comparison.sort(key=lambda b: -b["percentile"])

    return {
        "college_code": norm_code,
        "branch": branch,
        "requested_category": requested,
        "basis_category": basis,
        "is_estimate": basis is not None and basis != requested,
        "available_categories": sorted(available, key=lambda c: (-available[c], c)),
        "trends": trends,
        "summary": summary,
        "category_comparison": category_comparison,
        "branch_comparison": branch_comparison,
    }


# =====================================================================
# INDUSTRY FEATURES: SMART CAP OPTION FORM BUILDER & RANK CURVE ENGINE
# =====================================================================

class OptionFormRequest(BaseModel):
    percentile: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rank: Optional[float] = Field(default=None, ge=1.0, le=500000.0)
    category: str = Field(default="GOPENS", min_length=1, max_length=24)
    branches: Optional[List[str]] = Field(default=None, max_length=50)
    cities: Optional[List[str]] = Field(default=None, max_length=50)
    round_number: Optional[int] = Field(default=None, ge=1, le=4)
    strategy: str = Field(default="balanced", max_length=24)  # balanced | dream_heavy | safe_first
    max_choices: int = Field(default=30, ge=5, le=60)
    exact_only: Optional[bool] = False


# Empirical MHT-CET PCM Marks (out of 200) -> Approximate Percentile anchors
# Derived from recent State CET Cell PCM shift normalization tables
MARKS_PERCENTILE_ANCHORS = [
    (200, 100.00),
    (175, 99.90),
    (160, 99.65),
    (150, 99.30),
    (140, 98.80),
    (130, 98.05),
    (120, 97.00),
    (110, 95.60),
    (100, 93.70),
    (90, 90.80),
    (80, 86.50),
    (70, 80.50),
    (60, 72.00),
    (50, 61.00),
    (40, 46.00),
    (30, 28.00),
    (20, 12.00),
    (0, 1.00),
]


def _marks_to_percentile(marks: float) -> float:
    m = max(0.0, min(200.0, float(marks)))
    for i in range(len(MARKS_PERCENTILE_ANCHORS) - 1):
        m_hi, p_hi = MARKS_PERCENTILE_ANCHORS[i]
        m_lo, p_lo = MARKS_PERCENTILE_ANCHORS[i + 1]
        if m_lo <= m <= m_hi:
            t = (m - m_lo) / max(1e-6, (m_hi - m_lo))
            return round(p_lo + t * (p_hi - p_lo), 2)
    return 1.0


@app.get("/api/rank-curve")
def get_rank_curve(
    marks: Optional[float] = None,
    percentile: Optional[float] = None,
    rank: Optional[float] = None,
    db: Session = Depends(get_db),
):
    scale = get_rank_scale(db)
    latest_year = scale.latest_year
    sample_pcts = [
        99.9, 99.5, 99.0, 98.0, 97.0, 95.0, 92.0, 90.0,
        85.0, 80.0, 75.0, 70.0, 60.0, 50.0, 40.0, 25.0, 10.0,
    ]
    curve = []
    for p in sample_pcts:
        curve.append(
            {
                "percentile": p,
                "rank_2026": scale.pct_to_rank(2026, p),
                "rank_2025": scale.pct_to_rank(2025, p),
                "rank_2024": scale.pct_to_rank(2024, p),
                "rank_2023": scale.pct_to_rank(2023, p),
            }
        )

    estimate = None
    if marks is not None:
        if marks < 0 or marks > 200:
            raise HTTPException(status_code=400, detail="Marks must be between 0 and 200")
        est_pct = _marks_to_percentile(marks)
        est_pct_low = max(1.0, round(est_pct - 1.2, 2))
        est_pct_high = min(99.99, round(est_pct + 0.9, 2))
        estimate = {
            "mode": "marks",
            "marks": marks,
            "estimated_percentile": est_pct,
            "percentile_range": [est_pct_low, est_pct_high],
            "estimated_rank": scale.pct_to_rank(latest_year, est_pct),
            "by_year": {
                str(y): scale.pct_to_rank(y, est_pct) for y in scale.years
            },
        }
    elif percentile is not None:
        if percentile <= 0 or percentile > 100:
            raise HTTPException(status_code=400, detail="Percentile must be between 0 and 100")
        estimate = {
            "mode": "percentile",
            "estimated_percentile": round(percentile, 4),
            "estimated_rank": scale.pct_to_rank(latest_year, percentile),
            "by_year": {
                str(y): scale.pct_to_rank(y, percentile) for y in scale.years
            },
        }
    elif rank is not None:
        if rank < 1:
            raise HTTPException(status_code=400, detail="Rank must be >= 1")
        est_pct = round(scale.rank_to_pct(latest_year, rank), 4)
        estimate = {
            "mode": "rank",
            "estimated_rank": int(round(rank)),
            "estimated_percentile": est_pct,
            "by_year": {
                str(y): round(scale.rank_to_pct(y, rank), 4) for y in scale.years
            },
        }

    return {
        "latest_year": latest_year,
        "pool_sizes": {
            "2023": scale.pct_to_rank(2023, 1.0),
            "2024": scale.pct_to_rank(2024, 1.0),
            "2025": scale.pct_to_rank(2025, 1.0),
            "2026": scale.pct_to_rank(2026, 1.0),
        },
        "curve": curve,
        "estimate": estimate,
        "marks_table": [
            {
                "marks": m,
                "percentile": p,
                "rank_2026": scale.pct_to_rank(2026, p),
                "rank_2025": scale.pct_to_rank(2025, p),
            }
            for m, p in MARKS_PERCENTILE_ANCHORS
            if m in (175, 160, 150, 140, 130, 120, 110, 100, 90, 80, 70, 60, 50)
        ],
    }


@app.post("/api/option-form/generate")
def generate_option_form(
    req: OptionFormRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
    if req.percentile is None and req.rank is None:
        raise HTTPException(status_code=400, detail="Provide percentile or rank")

    max_choices = max(10, min(60, int(req.max_choices or 30)))
    pred_req = PredictionRequest(
        percentile=req.percentile,
        rank=req.rank,
        category=req.category,
        branch=None,
        city=None,
        round_number=req.round_number,
        exact_only=req.exact_only,
    )
    pred_res = predict_colleges(pred_req, db)
    all_preds = pred_res.get("predictions", [])

    # Apply multi-branch & multi-city filters
    branch_set = {b.strip() for b in (req.branches or []) if b and b.strip()}
    city_set = {c.strip() for c in (req.cities or []) if c and c.strip()}

    filtered = []
    for p in all_preds:
        if branch_set and p["branch"] not in branch_set:
            continue
        if city_set and p["city"] not in city_set:
            continue
        filtered.append(p)

    # Deduplicate by (college_code, branch) preferring standard English-medium choice code over '...L' regional language
    dedup = {}
    for p in filtered:
        key = (p["college_code"], p["branch"])
        is_lang = str(p.get("choice_code") or "").upper().endswith("L")
        if key not in dedup:
            dedup[key] = p
        else:
            prev_lang = str(dedup[key].get("choice_code") or "").upper().endswith("L")
            if prev_lang and not is_lang:
                dedup[key] = p
    pool = list(dedup.values())

    # Partition into Dream / Target / Safe buckets
    dream_pool = []
    target_pool = []
    safe_pool = []
    for p in pool:
        band = p.get("prediction_category")
        margin_pct = p.get("margin_percentile", 0) or 0
        if band == "Ambitious":
            dream_pool.append({**p, "tier": "Dream"})
        elif band == "Moderate" or (band == "Historically Within Range" and margin_pct < 1.5):
            target_pool.append({**p, "tier": "Target"})
        else:
            safe_pool.append({**p, "tier": "Safe"})

    # Sort each bucket cleanly:
    dream_pool.sort(key=lambda x: (abs(x.get("margin_percentile", -99)), x.get("historical_rank", 1e9)))
    target_pool.sort(key=lambda x: x.get("historical_rank", 1e9))
    safe_pool.sort(key=lambda x: x.get("historical_rank", 1e9))

    strategy = (req.strategy or "balanced").lower()
    if strategy == "dream_heavy":
        ratios = (0.35, 0.40, 0.25)
    elif strategy == "safe_first":
        ratios = (0.10, 0.40, 0.50)
    else:
        ratios = (0.20, 0.45, 0.35)

    n_dream = max(1, round(max_choices * ratios[0]))
    n_target = max(1, round(max_choices * ratios[1]))
    n_safe = max(1, max_choices - n_dream - n_target)

    chosen = []
    chosen.extend(dream_pool[:n_dream])
    chosen.extend(target_pool[:n_target])
    chosen.extend(safe_pool[:n_safe])

    # Backfill if any bucket was short
    used_keys = {(c["college_code"], c["branch"]) for c in chosen}
    for extra_pool in (target_pool, safe_pool, dream_pool):
        if len(chosen) >= max_choices:
            break
        for item in extra_pool:
            if len(chosen) >= max_choices:
                break
            k = (item["college_code"], item["branch"])
            if k not in used_keys:
                used_keys.add(k)
                chosen.append(item)

    # Crucial DTE CAP rule: strictly order final Option Form by prestige / lowest cutoff rank first!
    chosen.sort(key=lambda x: x.get("historical_rank") or float("inf"))

    ordered_choices = []
    for idx, c in enumerate(chosen, start=1):
        ordered_choices.append(
            {
                "preference_no": idx,
                "tier": c["tier"],
                **c,
            }
        )

    dream_cnt = sum(1 for c in ordered_choices if c["tier"] == "Dream")
    target_cnt = sum(1 for c in ordered_choices if c["tier"] == "Target")
    safe_cnt = sum(1 for c in ordered_choices if c["tier"] == "Safe")

    warnings = []
    health = 100
    if len(ordered_choices) < 10:
        warnings.append("Short list (< 10 choices): consider adding more cities or branches to avoid non-allotment.")
        health -= 18
    if safe_cnt < 3:
        warnings.append("Fewer than 3 Safe backup options — add at least 3–5 Safe colleges at the bottom of your form.")
        health -= 20
    if dream_cnt == 0 and len(ordered_choices) > 0:
        warnings.append("No Dream choices at the top — adding 3–5 upward-stretch choices maximizes Round 1/2 betterment upside.")
        health -= 10
    if not warnings:
        warnings.append("Optimal DTE Preference Order: Dream choices placed at the top, followed by Target and guaranteed Safe backups.")

    # Server-side Pro/VIP entitlement enforcement (never rely on frontend paywall alone)
    tier = _resolve_entitlement_tier(x_entitlement_token, app_db, authorization)
    is_pro = tier in ("pro", "vip")
    FREE_OPTION_FORM_LIMIT = 10
    returned_choices = ordered_choices if is_pro else ordered_choices[:FREE_OPTION_FORM_LIMIT]
    locked_choices_count = 0 if is_pro else max(0, len(ordered_choices) - len(returned_choices))
    locked_teasers = (
        []
        if is_pro
        else [
            {
                "preference_no": c["preference_no"],
                "tier": c["tier"],
                "city": c["city"],
                "branch": c["branch"],
                "historical_percentile": round(float(c["historical_percentile"]), 2)
                if c.get("historical_percentile") is not None
                else None,
                "nirf_median_lpa": c.get("nirf_median_lpa"),
            }
            for c in ordered_choices[FREE_OPTION_FORM_LIMIT : FREE_OPTION_FORM_LIMIT + 3]
        ]
    )

    return {
        "tier": tier,
        "is_pro": is_pro,
        "locked_choices_count": locked_choices_count,
        "locked_teasers": locked_teasers,
        "total_generated": len(ordered_choices),
        "student": pred_res["student"],
        "strategy": strategy,
        "total_pool_matched": len(pool),
        "counts": {
            "total": len(returned_choices),
            "full_total": len(ordered_choices),
            "dream": dream_cnt,
            "target": target_cnt,
            "safe": safe_cnt,
        },
        "health_score": max(35, health),
        "advice": warnings,
        "choices": returned_choices,
    }


# =====================================================================
# PRO CONVERSION FEATURES: MISTAKE AUDITOR & MULTI-QUOTA SEAT UNLOCKER
# =====================================================================

UNIVERSITY_REGION_CITIES: dict[str, set[str]] = {
    "MU": {
        "Mumbai",
        "Navi Mumbai",
        "Thane",
        "Palghar",
        "Panvel",
        "Kalyan",
        "Vasai",
        "Virar",
        "Ambernath",
        "Badlapur",
        "Karjat",
        "Ratnagiri",
        "Sindhudurg",
        "Raigad",
    },
    "SPPU": {
        "Pune",
        "Nashik",
        "Ahmednagar",
        "Ahilyanagar",
        "Baramati",
        "Talegaon",
        "Lonavala",
        "Avasari",
        "Sangamner",
        "Kopargaon",
    },
    "RTMNU": {
        "Nagpur",
        "Wardha",
        "Bhandara",
        "Chandrapur",
        "Gondia",
        "Ramtek",
    },
    "SUK": {
        "Kolhapur",
        "Sangli",
        "Satara",
        "Karad",
        "Ichalkaranji",
        "Miraj",
        "Jaysingpur",
    },
    "BAMU": {
        "Chhatrapati Sambhajinagar",
        "Aurangabad",
        "Jalna",
        "Beed",
        "Dharashiv",
        "Osmanabad",
    },
    "NMU": {"Jalgaon", "Dhule", "Nandurbar", "Shirpur", "Bhusawal"},
    "SGBAU": {"Amravati", "Akola", "Buldhana", "Yavatmal", "Washim", "Shegaon"},
    "SRTMU": {"Nanded", "Latur", "Parbhani", "Hingoli"},
    "SOLU": {"Solapur", "Pandharpur", "Barshi"},
}


class AuditChoiceInput(BaseModel):
    college_code: str = Field(..., min_length=1, max_length=12)
    branch: str = Field(..., min_length=2, max_length=140)
    choice_code: Optional[str] = Field(default=None, max_length=24)


class OptionFormAuditRequest(BaseModel):
    percentile: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rank: Optional[float] = Field(default=None, ge=1.0, le=500000.0)
    category: str = Field(default="GOPENS", min_length=1, max_length=24)
    income_below_8l: bool = Field(default=True)
    choices: List[AuditChoiceInput] = Field(..., min_length=1, max_length=80)


@app.post("/api/option-form/audit")
def audit_option_form(
    req: OptionFormAuditRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
    """
    CAP Option Form Mistake Auditor & Zero-Tuition TFWS Enhancer.
    Scans a student's preference list for fatal DTE ordering blunders (Safe/lower-cutoff
    colleges placed above Dream/Target colleges, blocking betterment), non-allotment risk,
    duplicate rows, and missed TFWS 100%-tuition-waiver choice codes.
    Server-enforces Free diagnostic summary vs Paid Pro/VIP auto-fix & TFWS injection.
    """
    if req.percentile is None and req.rank is None:
        raise HTTPException(status_code=400, detail="Provide percentile or rank")

    scale = get_rank_scale(db)
    latest_year = scale.latest_year
    use_pct = req.percentile is not None
    student_pct = (
        float(req.percentile) if use_pct else float(scale.rank_to_pct(latest_year, req.rank))
    )
    student_rank = (
        float(scale.pct_to_rank(latest_year, req.percentile)) if use_pct else float(req.rank)
    )
    if not (0 < student_pct <= 100):
        raise HTTPException(status_code=400, detail="Percentile must be between 0 and 100")

    req_cat = (req.category or "GOPENS").upper().strip()
    pred_res = predict_colleges(
        PredictionRequest(
            percentile=student_pct,
            category=req_cat,
        ),
        db,
    )
    pred_lookup: dict[tuple[str, str], dict] = {}
    for p in pred_res.get("predictions", []):
        k = (p["college_code"], p["branch"])
        if k not in pred_lookup:
            pred_lookup[k] = p

    norm_codes = list({_norm_college_code(c.college_code) for c in req.choices if c.college_code})
    raw_rows = (
        db.query(CollegeRecord)
        .filter(
            CollegeRecord.college_code.in_(norm_codes),
            CollegeRecord.percentile.isnot(None),
        )
        .all()
        if norm_codes
        else []
    )

    chain = build_category_chain(req_cat, include_open_fallback=True)
    priority = {cat: i for i, grp in enumerate(chain) for cat in grp}
    requested_family = _direct_family_set(req_cat)
    minority_colleges, _ = _get_college_sets(db)

    # Best cutoff row + official TFWS row per (college_code, branch)
    fallback_course: dict[tuple[str, str], tuple[tuple, Any]] = {}
    tfws_by_course: dict[tuple[str, str], tuple[tuple, Any]] = {}
    for r in raw_rows:
        ckey = (r.college_code, r.branch_name)
        st_prio = _stage_priority(r.stage)
        lang_prio = 1 if str(r.choice_code or "").upper().endswith("L") else 0
        if r.category == "TFWS":
            t_score = (lang_prio, st_prio, -int(r.year or 0), float(r.percentile))
            if ckey not in tfws_by_course or t_score < tfws_by_course[ckey][0]:
                tfws_by_course[ckey] = (t_score, r)
        if r.category in priority:
            f_score = (priority[r.category], lang_prio, st_prio, -int(r.year or 0), float(r.percentile))
            if ckey not in fallback_course or f_score < fallback_course[ckey][0]:
                fallback_course[ckey] = (f_score, r)

    evaluated: List[dict] = []
    seen_pairs: set[tuple[str, str, str]] = set()
    issues: List[dict] = []

    for idx, item in enumerate(req.choices, start=1):
        code = _norm_college_code(item.college_code)
        branch = (sanitize_text(item.branch, max_len=140) or "").strip()
        sub_choice = re.sub(r"[^0-9A-Za-z]", "", str(item.choice_code or "")).upper()[:20]

        dup_key = (code, branch, sub_choice)
        if dup_key in seen_pairs:
            issues.append(
                {
                    "type": "duplicate_choice",
                    "severity": "warning",
                    "preference_no": idx,
                    "title": f"Duplicate Preference at #{idx}",
                    "detail": f"DTE {code} ({branch}) appears multiple times, wasting an Option Form slot.",
                }
            )
            continue
        seen_pairs.add(dup_key)

        matched = pred_lookup.get((code, branch))
        if matched:
            eff_pct = float(matched["historical_percentile"])
            eff_rank = float(matched["historical_rank"])
            college_name = matched["college_name"]
            city = matched["city"]
            choice_code = sub_choice or (matched.get("choice_code") or "")
            basis_cat = matched.get("basis_category") or req_cat
            is_est = bool(matched.get("is_estimate"))
        elif (code, branch) in fallback_course:
            _, r = fallback_course[(code, branch)]
            is_est = r.category not in requested_family
            eff_pct = float(r.percentile)
            if is_est:
                cal_p, _ = _calibrate_cutoff_for_category(
                    req_cat,
                    r.category,
                    eff_pct,
                    None,
                    r.year,
                    is_minority_college=(code in minority_colleges),
                )
                if cal_p is not None:
                    eff_pct = float(cal_p)
            _, eff_rank = _cutoff_ranks(scale, r.year, eff_pct, r.percentile, r.merit_rank, is_est)
            college_name = r.college_name
            city = r.city
            choice_code = sub_choice or (r.choice_code or "")
            basis_cat = r.category
        else:
            continue

        margin_pct = round(student_pct - eff_pct, 2)
        if margin_pct >= 1.2:
            c_tier = "Safe"
        elif margin_pct >= -1.8:
            c_tier = "Target"
        elif margin_pct >= -8.0:
            c_tier = "Dream"
        else:
            c_tier = "Out-of-Reach"

        evaluated.append(
            {
                "submitted_pref": idx,
                "preference_no": idx,
                "college_code": code,
                "college_name": college_name,
                "city": city,
                "branch": branch,
                "choice_code": choice_code,
                "tier": c_tier,
                "historical_percentile": round(eff_pct, 2),
                "historical_rank": int(round(eff_rank)),
                "margin_percentile": margin_pct,
                "basis_category": basis_cat,
                "is_estimate": is_est,
                **get_college_links(code),
                **get_college_insights_summary(code),
            }
        )

    # 1. Detect Ordering Blunders (lower-cutoff college placed ABOVE higher-cutoff college)
    blunder_count = 0
    for i in range(len(evaluated)):
        cur = evaluated[i]
        # Find the highest-prestige (lowest rank) choice placed anywhere BELOW cur
        better_below = [
            later
            for later in evaluated[i + 1 :]
            if later["historical_percentile"] - cur["historical_percentile"] >= 0.40
            and cur["historical_rank"] > later["historical_rank"] * 1.08
        ]
        if better_below:
            best_blocked = min(better_below, key=lambda x: x["historical_rank"])
            blunder_count += 1
            issues.append(
                {
                    "type": "ordering_blunder",
                    "severity": "critical",
                    "preference_no": cur["submitted_pref"],
                    "title": (
                        f"Pref #{cur['submitted_pref']} ({cur['historical_percentile']:.2f}%) "
                        f"blocks higher-cutoff Pref #{best_blocked['submitted_pref']} ({best_blocked['historical_percentile']:.2f}%)"
                    ),
                    "detail": (
                        f"{cur['college_name']} ({cur['branch']}) has a lower cutoff than "
                        f"{best_blocked['college_name']} placed below it. If allotted #{cur['submitted_pref']}, "
                        f"CET Cell permanently deletes #{best_blocked['submitted_pref']} from betterment!"
                    ),
                }
            )

    # 2. Detect Missing Official TFWS Zero-Tuition Choice Codes
    tfws_injections: List[dict] = []
    submitted_tfws_pairs = {
        (e["college_code"], e["branch"])
        for e in evaluated
        if str(e.get("choice_code") or "").upper().endswith("T") or req_cat == "TFWS"
    }
    verified_tuition_at_stake = 0

    if req.income_below_8l and req_cat != "TFWS":
        for e in evaluated:
            ckey = (e["college_code"], e["branch"])
            if ckey in submitted_tfws_pairs or ckey not in tfws_by_course:
                continue
            _, tr = tfws_by_course[ckey]
            tfws_pct = round(float(tr.percentile), 2)
            # Reachable or realistic stretch TFWS seat (within 3.5 %ile of student's score)
            if tfws_pct <= student_pct + 3.5:
                _, tfws_rnk = _cutoff_ranks(
                    scale, tr.year, tfws_pct, tr.percentile, tr.merit_rank, False
                )
                ins_raw = VERIFIED_COLLEGE_INSIGHTS.get(e["college_code"])
                four_yr_tuition_saved = (
                    int(round(ins_raw["annual_open_inr"] * 0.87 * 4)) if ins_raw else None
                )
                if four_yr_tuition_saved:
                    verified_tuition_at_stake = max(verified_tuition_at_stake, four_yr_tuition_saved)
                tfws_code = tr.choice_code or f"{e['choice_code']}T"
                tfws_injections.append(
                    {
                        "college_code": e["college_code"],
                        "college_name": e["college_name"],
                        "city": e["city"],
                        "branch": e["branch"],
                        "choice_code": tfws_code,
                        "tier": "Safe" if student_pct >= tfws_pct + 1.0 else ("Target" if student_pct >= tfws_pct - 1.5 else "Dream"),
                        "historical_percentile": tfws_pct,
                        "historical_rank": int(round(tfws_rnk)),
                        "margin_percentile": round(student_pct - tfws_pct, 2),
                        "basis_category": "TFWS",
                        "is_estimate": False,
                        "four_year_tuition_saved_inr": four_yr_tuition_saved,
                        **get_college_links(e["college_code"]),
                        **get_college_insights_summary(e["college_code"]),
                    }
                )
                issues.append(
                    {
                        "type": "missing_tfws_code",
                        "severity": "high",
                        "preference_no": e["submitted_pref"],
                        "title": f"Missing TFWS Zero-Tuition Code ({tfws_code}) above Pref #{e['submitted_pref']}",
                        "detail": (
                            f"{e['college_name']} ({e['branch']}) offers an official TFWS seat closing at "
                            f"{tfws_pct:.2f}%ile"
                            + (
                                f" — saves ₹{four_yr_tuition_saved:,} in 4-year tuition!"
                                if four_yr_tuition_saved
                                else " — waives 100% of FRA Tuition Fees!"
                            )
                        ),
                    }
                )

    # 3. Check Safe Backup Coverage & Unrealistic Top Slots
    safe_backups = sum(1 for e in evaluated if e["tier"] in ("Safe",) or e["margin_percentile"] >= 0.5)
    out_of_reach = [e for e in evaluated if e["tier"] == "Out-of-Reach"]

    if safe_backups < 3:
        issues.insert(
            0,
            {
                "type": "insufficient_safe_backups",
                "severity": "critical",
                "preference_no": None,
                "title": f"High Non-Allotment Risk: Only {safe_backups} Safe Backup(s)",
                "detail": "Include at least 3–5 Safe backup courses where your score exceeds the historical cutoff by +0.5%ile or more.",
            },
        )
    for oor in out_of_reach[:3]:
        issues.append(
            {
                "type": "unrealistic_reach",
                "severity": "medium",
                "preference_no": oor["submitted_pref"],
                "title": f"Pref #{oor['submitted_pref']} is {abs(oor['margin_percentile']):.2f}%ile above your score",
                "detail": f"{oor['college_name']} ({oor['branch']}) closed at {oor['historical_percentile']:.2f}%ile.",
            }
        )

    # Build Optimal Auto-Fixed + TFWS-Injected List
    combined_for_optimal: List[dict] = []
    tfws_map = {(t["college_code"], t["branch"]): t for t in tfws_injections}
    for e in evaluated:
        t_row = tfws_map.get((e["college_code"], e["branch"]))
        if t_row:
            combined_for_optimal.append({**t_row, "is_tfws_injected": True})
        combined_for_optimal.append({**e, "is_tfws_injected": False})

    # Sort strictly by prestige / cutoff rank ascending; for identical college+branch keep TFWS immediately above regular!
    base_rank_by_pair = {
        (e["college_code"], e["branch"]): e["historical_rank"] for e in evaluated
    }
    combined_for_optimal.sort(
        key=lambda x: (
            base_rank_by_pair.get((x["college_code"], x["branch"]), x["historical_rank"]),
            0 if x.get("basis_category") == "TFWS" else 1,
            x["historical_rank"],
        )
    )
    optimized_choices = [
        {**row, "preference_no": idx}
        for idx, row in enumerate(combined_for_optimal[:80], start=1)
    ]

    penalty = (
        blunder_count * 18
        + len(tfws_injections) * 7
        + (25 if safe_backups < 3 else 0)
        + len(out_of_reach) * 5
    )
    safety_score = max(18, min(100, 100 - penalty))
    risk_level = (
        "Critical"
        if safety_score < 55
        else ("High" if safety_score < 75 else ("Moderate" if safety_score < 90 else "Optimal"))
    )

    tier = _resolve_entitlement_tier(x_entitlement_token, app_db, authorization)
    is_pro = tier in ("pro", "vip")

    return {
        "tier": tier,
        "is_pro": is_pro,
        "student": {
            "percentile": round(student_pct, 4),
            "rank": int(round(student_rank)),
            "category": req_cat,
            "rank_scale_year": latest_year,
        },
        "safety_score": safety_score,
        "risk_level": risk_level,
        "summary": {
            "submitted_count": len(evaluated),
            "total_issues": len(issues),
            "ordering_blunders": blunder_count,
            "missing_tfws_codes": len(tfws_injections),
            "safe_backups": safe_backups,
            "out_of_reach_count": len(out_of_reach),
            "verified_tuition_at_stake_inr": verified_tuition_at_stake,
            "optimized_total_choices": len(optimized_choices),
            "locked_issues_count": 0 if is_pro else max(0, len(issues) - 1),
            "locked_tfws_count": 0 if is_pro else len(tfws_injections),
        },
        "issues": issues if is_pro else issues[:1],
        "tfws_injections": tfws_injections if is_pro else [],
        "optimized_choices": optimized_choices if is_pro else [],
    }


class QuotaOptimizerRequest(BaseModel):
    percentile: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    rank: Optional[float] = Field(default=None, ge=1.0, le=500000.0)
    base_category: str = Field(default="GOPENS", min_length=1, max_length=24)
    gender: str = Field(default="male", max_length=12)
    home_university: str = Field(default="SPPU", max_length=16)
    income_below_8l: bool = Field(default=True)
    is_minority: bool = Field(default=False)
    branches: Optional[List[str]] = Field(default=None, max_length=50)
    cities: Optional[List[str]] = Field(default=None, max_length=50)


@app.post("/api/quota-optimizer")
def quota_seat_optimizer(
    req: QuotaOptimizerRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
    """
    Multi-Quota & Hidden Seat Pool Unlocker.
    Simultaneously scans all CAP seat pools a student legally qualifies for
    (Home University 70% 'H', Other Univ 'O', Ladies 30% Horizontal 'L',
    TFWS 100% Tuition Waiver, EWS, and Minority 'MI') against standard State-Level
    cutoffs to uncover newly reachable colleges and zero-tuition seats.
    Server-enforces Free Top-3 preview + anonymized teasers vs Paid Pro/VIP full list.
    """
    if req.percentile is None and req.rank is None:
        raise HTTPException(status_code=400, detail="Provide percentile or rank")

    scale = get_rank_scale(db)
    latest_year = scale.latest_year
    use_pct = req.percentile is not None
    student_pct = (
        float(req.percentile) if use_pct else float(scale.rank_to_pct(latest_year, req.rank))
    )
    student_rank = (
        float(scale.pct_to_rank(latest_year, req.percentile)) if use_pct else float(req.rank)
    )
    if not (0 < student_pct <= 100):
        raise HTTPException(status_code=400, detail="Percentile must be between 0 and 100")

    raw_cat = (req.base_category or "GOPENS").upper().strip()
    is_female = (req.gender or "male").strip().lower() == "female" or raw_cat.startswith("L")
    m_cat = _CAT_RE.match(raw_cat)
    caste = m_cat.group(2) if m_cat else ("OPEN" if raw_cat in ("GOPENS", "EWS", "TFWS", "MI") else raw_cat)

    home_univ = (req.home_university or "SPPU").upper().strip()
    home_cities = UNIVERSITY_REGION_CITIES.get(home_univ, set())

    # Build candidate category universe to query once from DB
    query_cats: set[str] = {"GOPENS", "GOPENH", "GOPENO"}
    if caste in ("OBC", "SEBC", "SC", "ST", "VJ", "NT1", "NT2", "NT3"):
        query_cats.update({f"G{caste}S", f"G{caste}H", f"G{caste}O"})
    if is_female:
        query_cats.update({"LOPENS", "LOPENH", "LOPENO"})
        if caste in ("OBC", "SEBC", "SC", "ST", "VJ", "NT1", "NT2", "NT3"):
            query_cats.update({f"L{caste}S", f"L{caste}H", f"L{caste}O"})
    if req.income_below_8l:
        query_cats.add("TFWS")
        if caste == "OPEN" or raw_cat == "EWS":
            query_cats.add("EWS")
    if req.is_minority or raw_cat == "MI":
        query_cats.add("MI")

    baseline_state_cat = f"G{caste}S" if caste in ("OBC", "SEBC", "SC", "ST", "VJ", "NT1", "NT2", "NT3") else "GOPENS"
    query_cats.add(baseline_state_cat)

    query = db.query(
        CollegeRecord.choice_code,
        CollegeRecord.college_code,
        CollegeRecord.college_name,
        CollegeRecord.city,
        CollegeRecord.branch_name,
        CollegeRecord.category,
        CollegeRecord.stage,
        CollegeRecord.percentile,
        CollegeRecord.merit_rank,
        CollegeRecord.year,
        CollegeRecord.round_number,
    ).filter(
        CollegeRecord.category.in_(list(query_cats)),
        CollegeRecord.percentile.isnot(None),
    )

    target_branches = [b.strip() for b in (req.branches or []) if b and b.strip()]
    target_cities = [c.strip() for c in (req.cities or []) if c and c.strip()]
    quota_cache_key = (
        get_cutoff_db_fingerprint(),
        tuple(sorted(query_cats)),
        tuple(sorted(target_branches)),
        tuple(sorted(target_cities)),
        bool(is_female),
    )
    cached_quota = None
    with _QUERY_CACHE_LOCK:
        cached_quota = _QUOTA_CACHE.get(quota_cache_key)
        if cached_quota is not None:
            _QUOTA_CACHE.move_to_end(quota_cache_key)

    if cached_quota is not None:
        course_pools, course_meta = cached_quota
    else:
        if target_branches:
            query = query.filter(CollegeRecord.branch_name.in_(target_branches))
        if target_cities:
            query = query.filter(CollegeRecord.city.in_(target_cities))
        if not is_female:
            query = query.filter(~CollegeRecord.college_code.in_(list(WOMENS_ONLY_COLLEGES)))

        # Group best closing cutoff per (college_code, branch_name, category), preferring standard choice code, Stage I/MH & latest year
        course_pools: dict[tuple[str, str], dict[str, Any]] = {}
        course_meta: dict[tuple[str, str], dict[str, str]] = {}
        for r in query.all():
            if not is_female and (
                _norm_college_code(r.college_code) in WOMENS_ONLY_COLLEGES
                or str(r.choice_code or "").upper().endswith("F")
            ):
                continue
            ckey = (r.college_code, r.branch_name)
            lang_prio = 1 if str(r.choice_code or "").upper().endswith("L") else 0
            st_prio = _stage_priority(r.stage)
            score = (lang_prio, st_prio, -int(r.year or 0), float(r.percentile))
            cat_map = course_pools.setdefault(ckey, {})
            if r.category not in cat_map or score < cat_map[r.category][0]:
                cat_map[r.category] = (score, r)
            if ckey not in course_meta:
                course_meta[ckey] = {
                    "college_code": r.college_code,
                    "college_name": r.college_name,
                    "city": r.city or "",
                    "branch": r.branch_name,
                }
        with _QUERY_CACHE_LOCK:
            _QUOTA_CACHE[quota_cache_key] = (course_pools, course_meta)
            _QUOTA_CACHE.move_to_end(quota_cache_key)
            while len(_QUOTA_CACHE) > _QUOTA_CACHE_MAX:
                _QUOTA_CACHE.popitem(last=False)

    opportunities: List[dict] = []
    for ckey, cat_map in course_pools.items():
        meta = course_meta[ckey]
        city = meta["city"]
        code = meta["college_code"]
        in_home_univ = (city in home_cities) if home_cities else False

        # Determine baseline State-Level cutoff for comparison
        base_entry = cat_map.get(baseline_state_cat) or cat_map.get("GOPENS")
        base_pct = float(base_entry[1].percentile) if base_entry else None

        # Determine which alternate pools are legally valid AT THIS SPECIFIC COLLEGE
        eligible_alt_cats: List[tuple[str, str]] = []
        if home_univ != "ALL":
            if in_home_univ:
                eligible_alt_cats.append(("GOPENH", "Home University (70% Quota)"))
                if caste != "OPEN":
                    eligible_alt_cats.append((f"G{caste}H", f"Home Univ {caste} Quota"))
            else:
                eligible_alt_cats.append(("GOPENO", "Other-Than-Home Univ Quota"))
                if caste != "OPEN":
                    eligible_alt_cats.append((f"G{caste}O", f"Other Univ {caste} Quota"))

        if is_female:
            eligible_alt_cats.append(("LOPENS", "Ladies 30% State Quota"))
            if caste != "OPEN":
                eligible_alt_cats.append((f"L{caste}S", f"Ladies 30% {caste} Quota"))
            if home_univ != "ALL":
                if in_home_univ:
                    eligible_alt_cats.append(("LOPENH", "Ladies + Home Univ Quota"))
                    if caste != "OPEN":
                        eligible_alt_cats.append((f"L{caste}H", f"Ladies + Home Univ {caste}"))
                else:
                    eligible_alt_cats.append(("LOPENO", "Ladies + Other Univ Quota"))
                    if caste != "OPEN":
                        eligible_alt_cats.append((f"L{caste}O", f"Ladies + Other Univ {caste}"))

        if req.income_below_8l and (caste == "OPEN" or raw_cat == "EWS"):
            eligible_alt_cats.append(("EWS", "EWS 10% Economically Weaker Quota"))
        if req.is_minority or raw_cat == "MI":
            eligible_alt_cats.append(("MI", "Minority 51% Institute Quota"))

        # 1. Check best cutoff-lowering seat pool (H / L / EWS / MI / Women's College)
        best_alt = None
        for alt_cat, pool_label in eligible_alt_cats:
            if alt_cat == baseline_state_cat or alt_cat not in cat_map:
                continue
            _, ar = cat_map[alt_cat]
            alt_pct = float(ar.percentile)
            # Must be reachable or realistic Target (within 1.5 %ile)
            if alt_pct > student_pct + 1.5:
                continue
            is_womens_unlock = is_female and code in WOMENS_ONLY_COLLEGES
            gain = round((base_pct - alt_pct), 2) if base_pct is not None else 0.0
            if gain >= 0.25 or (base_pct is None and is_womens_unlock) or (base_pct is None and alt_cat == "MI"):
                cand = (alt_pct, -gain, alt_cat, pool_label, ar, gain)
                if best_alt is None or cand[1] < best_alt[1]:
                    best_alt = cand

        if best_alt is not None:
            alt_pct, _, alt_cat, pool_label, ar, gain = best_alt
            _, alt_rnk = _cutoff_ranks(scale, ar.year, alt_pct, ar.percentile, ar.merit_rank, False)
            newly_unlocked = (
                (base_pct is None)
                or (base_pct > student_pct and alt_pct <= student_pct)
            )
            pool_family = (
                "ladies"
                if alt_cat.startswith("L") or code in WOMENS_ONLY_COLLEGES
                else ("home_univ" if alt_cat.endswith("H") else ("ews_mi" if alt_cat in ("EWS", "MI") else "other_univ"))
            )
            ins_raw = VERIFIED_COLLEGE_INSIGHTS.get(code)
            net_yr, scheme_lbl = (
                _compute_maharashtra_net_fee(
                    ins_raw["annual_open_inr"], alt_cat, req.gender, req.income_below_8l
                )
                if ins_raw
                else (None, None)
            )
            four_yr_saved = (
                max(0, (ins_raw["annual_open_inr"] - net_yr) * 4)
                if (ins_raw and net_yr is not None)
                else None
            )
            opportunities.append(
                {
                    **meta,
                    "opportunity_type": "quota_upgrade",
                    "pool_family": pool_family,
                    "unlocked_category": alt_cat,
                    "pool_label": pool_label,
                    "choice_code": ar.choice_code,
                    "baseline_category": baseline_state_cat,
                    "baseline_percentile": round(base_pct, 2) if base_pct is not None else None,
                    "unlocked_percentile": round(alt_pct, 2),
                    "unlocked_rank": int(round(alt_rnk)),
                    "cutoff_gain_pct": gain,
                    "margin_percentile": round(student_pct - alt_pct, 2),
                    "is_newly_unlocked": newly_unlocked,
                    "year": ar.year,
                    "round_number": ar.round_number,
                    "four_year_fee_saved_inr": four_yr_saved,
                    "scheme_applied": scheme_lbl,
                    **get_college_links(code),
                    **get_college_insights_summary(code),
                    **get_course_intake(code, meta["branch"], ar.choice_code),
                }
            )

        # 2. Check official TFWS Zero-Tuition Seat Pool (100% Tuition Waiver!)
        if req.income_below_8l and "TFWS" in cat_map:
            _, tr = cat_map["TFWS"]
            tfws_pct = float(tr.percentile)
            if tfws_pct <= student_pct + 1.2:
                _, tfws_rnk = _cutoff_ranks(
                    scale, tr.year, tfws_pct, tr.percentile, tr.merit_rank, False
                )
                ins_raw = VERIFIED_COLLEGE_INSIGHTS.get(code)
                four_yr_tuition_saved = (
                    int(round(ins_raw["annual_open_inr"] * 0.87 * 4)) if ins_raw else None
                )
                opportunities.append(
                    {
                        **meta,
                        "opportunity_type": "tfws_waiver",
                        "pool_family": "tfws",
                        "unlocked_category": "TFWS",
                        "pool_label": "TFWS 100% Tuition Fee Waiver",
                        "choice_code": tr.choice_code,
                        "baseline_category": baseline_state_cat,
                        "baseline_percentile": round(base_pct, 2) if base_pct is not None else None,
                        "unlocked_percentile": round(tfws_pct, 2),
                        "unlocked_rank": int(round(tfws_rnk)),
                        "cutoff_gain_pct": round((base_pct - tfws_pct), 2) if base_pct is not None else 0.0,
                        "margin_percentile": round(student_pct - tfws_pct, 2),
                        "is_newly_unlocked": tfws_pct <= student_pct,
                        "year": tr.year,
                        "round_number": tr.round_number,
                        "four_year_fee_saved_inr": four_yr_tuition_saved,
                        "scheme_applied": "TFWS 100% Tuition Fee Waiver",
                        **get_college_links(code),
                        **get_college_insights_summary(code),
                        **get_course_intake(code, meta["branch"], tr.choice_code),
                    }
                )

    # Prioritize newly unlocked & high-prestige colleges (lowest unlocked_rank first)
    opportunities.sort(
        key=lambda x: (
            0 if x["margin_percentile"] >= 0 else 1,
            0 if (x["is_newly_unlocked"] or x["pool_family"] == "tfws") else 1,
            x["unlocked_rank"],
        )
    )

    tier = _resolve_entitlement_tier(x_entitlement_token, app_db, authorization)
    is_pro = tier in ("pro", "vip")
    FREE_QUOTA_LIMIT = 3

    newly_unlocked_cnt = sum(
        1 for x in opportunities if x["opportunity_type"] == "quota_upgrade" and x["is_newly_unlocked"]
    )
    tfws_cnt = sum(1 for x in opportunities if x["pool_family"] == "tfws")
    home_cnt = sum(1 for x in opportunities if x["pool_family"] == "home_univ")
    ladies_cnt = sum(1 for x in opportunities if x["pool_family"] == "ladies")
    max_gain = max((x["cutoff_gain_pct"] for x in opportunities), default=0.0)
    max_savings = max(
        (x["four_year_fee_saved_inr"] or 0 for x in opportunities),
        default=0,
    )

    returned = opportunities[:80] if is_pro else opportunities[:FREE_QUOTA_LIMIT]
    locked_count = 0 if is_pro else max(0, len(opportunities) - len(returned))
    locked_teasers = (
        []
        if is_pro
        else [
            {
                "city": x["city"],
                "branch": x["branch"],
                "pool_label": x["pool_label"],
                "unlocked_category": x["unlocked_category"],
                "unlocked_percentile": x["unlocked_percentile"],
                "cutoff_gain_pct": x["cutoff_gain_pct"],
                "is_newly_unlocked": x["is_newly_unlocked"],
                "four_year_fee_saved_inr": x["four_year_fee_saved_inr"],
            }
            for x in opportunities[FREE_QUOTA_LIMIT : FREE_QUOTA_LIMIT + 3]
        ]
    )

    return {
        "tier": tier,
        "is_pro": is_pro,
        "student": {
            "percentile": round(student_pct, 4),
            "rank": int(round(student_rank)),
            "base_category": baseline_state_cat,
            "gender": "female" if is_female else "male",
            "home_university": home_univ,
            "rank_scale_year": latest_year,
        },
        "summary": {
            "total_opportunities": len(opportunities),
            "newly_unlocked_colleges": newly_unlocked_cnt,
            "tfws_zero_tuition_seats": tfws_cnt,
            "home_univ_upgrades": home_cnt,
            "ladies_quota_upgrades": ladies_cnt,
            "max_cutoff_advantage_pct": round(max_gain, 2),
            "max_verified_4yr_savings_inr": max_savings,
            "locked_count": locked_count,
        },
        "locked_teasers": locked_teasers,
        "results": returned,
    }


# =====================================================================
# MONETIZATION, GPAY (9920627188) ORDERS, LEADS & ADMIN REVENUE API
# =====================================================================

class PaymentSubmitRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=10, max_length=20)
    email: Optional[str] = Field(default=None, max_length=120)
    plan: str = Field(..., max_length=16)  # "pro" or "vip"
    utr_number: str = Field(..., min_length=8, max_length=30)
    notes: Optional[str] = Field(default=None, max_length=300)


class LeadSubmitRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=10, max_length=20)
    score_info: Optional[str] = Field(default=None, max_length=80)
    category: Optional[str] = Field(default=None, max_length=40)
    preferred_branch: Optional[str] = Field(default=None, max_length=120)
    message: Optional[str] = Field(default=None, max_length=600)


class AdminLoginRequest(BaseModel):
    pin: str = Field(..., min_length=4, max_length=64)


class AdminStatusUpdateRequest(BaseModel):
    status: str = Field(..., max_length=20)
    notes: Optional[str] = Field(default=None, max_length=300)


class AdminKeyGenerateRequest(BaseModel):
    full_name: str = Field(..., max_length=100)
    phone: str = Field(..., max_length=20)
    email: Optional[str] = Field(default=None, max_length=120)
    plan: str = Field(default="pro", max_length=16)
    notes: Optional[str] = Field(default="Direct GPay / WhatsApp Payment", max_length=300)


class EntitlementVerifyRequest(BaseModel):
    entitlement_token: str = Field(..., min_length=10, max_length=512)


class AdminRoleUpdateRequest(BaseModel):
    role: str = Field(..., max_length=24)  # student | counsellor | admin | super_admin
    is_active: Optional[bool] = Field(default=None)
    reason: Optional[str] = Field(default=None, max_length=400)
    send_email: bool = Field(default=True)
    resend_notice: bool = Field(default=False)


class ExportAuditRequest(BaseModel):
    export_type: str = Field(..., min_length=2, max_length=64)
    format: str = Field(default="csv", max_length=16)
    record_count: int = Field(default=0, ge=0, le=50000)


def _is_token_revoked(jti: Optional[str], db: Session) -> bool:
    if not jti:
        return False
    return (
        db.query(RevokedToken.id)
        .filter(RevokedToken.jti == jti)
        .first()
        is not None
    )


def _revoke_token(jti: Optional[str], scope: str, exp: int, db: Session) -> None:
    if not jti:
        return
    try:
        now_ts = int(time.time())
        db.query(RevokedToken).filter(RevokedToken.expires_at < now_ts).delete()
        exists = db.query(RevokedToken.id).filter(RevokedToken.jti == jti).first()
        if not exists:
            db.add(
                RevokedToken(
                    jti=jti,
                    scope=scope,
                    expires_at=int(exp or (now_ts + 3600)),
                )
            )
        db.commit()
    except Exception:
        db.rollback()


def _safe_float(val: Any, min_v: float = 0.0, max_v: float = 1_000_000.0) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
        if num != num or num < min_v or num > max_v:
            return None
        return round(num, 4)
    except Exception:
        return None


def _require_admin(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    x_admin_pin: Optional[str] = Header(default=None),
    app_db: Session = Depends(get_app_db),
) -> dict:
    ip = get_client_ip(request)
    locked_sec = admin_guard.check_locked(ip)
    if locked_sec is not None:
        log_security_event(
            app_db,
            event_type="admin_access_locked",
            outcome="blocked",
            severity="warning",
            target_resource=request.url.path,
            request=request,
            details=f"Lockout active ({locked_sec}s remaining)",
        )
        raise HTTPException(
            status_code=429,
            detail=f"Too many failed admin login attempts. Try again in {locked_sec}s.",
            headers={"Retry-After": str(locked_sec)},
        )

    # 1. Preferred: Signed Bearer token (Admin session token OR live-DB verified Google admin/super_admin)
    if authorization and authorization.lower().startswith("bearer "):
        tok = authorization[7:].strip()

        admin_payload = verify_admin_token(tok)
        if admin_payload:
            jti = admin_payload.get("jti")
            if _is_token_revoked(jti, app_db):
                log_security_event(
                    app_db,
                    event_type="revoked_admin_token_rejected",
                    outcome="blocked",
                    severity="warning",
                    actor_identity=admin_payload.get("actor"),
                    actor_role=admin_payload.get("role"),
                    target_resource=request.url.path,
                    request=request,
                )
                raise HTTPException(
                    status_code=401,
                    detail="Admin session has been signed out or revoked. Please log in again.",
                )
            admin_guard.reset(ip)
            return {
                "actor": admin_payload.get("actor") or "admin_pin",
                "role": admin_payload.get("role") or "super_admin",
                "user_id": None,
                "jti": jti,
                "exp": int(admin_payload.get("exp") or 0),
                "scope": "admin",
            }

        # Verify Google User token against live DB role (never trust client-supplied role!)
        user_payload = verify_user_token(tok)
        if user_payload:
            jti = user_payload.get("jti")
            if _is_token_revoked(jti, app_db):
                raise HTTPException(
                    status_code=401,
                    detail="Session has been revoked. Please sign in again.",
                )
            user = (
                app_db.query(UserAccount)
                .filter(UserAccount.id == user_payload.get("uid"))
                .first()
            )
            if (
                user
                and user.is_active
                and int(user_payload.get("tv") or 0) == int(user.token_version or 1)
            ):
                if user.role in ("admin", "super_admin"):
                    admin_guard.reset(ip)
                    return {
                        "actor": user.email,
                        "role": user.role,
                        "user_id": user.id,
                        "jti": jti,
                        "exp": int(user_payload.get("exp") or 0),
                        "scope": "user",
                    }
                log_security_event(
                    app_db,
                    event_type="rbac_privilege_escalation_blocked",
                    outcome="blocked",
                    severity="critical",
                    actor_identity=user.email,
                    actor_role=user.role,
                    target_resource=request.url.path,
                    request=request,
                    details=f"Role '{user.role}' attempted to access admin endpoint",
                )
                raise HTTPException(
                    status_code=403,
                    detail="Forbidden: Administrator role required.",
                )

    # 2. Legacy X-Admin-Pin header is DISABLED in production (forces Bearer tokens from /api/admin/login)
    if x_admin_pin and not is_production_runtime() and verify_admin_secret(x_admin_pin):
        admin_guard.reset(ip)
        return {
            "actor": "dev_admin_pin",
            "role": "super_admin",
            "user_id": None,
            "jti": None,
            "exp": 0,
            "scope": "dev_header",
        }

    remaining = admin_guard.record_failure(ip)
    log_security_event(
        app_db,
        event_type="admin_auth_failed",
        outcome="failure" if remaining > 0 else "blocked",
        severity="warning" if remaining > 0 else "critical",
        target_resource=request.url.path,
        request=request,
        details=f"Invalid admin credentials ({remaining} attempt(s) remaining)",
    )
    if remaining <= 0:
        raise HTTPException(
            status_code=429,
            detail="Account temporarily locked due to repeated invalid credentials.",
            headers={"Retry-After": "900"},
        )
    raise HTTPException(status_code=401, detail="Invalid Admin credentials")


def _require_super_admin(
    request: Request,
    admin_ctx: dict = Depends(_require_admin),
    app_db: Session = Depends(get_app_db),
) -> dict:
    if admin_ctx.get("role") != "super_admin":
        log_security_event(
            app_db,
            event_type="rbac_superadmin_denied",
            outcome="blocked",
            severity="critical",
            actor_identity=admin_ctx.get("actor"),
            actor_role=admin_ctx.get("role"),
            target_resource=request.url.path,
            request=request,
            details="Super-Admin privileges required",
        )
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Super-Admin privileges required for this operation.",
        )
    return admin_ctx


@app.post("/api/admin/login")
def admin_login(
    req: AdminLoginRequest,
    request: Request,
    app_db: Session = Depends(get_app_db),
):
    if is_production_runtime() and not is_admin_pin_configured():
        log_security_event(
            app_db,
            event_type="admin_login_misconfigured",
            outcome="blocked",
            severity="critical",
            target_resource="/api/admin/login",
            request=request,
            details="Production PIN login blocked: set CAP_ADMIN_PIN_HASH or strong CAP_ADMIN_PIN (>=8 chars)",
        )
        raise HTTPException(
            status_code=503,
            detail=(
                "Admin PIN login is locked down in production until CAP_ADMIN_PIN_HASH "
                "(or a non-default 8+ character CAP_ADMIN_PIN) is configured in Render. "
                "Authorized Super-Admins can also sign in with Google."
            ),
        )

    ip = get_client_ip(request)
    locked_sec = admin_guard.check_locked(ip)
    if locked_sec is not None:
        log_security_event(
            app_db,
            event_type="admin_login_locked",
            outcome="blocked",
            severity="warning",
            target_resource="/api/admin/login",
            request=request,
            details=f"Lockout active ({locked_sec}s remaining)",
        )
        raise HTTPException(
            status_code=429,
            detail=f"Too many failed attempts. Locked for {locked_sec} seconds.",
            headers={"Retry-After": str(locked_sec)},
        )
    if not verify_admin_secret(req.pin):
        remaining = admin_guard.record_failure(ip)
        log_security_event(
            app_db,
            event_type="admin_login_failed",
            outcome="failure" if remaining > 0 else "blocked",
            severity="warning" if remaining > 0 else "critical",
            target_resource="/api/admin/login",
            request=request,
            details=f"Invalid PIN ({remaining} attempt(s) left before lockout)",
        )
        if remaining <= 0:
            raise HTTPException(
                status_code=429,
                detail="Too many failed attempts. Admin login temporarily locked for 15 minutes.",
                headers={"Retry-After": "900"},
            )
        raise HTTPException(
            status_code=401,
            detail=f"Invalid Admin PIN ({remaining} attempt(s) remaining before lockout).",
        )
    admin_guard.reset(ip)
    token, expires_in = issue_admin_token(
        ttl_seconds=3600, role="super_admin", actor="admin_pin"
    )
    log_security_event(
        app_db,
        event_type="admin_login_success",
        outcome="success",
        severity="info",
        actor_identity="admin_pin",
        actor_role="super_admin",
        target_resource="/api/admin/login",
        request=request,
    )
    return {
        "token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "role": "super_admin",
    }


@app.post("/api/admin/logout")
def admin_logout(
    request: Request,
    admin_ctx: dict = Depends(_require_admin),
    app_db: Session = Depends(get_app_db),
):
    _revoke_token(
        admin_ctx.get("jti"),
        admin_ctx.get("scope") or "admin",
        int(admin_ctx.get("exp") or 0),
        app_db,
    )
    log_security_event(
        app_db,
        event_type="admin_logout",
        outcome="success",
        severity="info",
        actor_identity=admin_ctx.get("actor"),
        actor_role=admin_ctx.get("role"),
        target_resource="/api/admin/logout",
        request=request,
    )
    return {"logged_out": True}


def _generate_access_key(plan: str) -> str:
    # 48 bits of cryptographic entropy (281+ trillion combinations) — immune to guessing/enumeration
    prefix = "CAP-VIP" if plan == "vip" else "CAP-PRO"
    raw = secrets.token_hex(6).upper()
    return f"{prefix}-{raw[:4]}-{raw[4:8]}-{raw[8:12]}"


@app.get("/api/monetization/config")
def get_monetization_config():
    rzp_id, rzp_secret = get_razorpay_credentials()
    rzp_enabled = bool(rzp_id and rzp_secret)
    return {
        "gpay_number": GPAY_NUMBER,
        "whatsapp_number": f"91{GPAY_NUMBER}",
        "payee_label": "CAP Compass Counselling",
        "razorpay_enabled": rzp_enabled,
        "razorpay_key_id": rzp_id if rzp_enabled else None,
        "plans": PLAN_CATALOG,
    }


class RazorpayCreateOrderRequest(BaseModel):
    plan: str = Field(..., max_length=16)
    full_name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=10, max_length=20)
    email: Optional[str] = Field(default=None, max_length=120)


class RazorpayVerifyRequest(BaseModel):
    razorpay_order_id: str = Field(..., min_length=6, max_length=80)
    razorpay_payment_id: str = Field(..., min_length=6, max_length=80)
    razorpay_signature: str = Field(..., min_length=32, max_length=160)


@app.post("/api/payments/razorpay/create-order")
def create_razorpay_order(
    req: RazorpayCreateOrderRequest,
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_app_db),
):
    rzp_id, rzp_secret = get_razorpay_credentials()
    if not (rzp_id and rzp_secret):
        raise HTTPException(
            status_code=503,
            detail="Instant Razorpay Checkout is not configured yet. Please use UPI/GPay payment option.",
        )

    plan_id = (req.plan or "").strip().lower()
    if plan_id not in PLAN_CATALOG:
        raise HTTPException(status_code=400, detail="Plan must be 'pro' or 'vip'")

    full_name = sanitize_text(req.full_name, max_len=100) or ""
    phone = re.sub(r"\D+", "", req.phone or "")
    authed_email = extract_authenticated_user_email(authorization, db)
    clean_email = authed_email or sanitize_email(req.email)
    if len(full_name) < 2:
        raise HTTPException(status_code=400, detail="Please enter your full name")
    if len(phone) < 10 or len(phone) > 15:
        raise HTTPException(status_code=400, detail="Please enter a valid 10-digit mobile number")

    # Duplicate active-plan guard: prevent double-charging if account already owns this tier (or VIP)
    if authed_email:
        active_order = (
            db.query(PaymentOrder)
            .filter(
                func.lower(PaymentOrder.email) == authed_email,
                PaymentOrder.status == "approved",
            )
            .order_by(desc(PaymentOrder.approved_at), desc(PaymentOrder.created_at))
            .first()
        )
        if active_order and (active_order.plan == "vip" or active_order.plan == plan_id):
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Your Google account ({authed_email}) already has an active "
                    f"{PLAN_CATALOG.get(active_order.plan, {}).get('name', active_order.plan.upper())} "
                    f"(Key: {active_order.access_key}). Open 'Activate Key' or refresh your account to restore it without paying again."
                ),
            )

    amount_inr = int(PLAN_CATALOG[plan_id]["amount_inr"])
    amount_paise = amount_inr * 100

    access_key = _generate_access_key(plan_id)
    while db.query(PaymentOrder).filter(PaymentOrder.access_key == access_key).first():
        access_key = _generate_access_key(plan_id)

    # Create order directly via Razorpay REST API (strictly server-controlled amount)
    auth_raw = base64.b64encode(f"{rzp_id}:{rzp_secret}".encode("utf-8")).decode("ascii")
    rzp_payload = json.dumps(
        {
            "amount": amount_paise,
            "currency": "INR",
            "receipt": access_key[:40],
            "notes": {
                "plan": plan_id,
                "access_key": access_key,
                "full_name": full_name[:80],
                "phone": phone[-10:],
                "email": clean_email or "",
            },
        }
    ).encode("utf-8")

    rzp_req = urllib.request.Request(
        "https://api.razorpay.com/v1/orders",
        data=rzp_payload,
        headers={
            "Authorization": f"Basic {auth_raw}",
            "Content-Type": "application/json",
            "User-Agent": "CAP-Compass-Payments/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(rzp_req, timeout=15) as resp:
            rzp_order = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        log_security_event(
            db,
            event_type="razorpay_order_gateway_error",
            outcome="failure",
            severity="warning",
            actor_identity=clean_email or phone[-10:],
            actor_role="student",
            target_resource=plan_id,
            request=request,
            details=f"Razorpay gateway returned HTTP {e.code}",
        )
        raise HTTPException(
            status_code=502,
            detail="Payment gateway rejected order creation. Please retry or use UPI payment.",
        )
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Could not reach Razorpay payment gateway right now. Please try again.",
        )

    rzp_order_id = str(rzp_order.get("id") or "").strip()
    if not rzp_order_id:
        raise HTTPException(status_code=502, detail="Razorpay did not return a valid order ID.")

    order = PaymentOrder(
        access_key=access_key,
        full_name=full_name,
        phone=phone[-10:],
        email=clean_email,
        plan=plan_id,
        amount_inr=amount_inr,
        utr_number=rzp_order_id,
        payment_method="Razorpay Instant (UPI/GPay/Card)",
        status="pending",
        notes=f"rzp_order:{rzp_order_id}",
    )
    db.add(order)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Duplicate payment order conflict. Please retry.",
        )
    db.refresh(order)

    log_security_event(
        db,
        event_type="razorpay_order_created",
        outcome="success",
        severity="info",
        actor_identity=clean_email or phone[-10:],
        actor_role="student",
        target_resource=order.access_key,
        request=request,
        details=f"plan={plan_id} amount_inr={amount_inr}",
    )

    return {
        "order_id": order.id,
        "razorpay_order_id": rzp_order_id,
        "key_id": rzp_id,
        "amount": amount_paise,
        "amount_inr": amount_inr,
        "currency": "INR",
        "access_key": access_key,
        "plan": plan_id,
        "plan_name": PLAN_CATALOG[plan_id]["name"],
    }


@app.post("/api/payments/razorpay/verify")
def verify_razorpay_payment(
    req: RazorpayVerifyRequest,
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_app_db),
):
    rzp_order_id = sanitize_text(req.razorpay_order_id, max_len=80) or ""
    rzp_payment_id = sanitize_text(req.razorpay_payment_id, max_len=80) or ""
    rzp_sig = (req.razorpay_signature or "").strip()

    if not verify_razorpay_signature(rzp_order_id, rzp_payment_id, rzp_sig):
        log_security_event(
            db,
            event_type="razorpay_signature_invalid",
            outcome="blocked",
            severity="critical",
            target_resource=rzp_order_id,
            request=request,
            details="Forged or invalid Razorpay payment HMAC signature",
        )
        raise HTTPException(
            status_code=400,
            detail="Payment signature verification failed. Please contact support if money was debited.",
        )

    order = (
        db.query(PaymentOrder)
        .filter(
            or_(
                PaymentOrder.utr_number == rzp_order_id,
                PaymentOrder.utr_number == rzp_payment_id,
                PaymentOrder.notes == f"rzp_order:{rzp_order_id}",
                PaymentOrder.notes.like(f"rzp_order:{rzp_order_id} |%"),
            )
        )
        .first()
    )
    if not order:
        raise HTTPException(
            status_code=404,
            detail="Matching payment order not found. Please contact support with your Payment ID.",
        )

    if order.status == "rejected":
        log_security_event(
            db,
            event_type="rejected_order_replay_blocked",
            outcome="blocked",
            severity="critical",
            actor_identity=order.email or order.phone,
            target_resource=order.access_key,
            request=request,
        )
        raise HTTPException(
            status_code=403,
            detail="This payment order has been rejected. Please contact support.",
        )

    # Atomic conditional state transition (defeats concurrent verify + webhook race conditions)
    if order.status == "pending":
        updated = (
            db.query(PaymentOrder)
            .filter(PaymentOrder.id == order.id, PaymentOrder.status == "pending")
            .update(
                {
                    PaymentOrder.status: "approved",
                    PaymentOrder.utr_number: rzp_payment_id,
                    PaymentOrder.approved_at: datetime.now(timezone.utc),
                    PaymentOrder.notes: f"rzp_order:{rzp_order_id} | verified_instant",
                },
                synchronize_session=False,
            )
        )
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="This payment ID has already been applied to another order.",
            )
        db.refresh(order)
        if updated:
            log_security_event(
                db,
                event_type="razorpay_payment_verified",
                outcome="success",
                severity="info",
                actor_identity=order.email or order.phone,
                actor_role="student",
                target_resource=order.access_key,
                request=request,
                details=f"plan={order.plan} amount_inr={order.amount_inr}",
            )

    authed_email = extract_authenticated_user_email(authorization, db)
    existing_owner = (order.email or "").strip().lower() or None
    if authed_email and existing_owner and existing_owner != authed_email:
        raise HTTPException(
            status_code=403,
            detail="This payment order belongs to another Google account.",
        )
    if authed_email and not existing_owner:
        order.email = authed_email
        db.commit()
        db.refresh(order)
        existing_owner = authed_email

    ent_token = issue_entitlement_token(
        order.access_key, order.plan, owner_email=existing_owner
    )
    first_name = (order.full_name or "").split()[0] if order.full_name else "Student"
    return {
        "verified": True,
        "status": "approved",
        "plan": order.plan,
        "access_key": order.access_key,
        "entitlement_token": ent_token,
        "owner_email": existing_owner,
        "full_name": first_name,
        "payment_id": mask_utr(rzp_payment_id),
        "amount_inr": order.amount_inr,
        "message": (
            f"Payment verified instantly! {PLAN_CATALOG[order.plan]['name']} is now unlocked."
        ),
    }


@app.post("/api/payments/razorpay/webhook")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: Optional[str] = Header(default=None, alias="X-Razorpay-Signature"),
    db: Session = Depends(get_app_db),
):
    """Server-to-server Razorpay webhook failsafe (auto-approves even if student closes browser)."""
    raw_body = await request.body()
    if not verify_razorpay_webhook_signature(raw_body, x_razorpay_signature or ""):
        log_security_event(
            db,
            event_type="razorpay_webhook_invalid_signature",
            outcome="blocked",
            severity="critical",
            target_resource="/api/payments/razorpay/webhook",
            request=request,
        )
        raise HTTPException(status_code=401, detail="Invalid Razorpay webhook signature")

    try:
        event = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    ev_type = str(event.get("event") or "")
    if ev_type in ("payment.captured", "order.paid"):
        pay_entity = (event.get("payload", {}).get("payment", {}) or {}).get("entity", {}) or {}
        rzp_order_id = str(pay_entity.get("order_id") or "").strip()
        rzp_payment_id = str(pay_entity.get("id") or "").strip()
        if rzp_order_id:
            order = (
                db.query(PaymentOrder)
                .filter(
                    or_(
                        PaymentOrder.utr_number == rzp_order_id,
                        PaymentOrder.notes.like(f"rzp_order:{rzp_order_id}%"),
                    )
                )
                .first()
            )
            if order and order.status == "pending":
                update_fields = {
                    PaymentOrder.status: "approved",
                    PaymentOrder.approved_at: datetime.now(timezone.utc),
                    PaymentOrder.notes: f"rzp_order:{rzp_order_id} | verified_webhook",
                }
                if rzp_payment_id:
                    update_fields[PaymentOrder.utr_number] = rzp_payment_id
                updated = (
                    db.query(PaymentOrder)
                    .filter(PaymentOrder.id == order.id, PaymentOrder.status == "pending")
                    .update(update_fields, synchronize_session=False)
                )
                try:
                    db.commit()
                    if updated:
                        log_security_event(
                            db,
                            event_type="razorpay_webhook_approved",
                            outcome="success",
                            severity="info",
                            actor_identity="razorpay_webhook",
                            actor_role="system",
                            target_resource=order.access_key,
                            request=request,
                            details=f"event={ev_type} plan={order.plan}",
                        )
                except IntegrityError:
                    db.rollback()

    return {"ok": True}


@app.post("/api/payments/submit")
def submit_gpay_payment(
    req: PaymentSubmitRequest,
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_app_db),
):
    plan_id = (req.plan or "").strip().lower()
    if plan_id not in PLAN_CATALOG:
        raise HTTPException(status_code=400, detail="Plan must be 'pro' or 'vip'")

    full_name = sanitize_text(req.full_name, max_len=100) or ""
    phone = re.sub(r"\D+", "", req.phone or "")
    utr = re.sub(r"[^A-Za-z0-9]", "", (req.utr_number or "").strip()).upper()
    authed_email = extract_authenticated_user_email(authorization, db)
    clean_email = authed_email or sanitize_email(req.email)
    clean_notes = sanitize_text(req.notes, max_len=300)

    if len(full_name) < 2:
        raise HTTPException(status_code=400, detail="Please enter your full name")
    if len(phone) < 10 or len(phone) > 15:
        raise HTTPException(status_code=400, detail="Please enter a valid 10-digit mobile/WhatsApp number")
    if len(utr) < 8 or len(utr) > 24:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid Google Pay UTR / UPI Transaction ID (8–24 characters)",
        )

    existing_utr = (
        db.query(PaymentOrder).filter(PaymentOrder.utr_number == utr).first()
    )
    if existing_utr:
        # Only return the existing access key if phone matches; prevents UTR probing for others' keys!
        if existing_utr.phone != phone[-10:]:
            log_security_event(
                db,
                event_type="utr_enumeration_blocked",
                outcome="blocked",
                severity="warning",
                actor_identity=phone[-10:],
                actor_role="guest",
                target_resource=mask_utr(utr),
                request=request,
                details="Mismatched phone probed an already-registered UTR",
            )
            raise HTTPException(
                status_code=409,
                detail="This UTR reference is already registered to another payment record.",
            )
        existing_owner = (existing_utr.email or "").strip().lower() or None
        if authed_email and existing_owner and existing_owner != authed_email:
            raise HTTPException(
                status_code=409,
                detail="This UTR reference is already linked to another Google account.",
            )
        if authed_email and not existing_owner:
            existing_utr.email = authed_email
            db.commit()
            db.refresh(existing_utr)
            existing_owner = authed_email
        return {
            "already_submitted": True,
            "order_id": existing_utr.id,
            "access_key": existing_utr.access_key,
            "entitlement_token": (
                issue_entitlement_token(
                    existing_utr.access_key, existing_utr.plan, owner_email=existing_owner
                )
                if existing_utr.status == "approved"
                else None
            ),
            "owner_email": existing_owner,
            "plan": existing_utr.plan,
            "amount_inr": existing_utr.amount_inr,
            "status": existing_utr.status,
            "gpay_number": GPAY_NUMBER,
            "message": "This UTR was already recorded. Use your Access Key below to check activation status.",
        }

    if authed_email:
        active_order = (
            db.query(PaymentOrder)
            .filter(
                func.lower(PaymentOrder.email) == authed_email,
                PaymentOrder.status == "approved",
            )
            .order_by(desc(PaymentOrder.approved_at), desc(PaymentOrder.created_at))
            .first()
        )
        if active_order and (active_order.plan == "vip" or active_order.plan == plan_id):
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Your Google account ({authed_email}) already has an active "
                    f"{PLAN_CATALOG.get(active_order.plan, {}).get('name', active_order.plan.upper())} "
                    f"(Key: {active_order.access_key}). Open 'Activate Key' or your Student Profile to restore it."
                ),
            )

    access_key = _generate_access_key(plan_id)
    while db.query(PaymentOrder).filter(PaymentOrder.access_key == access_key).first():
        access_key = _generate_access_key(plan_id)

    order = PaymentOrder(
        access_key=access_key,
        full_name=full_name,
        phone=phone[-10:],
        email=clean_email,
        plan=plan_id,
        amount_inr=PLAN_CATALOG[plan_id]["amount_inr"],
        utr_number=utr,
        payment_method=f"GPay ({GPAY_NUMBER})",
        status="pending",
        notes=clean_notes,
    )
    db.add(order)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This UTR reference was already submitted. Please check your Access Key.",
        )
    db.refresh(order)

    log_security_event(
        db,
        event_type="gpay_payment_submitted",
        outcome="success",
        severity="info",
        actor_identity=clean_email or phone[-10:],
        actor_role="student",
        target_resource=order.access_key,
        request=request,
        details=f"plan={plan_id} amount_inr={order.amount_inr}",
    )

    return {
        "already_submitted": False,
        "order_id": order.id,
        "access_key": order.access_key,
        "plan": order.plan,
        "amount_inr": order.amount_inr,
        "status": order.status,
        "gpay_number": GPAY_NUMBER,
        "message": (
            f"Payment UTR recorded! Send your GPay screenshot to WhatsApp {GPAY_NUMBER} "
            f"with key {order.access_key} for instant verification."
        ),
    }


@app.get("/api/payments/verify")
def verify_access_key(
    access_key: str,
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_app_db),
):
    key = re.sub(r"[^A-Za-z0-9\-]", "", (access_key or "").strip().upper())
    if not key or len(key) > 40:
        raise HTTPException(status_code=400, detail="Valid access key is required")

    order = db.query(PaymentOrder).filter(PaymentOrder.access_key == key).first()
    if not order:
        log_security_event(
            db,
            event_type="access_key_not_found",
            outcome="failure",
            severity="warning",
            target_resource=f"{key[:12]}...",
            request=request,
            details="Unknown access key verification attempt",
        )
        return {
            "valid": False,
            "status": "not_found",
            "plan": "free",
            "message": "Access key not found. Please check the code or submit your GPay UTR.",
        }

    authed_email = extract_authenticated_user_email(authorization, db)
    order_email = (order.email or "").strip().lower() or None

    if authed_email:
        if order_email and order_email != authed_email:
            log_security_event(
                db,
                event_type="access_key_email_mismatch_blocked",
                outcome="blocked",
                severity="warning",
                actor_identity=authed_email,
                actor_role="student",
                target_resource=order.access_key,
                request=request,
                details=f"Key bound to {order_email} attempted from {authed_email}",
            )
            return {
                "valid": False,
                "status": "email_mismatch",
                "plan": "free",
                "message": "This Access Key belongs to a different Google account and cannot be activated on this email.",
            }
        if not order_email and order.status in ("approved", "pending"):
            order.email = authed_email
            db.commit()
            db.refresh(order)
            order_email = authed_email

    is_active = order.status == "approved"
    masked_utr = mask_utr(order.utr_number)
    ent_token = (
        issue_entitlement_token(order.access_key, order.plan, owner_email=order_email)
        if is_active
        else None
    )
    first_name = (order.full_name or "").split()[0] if order.full_name else "Student"

    return {
        "valid": is_active,
        "status": order.status,
        "plan": order.plan if is_active else "free",
        "requested_plan": order.plan,
        "access_key": order.access_key,
        "entitlement_token": ent_token,
        "owner_email": order_email,
        "full_name": first_name,
        "amount_inr": order.amount_inr,
        "utr_number": masked_utr,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "message": (
            f"{PLAN_CATALOG.get(order.plan, {}).get('name', order.plan.upper())} is active!"
            if is_active
            else (
                f"Payment UTR {masked_utr} is pending owner verification on GPay {GPAY_NUMBER}."
                if order.status == "pending"
                else "This payment order was rejected. Please contact support on WhatsApp 9920627188."
            )
        ),
    }


@app.post("/api/payments/verify-token")
def verify_entitlement(
    req: EntitlementVerifyRequest,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_app_db),
):
    tier = resolve_verified_entitlement_tier(req.entitlement_token, db, authorization)
    if tier not in ("pro", "vip"):
        return {"valid": False, "plan": "free"}
    payload = verify_entitlement_token(req.entitlement_token) or {}
    order = (
        db.query(PaymentOrder)
        .filter(PaymentOrder.access_key == payload.get("key"))
        .first()
    )
    if not order or order.status != "approved":
        return {"valid": False, "plan": "free"}
    return {
        "valid": True,
        "plan": order.plan,
        "access_key": order.access_key,
        "owner_email": (order.email or "").strip().lower() or None,
        "full_name": (order.full_name or "").split()[0] if order.full_name else "Student",
    }


@app.post("/api/leads")
def submit_counselling_lead(req: LeadSubmitRequest, db: Session = Depends(get_app_db)):
    full_name = sanitize_text(req.full_name, max_len=100) or ""
    phone = re.sub(r"\D+", "", req.phone or "")
    if len(full_name) < 2:
        raise HTTPException(status_code=400, detail="Please enter your name")
    if len(phone) < 10 or len(phone) > 15:
        raise HTTPException(status_code=400, detail="Please enter a valid 10-digit phone number")

    lead = CounsellingLead(
        full_name=full_name,
        phone=phone[-10:],
        score_info=sanitize_text(req.score_info, max_len=80),
        category=sanitize_text(req.category, max_len=40),
        preferred_branch=sanitize_text(req.preferred_branch, max_len=120),
        message=sanitize_text(req.message, max_len=600),
        status="new",
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)

    return {
        "id": lead.id,
        "status": lead.status,
        "message": f"Callback request received! Our CAP counsellor will reach out on {lead.phone} or WhatsApp {GPAY_NUMBER}.",
    }


@app.get("/api/admin/overview")
def admin_overview(
    admin_ctx: dict = Depends(_require_admin), db: Session = Depends(get_app_db)
):
    orders = (
        db.query(PaymentOrder).order_by(desc(PaymentOrder.created_at)).limit(200).all()
    )
    leads = (
        db.query(CounsellingLead)
        .order_by(desc(CounsellingLead.created_at))
        .limit(200)
        .all()
    )
    users = (
        db.query(UserAccount)
        .order_by(desc(UserAccount.last_login_at))
        .limit(200)
        .all()
    )
    saved_forms_count = db.query(func.count(SavedOptionForm.id)).scalar() or 0
    security_alerts_count = (
        db.query(func.count(SecurityAuditLog.id))
        .filter(SecurityAuditLog.severity.in_(["warning", "critical"]))
        .scalar()
        or 0
    )

    approved_revenue = sum(o.amount_inr for o in orders if o.status == "approved")
    pending_revenue = sum(o.amount_inr for o in orders if o.status == "pending")

    return {
        "gpay_number": GPAY_NUMBER,
        "database": get_storage_info(),
        "email_notifications": get_email_delivery_status(),
        "security_posture": {
            "production_runtime": is_production_runtime(),
            "admin_pin_configured": is_admin_pin_configured(),
            "ephemeral_signing_secret": bool(
                is_production_runtime()
                and len(os.environ.get("CAP_SIGNING_SECRET", "").strip()) < 32
            ),
            "cors_strict": "*" not in ALLOWED_ORIGINS,
        },
        "actor": {
            "identity": admin_ctx.get("actor"),
            "role": admin_ctx.get("role"),
        },
        "metrics": {
            "total_revenue_inr": approved_revenue,
            "pending_revenue_inr": pending_revenue,
            "approved_orders": sum(1 for o in orders if o.status == "approved"),
            "pending_orders": sum(1 for o in orders if o.status == "pending"),
            "total_orders": len(orders),
            "total_leads": len(leads),
            "new_leads": sum(1 for l in leads if l.status == "new"),
            "total_users": len(users),
            "saved_forms": saved_forms_count,
            "security_alerts": security_alerts_count,
        },
        "users": [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "role": u.role or "student",
                "is_active": bool(u.is_active),
                "saved_category": u.saved_category,
                "saved_score": u.saved_score,
                "bookmarks_count": len(json.loads(u.bookmarks_json)) if u.bookmarks_json else 0,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in users
        ],
        "orders": [
            {
                "id": o.id,
                "access_key": o.access_key,
                "full_name": o.full_name,
                "phone": o.phone,
                "email": o.email,
                "plan": o.plan,
                "amount_inr": o.amount_inr,
                "utr_number": o.utr_number,
                "status": o.status,
                "notes": o.notes,
                "created_at": o.created_at.isoformat() if o.created_at else None,
                "approved_at": o.approved_at.isoformat() if o.approved_at else None,
            }
            for o in orders
        ],
        "leads": [
            {
                "id": l.id,
                "full_name": l.full_name,
                "phone": l.phone,
                "score_info": l.score_info,
                "category": l.category,
                "preferred_branch": l.preferred_branch,
                "message": l.message,
                "status": l.status,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in leads
        ],
    }


@app.post("/api/admin/payments/{order_id}/status")
def admin_update_payment_status(
    order_id: int,
    req: AdminStatusUpdateRequest,
    request: Request,
    admin_ctx: dict = Depends(_require_admin),
    db: Session = Depends(get_app_db),
):
    new_status = (req.status or "").strip().lower()
    if new_status not in ("pending", "approved", "rejected"):
        raise HTTPException(status_code=400, detail="Invalid status")

    order = db.query(PaymentOrder).filter(PaymentOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    old_status = order.status
    order.status = new_status
    if new_status == "approved":
        order.approved_at = datetime.now(timezone.utc)
    if req.notes is not None:
        order.notes = sanitize_text(req.notes, max_len=300)
    db.commit()
    db.refresh(order)

    log_security_event(
        db,
        event_type="admin_payment_status_changed",
        outcome="success",
        severity="warning" if new_status == "rejected" else "info",
        actor_identity=admin_ctx.get("actor"),
        actor_role=admin_ctx.get("role"),
        target_resource=order.access_key,
        request=request,
        details=f"order_id={order.id} {old_status} -> {new_status}",
    )

    return {
        "id": order.id,
        "access_key": order.access_key,
        "status": order.status,
        "plan": order.plan,
    }


@app.post("/api/admin/keys/generate")
def admin_generate_direct_key(
    req: AdminKeyGenerateRequest,
    request: Request,
    admin_ctx: dict = Depends(_require_admin),
    db: Session = Depends(get_app_db),
):
    plan_id = (req.plan or "pro").strip().lower()
    if plan_id not in PLAN_CATALOG:
        raise HTTPException(status_code=400, detail="Plan must be 'pro' or 'vip'")

    access_key = _generate_access_key(plan_id)
    while db.query(PaymentOrder).filter(PaymentOrder.access_key == access_key).first():
        access_key = _generate_access_key(plan_id)

    utr_synthetic = f"MANUAL-{secrets.token_hex(4).upper()}"
    order = PaymentOrder(
        access_key=access_key,
        full_name=sanitize_text(req.full_name, max_len=100) or "Direct GPay Buyer",
        phone=re.sub(r"\D+", "", req.phone or "")[-10:] or GPAY_NUMBER,
        email=sanitize_email(req.email),
        plan=plan_id,
        amount_inr=PLAN_CATALOG[plan_id]["amount_inr"],
        utr_number=utr_synthetic,
        payment_method=f"Direct GPay ({GPAY_NUMBER})",
        status="approved",
        notes=sanitize_text(req.notes, max_len=300) or "Issued via Admin Dashboard",
        approved_at=datetime.now(timezone.utc),
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    log_security_event(
        db,
        event_type="admin_direct_key_issued",
        outcome="success",
        severity="info",
        actor_identity=admin_ctx.get("actor"),
        actor_role=admin_ctx.get("role"),
        target_resource=order.access_key,
        request=request,
        details=f"plan={plan_id} amount_inr={order.amount_inr}",
    )

    return {
        "id": order.id,
        "access_key": order.access_key,
        "plan": order.plan,
        "amount_inr": order.amount_inr,
        "status": order.status,
    }


@app.post("/api/admin/leads/{lead_id}/status")
def admin_update_lead_status(
    lead_id: int,
    req: AdminStatusUpdateRequest,
    request: Request,
    admin_ctx: dict = Depends(_require_admin),
    db: Session = Depends(get_app_db),
):
    new_status = (req.status or "").strip().lower()
    if new_status not in ("new", "contacted", "resolved"):
        raise HTTPException(status_code=400, detail="Invalid lead status")

    lead = db.query(CounsellingLead).filter(CounsellingLead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    old_status = lead.status
    lead.status = new_status
    db.commit()

    log_security_event(
        db,
        event_type="admin_lead_status_changed",
        outcome="success",
        severity="info",
        actor_identity=admin_ctx.get("actor"),
        actor_role=admin_ctx.get("role"),
        target_resource=f"lead:{lead.id}",
        request=request,
        details=f"{old_status} -> {new_status}",
    )
    return {"id": lead.id, "status": lead.status}


@app.post("/api/admin/users/{user_id}/role")
def admin_update_user_role(
    user_id: int,
    req: AdminRoleUpdateRequest,
    request: Request,
    admin_ctx: dict = Depends(_require_super_admin),
    db: Session = Depends(get_app_db),
):
    """Strict Super-Admin RBAC endpoint: updates user role/active state and rotates token_version."""
    new_role = (req.role or "").strip().lower()
    if new_role not in ("student", "counsellor", "admin", "super_admin"):
        raise HTTPException(
            status_code=400,
            detail="Role must be student, counsellor, admin, or super_admin.",
        )

    user = db.query(UserAccount).filter(UserAccount.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User account not found")

    if admin_ctx.get("user_id") == user.id and (
        new_role != "super_admin" or req.is_active is False
    ):
        raise HTTPException(
            status_code=400,
            detail="Super-Admin cannot demote or suspend their own active account.",
        )

    old_role = user.role or "student"
    old_active = bool(user.is_active)
    user.role = new_role
    if req.is_active is not None:
        user.is_active = bool(req.is_active)
    # Force session re-validation across all devices immediately on permission change
    user.token_version = int(user.token_version or 1) + 1
    db.commit()
    db.refresh(user)

    just_suspended = old_active and not bool(user.is_active)
    just_reactivated = (not old_active) and bool(user.is_active)
    force_suspended_resend = bool(req.resend_notice) and not bool(user.is_active)
    email_notification = None
    if req.send_email and (just_suspended or just_reactivated or force_suspended_resend):
        is_susp_notice = just_suspended or force_suspended_resend
        email_notification = send_account_status_email(
            recipient_email=user.email,
            full_name=user.full_name,
            is_suspended=is_susp_notice,
            reason=req.reason if is_susp_notice else None,
        )

    event_type = (
        "user_account_suspended"
        if just_suspended
        else "user_account_reactivated"
        if just_reactivated
        else "rbac_role_changed"
    )
    email_audit = (
        f"; email={email_notification.get('provider')}:{'sent' if email_notification.get('sent') else 'not_sent'}"
        if email_notification
        else ""
    )
    reason_audit = (
        f"; reason={sanitize_text(req.reason, max_len=120)}"
        if just_suspended and req.reason
        else ""
    )

    log_security_event(
        db,
        event_type=event_type,
        outcome="success",
        severity="critical",
        actor_identity=admin_ctx.get("actor"),
        actor_role=admin_ctx.get("role"),
        target_resource=user.email,
        request=request,
        details=(
            f"role: {old_role}->{user.role}; active: {old_active}->{user.is_active}; "
            f"tv={user.token_version}{email_audit}{reason_audit}"
        ),
    )
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "is_active": bool(user.is_active),
        "token_version": user.token_version,
        "email_notification": email_notification,
    }


@app.get("/api/admin/audit-logs")
def admin_get_audit_logs(
    limit: int = 100,
    severity: Optional[str] = None,
    admin_ctx: dict = Depends(_require_admin),
    db: Session = Depends(get_app_db),
):
    limit = max(1, min(200, int(limit or 100)))
    q = db.query(SecurityAuditLog).order_by(desc(SecurityAuditLog.created_at))
    if severity in ("info", "warning", "critical"):
        q = q.filter(SecurityAuditLog.severity == severity)
    rows = q.limit(limit).all()

    total_logs = db.query(func.count(SecurityAuditLog.id)).scalar() or 0
    critical_count = (
        db.query(func.count(SecurityAuditLog.id))
        .filter(SecurityAuditLog.severity == "critical")
        .scalar()
        or 0
    )
    warning_count = (
        db.query(func.count(SecurityAuditLog.id))
        .filter(SecurityAuditLog.severity == "warning")
        .scalar()
        or 0
    )
    blocked_count = (
        db.query(func.count(SecurityAuditLog.id))
        .filter(SecurityAuditLog.outcome == "blocked")
        .scalar()
        or 0
    )

    return {
        "actor_role": admin_ctx.get("role"),
        "summary": {
            "total": total_logs,
            "critical": critical_count,
            "warning": warning_count,
            "blocked": blocked_count,
        },
        "logs": [
            {
                "id": r.id,
                "event_type": r.event_type,
                "severity": r.severity,
                "actor_identity": r.actor_identity,
                "actor_role": r.actor_role,
                "target_resource": r.target_resource,
                "ip_address": r.ip_address,
                "outcome": r.outcome,
                "details": r.details,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }


@app.post("/api/audit/export")
def record_export_audit(
    req: ExportAuditRequest,
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_app_db),
):
    """Record CSV/PDF data exports in the security audit trail (supports guest & signed-in users)."""
    actor_identity = "guest"
    actor_role = "guest"
    if authorization and authorization.lower().startswith("bearer "):
        payload = verify_user_token(authorization[7:].strip())
        if payload and not _is_token_revoked(payload.get("jti"), db):
            actor_identity = str(payload.get("email") or "user")
            actor_role = str(payload.get("role") or "student")

    fmt = sanitize_text(req.format.lower(), max_len=16) or "csv"
    exp_type = sanitize_text(req.export_type, max_len=64) or "option_form"
    log_security_event(
        db,
        event_type="data_exported",
        outcome="success",
        severity="info",
        actor_identity=actor_identity,
        actor_role=actor_role,
        target_resource=f"{exp_type}:{fmt}",
        request=request,
        details=f"records={int(req.record_count)}",
    )
    return {"recorded": True}


# =============================================================================
# GOOGLE SIGN-IN PORTAL & CLOUD PROFILE SYNC
# =============================================================================

class GoogleAuthRequest(BaseModel):
    credential: str = Field(min_length=40, max_length=4096)


class ProfileSyncRequest(BaseModel):
    saved_input_type: Optional[str] = Field(default="percentile", max_length=16)
    saved_score: Optional[float] = Field(default=None, ge=0.0, le=500000.0)
    saved_category: Optional[str] = Field(default="GOPENS", max_length=24)
    bookmarks: Optional[List[dict]] = Field(default=None, max_length=60)


def _verify_google_id_token(id_token: str, expected_client_id: str) -> dict:
    """Verify a Google Identity Services ID token via Google's official tokeninfo endpoint."""
    qs = urllib.parse.urlencode({"id_token": id_token})
    url = f"https://oauth2.googleapis.com/tokeninfo?{qs}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "CAP-Compass-Auth/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            info = json.loads(resp.read().decode("utf-8"))
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired Google Sign-In credential. Please try again.",
        )

    if info.get("aud") != expected_client_id:
        raise HTTPException(
            status_code=401, detail="Google token audience does not match this portal."
        )
    if str(info.get("email_verified", "")).lower() != "true":
        raise HTTPException(
            status_code=401, detail="Google account email must be verified."
        )
    if info.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise HTTPException(status_code=401, detail="Untrusted token issuer.")
    try:
        if int(info.get("exp", 0)) < int(time.time()):
            raise HTTPException(status_code=401, detail="Google sign-in token expired.")
    except ValueError:
        raise HTTPException(status_code=401, detail="Malformed Google token expiry.")
    return info


def _serialize_user(u: UserAccount) -> dict:
    try:
        bms = json.loads(u.bookmarks_json) if u.bookmarks_json else []
        if not isinstance(bms, list):
            bms = []
    except Exception:
        bms = []
    return {
        "id": u.id,
        "email": u.email,
        "full_name": u.full_name,
        "avatar_url": u.avatar_url,
        "role": u.role or "student",
        "is_active": bool(u.is_active),
        "saved_input_type": u.saved_input_type or "percentile",
        "saved_score": u.saved_score,
        "saved_category": u.saved_category or "GOPENS",
        "bookmarks": bms[:60],
        "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
    }


def _lookup_email_entitlement(email: str, db: Session) -> Optional[dict]:
    """Auto-restore an approved Pro/VIP pass ONLY if the student bought using this exact Google email."""
    clean = (email or "").strip().lower()
    if not clean:
        return None
    order = (
        db.query(PaymentOrder)
        .filter(
            func.lower(PaymentOrder.email) == clean,
            PaymentOrder.status == "approved",
        )
        .order_by(desc(PaymentOrder.approved_at), desc(PaymentOrder.created_at))
        .first()
    )
    if not order:
        return None
    return {
        "plan": order.plan,
        "access_key": order.access_key,
        "entitlement_token": issue_entitlement_token(
            order.access_key, order.plan, owner_email=clean
        ),
        "owner_email": clean,
        "status": "approved",
        "full_name": (order.full_name or "").split()[0] if order.full_name else "Student",
        "utr_number": mask_utr(order.utr_number),
    }


def _require_user(
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_app_db),
) -> UserAccount:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Sign in with Google required.")
    payload = verify_user_token(authorization[7:].strip())
    if not payload:
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")
    if _is_token_revoked(payload.get("jti"), db):
        raise HTTPException(
            status_code=401,
            detail="Session has been signed out. Please sign in again.",
        )
    user = db.query(UserAccount).filter(UserAccount.id == payload.get("uid")).first()
    if not user:
        raise HTTPException(status_code=401, detail="Account not found.")
    if not user.is_active:
        log_security_event(
            db,
            event_type="suspended_user_access_blocked",
            outcome="blocked",
            severity="warning",
            actor_identity=user.email,
            actor_role=user.role,
            target_resource=request.url.path,
            request=request,
        )
        raise HTTPException(
            status_code=403,
            detail="Your account has been suspended by an administrator.",
        )
    if int(payload.get("tv") or 0) != int(user.token_version or 1):
        raise HTTPException(
            status_code=401,
            detail="Session invalidated after security update. Please sign in again.",
        )
    return user


@app.get("/api/auth/config")
def get_auth_config():
    cid = get_google_client_id()
    return {
        "google_enabled": bool(cid),
        "google_client_id": cid or None,
    }


@app.post("/api/auth/google")
def login_with_google(
    req: GoogleAuthRequest,
    request: Request,
    db: Session = Depends(get_app_db),
):
    cid = get_google_client_id()
    if not cid:
        raise HTTPException(
            status_code=503,
            detail="Google Sign-In is not configured on the server yet. Set GOOGLE_CLIENT_ID in Render/.env.",
        )

    try:
        info = _verify_google_id_token(req.credential.strip(), cid)
    except HTTPException as exc:
        log_security_event(
            db,
            event_type="google_login_failed",
            outcome="failure",
            severity="warning",
            target_resource="/api/auth/google",
            request=request,
            details=str(exc.detail),
        )
        raise

    sub = sanitize_text(info.get("sub"), max_len=128)
    email = sanitize_email(info.get("email"))
    if not sub or not email:
        raise HTTPException(status_code=401, detail="Incomplete Google account profile.")

    name = sanitize_text(info.get("name"), max_len=100) or email.split("@")[0]
    pic = sanitize_google_avatar_url(info.get("picture"))
    superadmin_emails = get_superadmin_emails()

    user = (
        db.query(UserAccount)
        .filter(or_(UserAccount.google_sub == sub, UserAccount.email == email))
        .first()
    )
    now = datetime.now(timezone.utc)
    if user:
        if not user.is_active:
            log_security_event(
                db,
                event_type="suspended_login_blocked",
                outcome="blocked",
                severity="warning",
                actor_identity=user.email,
                actor_role=user.role,
                target_resource="/api/auth/google",
                request=request,
            )
            raise HTTPException(
                status_code=403,
                detail="This account has been suspended. Please contact support.",
            )
        user.google_sub = sub
        user.email = email
        user.full_name = name
        if pic:
            user.avatar_url = pic
        if email in superadmin_emails and user.role != "super_admin":
            user.role = "super_admin"
        user.last_login_at = now
    else:
        initial_role = "super_admin" if email in superadmin_emails else "student"
        user = UserAccount(
            google_sub=sub,
            email=email,
            full_name=name,
            avatar_url=pic,
            role=initial_role,
            is_active=True,
            token_version=1,
            last_login_at=now,
        )
        db.add(user)
    db.commit()
    db.refresh(user)

    token = issue_user_token(
        user.id,
        user.email,
        role=user.role or "student",
        token_version=int(user.token_version or 1),
    )
    entitlement = _lookup_email_entitlement(user.email, db)

    log_security_event(
        db,
        event_type="google_login_success",
        outcome="success",
        severity="info",
        actor_identity=user.email,
        actor_role=user.role,
        target_resource="/api/auth/google",
        request=request,
    )
    return {
        "token": token,
        "token_type": "bearer",
        "user": _serialize_user(user),
        "entitlement": entitlement,
    }


@app.post("/api/auth/logout")
def logout_user(
    request: Request,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_app_db),
):
    """Server-side session revocation: blacklists JTI and bumps token_version immediately."""
    if not authorization or not authorization.lower().startswith("bearer "):
        return {"logged_out": True}
    payload = verify_user_token(authorization[7:].strip())
    if not payload:
        return {"logged_out": True}

    _revoke_token(payload.get("jti"), "user", int(payload.get("exp") or 0), db)
    user = db.query(UserAccount).filter(UserAccount.id == payload.get("uid")).first()
    if user:
        user.token_version = int(user.token_version or 1) + 1
        db.commit()
        log_security_event(
            db,
            event_type="user_logout",
            outcome="success",
            severity="info",
            actor_identity=user.email,
            actor_role=user.role,
            target_resource="/api/auth/logout",
            request=request,
        )
    return {"logged_out": True}


@app.get("/api/auth/me")
def get_current_user_profile(
    user: UserAccount = Depends(_require_user),
    db: Session = Depends(get_app_db),
):
    return {
        "user": _serialize_user(user),
        "entitlement": _lookup_email_entitlement(user.email, db),
    }


@app.get("/api/payments/my-orders")
def get_my_payment_orders(
    user: UserAccount = Depends(_require_user),
    db: Session = Depends(get_app_db),
):
    """
    Authenticated student transaction history (strictly scoped to verified JWT email — zero IDOR).
    Never exposes unmasked UTRs or other students' records.
    """
    clean_email = (user.email or "").strip().lower()
    orders = (
        db.query(PaymentOrder)
        .filter(func.lower(PaymentOrder.email) == clean_email)
        .order_by(desc(PaymentOrder.created_at))
        .limit(25)
        .all()
    )
    return {
        "email": clean_email,
        "count": len(orders),
        "orders": [
            {
                "id": o.id,
                "access_key": o.access_key,
                "plan": o.plan,
                "plan_name": PLAN_CATALOG.get(o.plan, {}).get("name", o.plan.upper()),
                "amount_inr": o.amount_inr,
                "payment_method": o.payment_method,
                "status": o.status,
                "utr_masked": mask_utr(o.utr_number),
                "created_at": o.created_at.isoformat() if o.created_at else None,
                "approved_at": o.approved_at.isoformat() if o.approved_at else None,
                "entitlement_token": (
                    issue_entitlement_token(o.access_key, o.plan, owner_email=clean_email)
                    if o.status == "approved"
                    else None
                ),
            }
            for o in orders
        ],
    }


@app.post("/api/auth/sync")
def sync_user_profile(
    req: ProfileSyncRequest,
    request: Request,
    user: UserAccount = Depends(_require_user),
    db: Session = Depends(get_app_db),
):
    if req.saved_input_type in ("percentile", "rank"):
        user.saved_input_type = req.saved_input_type
    if req.saved_score is not None:
        eff_type = user.saved_input_type or "percentile"
        max_bound = 100.0 if eff_type == "percentile" else 500_000.0
        min_bound = 0.01 if eff_type == "percentile" else 1.0
        clamped = _safe_float(req.saved_score, min_bound, max_bound)
        if clamped is not None:
            user.saved_score = clamped
    if req.saved_category:
        cand_cat = (sanitize_text(req.saved_category.upper(), max_len=24) or "").strip()
        user.saved_category = cand_cat if re.match(r"^[A-Z0-9_\-]{2,24}$", cand_cat) else "GOPENS"
    if req.bookmarks is not None:
        cleaned_bms = []
        for item in req.bookmarks[:60]:
            if not isinstance(item, dict):
                continue
            cleaned_bms.append(
                {
                    "key": sanitize_text(item.get("key"), max_len=140) or "",
                    "college_code": sanitize_dte_code(item.get("college_code")),
                    "college_name": sanitize_text(item.get("college_name"), max_len=180) or "",
                    "city": sanitize_text(item.get("city"), max_len=60) or "",
                    "branch": sanitize_text(item.get("branch"), max_len=120) or "",
                    "historical_percentile": _safe_float(item.get("historical_percentile"), 0.0, 100.0),
                    "historical_rank": _safe_float(item.get("historical_rank"), 1.0, 500_000.0),
                    "prediction_category": sanitize_text(item.get("prediction_category"), max_len=40),
                }
            )
        user.bookmarks_json = json.dumps(cleaned_bms)

    db.commit()
    db.refresh(user)
    log_security_event(
        db,
        event_type="student_profile_synced",
        outcome="success",
        severity="info",
        actor_identity=user.email,
        actor_role=user.role,
        target_resource=f"user:{user.id}",
        request=request,
        details=f"category={user.saved_category}",
    )
    return {"synced": True, "user": _serialize_user(user)}


class SaveOptionFormRequest(BaseModel):
    title: Optional[str] = Field(default="My 2026 CAP Option Form", max_length=120)
    category: str = Field(default="GOPENS", max_length=24)
    score_label: Optional[str] = Field(default=None, max_length=60)
    choices: List[dict] = Field(default_factory=list, max_length=120)


@app.post("/api/option-form/save")
def save_option_form_to_db(
    req: SaveOptionFormRequest,
    request: Request,
    user: UserAccount = Depends(_require_user),
    db: Session = Depends(get_app_db),
):
    """Persist a signed-in student's custom DTE Option Form in the database."""
    cleaned_choices = []
    for idx, item in enumerate((req.choices or [])[:120], start=1):
        if not isinstance(item, dict):
            continue
        pref_raw = item.get("preference_no")
        pref_no = int(pref_raw) if isinstance(pref_raw, int) and 1 <= pref_raw <= 200 else idx
        cleaned_choices.append(
            {
                "preference_no": pref_no,
                "college_code": sanitize_dte_code(item.get("college_code")),
                "choice_code": re.sub(r"[^0-9A-Za-z]", "", str(item.get("choice_code") or ""))[:20],
                "college_name": sanitize_text(item.get("college_name"), max_len=180) or "",
                "city": sanitize_text(item.get("city"), max_len=60) or "",
                "branch": sanitize_text(item.get("branch"), max_len=120) or "",
                "band": sanitize_text(item.get("band"), max_len=30) or "",
                "historical_percentile": _safe_float(item.get("historical_percentile"), 0.0, 100.0),
                "historical_rank": _safe_float(item.get("historical_rank"), 1.0, 500_000.0),
            }
        )

    existing = (
        db.query(SavedOptionForm)
        .filter(SavedOptionForm.user_id == user.id)
        .order_by(desc(SavedOptionForm.updated_at))
        .first()
    )
    now = datetime.now(timezone.utc)
    if existing:
        existing.title = sanitize_text(req.title, max_len=120) or "My 2026 CAP Option Form"
        existing.category = sanitize_text(req.category.upper(), max_len=24) or "GOPENS"
        existing.score_label = sanitize_text(req.score_label, max_len=60)
        existing.choices_json = json.dumps(cleaned_choices)
        existing.updated_at = now
        form_row = existing
    else:
        form_row = SavedOptionForm(
            user_id=user.id,
            title=sanitize_text(req.title, max_len=120) or "My 2026 CAP Option Form",
            category=sanitize_text(req.category.upper(), max_len=24) or "GOPENS",
            score_label=sanitize_text(req.score_label, max_len=60),
            choices_json=json.dumps(cleaned_choices),
            updated_at=now,
        )
        db.add(form_row)
    db.commit()
    db.refresh(form_row)
    log_security_event(
        db,
        event_type="student_option_form_saved",
        outcome="success",
        severity="info",
        actor_identity=user.email,
        actor_role=user.role,
        target_resource=f"option_form:{form_row.id}",
        request=request,
        details=f"choices={len(cleaned_choices)}",
    )
    return {
        "saved": True,
        "id": form_row.id,
        "count": len(cleaned_choices),
        "updated_at": form_row.updated_at.isoformat() if form_row.updated_at else None,
    }


@app.get("/api/option-form/saved")
def get_saved_option_form(
    user: UserAccount = Depends(_require_user),
    db: Session = Depends(get_app_db),
):
    row = (
        db.query(SavedOptionForm)
        .filter(SavedOptionForm.user_id == user.id)
        .order_by(desc(SavedOptionForm.updated_at))
        .first()
    )
    if not row:
        return {"found": False, "form": None}
    try:
        choices = json.loads(row.choices_json) if row.choices_json else []
    except Exception:
        choices = []
    return {
        "found": True,
        "form": {
            "id": row.id,
            "title": row.title,
            "category": row.category,
            "score_label": row.score_label,
            "choices": choices,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        },
    }


# =============================================================================
# INTERACTIVE MAHARASHTRA ENGINEERING COLLEGE MAP API
# =============================================================================

_MAP_CATALOG_CACHE: Optional[List[dict]] = None


def _get_map_base_catalog(db: Session) -> List[dict]:
    global _MAP_CATALOG_CACHE
    if _MAP_CATALOG_CACHE is not None:
        return _MAP_CATALOG_CACHE

    minority_colleges, open_colleges = _get_college_sets(db)
    scale = get_rank_scale(db)

    # Aggregate colleges, branch counts, and highest recent GOPENS/Open benchmark cutoff
    rows = (
        db.query(
            CollegeRecord.college_code,
            CollegeRecord.college_name,
            CollegeRecord.city,
            CollegeRecord.branch_name,
            CollegeRecord.category,
            CollegeRecord.year,
            CollegeRecord.percentile,
            CollegeRecord.merit_rank,
        )
        .filter(CollegeRecord.percentile.isnot(None))
        .all()
    )

    by_code: dict[str, dict] = {}
    for code, name, city, br, cat, yr, pct, rnk in rows:
        if not code:
            continue
        entry = by_code.get(code)
        if entry is None:
            entry = {
                "college_code": code,
                "college_name": name,
                "city": city or "Maharashtra",
                "branches": set(),
                "best_open": None,  # (prio, -yr, -pct, branch, pct, rnk)
            }
            by_code[code] = entry
        if br:
            entry["branches"].add(br)

        # Prefer latest year GOPENS/GOPENH/LOPENS highest-demand branch as map headline benchmark
        cat_prio = 0 if cat == "GOPENS" else (1 if cat in ("GOPENH", "LOPENS", "TFWS") else 2)
        cand = (cat_prio, -(yr or 0), -(pct or 0.0), br, pct, rnk, yr)
        if entry["best_open"] is None or cand[:3] < entry["best_open"][:3]:
            entry["best_open"] = cand

    catalog: List[dict] = []
    for code, entry in sorted(by_code.items(), key=lambda kv: kv[1]["college_name"]):
        loc = get_college_location(code, entry["college_name"], entry["city"])
        links = get_college_links(code)
        ins = get_college_insights_summary(code)
        bo = entry["best_open"]
        top_pct = round(float(bo[4]), 2) if bo and bo[4] is not None else None
        top_rnk = (
            round(float(bo[5]))
            if bo and bo[5] is not None and bo[4] is not None and scale.is_consistent(bo[6], bo[4], bo[5])
            else (round(scale.pct_to_rank(scale.latest_year, top_pct)) if top_pct is not None else None)
        )
        catalog.append(
            {
                "college_code": code,
                "college_name": entry["college_name"],
                "city": entry["city"],
                "lat": loc["lat"],
                "lng": loc["lng"],
                "is_exact_campus": loc["is_exact_campus"],
                "google_maps_url": loc["google_maps_url"],
                "branches_count": len(entry["branches"]),
                "branches": sorted(entry["branches"]),
                "top_branch": bo[3] if bo else None,
                "top_cutoff_percentile": top_pct,
                "top_cutoff_rank": top_rnk,
                "top_cutoff_year": bo[6] if bo else None,
                "is_autonomous": code in open_colleges,
                "is_minority": code in minority_colleges,
                **links,
                **ins,
            }
        )

    _MAP_CATALOG_CACHE = catalog
    return catalog


@app.get("/api/map/colleges")
def get_map_colleges(
    city: Optional[str] = None,
    branch: Optional[str] = None,
    search: Optional[str] = None,
    percentile: Optional[float] = None,
    rank: Optional[float] = None,
    category: str = "GOPENS",
    insights_only: bool = False,
    db: Session = Depends(get_db),
):
    """
    Returns geographic pins for all 400 Maharashtra engineering colleges.
    When percentile or rank is supplied, switches into Score Match Map mode and
    tags every matching college with its live prediction band (Within Range / Moderate / Ambitious).
    """
    catalog = _get_map_base_catalog(db)
    score_mode = percentile is not None or rank is not None

    match_by_code: dict[str, dict] = {}
    student_info = None
    if score_mode:
        pred_res = predict_colleges(
            PredictionRequest(
                percentile=percentile,
                rank=rank,
                category=(category or "GOPENS").upper().strip(),
                branch=branch or None,
                city=city or None,
            ),
            db,
        )
        student_info = pred_res.get("student")
        band_prio = {"Historically Within Range": 0, "Moderate": 1, "Ambitious": 2}
        for p in pred_res.get("predictions", []):
            code = p["college_code"]
            cur = match_by_code.get(code)
            p_key = (
                band_prio.get(p["prediction_category"], 9),
                p.get("historical_rank") or 999999,
            )
            if cur is None or p_key < cur["_key"]:
                match_by_code[code] = {
                    "_key": p_key,
                    "prediction_category": p["prediction_category"],
                    "chance_level": p.get("chance_level"),
                    "matched_branch": p["branch"],
                    "matched_percentile": p.get("historical_percentile"),
                    "matched_rank": p.get("historical_rank"),
                    "margin_percentile": p.get("margin_percentile"),
                    "matched_year": p.get("year"),
                    "matched_round": p.get("round"),
                    "matched_courses_count": (cur["matched_courses_count"] + 1) if cur else 1,
                }
            else:
                cur["matched_courses_count"] += 1

    q = (search or "").strip().lower()
    out = []
    for item in catalog:
        if city and item["city"].lower() != city.strip().lower():
            continue
        if branch and branch not in item["branches"]:
            continue
        if insights_only and item.get("nirf_median_lpa") is None and item.get("annual_fee_inr") is None:
            continue
        if q:
            if (
                q not in item["college_name"].lower()
                and q not in item["college_code"].lower()
                and q not in item["city"].lower()
            ):
                continue

        # Exclude full branches list from bulk map payload to keep response super light (~95KB)
        row = {k: v for k, v in item.items() if k != "branches"}
        if score_mode:
            m = match_by_code.get(item["college_code"])
            if not m:
                continue
            row.update({k: v for k, v in m.items() if k != "_key"})
        out.append(row)

    summary = {
        "total": len(out),
        "exact_campus_count": sum(1 for r in out if r["is_exact_campus"]),
        "within_range": sum(1 for r in out if r.get("prediction_category") == "Historically Within Range"),
        "moderate": sum(1 for r in out if r.get("prediction_category") == "Moderate"),
        "ambitious": sum(1 for r in out if r.get("prediction_category") == "Ambitious"),
    }
    return {
        "score_mode": score_mode,
        "student": student_info,
        "summary": summary,
        "colleges": out,
    }


# =============================================================================
# ENGINEERING BRANCH ENCYCLOPEDIA, 8-SEM SYLLABUS & LIVE ACAP/ILS SEAT EXPLORER
# =============================================================================


@app.get("/api/branches")
def list_engineering_branches(domain: Optional[str] = None, search: Optional[str] = None):
    """
    Returns all canonical Engineering & Technology branches with 8-semester syllabus metadata,
    career roles, GATE paper codes, and live 2026-27 Maharashtra Seat Matrix totals.
    """
    intake_stats = get_statewide_branch_intake_stats()
    matrix_data = _load_matrix()

    q = (sanitize_text(search, max_len=80) or "").strip().lower()
    dom = (sanitize_text(domain, max_len=60) or "").strip().lower()

    items = []
    domains = []
    seen_dom = set()

    for b in BRANCH_CATALOG:
        d_grp = b["domain_group"]
        if d_grp not in seen_dom:
            seen_dom.add(d_grp)
            domains.append(d_grp)
        if dom and d_grp.lower() != dom:
            continue
        if q and (
            q not in b["title"].lower()
            and q not in b["short_code"].lower()
            and q not in b["overview"].lower()
            and not any(q in r.lower() for r in b["career_roles"])
            and not any(q in t.lower() for t in b["tools_and_technologies"])
        ):
            continue

        st = intake_stats.get(
            b["slug"],
            {
                "mhtcet_colleges_count": 0,
                "mhtcet_choice_codes_count": 0,
                "total_sanctioned_intake": 0,
                "total_cap_seats": 0,
                "total_ils_seats": 0,
                "total_tfws_seats": 0,
                "total_ews_seats": 0,
                "total_acap_vacant_seats": 0,
            },
        )
        items.append(
            {
                **b,
                "intake_stats": st,
            }
        )

    all_cols = matrix_data.get("colleges", {})
    total_si = sum(int(c.get("total_sanctioned_intake") or 0) for c in all_cols.values())
    total_cap = sum(int(c.get("total_cap_seats") or 0) for c in all_cols.values())
    total_ils = sum(int(c.get("total_ils_seats") or 0) for c in all_cols.values())
    total_tfws = sum(int(c.get("total_tfws_seats") or 0) for c in all_cols.values())
    total_ews = sum(int(c.get("total_ews_seats") or 0) for c in all_cols.values())
    total_acap = sum(int(c.get("total_acap_vacant_seats") or 0) for c in all_cols.values())

    return {
        "total": len(items),
        "domains": domains,
        "statewide_seat_summary": {
            "academic_year": matrix_data.get("academic_year", "2026-27"),
            "colleges_count": len(all_cols),
            "total_sanctioned_intake": total_si,
            "total_cap_seats": total_cap,
            "total_ils_seats": total_ils,
            "total_tfws_seats": total_tfws,
            "total_ews_seats": total_ews,
            "total_acap_vacant_seats": total_acap,
            "seat_matrix_pdf_url": SEAT_MATRIX_PDF_URL,
            "acap_vacancy_pdf_url": ACAP_VACANCY_PDF_URL,
            "brochure_pdf_url": BROCHURE_2026_PDF_URL,
        },
        "official_curriculum_sources": OFFICIAL_CURRICULUM_SOURCES,
        "branches": items,
    }


@app.get("/api/branches/{slug_or_name}")
def get_engineering_branch_detail(slug_or_name: str, db: Session = Depends(get_db)):
    """
    Full 8-semester syllabus, career/salary breakdown, and top offering Maharashtra &
    All-India JoSAA colleges (with exact 2026 Sanctioned Intake & latest Open cutoffs).
    """
    prof = get_branch_profile(slug_or_name)
    if not prof:
        raise HTTPException(status_code=404, detail="Branch profile not found")

    target_slug = prof["slug"]
    intake_stats = get_statewide_branch_intake_stats().get(target_slug, {})
    scale = get_rank_scale(db)
    latest_yr = scale.latest_year

    # Find distinct DB branch_names mapping to this canonical branch slug
    distinct_b = [
        r[0]
        for r in db.query(CollegeRecord.branch_name).distinct().all()
        if r[0] and match_branch_slug(r[0]) == target_slug
    ]

    top_colleges = []
    if distinct_b:
        rows = (
            db.query(
                CollegeRecord.college_code,
                CollegeRecord.college_name,
                CollegeRecord.city,
                CollegeRecord.branch_name,
                CollegeRecord.choice_code,
                CollegeRecord.percentile,
                CollegeRecord.merit_rank,
                CollegeRecord.year,
                CollegeRecord.round_number,
                CollegeRecord.stage,
            )
            .filter(
                CollegeRecord.branch_name.in_(distinct_b),
                CollegeRecord.category.in_(["GOPENS", "GOPENO", "GOPENH", "LOPENS"]),
                CollegeRecord.percentile.isnot(None),
                CollegeRecord.year.in_([latest_yr, latest_yr - 1]),
            )
            .all()
        )
        best_by_col = {}
        for r in rows:
            st_p = _stage_priority(r.stage)
            if st_p > 1:
                continue
            sc = (-int(r.year or 0), st_p, int(r.round_number or 9), -float(r.percentile))
            if r.college_code not in best_by_col or sc < best_by_col[r.college_code][0]:
                best_by_col[r.college_code] = (sc, r)

        picked = sorted(
            best_by_col.values(),
            key=lambda item: (-float(item[1].percentile), item[1].college_code),
        )[:18]
        for _, r in picked:
            _, rnk_lat = _cutoff_ranks(
                scale, r.year, r.percentile, r.percentile, r.merit_rank, False
            )
            top_colleges.append(
                {
                    "college_code": r.college_code,
                    "college_name": r.college_name,
                    "city": r.city,
                    "branch_name": r.branch_name,
                    "choice_code": r.choice_code,
                    "open_cutoff_percentile": round(float(r.percentile), 2),
                    "open_cutoff_rank": int(round(rnk_lat)),
                    "year": r.year,
                    "round": r.round_number,
                    **get_college_links(r.college_code),
                    **get_college_insights_summary(r.college_code),
                    **get_course_intake(r.college_code, r.branch_name, r.choice_code),
                }
            )

    return {
        **prof,
        "matched_cet_branch_variants": sorted(distinct_b),
        "intake_stats": intake_stats,
        "official_curriculum_sources": OFFICIAL_CURRICULUM_SOURCES,
        "top_maharashtra_colleges": top_colleges,
    }


@app.get("/api/spot-vacancies")
def search_acap_and_ils_seats(
    city: Optional[str] = None,
    branch_slug: Optional[str] = None,
    search: Optional[str] = None,
    mode: str = "acap",  # "acap" | "ils" | "all"
    limit: int = 80,
    db: Session = Depends(get_db),
):
    """
    Official 2026-27 Post-CAP-IV Vacant Seats (ACAP / Spot Round) & 20% Institutional Quota (ILS)
    Explorer backed by Official State CET Cell PDFs.
    """
    limit = max(1, min(200, int(limit or 80)))
    matrix_data = _load_matrix()
    courses = matrix_data.get("courses", {})
    colleges_meta = matrix_data.get("colleges", {})

    # Map college_code -> city & canonical name from DB (cached with DB fingerprint)
    fp = get_cutoff_db_fingerprint()
    with _QUERY_CACHE_LOCK:
        cached_cc = _COL_CITY_CACHE["data"] if _COL_CITY_CACHE["fp"] == fp else None
    if cached_cc is not None:
        col_city = cached_cc
    else:
        city_rows = (
            db.query(
                CollegeRecord.college_code,
                CollegeRecord.college_name,
                CollegeRecord.city,
            )
            .distinct()
            .all()
        )
        col_city = {r[0]: (r[1], r[2]) for r in city_rows}
        with _QUERY_CACHE_LOCK:
            _COL_CITY_CACHE["fp"] = fp
            _COL_CITY_CACHE["data"] = col_city

    q = (sanitize_text(search, max_len=80) or "").strip().lower()
    ct_f = (sanitize_text(city, max_len=60) or "").strip().lower()
    bs_f = (sanitize_text(branch_slug, max_len=60) or "").strip().lower()

    results = []
    for ch, item in courses.items():
        if ch.endswith("T"):
            continue
        ccode = item["college_code"]
        acap_v = int(item.get("acap_vacant_seats") or 0)
        ils_v = int(item.get("ils_seats") or 0)
        if mode == "acap" and acap_v <= 0:
            continue
        if mode == "ils" and ils_v <= 0:
            continue

        db_name, db_city = col_city.get(
            ccode, (colleges_meta.get(ccode, {}).get("official_name") or ccode, "")
        )
        if ct_f and (db_city or "").lower() != ct_f:
            continue
        b_slug = match_branch_slug(item.get("branch_name") or "")
        if bs_f and b_slug != bs_f:
            continue
        if q and (
            q not in (db_name or "").lower()
            and q not in ccode.lower()
            and q not in (db_city or "").lower()
            and q not in (item.get("branch_name") or "").lower()
            and q not in ch.lower()
        ):
            continue

        ins = get_college_insights_summary(ccode)
        results.append(
            {
                "choice_code": ch,
                "college_code": ccode,
                "college_name": db_name,
                "city": db_city,
                "official_status": colleges_meta.get(ccode, {}).get("official_status"),
                "branch_name": item.get("branch_name"),
                "branch_slug": b_slug,
                "sanctioned_intake": int(item.get("sanctioned_intake") or 0),
                "cap_seats": int(item.get("cap_seats") or 0),
                "ai_seats": int(item.get("ai_seats") or 0),
                "minority_seats": int(item.get("minority_seats") or 0),
                "ils_seats": ils_v,
                "ews_seats": int(item.get("ews_seats") or 0),
                "tfws_seats": int(item.get("tfws_seats") or 0),
                "tfws_choice_code": item.get("tfws_choice_code"),
                "acap_vacant_seats": acap_v,
                **get_college_links(ccode),
                **ins,
            }
        )

    # Sort premier NIRF-verified colleges first, then highest vacant/ILS seats
    results.sort(
        key=lambda x: (
            0 if x.get("nirf_median_lpa") is not None else 1,
            -(x.get("nirf_median_lpa") or 0.0),
            -(x["ils_seats"] if mode == "ils" else x["acap_vacant_seats"]),
        )
    )

    return {
        "academic_year": matrix_data.get("academic_year", "2026-27"),
        "mode": mode,
        "total_matching_courses": len(results),
        "total_acap_seats_in_filter": sum(r["acap_vacant_seats"] for r in results),
        "total_ils_seats_in_filter": sum(r["ils_seats"] for r in results),
        "seat_matrix_pdf_url": SEAT_MATRIX_PDF_URL,
        "acap_vacancy_pdf_url": ACAP_VACANCY_PDF_URL,
        "results": results[:limit],
    }
