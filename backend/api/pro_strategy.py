"""
Flagship Paid User USP Engine — Pro Strategy Lab & VIP Command Center (/api/pro/*).

Combines 198,336+ Maharashtra CAP R1–R4 cutoffs, 67,442+ All-India JoSAA/CSAB cutoffs,
official State CET Cell 2026-27 ACAP Spot & 20% ILS seat matrices, and verified
NIRF/FRA financial structures to deliver three high-value algorithmic engines:
  1. POST /api/pro/round-simulator       — CAP R1->R4 Trajectory & Freeze-vs-Float Advisor
  2. POST /api/pro/acap-ils-sniper       — ACAP Spot & 20% ILS Sniper + Scholarship Break-Even
  3. POST /api/pro/cross-counselling-matrix — JoSAA vs CAP 5-Year Wealth Arbitrage Matrix
"""

from __future__ import annotations

import math
import re
import statistics
import threading
from collections import OrderedDict
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .all_india import (
    OFFICIAL_INDIA_SOURCES,
    AllIndiaPredictRequest,
    _get_india_conn,
    _run_josaa_prediction,
)
from .branch_catalog import match_branch_slug
from .college_insights import (
    FRA_PORTAL_URL,
    MAHADBT_PORTAL_URL,
    NIRF_PORTAL_URL,
    VERIFIED_COLLEGE_INSIGHTS,
    get_college_insights_summary,
)
from .college_websites import get_college_links
from .database import get_app_db, get_cutoff_db_fingerprint, get_db
from .models import CollegeRecord
from .rank_scale import get_rank_scale
from .seat_matrix import (
    ACAP_VACANCY_PDF_URL,
    SEAT_MATRIX_PDF_URL,
    _load_matrix,
    get_course_intake,
)
from .security import (
    resolve_verified_entitlement_tier,
    sanitize_dte_code,
    sanitize_text,
)

router = APIRouter(prefix="/api/pro", tags=["Pro Strategy Command Center"])

WOMENS_ONLY_COLLEGES = {"3035", "4304", "6276", "6285", "6938", "16372"}
COLLEGE_CODE_ALIASES = {"16006": "6006", "14005": "4005"}
_CAT_CODE_RE = re.compile(r"^(G|L|PWD|DEF|DEFR)([A-Z0-9]+?)([SHO])$")


def _norm_college_code(code: Optional[str]) -> str:
    clean = sanitize_dte_code(code)
    if not clean:
        raw = re.sub(r"[^0-9]", "", str(code or ""))
        clean = raw[1:] if len(raw) == 5 and raw.startswith("0") else raw
    return COLLEGE_CODE_ALIASES.get(clean, clean)


def _compute_mh_net_fee(
    sticker_annual_inr: int,
    category: str,
    gender: str,
    income_below_8l: bool,
) -> Tuple[int, str]:
    """Compute net annual Maharashtra payable fee under official MahaDBT/TFWS/Girls GR."""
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


def _eligible_mh_categories(
    req_cat: str,
    gender: str,
    income_below_8l: bool,
) -> Tuple[List[str], set[str], bool]:
    """
    Build ordered directly-eligible MH CAP categories (without synthetic fallback
    discounts) plus boolean is_female.
    """
    cat = (req_cat or "GOPENS").upper().strip()
    is_female = (gender or "male").strip().lower() == "female" or cat.startswith("L")
    m = _CAT_CODE_RE.match(cat)

    ordered: List[str] = []
    seen = set()

    def add(code: Optional[str]) -> None:
        if code and code not in seen:
            seen.add(code)
            ordered.append(code)

    add(cat)
    if m:
        prefix, caste, suffix = m.group(1), m.group(2), m.group(3)
        if is_female:
            add(f"L{caste}{suffix}")
            add(f"L{caste}S")
            add(f"L{caste}H")
            add(f"L{caste}O")
        add(f"G{caste}S")
        add(f"G{caste}H")
        add(f"G{caste}O")
        if prefix in ("PWD", "DEF", "DEFR"):
            add(f"{prefix}{caste}S")
            add(f"{prefix}{caste}H")
    if is_female:
        add("LOPENS")
        add("LOPENH")
        add("LOPENO")
    add("GOPENS")
    add("GOPENH")
    add("GOPENO")
    if cat in ("EWS", "MI"):
        add(cat)
    if income_below_8l or cat == "TFWS":
        add("TFWS")

    return ordered, set(ordered), is_female


def _logistic_prob(student_rank: float, closing_rank: float, sigma: float = 0.14) -> float:
    """Smooth probability (%) of securing a seat given rank & historical closing dispersion."""
    if closing_rank <= 0 or student_rank <= 0:
        return 1.0
    z = math.log(max(1.0, float(closing_rank)) / max(1.0, float(student_rank))) / max(0.06, float(sigma))
    z_clamped = max(-18.0, min(18.0, 1.75 * z))
    prob = 100.0 / (1.0 + math.exp(-z_clamped))
    return round(min(99.0, max(1.0, prob)), 1)


def _branch_matches_group(branch_name: str, group: str) -> bool:
    g = (group or "all").strip().lower()
    if g in ("all", "any", ""):
        return True
    low = (branch_name or "").lower()
    if g == "cs_it_ai":
        return any(
            k in low
            for k in (
                "computer",
                "information technology",
                "artificial intelligence",
                "data science",
                "cyber",
                "software",
                "cse",
                "ai",
                "mathematics and computing",
            )
        )
    if g == "ece_entc":
        return any(
            k in low
            for k in (
                "electronics",
                "telecommunication",
                "ece",
                "entc",
                "vlsi",
                "instrumentation",
            )
        )
    if g == "core_mech_elec":
        return any(
            k in low
            for k in (
                "mechanical",
                "electrical",
                "robotics",
                "automation",
                "mechatronics",
                "aerospace",
                "production",
            )
        )
    return True


_TRAJ_LOCK = threading.Lock()
_TRAJ_CACHE: "OrderedDict[tuple, List[Dict[str, Any]]]" = OrderedDict()
_TRAJ_CACHE_MAX = 64


def _build_course_trajectories(
    db: Session,
    *,
    req_cat: str,
    gender: str,
    income_below_8l: bool,
    branches: Optional[List[str]] = None,
    cities: Optional[List[str]] = None,
    include_tfws: bool = True,
) -> Tuple[List[Dict[str, Any]], int, Any]:
    """
    Build round-by-round (R1..R4) closing trajectories & multi-year volatility
    for all matching Maharashtra engineering courses.
    """
    scale = get_rank_scale(db)
    latest_year = scale.latest_year
    eligible_list, _, is_female = _eligible_mh_categories(req_cat, gender, income_below_8l)
    if not include_tfws and req_cat.upper() != "TFWS":
        eligible_list = [c for c in eligible_list if c != "TFWS"]
    cat_prio = {c: idx for idx, c in enumerate(eligible_list)}

    clean_branches = [b.strip() for b in (branches or []) if b and b.strip()]
    clean_cities = [c.strip() for c in (cities or []) if c and c.strip()]
    traj_key = (
        get_cutoff_db_fingerprint(),
        (req_cat or "GOPENS").upper().strip(),
        bool(is_female),
        bool(income_below_8l),
        tuple(sorted(clean_branches)),
        tuple(sorted(clean_cities)),
        bool(include_tfws),
    )
    with _TRAJ_LOCK:
        cached_courses = _TRAJ_CACHE.get(traj_key)
        if cached_courses is not None:
            _TRAJ_CACHE.move_to_end(traj_key)
            return cached_courses, latest_year, scale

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
        CollegeRecord.category.in_(eligible_list),
        CollegeRecord.percentile.isnot(None),
        CollegeRecord.round_number.in_([1, 2, 3, 4]),
    )

    if clean_branches:
        query = query.filter(CollegeRecord.branch_name.in_(clean_branches))
    if clean_cities:
        query = query.filter(CollegeRecord.city.in_(clean_cities))
    if not is_female:
        query = query.filter(~CollegeRecord.college_code.in_(list(WOMENS_ONLY_COLLEGES)))

    # Key: (college_code, branch_name, is_tfws) -> year -> round -> best (score, record)
    grouped: Dict[Tuple[str, str, bool], Dict[int, Dict[int, Tuple[tuple, Any]]]] = {}
    meta: Dict[Tuple[str, str, bool], Dict[str, Any]] = {}

    for r in query.all():
        code = _norm_college_code(r.college_code)
        if not is_female and (
            code in WOMENS_ONLY_COLLEGES
            or str(r.choice_code or "").upper().endswith("F")
        ):
            continue
        is_tfws = (r.category == "TFWS") or str(r.choice_code or "").upper().endswith("T")
        if is_tfws and not (include_tfws and (income_below_8l or req_cat.upper() == "TFWS")):
            continue
        ckey = (code, r.branch_name, is_tfws)
        st_prio = 0 if r.stage in ("I", "MH", "AI") else 1
        lang_prio = 1 if str(r.choice_code or "").upper().endswith("L") else 0
        c_prio = 0 if is_tfws else cat_prio.get(r.category, 99)
        score = (c_prio, lang_prio, st_prio, float(r.percentile))

        yr_map = grouped.setdefault(ckey, {}).setdefault(int(r.year), {})
        rn = int(r.round_number)
        if rn not in yr_map or score < yr_map[rn][0]:
            yr_map[rn] = (score, r)

        if ckey not in meta or (
            not str(meta[ckey].get("choice_code") or "")
            and str(r.choice_code or "")
        ):
            meta[ckey] = {
                "college_code": code,
                "college_name": r.college_name,
                "city": r.city or "",
                "branch": r.branch_name,
                "choice_code": r.choice_code or "",
                "is_tfws": is_tfws,
            }

    courses: List[Dict[str, Any]] = []
    for ckey, yr_dict in grouped.items():
        m = meta[ckey]
        latest_course_yr = max(yr_dict.keys())
        rmap = yr_dict[latest_course_yr]
        p_raw = {rn: float(rmap[rn][1].percentile) for rn in rmap}

        p1 = p_raw.get(1) or p_raw.get(2) or p_raw.get(3) or p_raw.get(4)
        if p1 is None:
            continue
        p2 = min(p1, p_raw[2]) if 2 in p_raw else p1
        p3 = min(p2, p_raw[3]) if 3 in p_raw else p2
        p4 = min(p3, p_raw[4]) if 4 in p_raw else p3

        rk1 = float(scale.pct_to_rank(latest_year, p1))
        rk2 = max(rk1, float(scale.pct_to_rank(latest_year, p2)))
        rk3 = max(rk2, float(scale.pct_to_rank(latest_year, p3)))
        rk4 = max(rk3, float(scale.pct_to_rank(latest_year, p4)))

        # Empirical multi-year dispersion from final round log-closing ranks
        final_log_ranks: List[float] = []
        for yr_val, yr_rmap in yr_dict.items():
            last_rn = max(yr_rmap.keys())
            last_pct = float(yr_rmap[last_rn][1].percentile)
            last_rk = float(scale.pct_to_rank(latest_year, last_pct))
            final_log_ranks.append(math.log(max(1.0, last_rk)))
        if len(final_log_ranks) >= 2:
            sigma = max(0.08, min(0.26, float(statistics.pstdev(final_log_ranks)) + 0.04))
        else:
            sigma = 0.13

        # Pick representative basis_category & choice_code from final available round
        rep_rec = rmap[max(rmap.keys())][1]
        basis_cat = rep_rec.category
        choice_code = rep_rec.choice_code or m["choice_code"]

        ins_raw = VERIFIED_COLLEGE_INSIGHTS.get(m["college_code"])
        eff_fee_cat = "TFWS" if m["is_tfws"] else basis_cat
        if ins_raw:
            net_yr_fee, fee_scheme = _compute_mh_net_fee(
                ins_raw["annual_open_inr"], eff_fee_cat, gender, income_below_8l
            )
            four_yr_net_fee = net_yr_fee * 4
        else:
            net_yr_fee, fee_scheme, four_yr_net_fee = None, None, None

        courses.append(
            {
                **m,
                "choice_code": choice_code,
                "basis_category": basis_cat,
                "data_year": latest_course_yr,
                "r1_percentile": round(p1, 2),
                "r2_percentile": round(p2, 2),
                "r3_percentile": round(p3, 2),
                "r4_percentile": round(p4, 2),
                "r1_rank": int(round(rk1)),
                "r2_rank": int(round(rk2)),
                "r3_rank": int(round(rk3)),
                "r4_rank": int(round(rk4)),
                "sigma": round(sigma, 4),
                "net_annual_fee_inr": net_yr_fee,
                "four_year_net_fee_inr": four_yr_net_fee,
                "fee_scheme": fee_scheme,
                **get_college_links(m["college_code"]),
                **get_college_insights_summary(m["college_code"]),
                **get_course_intake(m["college_code"], m["branch"], choice_code),
            }
        )

    with _TRAJ_LOCK:
        _TRAJ_CACHE[traj_key] = courses
        _TRAJ_CACHE.move_to_end(traj_key)
        while len(_TRAJ_CACHE) > _TRAJ_CACHE_MAX:
            _TRAJ_CACHE.popitem(last=False)

    return courses, latest_year, scale


# =====================================================================
# ENGINE 1: CAP R1->R4 ROUND SIMULATOR & FREEZE-VS-FLOAT DECISION ENGINE
# =====================================================================

class RoundSimulatorRequest(BaseModel):
    percentile: Optional[float] = Field(default=None, ge=0.01, le=100.0)
    rank: Optional[float] = Field(default=None, ge=1.0, le=500000.0)
    category: str = Field(default="GOPENS", min_length=1, max_length=24)
    gender: str = Field(default="male", max_length=12)
    income_below_8l: bool = Field(default=True)
    branches: Optional[List[str]] = Field(default=None, max_length=50)
    cities: Optional[List[str]] = Field(default=None, max_length=50)
    current_allotted_college_code: Optional[str] = Field(default=None, max_length=16)
    current_allotted_branch: Optional[str] = Field(default=None, max_length=140)
    current_round: int = Field(default=1, ge=1, le=3)


_ROUND_GUIDANCE = {
    1: "Round 1: If satisfied, FREEZE & report; if targeting a higher ladder preference, pay ₹1,000 Seat Acceptance & select NOT FREEZE (Betterment).",
    2: "Round 2: Retaining Betterment preserves your upgraded seat safely while higher preferences stay active for Round 3.",
    3: "Round 3: Last optional Betterment window before Final Round 4 — remove any lower-appeal upper choices before Round 4 lock.",
    4: "Round 4 (Final CAP): Auto-Frozen allotment — no further Betterment round; prepare physical reporting or check ACAP/ILS Spot sniper.",
}


@router.post("/round-simulator")
def simulate_cap_rounds_and_freeze_float(
    req: RoundSimulatorRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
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
    if not (0 < student_pct <= 100) or student_rank < 1:
        raise HTTPException(status_code=400, detail="Invalid percentile or rank")

    req_cat = (req.category or "GOPENS").upper().strip()
    courses, _, _ = _build_course_trajectories(
        db,
        req_cat=req_cat,
        gender=req.gender,
        income_below_8l=req.income_below_8l,
        branches=req.branches,
        cities=req.cities,
        include_tfws=True,
    )
    if not courses:
        raise HTTPException(
            status_code=404,
            detail="No matching Maharashtra CAP courses found for these filters.",
        )

    evaluated: List[Dict[str, Any]] = []
    for c in courses:
        p1 = _logistic_prob(student_rank, c["r1_rank"], c["sigma"])
        p2 = max(p1, _logistic_prob(student_rank, c["r2_rank"], c["sigma"]))
        p3 = max(p2, _logistic_prob(student_rank, c["r3_rank"], c["sigma"]))
        p4 = max(p3, _logistic_prob(student_rank, c["r4_rank"], c["sigma"]))
        band = "Dream" if p4 < 45.0 else ("Target" if p4 < 78.0 else "Safe")
        evaluated.append(
            {
                **c,
                "prob_r1": p1,
                "prob_r2": p2,
                "prob_r3": p3,
                "prob_r4": p4,
                "band": band,
            }
        )

    # Select balanced 30-choice Strategic Preference Ladder
    strategic = [
        e
        for e in evaluated
        if (0.35 * student_rank <= e["r4_rank"] <= 2.6 * student_rank) or e["prob_r4"] >= 8.0
    ]
    if len(strategic) < 12:
        strategic = sorted(evaluated, key=lambda x: abs(x["r4_rank"] - student_rank))[:25]

    dreams = sorted([e for e in strategic if e["band"] == "Dream"], key=lambda x: (x["r1_rank"], -x["prob_r4"]))[:10]
    targets = sorted([e for e in strategic if e["band"] == "Target"], key=lambda x: (x["r1_rank"], -x["prob_r4"]))[:12]
    safes = sorted([e for e in strategic if e["band"] == "Safe"], key=lambda x: (x["r1_rank"], -x["prob_r4"]))[:8]

    ladder_raw = dreams + targets + safes
    if len(ladder_raw) < 12:
        seen_ids = {(x["college_code"], x["branch"], x["is_tfws"]) for x in ladder_raw}
        extras = [
            x
            for x in sorted(strategic, key=lambda e: abs(e["r4_rank"] - student_rank))
            if (x["college_code"], x["branch"], x["is_tfws"]) not in seen_ids
        ]
        ladder_raw.extend(extras[: 20 - len(ladder_raw)])

    # Sort strictly by prestige (R1 closing rank ascending, TFWS above regular for same course)
    ladder_raw.sort(
        key=lambda x: (
            x["r1_rank"],
            0 if x["is_tfws"] else 1,
            x["r4_rank"],
        )
    )
    ladder = [{**item, "preference_no": idx} for idx, item in enumerate(ladder_raw, start=1)]

    # Simulate Round 1 -> Round 4 Expected Allotment Trajectory
    tier = resolve_verified_entitlement_tier(x_entitlement_token, app_db, authorization)
    is_pro = tier in ("pro", "vip")

    full_trajectory: List[Dict[str, Any]] = []
    prev_pref_no: Optional[int] = None
    for rn in (1, 2, 3, 4):
        prob_key = f"prob_r{rn}"
        allotted = next((c for c in ladder if c[prob_key] >= 52.0), None)
        if allotted is None:
            allotted = max(ladder, key=lambda c: c[prob_key])
        upgraded = (
            rn > 1
            and prev_pref_no is not None
            and allotted["preference_no"] < prev_pref_no
        )
        prev_pref_no = allotted["preference_no"]
        row = {
            "round": rn,
            "locked": (not is_pro) and rn > 1,
            "preference_no": allotted["preference_no"],
            "probability_pct": allotted[prob_key],
            "upgraded_from_prev_round": upgraded,
            "city": allotted["city"],
            "branch": allotted["branch"],
            "is_tfws": allotted["is_tfws"],
            "nirf_median_lpa": allotted.get("nirf_median_lpa"),
            "annual_fee_inr": allotted.get("net_annual_fee_inr") or allotted.get("annual_fee_inr"),
            "cutoff_percentile": allotted[f"r{rn}_percentile"],
            "action_guidance": _ROUND_GUIDANCE[rn],
        }
        if is_pro or rn == 1:
            row.update(
                {
                    "college_code": allotted["college_code"],
                    "college_name": allotted["college_name"],
                    "choice_code": allotted["choice_code"],
                    "official_website": allotted.get("official_website"),
                    "band": allotted["band"],
                }
            )
        full_trajectory.append(row)

    # Freeze-vs-Float Decision Engine
    anchor_seat = None
    custom_anchor_matched = False
    if req.current_allotted_college_code:
        target_code = _norm_college_code(req.current_allotted_college_code)
        branch_q = (sanitize_text(req.current_allotted_branch, max_len=140) or "").strip().lower()
        matching_col = [e for e in evaluated if e["college_code"] == target_code]
        if matching_col:
            if branch_q:
                exact_b = [e for e in matching_col if branch_q in e["branch"].lower()]
                if exact_b:
                    matching_col = exact_b
            anchor_seat = min(matching_col, key=lambda x: abs(x["r4_rank"] - student_rank))
            custom_anchor_matched = True

    if anchor_seat is None:
        r1_item = full_trajectory[0]
        anchor_seat = next(
            (
                c
                for c in ladder
                if c["college_code"] == r1_item.get("college_code")
                and c["branch"] == r1_item.get("branch")
                and c["is_tfws"] == r1_item.get("is_tfws")
            ),
            ladder[-1],
        )

    superior_candidates = [
        e
        for e in evaluated
        if e["prob_r4"] >= 10.0
        and (
            e["r1_rank"] < anchor_seat["r1_rank"] * 0.96
            or (
                e["college_code"] == anchor_seat["college_code"]
                and e["branch"] == anchor_seat["branch"]
                and e["is_tfws"]
                and not anchor_seat["is_tfws"]
            )
        )
    ]
    superior_candidates.sort(
        key=lambda x: (x["r1_rank"], 0 if x["is_tfws"] else 1, -x["prob_r4"])
    )
    safe_betterment_full = [
        {**item, "betterment_pref_no": idx}
        for idx, item in enumerate(superior_candidates[:40], start=1)
    ]

    next_rn = min(4, int(req.current_round) + 1)
    next_prob_key = f"prob_r{next_rn}"
    top_realistic = [c for c in safe_betterment_full if c["prob_r4"] >= 15.0][:6]
    if top_realistic:
        comp_next = 1.0
        comp_r4 = 1.0
        for c in top_realistic:
            comp_next *= 1.0 - min(0.85, c[next_prob_key] / 100.0)
            comp_r4 *= 1.0 - min(0.85, c["prob_r4"] / 100.0)
        next_round_upgrade_prob = round(min(97.0, (1.0 - comp_next) * 100.0), 1)
        by_round4_upgrade_prob = round(min(97.0, (1.0 - comp_r4) * 100.0), 1)
    else:
        next_round_upgrade_prob = 4.0
        by_round4_upgrade_prob = 6.0

    anchor_lpa = float(anchor_seat.get("nirf_median_lpa") or 5.0)
    lpa_gains = [
        round(float(c["nirf_median_lpa"]) - anchor_lpa, 2)
        for c in safe_betterment_full
        if c.get("nirf_median_lpa") is not None and c["prob_r4"] >= 20.0
    ]
    max_lpa_gain = max(lpa_gains, default=0.0)
    if max_lpa_gain < 0:
        max_lpa_gain = 0.0

    if by_round4_upgrade_prob >= 45.0:
        ff_verdict = "FLOAT_STRONGLY_RECOMMENDED"
        ff_headline = f"Float (Not Freeze) — {by_round4_upgrade_prob:.0f}% odds of upgrading to a stronger preference by Round 4"
    elif by_round4_upgrade_prob >= 20.0:
        ff_verdict = "FLOAT_CALCULATED_SHOT"
        ff_headline = f"Calculated Float — {by_round4_upgrade_prob:.0f}% upgrade probability with zero downside risk"
    else:
        ff_verdict = "FREEZE_RECOMMENDED"
        ff_headline = "Freeze Recommended — Current allotment already sits near your highest historical rank ceiling"

    return {
        "tier": tier,
        "is_pro": is_pro,
        "student": {
            "percentile": round(student_pct, 4),
            "rank": int(round(student_rank)),
            "category": req_cat,
            "gender": "female" if (req.gender.lower() == "female" or req_cat.startswith("L")) else "male",
            "income_below_8l": req.income_below_8l,
            "rank_scale_year": latest_year,
        },
        "summary": {
            "evaluated_courses": len(evaluated),
            "ladder_size": len(ladder),
            "betterment_targets_count": len(safe_betterment_full),
            "locked_ladder_count": 0 if is_pro else max(0, len(ladder) - 4),
            "locked_betterment_count": 0 if is_pro else max(0, len(safe_betterment_full) - 2),
        },
        "round_trajectory": full_trajectory,
        "freeze_float_advisor": {
            "verdict": ff_verdict,
            "headline": ff_headline,
            "current_round": req.current_round,
            "custom_anchor_matched": custom_anchor_matched,
            "anchor_seat": {
                "college_code": anchor_seat["college_code"],
                "college_name": anchor_seat["college_name"],
                "city": anchor_seat["city"],
                "branch": anchor_seat["branch"],
                "choice_code": anchor_seat["choice_code"],
                "is_tfws": anchor_seat["is_tfws"],
                "r1_percentile": anchor_seat["r1_percentile"],
                "r4_percentile": anchor_seat["r4_percentile"],
                "nirf_median_lpa": anchor_seat.get("nirf_median_lpa"),
            },
            "next_round": next_rn,
            "next_round_upgrade_prob_pct": next_round_upgrade_prob,
            "by_round4_upgrade_prob_pct": by_round4_upgrade_prob,
            "max_median_lpa_gain": max_lpa_gain,
            "safe_betterment_option_list": (
                safe_betterment_full if is_pro else safe_betterment_full[:2]
            ),
        },
        "preference_probabilities": ladder if is_pro else ladder[:4],
    }


# =====================================================================
# ENGINE 2: ACAP SPOT & 20% ILS MERIT SNIPER + SCHOLARSHIP BREAK-EVEN
# =====================================================================

class AcapIlsSniperRequest(BaseModel):
    percentile: Optional[float] = Field(default=None, ge=0.01, le=100.0)
    rank: Optional[float] = Field(default=None, ge=1.0, le=500000.0)
    category: str = Field(default="GOPENS", min_length=1, max_length=24)
    gender: str = Field(default="male", max_length=12)
    income_below_8l: bool = Field(default=True)
    mode: str = Field(default="both", max_length=16)  # both | acap | ils
    max_four_year_budget_inr: Optional[int] = Field(default=None, ge=100000, le=4000000)
    branches: Optional[List[str]] = Field(default=None, max_length=50)
    cities: Optional[List[str]] = Field(default=None, max_length=50)


def _find_best_cap_anchor(
    db: Session,
    *,
    student_rank: float,
    req_cat: str,
    gender: str,
    income_below_8l: bool,
    branches: Optional[List[str]],
    cities: Optional[List[str]],
) -> Dict[str, Any]:
    """Identify the student's best guaranteed/likely regular CAP seat for scholarship break-even comparison."""
    courses, _, _ = _build_course_trajectories(
        db,
        req_cat=req_cat,
        gender=gender,
        income_below_8l=income_below_8l,
        branches=branches,
        cities=cities,
        include_tfws=True,
    )
    reachable = [c for c in courses if student_rank <= c["r4_rank"] * 1.05]
    if not reachable and courses:
        reachable = sorted(courses, key=lambda x: abs(x["r4_rank"] - student_rank))[:10]

    best = None
    if reachable:
        verified_reach = [r for r in reachable if r.get("nirf_median_lpa") is not None]
        pool = verified_reach or reachable
        best = max(
            pool,
            key=lambda x: (
                float(x.get("nirf_median_lpa") or 0.0),
                -int(x["r4_rank"]),
            ),
        )

    if not best:
        est_net, scheme = _compute_mh_net_fee(125_000, req_cat, gender, income_below_8l)
        return {
            "college_code": None,
            "college_name": "Standard State CAP Seat Benchmark",
            "city": "Maharashtra",
            "branch": "Engineering",
            "nirf_median_lpa": 4.5,
            "net_annual_fee_inr": est_net,
            "four_year_net_fee_inr": est_net * 4,
            "scheme_applied": scheme,
        }

    net_yr = best.get("net_annual_fee_inr")
    scheme = best.get("fee_scheme")
    if net_yr is None:
        net_yr, scheme = _compute_mh_net_fee(125_000, req_cat, gender, income_below_8l)
    return {
        "college_code": best["college_code"],
        "college_name": best["college_name"],
        "city": best["city"],
        "branch": best["branch"],
        "choice_code": best["choice_code"],
        "nirf_median_lpa": float(best.get("nirf_median_lpa") or 4.5),
        "net_annual_fee_inr": int(net_yr),
        "four_year_net_fee_inr": int(net_yr) * 4,
        "scheme_applied": scheme or "CAP Merit Seat",
    }


@router.post("/acap-ils-sniper")
def acap_ils_merit_sniper(
    req: AcapIlsSniperRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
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
    if not (0 < student_pct <= 100) or student_rank < 1:
        raise HTTPException(status_code=400, detail="Invalid percentile or rank")

    req_cat = (req.category or "GOPENS").upper().strip()
    is_female = (req.gender or "male").strip().lower() == "female" or req_cat.startswith("L")
    mode = (req.mode or "both").strip().lower()
    if mode not in ("both", "acap", "ils"):
        mode = "both"

    tier = resolve_verified_entitlement_tier(x_entitlement_token, app_db, authorization)
    is_pro = tier in ("pro", "vip")

    best_cap_anchor = _find_best_cap_anchor(
        db,
        student_rank=student_rank,
        req_cat=req_cat,
        gender=req.gender,
        income_below_8l=req.income_below_8l,
        branches=req.branches,
        cities=req.cities,
    )
    anchor_4yr_net = best_cap_anchor["four_year_net_fee_inr"]
    anchor_median_lpa = float(best_cap_anchor["nirf_median_lpa"])

    # Scan Open CAP benchmarks + 2026-27 ACAP/ILS matrix (Spot/ILS seats use Open merit)
    open_cats = ["GOPENS", "GOPENH", "GOPENO"]
    if is_female:
        open_cats = ["LOPENS", "GOPENS", "LOPENH", "GOPENH", "GOPENO"]
    open_prio = {c: idx for idx, c in enumerate(open_cats)}

    q = db.query(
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
        CollegeRecord.category.in_(open_cats),
        CollegeRecord.percentile.isnot(None),
        CollegeRecord.round_number.in_([1, 2, 3, 4]),
    )
    clean_branches = [b.strip() for b in (req.branches or []) if b and b.strip()]
    clean_cities = [c.strip() for c in (req.cities or []) if c and c.strip()]
    if clean_branches:
        q = q.filter(CollegeRecord.branch_name.in_(clean_branches))
    if clean_cities:
        q = q.filter(CollegeRecord.city.in_(clean_cities))
    if not is_female:
        q = q.filter(~CollegeRecord.college_code.in_(list(WOMENS_ONLY_COLLEGES)))

    by_course: Dict[Tuple[str, str], Dict[int, Dict[int, Tuple[tuple, Any]]]] = {}
    course_meta: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for r in q.all():
        code = _norm_college_code(r.college_code)
        if str(r.choice_code or "").upper().endswith("T"):
            continue
        ckey = (code, r.branch_name)
        st_prio = 0 if r.stage in ("I", "MH", "AI") else 1
        lang_prio = 1 if str(r.choice_code or "").upper().endswith("L") else 0
        sc = (open_prio.get(r.category, 99), lang_prio, st_prio, float(r.percentile))
        yr_map = by_course.setdefault(ckey, {}).setdefault(int(r.year), {})
        rn = int(r.round_number)
        if rn not in yr_map or sc < yr_map[rn][0]:
            yr_map[rn] = (sc, r)
        if ckey not in course_meta:
            course_meta[ckey] = {
                "college_code": code,
                "college_name": r.college_name,
                "city": r.city or "",
                "branch": r.branch_name,
                "choice_code": r.choice_code or "",
            }

    matrix = _load_matrix()
    by_col_branch = matrix.get("by_col_branch", {})

    targets: List[Dict[str, Any]] = []
    for ckey, yr_dict in by_course.items():
        code, bname = ckey
        meta = course_meta[ckey]
        intake = by_col_branch.get((code, bname.strip().lower()))
        if not intake:
            intake = get_course_intake(code, bname, meta.get("choice_code"))
        sanctioned = int(intake.get("sanctioned_intake") or 0)
        acap_vacant = int(intake.get("acap_vacant_seats") or 0)
        ils_seats = int(intake.get("ils_seats") or 0)

        if mode == "acap" and acap_vacant <= 0:
            continue
        if mode == "ils" and ils_seats <= 0:
            continue
        if mode == "both" and (acap_vacant <= 0 and ils_seats <= 0):
            continue

        latest_c_yr = max(yr_dict.keys())
        rmap = yr_dict[latest_c_yr]
        p_final = float(rmap[max(rmap.keys())][1].percentile)
        r4_open_rank = max(1, int(round(scale.pct_to_rank(latest_year, p_final))))

        ins_raw = VERIFIED_COLLEGE_INSIGHTS.get(code)
        is_upgrade_target = r4_open_rank <= student_rank * 1.15 or (
            ins_raw is not None and float(ins_raw["nirf_median_lpa"]) > anchor_median_lpa
        )
        if not is_upgrade_target:
            continue

        denom = max(30, sanctioned)
        v_ratio = acap_vacant / denom
        ils_ratio = (ils_seats / denom) if mode in ("both", "ils") else 0.0
        relax_mult = 1.18 + min(0.95, 1.35 * v_ratio + 0.60 * ils_ratio)
        est_spot_rank = int(round(r4_open_rank * relax_mult))
        est_spot_pct = round(float(scale.rank_to_pct(latest_year, est_spot_rank)), 2)
        spot_prob = _logistic_prob(student_rank, est_spot_rank, sigma=0.22)
        if spot_prob < 18.0:
            continue

        if ins_raw:
            spot_annual_fee = int(ins_raw["annual_open_inr"])
            spot_4yr_fee = spot_annual_fee * 4
            if is_pro and req.max_four_year_budget_inr and spot_4yr_fee > req.max_four_year_budget_inr:
                continue
            extra_4yr_cost = spot_4yr_fee - anchor_4yr_net
            med_lpa = float(ins_raw["nirf_median_lpa"])
            sal_jump = round(med_lpa - anchor_median_lpa, 2)
            if sal_jump > 0:
                breakeven_months = (
                    0.0
                    if extra_4yr_cost <= 0
                    else round((extra_4yr_cost / (sal_jump * 100_000.0)) * 12.0, 1)
                )
            else:
                breakeven_months = None

            if sal_jump >= 1.5 and breakeven_months is not None and breakeven_months <= 12.0:
                roi_verdict = "HIGH_ROI_SNIPE"
            elif sal_jump > 0 and breakeven_months is not None and breakeven_months <= 28.0:
                roi_verdict = "MODERATE_UPGRADE"
            else:
                roi_verdict = "KEEP_CAP_SCHOLARSHIP"
        else:
            spot_annual_fee = None
            spot_4yr_fee = None
            extra_4yr_cost = None
            med_lpa = None
            sal_jump = None
            breakeven_months = None
            roi_verdict = "VERIFY_FRA_FEES"

        targets.append(
            {
                "college_code": code,
                "college_name": meta["college_name"],
                "city": meta["city"],
                "branch": bname,
                "choice_code": rmap[max(rmap.keys())][1].choice_code or meta["choice_code"],
                "branch_slug": match_branch_slug(bname),
                "sanctioned_intake": sanctioned,
                "acap_vacant_seats": acap_vacant,
                "ils_seats": ils_seats,
                "cap_final_percentile": round(p_final, 2),
                "cap_final_rank": r4_open_rank,
                "est_spot_percentile": est_spot_pct,
                "est_spot_rank": est_spot_rank,
                "spot_probability_pct": spot_prob,
                "spot_annual_fee_inr": spot_annual_fee,
                "spot_four_year_fee_inr": spot_4yr_fee,
                "extra_four_year_cost_inr": extra_4yr_cost,
                "nirf_median_lpa": med_lpa,
                "salary_jump_lpa": sal_jump,
                "breakeven_months": breakeven_months,
                "roi_verdict": roi_verdict,
                **get_college_links(code),
                **get_college_insights_summary(code),
            }
        )

    verdict_order = {
        "HIGH_ROI_SNIPE": 0,
        "MODERATE_UPGRADE": 1,
        "KEEP_CAP_SCHOLARSHIP": 2,
        "VERIFY_FRA_FEES": 3,
    }
    targets.sort(
        key=lambda x: (
            verdict_order.get(x["roi_verdict"], 9),
            -(x["nirf_median_lpa"] or 0.0),
            x["cap_final_rank"],
        )
    )

    FREE_LIMIT = 2
    high_roi_cnt = sum(1 for t in targets if t["roi_verdict"] == "HIGH_ROI_SNIPE")
    total_acap_seats = sum(t["acap_vacant_seats"] for t in targets)
    total_ils_seats = sum(t["ils_seats"] for t in targets)

    locked_teasers = (
        []
        if is_pro
        else [
            {
                "city": t["city"],
                "branch": t["branch"],
                "acap_vacant_seats": t["acap_vacant_seats"],
                "ils_seats": t["ils_seats"],
                "spot_probability_pct": t["spot_probability_pct"],
                "roi_verdict": t["roi_verdict"],
                "salary_jump_lpa": t["salary_jump_lpa"],
                "breakeven_months": t["breakeven_months"],
            }
            for t in targets[FREE_LIMIT : FREE_LIMIT + 3]
        ]
    )

    return {
        "tier": tier,
        "is_pro": is_pro,
        "student": {
            "percentile": round(student_pct, 4),
            "rank": int(round(student_rank)),
            "category": req_cat,
            "gender": "female" if is_female else "male",
            "income_below_8l": req.income_below_8l,
            "mode": mode,
            "rank_scale_year": latest_year,
        },
        "best_cap_anchor": best_cap_anchor,
        "sources": {
            "seat_matrix_pdf_url": SEAT_MATRIX_PDF_URL,
            "acap_vacancy_pdf_url": ACAP_VACANCY_PDF_URL,
            "fra_portal_url": FRA_PORTAL_URL,
            "nirf_portal_url": NIRF_PORTAL_URL,
            "mahadbt_portal_url": MAHADBT_PORTAL_URL,
        },
        "summary": {
            "total_targets": len(targets),
            "high_roi_snipes": high_roi_cnt,
            "total_acap_vacancies_in_targets": total_acap_seats,
            "total_ils_seats_in_targets": total_ils_seats,
            "locked_count": 0 if is_pro else max(0, len(targets) - FREE_LIMIT),
        },
        "locked_teasers": locked_teasers,
        "targets": targets[:50] if is_pro else targets[:FREE_LIMIT],
    }


# =====================================================================
# ENGINE 3: DUAL-BOARD JoSAA vs CAP 5-YEAR WEALTH ARBITRAGE MATRIX
# =====================================================================

class CrossCounsellingRequest(BaseModel):
    mhtcet_percentile: Optional[float] = Field(default=97.5, ge=0.01, le=100.0)
    jee_main_percentile: Optional[float] = Field(default=None, ge=0.01, le=100.0)
    jee_advanced_rank: Optional[int] = Field(default=None, ge=1, le=250000)
    mhtcet_category: str = Field(default="GOPENS", max_length=24)
    josaa_category: str = Field(default="OPEN", max_length=24)
    gender: str = Field(default="male", max_length=16)
    home_state: str = Field(default="Maharashtra", max_length=60)
    home_city: Optional[str] = Field(default="Pune", max_length=60)
    family_income_lakhs: float = Field(default=4.5, ge=0.0, le=100.0)
    preferred_branch_group: str = Field(default="cs_it_ai", max_length=32)


def _estimate_josaa_benchmark_lpa(
    institute_type: str,
    nirf_rank: Optional[int],
    branch_name: str,
) -> float:
    """Transparent NIRF-tier median compensation benchmark for central institutes."""
    itype = (institute_type or "NIT").upper()
    rank = int(nirf_rank or 999)
    is_cs = _branch_matches_group(branch_name, "cs_it_ai")
    is_ece = _branch_matches_group(branch_name, "ece_entc")

    if itype == "IIT":
        if rank <= 15:
            return 24.0 if is_cs else (19.5 if is_ece else 16.5)
        return 18.5 if is_cs else (15.5 if is_ece else 13.5)
    if itype == "NIT":
        if rank <= 25:
            return 17.5 if is_cs else (14.5 if is_ece else 10.8)
        if rank <= 60:
            return 13.8 if is_cs else (11.2 if is_ece else 8.8)
        return 10.5 if is_cs else (8.8 if is_ece else 7.2)
    if itype == "IIIT":
        if rank <= 60:
            return 16.0 if is_cs else 13.0
        return 11.5 if is_cs else 9.5
    return 7.8 if is_cs else 6.4


@router.post("/cross-counselling-matrix")
def cross_counselling_arbitrage_matrix(
    req: CrossCounsellingRequest,
    x_entitlement_token: Optional[str] = Header(default=None, alias="X-Entitlement-Token"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    app_db: Session = Depends(get_app_db),
):
    if req.mhtcet_percentile is None and req.jee_main_percentile is None and req.jee_advanced_rank is None:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one score (MHT-CET percentile, JEE Main percentile, or JEE Advanced rank).",
        )

    tier = resolve_verified_entitlement_tier(x_entitlement_token, app_db, authorization)
    is_pro = tier in ("pro", "vip")

    income_below_8l = float(req.family_income_lakhs) < 8.0
    if req.family_income_lakhs < 1.0:
        josaa_income = "below_1l"
    elif req.family_income_lakhs <= 5.0:
        josaa_income = "1l_to_5l"
    else:
        josaa_income = "above_5l"

    home_city_clean = (sanitize_text(req.home_city, max_len=60) or "").strip().lower()
    raw_contenders: List[Dict[str, Any]] = []

    # 1. Track A: Maharashtra MHT-CET Regular CAP (with MahaDBT/Girls/TFWS Waivers)
    if req.mhtcet_percentile is not None:
        scale = get_rank_scale(db)
        mh_rank = float(scale.pct_to_rank(scale.latest_year, float(req.mhtcet_percentile)))
        mh_courses, _, _ = _build_course_trajectories(
            db,
            req_cat=req.mhtcet_category,
            gender=req.gender,
            income_below_8l=income_below_8l,
            include_tfws=True,
        )
        verified_mh = [
            c
            for c in mh_courses
            if c["college_code"] in VERIFIED_COLLEGE_INSIGHTS
        ]
        mh_matched = [
            c for c in verified_mh if _branch_matches_group(c["branch"], req.preferred_branch_group)
        ]
        if len(mh_matched) < 2:
            mh_matched = verified_mh

        mh_scored = []
        for c in mh_matched:
            p4 = max(
                _logistic_prob(mh_rank, c["r1_rank"], c["sigma"]),
                _logistic_prob(mh_rank, c["r4_rank"], c["sigma"]),
            )
            if p4 < 35.0:
                continue
            ins = VERIFIED_COLLEGE_INSIGHTS[c["college_code"]]
            four_yr_tuition = int(c["four_year_net_fee_inr"] or (ins["annual_open_inr"] * 4))
            mh_scored.append(
                {
                    "track": "MHT_CET_CAP",
                    "track_label": "MHT-CET CAP (State Waiver)",
                    "code": c["college_code"],
                    "choice_code": c["choice_code"],
                    "institute_name": c["college_name"],
                    "city": c["city"],
                    "state": "Maharashtra",
                    "branch": c["branch"],
                    "admission_probability_pct": p4,
                    "cutoff_label": f"{c['r4_percentile']:.2f}%ile ({'TFWS' if c['is_tfws'] else c['basis_category']})",
                    "four_year_tuition_inr": four_yr_tuition,
                    "tuition_scheme": c["fee_scheme"] or "MHT-CET CAP Fee",
                    "median_lpa": float(ins["nirf_median_lpa"]),
                    "salary_source": "Verified NIRF / T&P",
                    "prestige_boost": 78.0 if ins["nirf_median_lpa"] >= 10.0 else 66.0,
                    "branch_fit": 95.0 if _branch_matches_group(c["branch"], req.preferred_branch_group) else 72.0,
                    "official_url": c.get("official_website") or FRA_PORTAL_URL,
                }
            )
        mh_scored.sort(key=lambda x: (-x["median_lpa"], x["four_year_tuition_inr"]))
        raw_contenders.extend(mh_scored[:8])

        # 2. Track B: MHT-CET ACAP Spot / 20% ILS (Full Open FRA Fee)
        matrix = _load_matrix()
        by_col_branch = matrix.get("by_col_branch", {})
        spot_scored = []
        for c in mh_matched:
            if c["is_tfws"]:
                continue
            intake = by_col_branch.get((c["college_code"], c["branch"].strip().lower())) or {}
            vac = int(intake.get("acap_vacant_seats") or 0)
            ils = int(intake.get("ils_seats") or 0)
            if vac <= 0 and ils <= 0:
                continue
            sanc = max(30, int(intake.get("sanctioned_intake") or 60))
            relax = 1.18 + min(0.95, 1.35 * (vac / sanc) + 0.60 * (ils / sanc))
            est_spot_rk = int(round(c["r4_rank"] * relax))
            s_prob = _logistic_prob(mh_rank, est_spot_rk, sigma=0.22)
            if s_prob < 28.0:
                continue
            ins = VERIFIED_COLLEGE_INSIGHTS[c["college_code"]]
            spot_scored.append(
                {
                    "track": "MHT_CET_SPOT_ILS",
                    "track_label": "MHT-CET ACAP / ILS Spot",
                    "code": c["college_code"],
                    "choice_code": c["choice_code"],
                    "institute_name": c["college_name"],
                    "city": c["city"],
                    "state": "Maharashtra",
                    "branch": c["branch"],
                    "admission_probability_pct": s_prob,
                    "cutoff_label": f"Spot/ILS ({vac} ACAP • {ils} ILS seats)",
                    "four_year_tuition_inr": int(ins["annual_open_inr"]) * 4,
                    "tuition_scheme": "Full FRA Open Fee (Spot/ILS)",
                    "median_lpa": float(ins["nirf_median_lpa"]),
                    "salary_source": "Verified NIRF / T&P",
                    "prestige_boost": 80.0 if ins["nirf_median_lpa"] >= 10.0 else 68.0,
                    "branch_fit": 95.0 if _branch_matches_group(c["branch"], req.preferred_branch_group) else 72.0,
                    "official_url": c.get("official_website") or FRA_PORTAL_URL,
                }
            )
        spot_scored.sort(key=lambda x: (-x["median_lpa"], -x["admission_probability_pct"]))
        raw_contenders.extend(spot_scored[:6])

    # 3. Track C: All-India JoSAA / CSAB Central Institutes (IIT / NIT / IIIT / GFTI)
    josaa_requests: List[AllIndiaPredictRequest] = []
    if req.jee_main_percentile is not None:
        josaa_requests.append(
            AllIndiaPredictRequest(
                exam="JEE_MAIN",
                input_mode="percentile",
                percentile=float(req.jee_main_percentile),
                category=req.josaa_category,
                gender=req.gender,
                home_state=req.home_state,
                income_bracket=josaa_income,
            )
        )
    if req.jee_advanced_rank is not None:
        josaa_requests.append(
            AllIndiaPredictRequest(
                exam="JEE_ADVANCED",
                input_mode="category_rank",
                rank=int(req.jee_advanced_rank),
                category=req.josaa_category,
                gender=req.gender,
                home_state=req.home_state,
                income_bracket=josaa_income,
            )
        )

    if josaa_requests:
        conn = _get_india_conn()
        try:
            josaa_pool: List[Dict[str, Any]] = []
            for jreq in josaa_requests:
                jres = _run_josaa_prediction(jreq, conn)
                josaa_pool.extend(jres.get("all_matches", []))
        finally:
            conn.close()

        j_filtered = [
            m
            for m in josaa_pool
            if (m["band"] in ("Safe", "Target") or m["rank_ratio"] <= 1.18)
        ]
        j_branch = [
            m for m in j_filtered if _branch_matches_group(m["branch"], req.preferred_branch_group)
        ]
        if len(j_branch) < 2:
            j_branch = j_filtered

        j_scored = []
        for m in j_branch[:24]:
            j_prob = _logistic_prob(
                float(m["student_comparison_rank"]),
                float(m["closing_rank"]),
                sigma=0.14,
            )
            net_yr = m.get("net_annual_tuition_inr")
            if net_yr is not None:
                tuition_4yr = int(net_yr) * 4
                tuition_lbl = m.get("waiver_label") or "MoE Statutory Tuition"
            elif m["institute_type"] == "IIIT":
                tuition_4yr = 185_000 * 4
                tuition_lbl = "IIIT Benchmark Tuition (PPP/CFTI)"
            else:
                tuition_4yr = 95_000 * 4
                tuition_lbl = "GFTI Benchmark Tuition"

            med_lpa = _estimate_josaa_benchmark_lpa(
                m["institute_type"], m.get("nirf_rank"), m["branch"]
            )
            prestige = (
                96.0
                if m["institute_type"] == "IIT"
                else (88.0 if m["institute_type"] == "NIT" and (m.get("nirf_rank") or 999) <= 30 else 80.0)
            )
            j_scored.append(
                {
                    "track": "JOSAA_CENTRAL",
                    "track_label": f"JoSAA {m['institute_type']} ({m['quota']})",
                    "code": m["institute_code"],
                    "choice_code": f"JOSAA-{m['institute_code']}",
                    "institute_name": m["institute_name"],
                    "city": m["city"],
                    "state": m["state"],
                    "branch": m["branch"],
                    "admission_probability_pct": j_prob,
                    "cutoff_label": f"CR #{m['closing_rank']:,} ({m['quota']} • {m['band']})",
                    "four_year_tuition_inr": tuition_4yr,
                    "tuition_scheme": tuition_lbl,
                    "median_lpa": med_lpa,
                    "salary_source": "NIRF Tier Benchmark",
                    "prestige_boost": prestige,
                    "branch_fit": 95.0 if _branch_matches_group(m["branch"], req.preferred_branch_group) else 72.0,
                    "official_url": OFFICIAL_INDIA_SOURCES["josaa_portal"],
                }
            )
        j_scored.sort(key=lambda x: (-x["median_lpa"], x["four_year_tuition_inr"]))
        raw_contenders.extend(j_scored[:10])

    if not raw_contenders:
        raise HTTPException(
            status_code=404,
            detail="No reachable contenders found across JoSAA or Maharashtra CAP for these inputs.",
        )

    # Deduplicate (track, code, branch) & compute Day-Scholar vs Hostel + 5-Year Wealth
    enriched: List[Dict[str, Any]] = []
    seen_c = set()
    for item in raw_contenders:
        ck = (item["track"], item["code"], item["branch"])
        if ck in seen_c:
            continue
        seen_c.add(ck)

        is_day_scholar = bool(
            home_city_clean and item["city"].strip().lower() == home_city_clean
        )
        living_4yr = 160_000 if is_day_scholar else 380_000
        all_in_4yr = int(item["four_year_tuition_inr"]) + living_4yr
        # 5-yr gross post-BTech earnings factor = sum(1.08^k for k=0..4) ≈ 5.8666
        gross_5yr = int(round(item["median_lpa"] * 100_000.0 * 5.87))
        net_wealth_5yr = gross_5yr - all_in_4yr

        enriched.append(
            {
                **item,
                "is_day_scholar": is_day_scholar,
                "living_mode_label": (
                    f"Day-Scholar ({item['city']})"
                    if is_day_scholar
                    else f"Outstation Hostel ({item['city']})"
                ),
                "four_year_living_inr": living_4yr,
                "total_four_year_all_in_inr": all_in_4yr,
                "five_year_gross_earnings_inr": gross_5yr,
                "five_year_net_wealth_inr": net_wealth_5yr,
            }
        )

    max_w = max(x["five_year_net_wealth_inr"] for x in enriched)
    min_w = min(x["five_year_net_wealth_inr"] for x in enriched)
    span_w = max(1, max_w - min_w)

    for x in enriched:
        wealth_norm = 65.0 + 35.0 * ((x["five_year_net_wealth_inr"] - min_w) / span_w)
        score = (
            0.45 * wealth_norm
            + 0.25 * float(x["admission_probability_pct"])
            + 0.15 * float(x["branch_fit"])
            + 0.15 * float(x["prestige_boost"])
        )
        x["decision_score_100"] = round(min(99.0, max(35.0, score)), 1)

    enriched.sort(
        key=lambda x: (-x["decision_score_100"], -x["five_year_net_wealth_inr"])
    )

    champion = enriched[0]
    other_track = next((x for x in enriched[1:] if x["track"] != champion["track"]), None)
    if other_track:
        cost_diff = other_track["total_four_year_all_in_inr"] - champion["total_four_year_all_in_inr"]
        wealth_adv = champion["five_year_net_wealth_inr"] - other_track["five_year_net_wealth_inr"]
        cost_phrase = (
            f"saves ₹{abs(cost_diff) / 100_000:.2f}L over 4 years"
            if cost_diff > 0
            else f"costs ₹{abs(cost_diff) / 100_000:.2f}L more upfront but boosts 5-year net career wealth"
        )
        verdict_summary = (
            f"{champion['institute_name']} ({champion['branch']} via {champion['track_label']}) ranks #1 "
            f"(Score {champion['decision_score_100']}/100): {cost_phrase} vs runner-up track {other_track['track_label']}, "
            f"yielding ₹{wealth_adv / 100_000:.2f}L advantage in 5-year net career value."
        )
    else:
        verdict_summary = (
            f"{champion['institute_name']} ({champion['branch']}) leads with ₹{champion['five_year_net_wealth_inr'] / 100_000:.2f}L "
            f"projected 5-year net career wealth and {champion['admission_probability_pct']:.0f}% admission probability."
        )

    FREE_LIMIT = 2
    locked_teasers = (
        []
        if is_pro
        else [
            {
                "track_label": x["track_label"],
                "city": x["city"],
                "state": x["state"],
                "branch": x["branch"],
                "median_lpa": x["median_lpa"],
                "total_four_year_all_in_inr": x["total_four_year_all_in_inr"],
                "five_year_net_wealth_inr": x["five_year_net_wealth_inr"],
                "decision_score_100": x["decision_score_100"],
            }
            for x in enriched[FREE_LIMIT : FREE_LIMIT + 3]
        ]
    )

    return {
        "tier": tier,
        "is_pro": is_pro,
        "dossier_unlocked": is_pro,
        "vip_mentor_dispatch_unlocked": tier == "vip",
        "student": {
            "mhtcet_percentile": req.mhtcet_percentile,
            "jee_main_percentile": req.jee_main_percentile,
            "jee_advanced_rank": req.jee_advanced_rank,
            "home_state": req.home_state,
            "home_city": req.home_city,
            "family_income_lakhs": req.family_income_lakhs,
            "preferred_branch_group": req.preferred_branch_group,
        },
        "executive_verdict": {
            "recommended_track": champion["track_label"],
            "champion_name": champion["institute_name"],
            "champion_branch": champion["branch"],
            "champion_score_100": champion["decision_score_100"],
            "champion_5yr_net_wealth_inr": champion["five_year_net_wealth_inr"],
            "summary": verdict_summary,
        },
        "summary": {
            "total_contenders": len(enriched),
            "tracks_compared": sorted({x["track"] for x in enriched}),
            "day_scholar_options": sum(1 for x in enriched if x["is_day_scholar"]),
            "locked_count": 0 if is_pro else max(0, len(enriched) - FREE_LIMIT),
        },
        "locked_teasers": locked_teasers,
        "contenders": enriched[:24] if is_pro else enriched[:FREE_LIMIT],
    }
