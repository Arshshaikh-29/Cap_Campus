"""
Builds backend/data/all_india_cutoffs.sqlite3 from authentic public Indian engineering
admission sources:
  1. Official Ministry of Education NIRF 2025 Engineering Rankings
     (https://www.nirfindia.org/Rankings/2025/EngineeringRanking.html)
  2. Official JoSAA Opening & Closing Ranks (2023 R1 & R6, 2024 R1 & R5, 2025 R1 & R6)
     across all IITs, NITs, IIITs, and GFTIs (https://josaa.nic.in / https://csab.nic.in),
     excluding preparatory ('P') ranks so standard CRL/Category ranks remain exact.
"""

import html as html_lib
import json
import re
import sqlite3
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DB = ROOT / "backend" / "data" / "all_india_cutoffs.sqlite3"

JOSAA_ARCHIVE_BASE = (
    "https://raw.githubusercontent.com/AnupamKhurana/josaa-rankings-explorer/main/data/josaa_raw"
)
JOSAA_FILES = [
    (2023, 1, "josaa_2023_r1_ALL.json"),
    (2023, 6, "josaa_2023_r6_ALL.json"),
    (2024, 1, "josaa_2024_r1_ALL.json"),
    (2024, 5, "josaa_2024_r5_ALL.json"),
    (2025, 1, "josaa_2025_r1_ALL.json"),
    (2025, 6, "josaa_2025_r6_ALL.json"),
]

NIRF_2025_URL = "https://www.nirfindia.org/Rankings/2025/EngineeringRanking.html"

# Approximate city coordinates across India for interactive All-India map pins
INDIA_CITY_COORDS = {
    "Chennai": (12.9915, 80.2337, "Tamil Nadu"),
    "New Delhi": (28.5459, 77.1926, "Delhi"),
    "Delhi": (28.7501, 77.1177, "Delhi"),
    "Mumbai": (19.1334, 72.9133, "Maharashtra"),
    "Kanpur": (26.5123, 80.2329, "Uttar Pradesh"),
    "Kharagpur": (22.3149, 87.3105, "West Bengal"),
    "Roorkee": (29.8649, 77.8966, "Uttarakhand"),
    "Hyderabad": (17.5947, 78.1230, "Telangana"),
    "Guwahati": (26.1878, 91.6916, "Assam"),
    "Tiruchirappalli": (10.7589, 78.8132, "Tamil Nadu"),
    "Varanasi": (25.2677, 82.9913, "Uttar Pradesh"),
    "Dhanbad": (23.8143, 86.4412, "Jharkhand"),
    "Indore": (22.5204, 75.9207, "Madhya Pradesh"),
    "Gandhinagar": (23.2114, 72.6842, "Gujarat"),
    "Ropar": (30.9686, 76.4733, "Punjab"),
    "Rupnagar": (30.9686, 76.4733, "Punjab"),
    "Jodhpur": (26.4710, 73.1134, "Rajasthan"),
    "Mandi": (31.7754, 76.9861, "Himachal Pradesh"),
    "Patna": (25.5357, 84.8513, "Bihar"),
    "Bhubaneswar": (20.1483, 85.6712, "Odisha"),
    "Tirupati": (13.7065, 79.5945, "Andhra Pradesh"),
    "Palakkad": (10.8007, 76.7261, "Kerala"),
    "Jammu": (32.8027, 74.8973, "Jammu and Kashmir"),
    "Dharwad": (15.4859, 74.9369, "Karnataka"),
    "Bhilai": (21.2464, 81.3193, "Chhattisgarh"),
    "Goa": (15.4226, 73.9800, "Goa"),
    "Ponda": (15.4027, 73.9794, "Goa"),
    "Surathkal": (13.0108, 74.7943, "Karnataka"),
    "Mangaluru": (13.0108, 74.7943, "Karnataka"),
    "Rourkela": (22.2530, 84.9011, "Odisha"),
    "Warangal": (17.9835, 79.5308, "Telangana"),
    "Kozhikode": (11.3217, 75.9342, "Kerala"),
    "Calicut": (11.3217, 75.9342, "Kerala"),
    "Nagpur": (21.1232, 79.0515, "Maharashtra"),
    "Jaipur": (26.8640, 75.8108, "Rajasthan"),
    "Kurukshetra": (29.9476, 76.8155, "Haryana"),
    "Silchar": (24.7577, 92.7923, "Assam"),
    "Durgapur": (23.5477, 87.2931, "West Bengal"),
    "Prayagraj": (25.4920, 81.8639, "Uttar Pradesh"),
    "Allahabad": (25.4920, 81.8639, "Uttar Pradesh"),
    "Surat": (21.1663, 72.7833, "Gujarat"),
    "Jalandhar": (31.3959, 75.5358, "Punjab"),
    "Bhopal": (23.2136, 77.4068, "Madhya Pradesh"),
    "Raipur": (21.2497, 81.6050, "Chhattisgarh"),
    "Srinagar": (34.1257, 74.8358, "Jammu and Kashmir"),
    "Hamirpur": (31.7084, 76.5273, "Himachal Pradesh"),
    "Jamshedpur": (22.7766, 86.1437, "Jharkhand"),
    "Agartala": (23.8408, 91.4214, "Tripura"),
    "Tadepalligudem": (16.8281, 81.5269, "Andhra Pradesh"),
    "Shibpur": (22.5552, 88.3068, "West Bengal"),
    "Howrah": (22.5552, 88.3068, "West Bengal"),
    "Kolkata": (22.4989, 88.3714, "West Bengal"),
    "Yupia": (27.1432, 93.7192, "Arunachal Pradesh"),
    "Dimapur": (25.7867, 93.7767, "Nagaland"),
    "Shillong": (25.5738, 91.8962, "Meghalaya"),
    "Imphal": (24.8312, 93.9163, "Manipur"),
    "Aizawl": (23.7367, 92.7146, "Mizoram"),
    "Ravangla": (27.3061, 88.3640, "Sikkim"),
    "Karaikal": (10.9504, 79.8323, "Puducherry"),
    "Puducherry": (12.0192, 79.8447, "Puducherry"),
    "Srinagar (Garhwal)": (30.2230, 78.7836, "Uttarakhand"),
    "Gwalior": (26.2495, 78.1741, "Madhya Pradesh"),
    "Jabalpur": (23.1765, 80.0243, "Madhya Pradesh"),
    "Kancheepuram": (12.8395, 80.1375, "Tamil Nadu"),
    "Kurnool": (15.7623, 78.0372, "Andhra Pradesh"),
    "Lucknow": (26.8007, 81.0240, "Uttar Pradesh"),
    "Pune": (18.5204, 73.8567, "Maharashtra"),
    "Kota": (25.1438, 75.8235, "Rajasthan"),
    "Sri City": (13.5553, 80.0267, "Andhra Pradesh"),
    "Chittoor": (13.5553, 80.0267, "Andhra Pradesh"),
    "Vadodara": (22.3245, 73.1812, "Gujarat"),
    "Guwahati": (26.1878, 91.6916, "Assam"),
    "Kalyani": (22.9610, 88.4337, "West Bengal"),
    "Sonepat": (28.9519, 77.1031, "Haryana"),
    "Sonipat": (28.9519, 77.1031, "Haryana"),
    "Una": (31.4808, 76.1904, "Himachal Pradesh"),
    "Ranchi": (23.4123, 85.4399, "Jharkhand"),
    "Dharwad": (15.4859, 74.9369, "Karnataka"),
    "Bengaluru": (12.9716, 77.5946, "Karnataka"),
    "Kottayam": (9.7548, 76.6501, "Kerala"),
    "Senapati": (25.2691, 94.0226, "Manipur"),
    "Bhagalpur": (25.2538, 87.0422, "Bihar"),
    "Raichur": (16.2076, 77.3463, "Karnataka"),
    "Agartala": (23.8408, 91.4214, "Tripura"),
    "Chandigarh": (30.7673, 76.7869, "Chandigarh"),
    "Vellore": (12.9692, 79.1559, "Tamil Nadu"),
    "Pilani": (28.3639, 75.5870, "Rajasthan"),
    "Patiala": (30.3564, 76.3647, "Punjab"),
    "Coimbatore": (11.0247, 77.0028, "Tamil Nadu"),
    "Manipal": (13.3525, 74.7928, "Karnataka"),
    "Bhubaneshwar": (20.1483, 85.6712, "Odisha"),
    "Noida": (28.5355, 77.3910, "Uttar Pradesh"),
    "Amethi": (26.1591, 81.8140, "Uttar Pradesh"),
    "Tezpur": (26.7003, 92.8308, "Assam"),
    "Koni": (22.1293, 82.1360, "Chhattisgarh"),
    "Bilaspur": (22.1293, 82.1360, "Chhattisgarh"),
    "Haridwar": (29.9209, 78.1235, "Uttarakhand"),
    "Pantnagar": (29.0229, 79.4879, "Uttarakhand"),
    "kokrajhar": (26.4014, 90.2729, "Assam"),
    "Kokrajhar": (26.4014, 90.2729, "Assam"),
    "Aizawl": (23.7367, 92.7146, "Mizoram"),
    "Longowal": (30.2007, 75.6980, "Punjab"),
    "Thanjavur": (10.7280, 79.0185, "Tamil Nadu"),
    "Gandigram": (10.2785, 77.9333, "Tamil Nadu"),
    "Deoghar": (24.4852, 86.6948, "Jharkhand"),
    "Niamt": (23.3039, 85.3096, "Jharkhand"),
}

# Explicit State/City lookup keywords for all 128 JoSAA institutes
INSTITUTE_LOCATION_HINTS = [
    ("Bhubaneswar", "Bhubaneswar", "Odisha"),
    ("Bombay", "Mumbai", "Maharashtra"),
    ("Mandi", "Mandi", "Himachal Pradesh"),
    ("Delhi", "New Delhi", "Delhi"),
    ("Indore", "Indore", "Madhya Pradesh"),
    ("Kharagpur", "Kharagpur", "West Bengal"),
    ("Hyderabad", "Hyderabad", "Telangana"),
    ("Jodhpur", "Jodhpur", "Rajasthan"),
    ("Kanpur", "Kanpur", "Uttar Pradesh"),
    ("Madras", "Chennai", "Tamil Nadu"),
    ("Gandhinagar", "Gandhinagar", "Gujarat"),
    ("Patna", "Patna", "Bihar"),
    ("Roorkee", "Roorkee", "Uttarakhand"),
    ("Ropar", "Rupnagar", "Punjab"),
    ("Varanasi", "Varanasi", "Uttar Pradesh"),
    ("BHU", "Varanasi", "Uttar Pradesh"),
    ("Guwahati", "Guwahati", "Assam"),
    ("Bhilai", "Bhilai", "Chhattisgarh"),
    ("Goa", "Ponda", "Goa"),
    ("Palakkad", "Palakkad", "Kerala"),
    ("Tirupati", "Tirupati", "Andhra Pradesh"),
    ("Jammu", "Jammu", "Jammu and Kashmir"),
    ("Dharwad", "Dharwad", "Karnataka"),
    ("Dhanbad", "Dhanbad", "Jharkhand"),
    ("ISM", "Dhanbad", "Jharkhand"),
    ("Jalandhar", "Jalandhar", "Punjab"),
    ("Jaipur", "Jaipur", "Rajasthan"),
    ("Bhopal", "Bhopal", "Madhya Pradesh"),
    ("Allahabad", "Prayagraj", "Uttar Pradesh"),
    ("Prayagraj", "Prayagraj", "Uttar Pradesh"),
    ("Agartala", "Agartala", "Tripura"),
    ("Calicut", "Kozhikode", "Kerala"),
    ("Kozhikode", "Kozhikode", "Kerala"),
    ("Durgapur", "Durgapur", "West Bengal"),
    ("Hamirpur", "Hamirpur", "Himachal Pradesh"),
    ("Surathkal", "Surathkal", "Karnataka"),
    ("Karnataka", "Surathkal", "Karnataka"),
    ("Meghalaya", "Shillong", "Meghalaya"),
    ("Nagaland", "Dimapur", "Nagaland"),
    ("Puducherry", "Karaikal", "Puducherry"),
    ("Raipur", "Raipur", "Chhattisgarh"),
    ("Sikkim", "Ravangla", "Sikkim"),
    ("Arunachal", "Yupia", "Arunachal Pradesh"),
    ("Jamshedpur", "Jamshedpur", "Jharkhand"),
    ("Kurukshetra", "Kurukshetra", "Haryana"),
    ("Manipur", "Imphal", "Manipur"),
    ("Mizoram", "Aizawl", "Mizoram"),
    ("Rourkela", "Rourkela", "Odisha"),
    ("Silchar", "Silchar", "Assam"),
    ("Srinagar", "Srinagar", "Jammu and Kashmir"),
    ("Tiruchirappalli", "Tiruchirappalli", "Tamil Nadu"),
    ("Uttarakhand", "Srinagar (Garhwal)", "Uttarakhand"),
    ("Warangal", "Warangal", "Telangana"),
    ("Surat", "Surat", "Gujarat"),
    ("Nagpur", "Nagpur", "Maharashtra"),
    ("Visvesvaraya", "Nagpur", "Maharashtra"),
    ("Andhra Pradesh", "Tadepalligudem", "Andhra Pradesh"),
    ("Shibpur", "Howrah", "West Bengal"),
    ("Gwalior", "Gwalior", "Madhya Pradesh"),
    ("Kota", "Kota", "Rajasthan"),
    ("Sonepat", "Sonipat", "Haryana"),
    ("Sonipat", "Sonipat", "Haryana"),
    ("Kalyani", "Kalyani", "West Bengal"),
    ("Una", "Una", "Himachal Pradesh"),
    ("Chittoor", "Sri City", "Andhra Pradesh"),
    ("Sri City", "Sri City", "Andhra Pradesh"),
    ("Vadodara", "Vadodara", "Gujarat"),
    ("Kancheepuram", "Kancheepuram", "Tamil Nadu"),
    ("Jabalpur", "Jabalpur", "Madhya Pradesh"),
    ("Kurnool", "Kurnool", "Andhra Pradesh"),
    ("Lucknow", "Lucknow", "Uttar Pradesh"),
    ("Kottayam", "Kottayam", "Kerala"),
    ("Ranchi", "Ranchi", "Jharkhand"),
    ("Pune", "Pune", "Maharashtra"),
    ("Bhagalpur", "Bhagalpur", "Bihar"),
    ("Bhopal", "Bhopal", "Madhya Pradesh"),
    ("Surat", "Surat", "Gujarat"),
    ("Agartala", "Agartala", "Tripura"),
    ("Raichur", "Raichur", "Karnataka"),
    ("Mesra", "Ranchi", "Jharkhand"),
    ("Deoghar", "Deoghar", "Jharkhand"),
    ("Tezpur", "Tezpur", "Assam"),
    ("Panjab", "Chandigarh", "Chandigarh"),
    ("Punjab Engineering College", "Chandigarh", "Chandigarh"),
    ("Chandigarh", "Chandigarh", "Chandigarh"),
    ("Jawaharlal Nehru University", "New Delhi", "Delhi"),
    ("Longowal", "Longowal", "Punjab"),
    ("Kokrajar", "Kokrajhar", "Assam"),
    ("Kokrajhar", "Kokrajhar", "Assam"),
    ("Haryana", "Kurukshetra", "Haryana"),
    ("Rajasthan", "Jaipur", "Rajasthan"),
    ("Jharkhand", "Ranchi", "Jharkhand"),
    ("Bilaspur", "Bilaspur", "Chhattisgarh"),
    ("Ghasidas", "Bilaspur", "Chhattisgarh"),
    ("Gurukula Kangri", "Haridwar", "Uttarakhand"),
    ("Naya Raipur", "Raipur", "Chhattisgarh"),
    ("Bhubaneswar", "Bhubaneswar", "Odisha"),
]


def fetch_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (CAP-Compass-AllIndia-Builder/1.0)"}
    )
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")


def classify_institute_type(name: str) -> str:
    low = re.sub(r"\s+", " ", name).strip().lower()
    if (
        "indian institute of technology" in low
        and "information technology" not in low
        and "ram" not in low
    ):
        return "IIT"
    if (
        "national institute of technology" in low
        or "shibpur" in low
        or "visvesvaraya national" in low
        or "malaviya national" in low
        or "maulana azad national" in low
        or "motilal nehru national" in low
        or "sardar vallabhbhai national" in low
        or "dr. b r ambedkar national" in low
    ):
        return "NIT"
    if "information technology" in low and (
        "indian institute" in low or "iiit" in low or "atal bihari" in low or "pandit dwarka" in low
    ):
        return "IIIT"
    return "GFTI"


def infer_city_and_state(inst_name: str) -> tuple[str, str, float, float]:
    clean = re.sub(r"\s+", " ", inst_name).strip()
    city, state = "New Delhi", "Delhi"
    for kw, c, st in INSTITUTE_LOCATION_HINTS:
        if kw.lower() in clean.lower():
            city, state = c, st
            break
    lat, lng, st_override = INDIA_CITY_COORDS.get(city, (22.9734, 78.6569, state))
    return city, state or st_override, lat, lng


def normalize_program_name(prog: str) -> tuple[str, str]:
    """Returns (clean_branch_name, duration_degree_tag)."""
    p = re.sub(r"\s+", " ", (prog or "").strip())
    m = re.match(r"^(.*?)\s*\((\d+\s*Years?.*?)\)\s*$", p)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return p, "4 Years, B.Tech"


def parse_nirf_2025_html(html: str) -> list[dict]:
    rows = []
    # Official NIRF table structure: <td>IR-E-...</td><td>Name...pdf...</td><td>City</td><td>State</td><td>Score</td><td>Rank</td>
    pattern = re.compile(
        r"<td>\s*(IR-E-[A-Z0-9-]+)\s*</td>\s*<td>(.*?)</td>\s*<td>\s*([^<]+?)\s*</td>\s*<td>\s*([^<]+?)\s*</td>\s*<td>\s*([0-9.]+)\s*</td>\s*<td>\s*(\d+)\s*</td>",
        flags=re.S,
    )
    for m in pattern.finditer(html):
        nirf_id, name_cell, city, state, score_s, rank_s = m.groups()
        pdf_match = re.search(r'href="(https://www\.nirfindia\.org/nirfpdfcdn/[^"]+\.pdf)"', name_cell)
        pdf_url = pdf_match.group(1) if pdf_match else f"https://www.nirfindia.org/Rankings/2025/EngineeringRanking.html"
        # Strip inner <div ...>...</div> tags to get clean official institute name
        clean_name = re.sub(r"<div.*?</div>", "", name_cell, flags=re.S)
        clean_name = re.sub(r"<[^>]+>", "", clean_name)
        clean_name = html_lib.unescape(re.sub(r"\s+", " ", clean_name)).strip().rstrip("|").strip()
        city_c = html_lib.unescape(city.strip())
        state_c = html_lib.unescape(state.strip())
        lat, lng, _ = INDIA_CITY_COORDS.get(city_c, (22.9734, 78.6569, state_c))
        rows.append(
            {
                "nirf_id": nirf_id.strip(),
                "nirf_rank": int(rank_s),
                "nirf_score": float(score_s),
                "institute_name": clean_name,
                "institute_type": classify_institute_type(clean_name),
                "city": city_c,
                "state": state_c,
                "lat": lat,
                "lng": lng,
                "pdf_url": pdf_url,
            }
        )
    rows.sort(key=lambda r: r["nirf_rank"])
    return rows


def norm_key(name: str) -> str:
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def match_nirf_to_josaa(josaa_name: str, nirf_rows: list[dict]):
    jn = norm_key(josaa_name)
    for nr in nirf_rows:
        nn = norm_key(nr["institute_name"])
        if jn == nn or (len(nn) > 18 and (nn in jn or jn in nn)):
            return nr
    # Keyword pair match for IIT/NIT variants (e.g. "bhu varanasi", "ism dhanbad", "surathkal")
    special = [
        ("varanasi", "varanasi", "IIT"),
        ("dhanbad", "dhanbad", "IIT"),
        ("surathkal", "karnataka", "NIT"),
        ("shibpur", "shibpur", "NIT"),
        ("calicut", "calicut", "NIT"),
        ("warangal", "warangal", "NIT"),
        ("tiruchirappalli", "tiruchirappalli", "NIT"),
        ("rourkela", "rourkela", "NIT"),
        ("nagpur", "visvesvaraya", "NIT"),
        ("jaipur", "malaviya", "NIT"),
        ("surat", "sardar vallabhbhai", "NIT"),
        ("kurukshetra", "kurukshetra", "NIT"),
        ("durgapur", "durgapur", "NIT"),
        ("silchar", "silchar", "NIT"),
        ("allahabad", "motilal nehru", "NIT"),
        ("bhopal", "maulana azad", "NIT"),
        ("jalandhar", "ambedkar", "NIT"),
        ("mesra", "birla institute of technology", "GFTI"),
        ("punjab engineering college", "punjab engineering college", "GFTI"),
    ]
    j_type = classify_institute_type(josaa_name)
    for j_kw, n_kw, req_t in special:
        if j_type == req_t and j_kw in jn:
            for nr in nirf_rows:
                if n_kw in norm_key(nr["institute_name"]):
                    return nr
    return None


def main():
    OUT_DB.parent.mkdir(parents=True, exist_ok=True)
    if OUT_DB.exists():
        OUT_DB.unlink()

    print("1. Fetching official NIRF 2025 Engineering Rankings from nirfindia.org...")
    nirf_html = fetch_text(NIRF_2025_URL)
    nirf_rows = parse_nirf_2025_html(nirf_html)
    print(f"   Parsed {len(nirf_rows)} official NIRF 2025 ranked institutes.")

    conn = sqlite3.connect(str(OUT_DB))
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE nirf_rankings (
            nirf_id TEXT PRIMARY KEY,
            nirf_rank INTEGER NOT NULL,
            institute_name TEXT NOT NULL,
            institute_type TEXT NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            nirf_score REAL NOT NULL,
            lat REAL NOT NULL,
            lng REAL NOT NULL,
            pdf_url TEXT NOT NULL
        );

        CREATE TABLE josaa_institutes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT UNIQUE NOT NULL,
            institute_type TEXT NOT NULL,
            exam_type TEXT NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            lat REAL NOT NULL,
            lng REAL NOT NULL,
            nirf_rank INTEGER,
            nirf_score REAL,
            nirf_pdf_url TEXT
        );

        CREATE TABLE josaa_cutoffs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            institute_id INTEGER NOT NULL,
            branch_name TEXT NOT NULL,
            degree_label TEXT NOT NULL,
            quota TEXT NOT NULL,
            category TEXT NOT NULL,
            gender TEXT NOT NULL,
            opening_rank INTEGER NOT NULL,
            closing_rank INTEGER NOT NULL,
            year INTEGER NOT NULL,
            round_number INTEGER NOT NULL,
            FOREIGN KEY (institute_id) REFERENCES josaa_institutes(id)
        );
        """
    )

    cur.executemany(
        """
        INSERT INTO nirf_rankings (
            nirf_rank, nirf_id, institute_name, institute_type, city, state, nirf_score, lat, lng, pdf_url
        ) VALUES (
            :nirf_rank, :nirf_id, :institute_name, :institute_type, :city, :state, :nirf_score, :lat, :lng, :pdf_url
        )
        """,
        nirf_rows,
    )

    inst_id_by_name: dict[str, int] = {}
    type_counters = {"IIT": 100, "NIT": 200, "IIIT": 300, "GFTI": 400}
    total_inserted = 0

    for yr, rnd, fname in JOSAA_FILES:
        url = f"{JOSAA_ARCHIVE_BASE}/{fname}"
        print(f"2. Fetching JoSAA {yr} Round {rnd} ({fname})...")
        raw_list = json.loads(fetch_text(url, timeout=45))
        batch = []
        for row in raw_list:
            inst_raw = re.sub(r"\s+", " ", (row.get("institute") or "").strip())
            prog_raw = (row.get("program") or "").strip()
            quota = (row.get("quota") or "AI").strip().upper()
            seat_type = (row.get("seat_type") or "OPEN").strip().upper()
            gender = (row.get("gender") or "Gender-Neutral").strip()
            or_str = str(row.get("opening_rank_str") or row.get("opening_rank") or "").strip()
            cr_str = str(row.get("closing_rank_str") or row.get("closing_rank") or "").strip()

            if not inst_raw or not prog_raw or not cr_str:
                continue
            # Skip Preparatory ('P') ranks so standard CRL/Category ranks are never distorted
            if or_str.upper().endswith("P") or cr_str.upper().endswith("P"):
                continue
            try:
                o_rnk = int(float(or_str))
                c_rnk = int(float(cr_str))
            except ValueError:
                continue
            if c_rnk <= 0:
                continue

            if inst_raw not in inst_id_by_name:
                itype = classify_institute_type(inst_raw)
                exam_t = "JEE_ADVANCED" if itype == "IIT" else "JEE_MAIN"
                type_counters[itype] += 1
                code = f"{itype}-{type_counters[itype]}"
                city, state, lat, lng = infer_city_and_state(inst_raw)
                nirf_match = match_nirf_to_josaa(inst_raw, nirf_rows)
                if nirf_match:
                    lat = nirf_match["lat"]
                    lng = nirf_match["lng"]
                    state = nirf_match["state"]
                    city = nirf_match["city"]
                # Deterministic micro-offset so multiple institutes in one city remain distinct map pins
                idx_seed = len(inst_id_by_name)
                lat = round(lat + ((idx_seed % 5) - 2) * 0.011, 5)
                lng = round(lng + (((idx_seed // 5) % 5) - 2) * 0.011, 5)
                cur.execute(
                    """
                    INSERT INTO josaa_institutes (
                        code, name, institute_type, exam_type, city, state, lat, lng,
                        nirf_rank, nirf_score, nirf_pdf_url
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        code,
                        inst_raw,
                        itype,
                        exam_t,
                        city,
                        state,
                        lat,
                        lng,
                        nirf_match["nirf_rank"] if nirf_match else None,
                        nirf_match["nirf_score"] if nirf_match else None,
                        nirf_match["pdf_url"] if nirf_match else None,
                    ),
                )
                inst_id_by_name[inst_raw] = cur.lastrowid

            branch_clean, deg_label = normalize_program_name(prog_raw)
            gender_norm = "Female-Only" if "female" in gender.lower() else "Gender-Neutral"
            batch.append(
                (
                    inst_id_by_name[inst_raw],
                    branch_clean,
                    deg_label,
                    quota,
                    seat_type,
                    gender_norm,
                    o_rnk,
                    c_rnk,
                    yr,
                    rnd,
                )
            )

        cur.executemany(
            """
            INSERT INTO josaa_cutoffs (
                institute_id, branch_name, degree_label, quota, category, gender,
                opening_rank, closing_rank, year, round_number
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            batch,
        )
        total_inserted += len(batch)
        print(f"   Inserted {len(batch):,} official rows (cumulative: {total_inserted:,})")

    cur.executescript(
        """
        CREATE INDEX idx_josaa_cat_yr ON josaa_cutoffs(category, gender, year, closing_rank);
        CREATE INDEX idx_josaa_inst_br ON josaa_cutoffs(institute_id, branch_name);
        CREATE INDEX idx_inst_type_state ON josaa_institutes(institute_type, state);
        """
    )
    conn.commit()
    cur.execute("VACUUM")
    conn.close()
    size_mb = OUT_DB.stat().st_size / (1024 * 1024)
    print(
        f"SUCCESS! Built {OUT_DB.name}: {len(inst_id_by_name)} JoSAA institutes, "
        f"{len(nirf_rows)} NIRF 2025 institutes, {total_inserted:,} cutoff rows ({size_mb:.2f} MB)."
    )


if __name__ == "__main__":
    main()
