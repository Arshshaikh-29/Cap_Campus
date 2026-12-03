"""
Extracts Official 2026-27 Maharashtra State CET Cell Engineering Seat Matrix
(Sanctioned Intake, MS CAP, All-India, Minority, Institutional/ILS, EWS & TFWS seats)
and Official 2026-27 Post-CAP-IV Vacant Seats (ACAP / Spot Round) into
`backend/data/seat_matrix_2026.json`.
"""

import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.scripts.ingest_cet_pdfs import (
    BRANCH_ALIASES,
    norm_choice_code,
    norm_college_code,
)

DEFAULT_PDF_DIR = Path(
    r"C:\Users\arsha\.gemini\antigravity\brain\3da57514-694e-4b66-bd06-a7a631144ddc\scratch\cet_pdfs"
)
OUT_JSON = ROOT / "backend" / "data" / "seat_matrix_2026.json"

SEAT_MATRIX_URL = "https://cappublicdocs2026.blob.core.windows.net/documents/2026_fe_seatmatrix_V1.pdf"
ACAP_VACANCY_URL = "https://cappublicdocs2026.blob.core.windows.net/documents/FE2026_Vacancy_For_ACAP.pdf"

DTE_REGIONS = {
    "1": "Amravati Region (SGBAU)",
    "2": "Chhatrapati Sambhajinagar Region (BAMU / SRTMU)",
    "3": "Mumbai & Konkan Region (MU)",
    "4": "Nagpur Region (RTMNU)",
    "5": "Nashik Region (SPPU / KBCNMU)",
    "6": "Pune & Kolhapur Region (SPPU / SUK / PAH)",
}

INST_RE = re.compile(r"^(\d{4,5})\s*-\s*(.+)$")
CAP_RE = re.compile(r"^(?:Vacant\s+)?CAP\s+Seats\s*:\s*(\d+)", re.I)
CHOICE_RE = re.compile(r"^(\d{9,10}[A-Z]?)$")
EWS_RE = re.compile(r"Economically Weaker Section \(EWS\) Seats\s*:\s*(\d+)", re.I)
TFWS_RE = re.compile(
    r"Waiver Scheme Choice Code\s*:\s*(\d{9,10}T)\s*:?\s*Seats\s*:\s*(\d+)", re.I
)


def canon_branch(raw_b: str) -> str:
    b = re.sub(r"\s+", " ", raw_b).strip()
    return BRANCH_ALIASES.get(b.lower(), b)


def parse_pdf(pdf_path: Path):
    doc = pymupdf.open(pdf_path)
    full_lines = []
    for page in doc:
        for ln in page.get_text("text").splitlines():
            s = ln.strip()
            if s:
                full_lines.append(s)

    colleges = {}
    courses = {}
    n = len(full_lines)
    i = 0
    cur_col_code = None
    cur_col_name = None
    cur_status = None
    cur_cap_seats = 0

    while i < n:
        ln = full_lines[i]
        m_inst = INST_RE.match(ln)
        if m_inst and not CHOICE_RE.match(ln):
            raw_c, cname = m_inst.group(1), m_inst.group(2).strip()
            cur_col_code = norm_college_code(raw_c)
            cur_col_name = cname
            if (
                i + 1 < n
                and not CAP_RE.match(full_lines[i + 1])
                and not INST_RE.match(full_lines[i + 1])
            ):
                st_cand = full_lines[i + 1]
                if len(st_cand) < 90 and "Choice Code" not in st_cand:
                    cur_status = st_cand
            colleges.setdefault(
                cur_col_code,
                {
                    "college_code": cur_col_code,
                    "official_name": cur_col_name,
                    "official_status": cur_status or "",
                    "dte_region": DTE_REGIONS.get(cur_col_code[0], "Maharashtra"),
                },
            )
            if cur_status and not colleges[cur_col_code]["official_status"]:
                colleges[cur_col_code]["official_status"] = cur_status
            i += 1
            continue

        m_cap = CAP_RE.match(ln)
        if m_cap:
            cur_cap_seats = int(m_cap.group(1))
            i += 1
            continue

        m_ch = CHOICE_RE.match(ln)
        if m_ch and cur_col_code:
            raw_ch = m_ch.group(1)
            norm_ch = norm_choice_code(raw_ch, cur_col_code)
            b_parts = []
            j = i + 1
            while j < min(n, i + 5) and not re.match(r"^\d+$", full_lines[j]):
                b_parts.append(full_lines[j])
                j += 1
            nums = []
            while j < min(n, i + 15) and re.match(r"^\d+$", full_lines[j]):
                nums.append(int(full_lines[j]))
                j += 1
            if b_parts and len(nums) >= 5:
                b_name = canon_branch(" ".join(b_parts))
                si, ms, mi, ai, ils = nums[0], nums[1], nums[2], nums[3], nums[4]
                ews_seats = 0
                tfws_code = None
                tfws_seats = 0
                has_hu_ohu = False
                k = j
                while k < min(n, j + 95):
                    kl = full_lines[k]
                    if CHOICE_RE.match(kl) or (
                        INST_RE.match(kl) and not CHOICE_RE.match(kl)
                    ):
                        break
                    if kl in ("HU", "OHU"):
                        has_hu_ohu = True
                    me = EWS_RE.search(kl)
                    if me:
                        ews_seats = int(me.group(1))
                    mt = TFWS_RE.search(kl)
                    if mt:
                        tfws_code = norm_choice_code(mt.group(1), cur_col_code)
                        tfws_seats = int(mt.group(2))
                    k += 1
                courses[norm_ch] = {
                    "choice_code": norm_ch,
                    "raw_choice_code": raw_ch,
                    "college_code": cur_col_code,
                    "branch_name": b_name,
                    "sanctioned_intake": si,
                    "cap_seats": cur_cap_seats or (ms + mi + ai),
                    "ms_seats": ms,
                    "minority_seats": mi,
                    "ai_seats": ai,
                    "ils_seats": ils,
                    "ews_seats": ews_seats,
                    "tfws_choice_code": tfws_code,
                    "tfws_seats": tfws_seats,
                    "acap_vacant_seats": 0,
                    "seat_pool_type": "HU_OHU" if has_hu_ohu else "STATE_LEVEL",
                }
                i = j
                continue
        i += 1
    return colleges, courses


def main():
    sm_pdf = DEFAULT_PDF_DIR / "2026_seatmatrix.pdf"
    acap_pdf = DEFAULT_PDF_DIR / "2026_acap_vacancy.pdf"
    colleges, courses = parse_pdf(sm_pdf)
    acap_cols, acap_courses = parse_pdf(acap_pdf)

    for ccode, cmeta in acap_cols.items():
        if ccode not in colleges:
            colleges[ccode] = cmeta

    for ch, ainfo in acap_courses.items():
        if ch in courses:
            courses[ch]["acap_vacant_seats"] = ainfo["cap_seats"]
        else:
            ainfo["acap_vacant_seats"] = ainfo["cap_seats"]
            courses[ch] = ainfo

    # Build aggregated college intake rollups
    for ccode, cmeta in colleges.items():
        c_rows = [
            v
            for v in courses.values()
            if v["college_code"] == ccode and not v["choice_code"].endswith("T")
        ]
        cmeta["courses_count"] = len(c_rows)
        cmeta["total_sanctioned_intake"] = sum(v["sanctioned_intake"] for v in c_rows)
        cmeta["total_cap_seats"] = sum(v["cap_seats"] for v in c_rows)
        cmeta["total_ms_seats"] = sum(v["ms_seats"] for v in c_rows)
        cmeta["total_ai_seats"] = sum(v["ai_seats"] for v in c_rows)
        cmeta["total_minority_seats"] = sum(v["minority_seats"] for v in c_rows)
        cmeta["total_ils_seats"] = sum(v["ils_seats"] for v in c_rows)
        cmeta["total_ews_seats"] = sum(v["ews_seats"] for v in c_rows)
        cmeta["total_tfws_seats"] = sum(v["tfws_seats"] for v in c_rows)
        cmeta["total_supernumerary_seats"] = (
            cmeta["total_ews_seats"] + cmeta["total_tfws_seats"]
        )
        cmeta["total_grand_seats"] = (
            cmeta["total_sanctioned_intake"] + cmeta["total_supernumerary_seats"]
        )
        cmeta["total_acap_vacant_seats"] = sum(v["acap_vacant_seats"] for v in c_rows)

    payload = {
        "academic_year": "2026-27",
        "authority": "State Common Entrance Test Cell, Government of Maharashtra",
        "seat_matrix_published": "27/07/2026",
        "acap_vacancy_published": "08/09/2026",
        "seat_matrix_pdf_url": SEAT_MATRIX_URL,
        "acap_vacancy_pdf_url": ACAP_VACANCY_URL,
        "colleges": colleges,
        "courses": courses,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    total_si = sum(c["total_sanctioned_intake"] for c in colleges.values())
    total_acap = sum(c["total_acap_vacant_seats"] for c in colleges.values())
    print(
        f"Saved {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB) | "
        f"colleges={len(colleges)} | courses={len(courses)} | total_SI={total_si:,} | total_ACAP_vacant={total_acap:,}"
    )


if __name__ == "__main__":
    main()
