"""
Fast O(1) in-memory Seat Matrix & ACAP Vacancy lookup module backed by
`backend/data/seat_matrix_2026.json` (extracted from Official Government of
Maharashtra State CET Cell A.Y. 2026-27 Seat Matrix & ACAP Vacancy PDFs).
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .branch_catalog import match_branch_slug

ROOT = Path(__file__).resolve().parents[2]
SEAT_MATRIX_PATH = ROOT / "backend" / "data" / "seat_matrix_2026.json"

SEAT_MATRIX_PDF_URL = "https://cappublicdocs2026.blob.core.windows.net/documents/2026_fe_seatmatrix_V1.pdf"
ACAP_VACANCY_PDF_URL = "https://cappublicdocs2026.blob.core.windows.net/documents/FE2026_Vacancy_For_ACAP.pdf"
BROCHURE_2026_PDF_URL = "https://cappublicdocs2026.blob.core.windows.net/documents/PublicPages/Information_Brochure_UG_PG_2026_27_dt_2_7_2026_DHG_1_Display.pdf"

_CACHE: Optional[Dict[str, Any]] = None


def _norm_col(code: str) -> str:
    c = str(code or "").strip()
    if c == "16006":
        return "6006"
    if c == "14005":
        return "4005"
    if len(c) == 5 and c.startswith("0"):
        return c[1:]
    return c


def _norm_choice(choice_code: Optional[str]) -> str:
    c = str(choice_code or "").strip().upper()
    if len(c) >= 10 and c.startswith("0"):
        c = c[1:]
    if c.startswith("16006"):
        c = "6006" + c[5:]
    elif c.startswith("14005"):
        c = "4005" + c[5:]
    return c


def _load_matrix() -> Dict[str, Any]:
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    if not SEAT_MATRIX_PATH.exists():
        _CACHE = {
            "colleges": {},
            "courses": {},
            "by_college_courses": {},
            "by_col_branch": {},
            "by_tfws_code": {},
        }
        return _CACHE

    raw = json.loads(SEAT_MATRIX_PATH.read_text(encoding="utf-8"))
    colleges: Dict[str, Dict[str, Any]] = raw.get("colleges", {})
    courses: Dict[str, Dict[str, Any]] = raw.get("courses", {})

    by_college_courses: Dict[str, List[Dict[str, Any]]] = {}
    by_col_branch: Dict[Tuple[str, str], Dict[str, Any]] = {}
    by_tfws_code: Dict[str, Dict[str, Any]] = {}

    for ch, item in courses.items():
        ccode = item["college_code"]
        bname = (item.get("branch_name") or "").strip().lower()
        enriched = {
            **item,
            "branch_slug": match_branch_slug(item.get("branch_name") or ""),
        }
        by_college_courses.setdefault(ccode, []).append(enriched)
        if item.get("tfws_choice_code"):
            by_tfws_code[_norm_choice(item["tfws_choice_code"])] = enriched

        # Aggregate multiple divisions / choice codes of the same branch at the same college
        key = (ccode, bname)
        if key not in by_col_branch:
            by_col_branch[key] = {
                "choice_code": ch,
                "sanctioned_intake": int(item.get("sanctioned_intake") or 0),
                "cap_seats": int(item.get("cap_seats") or 0),
                "ms_seats": int(item.get("ms_seats") or 0),
                "ai_seats": int(item.get("ai_seats") or 0),
                "minority_seats": int(item.get("minority_seats") or 0),
                "ils_seats": int(item.get("ils_seats") or 0),
                "ews_seats": int(item.get("ews_seats") or 0),
                "tfws_seats": int(item.get("tfws_seats") or 0),
                "tfws_choice_code": item.get("tfws_choice_code"),
                "acap_vacant_seats": int(item.get("acap_vacant_seats") or 0),
                "branch_slug": enriched["branch_slug"],
            }
        else:
            agg = by_col_branch[key]
            agg["sanctioned_intake"] += int(item.get("sanctioned_intake") or 0)
            agg["cap_seats"] += int(item.get("cap_seats") or 0)
            agg["ms_seats"] += int(item.get("ms_seats") or 0)
            agg["ai_seats"] += int(item.get("ai_seats") or 0)
            agg["minority_seats"] += int(item.get("minority_seats") or 0)
            agg["ils_seats"] += int(item.get("ils_seats") or 0)
            agg["ews_seats"] += int(item.get("ews_seats") or 0)
            agg["tfws_seats"] += int(item.get("tfws_seats") or 0)
            agg["acap_vacant_seats"] += int(item.get("acap_vacant_seats") or 0)
            if not agg.get("tfws_choice_code") and item.get("tfws_choice_code"):
                agg["tfws_choice_code"] = item.get("tfws_choice_code")

    for ccode in by_college_courses:
        by_college_courses[ccode].sort(
            key=lambda x: (-int(x.get("sanctioned_intake") or 0), x.get("branch_name") or "")
        )

    _CACHE = {
        "academic_year": raw.get("academic_year", "2026-27"),
        "colleges": colleges,
        "courses": courses,
        "by_college_courses": by_college_courses,
        "by_col_branch": by_col_branch,
        "by_tfws_code": by_tfws_code,
    }
    return _CACHE


def get_college_seat_summary(college_code: str) -> Dict[str, Any]:
    """Compact seat-intake summary attached to Explorer / Predictor / Compare college objects."""
    data = _load_matrix()
    code = _norm_col(college_code)
    col = data["colleges"].get(code)
    if not col:
        return {
            "total_intake": None,
            "total_cap_seats": None,
            "total_ils_seats": None,
            "total_tfws_seats": None,
            "total_acap_vacant_seats": None,
            "official_status": None,
            "dte_region": None,
        }
    return {
        "total_intake": col.get("total_sanctioned_intake"),
        "total_cap_seats": col.get("total_cap_seats"),
        "total_ils_seats": col.get("total_ils_seats"),
        "total_tfws_seats": col.get("total_tfws_seats"),
        "total_acap_vacant_seats": col.get("total_acap_vacant_seats"),
        "official_status": col.get("official_status") or None,
        "dte_region": col.get("dte_region") or None,
    }


def get_college_seat_matrix(college_code: str) -> Dict[str, Any]:
    """Full branch-by-branch seat matrix & post-CAP-IV ACAP vacancy breakdown for a college."""
    data = _load_matrix()
    code = _norm_col(college_code)
    col = data["colleges"].get(code)
    courses = data["by_college_courses"].get(code, [])
    return {
        "has_seat_matrix": bool(col and courses),
        "academic_year": data.get("academic_year", "2026-27"),
        "authority": "State Common Entrance Test Cell, Government of Maharashtra",
        "seat_matrix_pdf_url": SEAT_MATRIX_PDF_URL,
        "acap_vacancy_pdf_url": ACAP_VACANCY_PDF_URL,
        "brochure_pdf_url": BROCHURE_2026_PDF_URL,
        "summary": col,
        "courses": courses,
    }


def get_course_intake(
    college_code: str,
    branch_name: str,
    choice_code: Optional[str] = None,
) -> Dict[str, Any]:
    """Exact course intake fields attached to Predictor, Option Form, Betterment & Quota rows."""
    data = _load_matrix()
    code = _norm_col(college_code)
    nch = _norm_choice(choice_code)

    hit = None
    if nch:
        hit = data["courses"].get(nch) or data["by_tfws_code"].get(nch)
    if not hit and branch_name:
        hit = data["by_col_branch"].get((code, branch_name.strip().lower()))

    slug = match_branch_slug(branch_name or "")
    if not hit:
        return {
            "sanctioned_intake": None,
            "cap_seats": None,
            "ils_seats": None,
            "tfws_seats": None,
            "acap_vacant_seats": None,
            "branch_slug": slug,
        }

    is_tfws_code = nch.endswith("T")
    return {
        "sanctioned_intake": (
            int(hit.get("tfws_seats") or 0)
            if is_tfws_code and hit.get("tfws_seats")
            else int(hit.get("sanctioned_intake") or 0)
        ),
        "cap_seats": int(hit.get("cap_seats") or 0),
        "ai_seats": int(hit.get("ai_seats") or 0),
        "minority_seats": int(hit.get("minority_seats") or 0),
        "ils_seats": int(hit.get("ils_seats") or 0),
        "ews_seats": int(hit.get("ews_seats") or 0),
        "tfws_seats": int(hit.get("tfws_seats") or 0),
        "tfws_choice_code": hit.get("tfws_choice_code"),
        "acap_vacant_seats": int(hit.get("acap_vacant_seats") or 0),
        "branch_slug": slug,
    }


def get_statewide_branch_intake_stats() -> Dict[str, Dict[str, Any]]:
    """Aggregate statewide 2026-27 seats, colleges, TFWS seats & ACAP vacancies per canonical branch slug."""
    data = _load_matrix()
    agg: Dict[str, Dict[str, Any]] = {}
    col_sets: Dict[str, set] = {}

    for ch, item in data["courses"].items():
        if ch.endswith("T"):
            continue
        slug = match_branch_slug(item.get("branch_name") or "")
        col_sets.setdefault(slug, set()).add(item["college_code"])
        entry = agg.setdefault(
            slug,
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
        entry["mhtcet_choice_codes_count"] += 1
        entry["total_sanctioned_intake"] += int(item.get("sanctioned_intake") or 0)
        entry["total_cap_seats"] += int(item.get("cap_seats") or 0)
        entry["total_ils_seats"] += int(item.get("ils_seats") or 0)
        entry["total_tfws_seats"] += int(item.get("tfws_seats") or 0)
        entry["total_ews_seats"] += int(item.get("ews_seats") or 0)
        entry["total_acap_vacant_seats"] += int(item.get("acap_vacant_seats") or 0)

    for slug, cset in col_sets.items():
        agg[slug]["mhtcet_colleges_count"] = len(cset)
    return agg
