import os
import pytest
from fastapi.testclient import TestClient
from backend.api.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _allow_legacy_guest_unit_tests(monkeypatch, request):
    """
    Production enforces CAP_REQUIRE_LOGIN=1 by default. Legacy endpoint unit tests
    opt out via CAP_REQUIRE_LOGIN=0, while test_login_required_for_all_features
    tests the real default fail-closed login enforcement end-to-end.
    """
    if request.node.name != "test_login_required_for_all_features":
        monkeypatch.setenv("CAP_REQUIRE_LOGIN", "0")


def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_get_filters():
    response = client.get("/api/filters")
    assert response.status_code == 200
    data = response.json()
    assert "categories" in data
    assert "branches" in data
    assert "cities" in data
    assert "Unknown" not in data["cities"]
    assert "Pune" in data["cities"]
    assert "Mumbai" in data["cities"]
    assert "Computer Engineering" in data["branches"]


def test_search_colleges_and_sorting():
    response = client.get("/api/colleges?limit=5")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert data["total"] >= 350
    assert "results" in data
    assert len(data["results"]) == 5

    # Search by college code (VJTI 3012 and COEP 6006 / 16006)
    res_code = client.get("/api/colleges?search=3012")
    assert res_code.status_code == 200
    codes = [c["college_code"] for c in res_code.json()["results"]]
    assert "3012" in codes

    res_alias = client.get("/api/colleges?search=16006")
    assert res_alias.status_code == 200
    assert any(c["college_code"] == "6006" for c in res_alias.json()["results"])

    # Sort by code
    res_sort = client.get("/api/colleges?sort_by=code&limit=5")
    assert res_sort.status_code == 200
    sorted_codes = [c["college_code"] for c in res_sort.json()["results"]]
    assert sorted_codes == sorted(sorted_codes)


def test_college_details_and_disambiguated_branches():
    # VJTI 3012 must have Computer Engineering, Information Technology, Civil, Mechanical, Electrical, E&TC
    res_vjti = client.get("/api/colleges/3012")
    assert res_vjti.status_code == 200
    vjti = res_vjti.json()
    assert vjti["city"] == "Mumbai"
    for expected_branch in [
        "Computer Engineering",
        "Information Technology",
        "Civil Engineering",
        "Mechanical Engineering",
        "Electrical Engineering",
        "Electronics and Telecommunication Engg",
    ]:
        assert expected_branch in vjti["branches"]

    # COEP works with both 6006 and 16006
    res_coep = client.get("/api/colleges/16006")
    assert res_coep.status_code == 200
    coep = res_coep.json()
    assert coep["college_code"] == "6006"
    assert coep["city"] == "Pune"
    assert "Computer Engineering" in coep["branches"]


def test_predict_validation():
    response = client.post("/api/predict", json={"category": "GOPENS"})
    assert response.status_code == 400


def test_predict_percentile_and_rank():
    # Top percentile should include VJTI, COEP, PICT, SPIT Computer Engineering
    response = client.post(
        "/api/predict",
        json={
            "category": "GOPENS",
            "percentile": 99.6,
            "branch": "Computer Engineering",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] > 40
    codes = {p["college_code"] for p in data["predictions"]}
    assert {"3012", "6006", "6271", "3215"}.issubset(codes)

    # Rank-based prediction with round filter
    res_rank = client.post(
        "/api/predict",
        json={
            "category": "GOBCS",
            "rank": 15000,
            "city": "Pune",
            "round_number": 1,
        },
    )
    assert res_rank.status_code == 200
    rank_data = res_rank.json()
    assert rank_data["count"] > 10
    assert all(p["round"] == 1 for p in rank_data["predictions"])


def test_compare_colleges():
    response = client.post(
        "/api/compare",
        json={
            "college_codes": ["3012", "6006", "6271", "6141"],
            "category": "GOPENS",
            "year": 2025,
            "round_number": 3,
        },
    )
    assert response.status_code == 200
    comp = response.json()["comparison"]
    assert len(comp) > 15
    returned_colleges = {r["college_code"] for r in comp}
    # All 4 colleges (including non-autonomous 6141 via category fallback) must return comparison rows
    assert {"3012", "6006", "6271", "6141"}.issubset(returned_colleges)


def test_analytics_endpoints():
    res_opt = client.get("/api/analytics/options?college_code=6271")
    assert res_opt.status_code == 200
    opt = res_opt.json()
    branch_names = [b["name"] for b in opt["branches"]]
    assert "Computer Engineering" in branch_names

    res_cut = client.get(
        "/api/analytics/cutoffs?college_code=6271&branch=Computer+Engineering&category=GOPENS"
    )
    assert res_cut.status_code == 200
    cut = res_cut.json()
    assert len(cut["trends"]) >= 6
    assert cut["summary"] is not None
    assert cut["summary"]["latest"]["percentile"] > 99.0
    assert len(cut["branch_comparison"]) >= 4
    assert len(cut["category_comparison"]) >= 5


def test_category_accuracy_and_domain_rules():
    # 1. Minority colleges (e.g. 3199 DJ Sanghvi, 3211 SIES) have no SC/ST/OBC/EWS quota
    # and must not appear with synthetic discounts in reserved-category predictions
    for reserved_cat in ["GSCS", "GSTS", "GOBCS", "EWS"]:
        res = client.post(
            "/api/predict",
            json={
                "category": reserved_cat,
                "percentile": 90.0,
                "branch": "Computer Engineering",
            },
        )
        assert res.status_code == 200
        preds = res.json()["predictions"]
        pred_codes = {p["college_code"] for p in preds}
        assert "3199" not in pred_codes
        assert "3211" not in pred_codes

    # 2. Women-only colleges (6276 Cummins, 3035 SNDT) must not appear in General (G...) categories
    # but MUST appear in Ladies (L...) categories with their exact L... cutoffs
    res_g = client.post(
        "/api/predict",
        json={"category": "GSTS", "percentile": 90.0, "branch": "Computer Engineering"},
    )
    g_codes = {p["college_code"] for p in res_g.json()["predictions"]}
    assert "6276" not in g_codes
    assert "3035" not in g_codes

    res_l = client.post(
        "/api/predict",
        json={"category": "LSTS", "percentile": 90.0, "branch": "Computer Engineering"},
    )
    l_preds = {p["college_code"]: p for p in res_l.json()["predictions"]}
    assert "6276" in l_preds
    assert l_preds["6276"]["basis_category"] == "LSTS"
    assert l_preds["6276"]["is_estimate"] is False

    # 3. MI and TFWS must return 100% direct exact seats
    for exact_cat in ["MI", "TFWS"]:
        res_ex = client.post(
            "/api/predict",
            json={
                "category": exact_cat,
                "percentile": 92.0,
                "branch": "Computer Engineering",
            },
        )
        assert res_ex.status_code == 200
        ex_preds = res_ex.json()["predictions"]
        assert len(ex_preds) > 15
        assert all(p["basis_category"] == exact_cat and not p["is_estimate"] for p in ex_preds)

    # 4. Subsequence alignment: VJTI (3012) Computer Engineering GOPENS cutoff is > 99.94%
    # (not shifted by 2025 CAP3 Information Technology 99.81%)
    res_vjti = client.get(
        "/api/analytics/cutoffs?college_code=3012&branch=Computer+Engineering&category=GOPENS"
    )
    assert res_vjti.status_code == 200
    vjti_latest = res_vjti.json()["summary"]["latest"]
    assert vjti_latest["percentile"] > 99.94



def test_rank_scale_and_rank_percentile_consistency():
    # Percentile -> rank conversion is learned per year from real CAP rows
    res = client.get("/api/convert?percentile=90")
    assert res.status_code == 200
    conv = res.json()
    by_year = {p["year"]: p["rank"] for p in conv["per_year"]}
    assert 23000 < by_year[2023] < 26500
    assert 28000 < by_year[2024] < 31500
    assert 32000 < by_year[2025] < 36000
    assert 38000 < by_year[2026] < 48000

    latest_yr = max(by_year)
    assert latest_yr == 2026
    back = client.get(f"/api/convert?rank={by_year[latest_yr]}").json()
    assert abs(back["latest"]["percentile"] - 90) < 0.05

    # Predicting with a percentile or its equivalent rank must give the same answer
    body = {"category": "GOBCS", "branch": "Computer Engineering"}
    by_pct = client.post("/api/predict", json={**body, "percentile": 95.0}).json()
    rank95 = by_pct["student"]["rank"]
    by_rank = client.post("/api/predict", json={**body, "rank": rank95}).json()
    within_pct = {p["choice_code"] for p in by_pct["predictions"] if p["prediction_category"] == "Historically Within Range"}
    within_rank = {p["choice_code"] for p in by_rank["predictions"] if p["prediction_category"] == "Historically Within Range"}
    overlap = len(within_pct & within_rank) / max(1, len(within_pct | within_rank))
    assert overlap > 0.97

    # Exact latest-year rows report the official closing rank unchanged
    vjti = client.post(
        "/api/predict",
        json={"category": "GOPENS", "percentile": 99.99, "branch": "Computer Engineering", "round_number": 1},
    ).json()
    row = next(p for p in vjti["predictions"] if p["college_code"] == "3012")
    assert row["is_estimate"] is False
    if row["year"] == 2025:
        assert row["historical_rank"] == row["raw_rank"]
    assert len(row["history"]) >= 2
    assert row["chance_level"] in {"High", "Good", "Borderline", "Low", "Reach"}



def test_option_form_and_rank_curve():
    # 1. Rank curve + marks-to-percentile estimate
    res_curve = client.get("/api/rank-curve?marks=140")
    assert res_curve.status_code == 200
    data = res_curve.json()
    assert len(data["curve"]) >= 10
    assert data["estimate"]["mode"] == "marks"
    assert 98.0 <= data["estimate"]["estimated_percentile"] <= 99.5
    assert data["estimate"]["estimated_rank"] > 1000

    # 2. Smart CAP Option Form Generator (server-side Free cap of 10 choices)
    res_opt = client.post(
        "/api/option-form/generate",
        json={
            "percentile": 96.5,
            "category": "GOPENS",
            "branches": ["Computer Engineering", "Information Technology"],
            "cities": ["Pune", "Mumbai"],
            "strategy": "balanced",
            "max_choices": 25,
        },
    )
    assert res_opt.status_code == 200
    opt = res_opt.json()
    assert opt["is_pro"] is False
    assert opt["counts"]["total"] == 10
    assert opt["locked_choices_count"] == 15
    assert opt["total_generated"] == 25
    assert opt["health_score"] >= 50
    choices = opt["choices"]
    assert len(choices) == 10
    # Verify strict DTE preference order: cutoff rank ascending (best rank first)
    ranks = [c["historical_rank"] for c in choices if c["historical_rank"] is not None]
    assert ranks == sorted(ranks)
    assert choices[0]["preference_no"] == 1


def test_monetization_gpay_payments_leads_and_admin():
    import uuid
    from backend.api.database import SessionLocal
    from backend.api.models import PaymentOrder, CounsellingLead

    cfg = client.get("/api/monetization/config").json()
    assert cfg["gpay_number"] == "9920627188"
    assert cfg["plans"]["pro"]["amount_inr"] == 199
    assert cfg["plans"]["vip"]["amount_inr"] == 499

    unique_utr = f"TESTUTR{uuid.uuid4().hex[:8].upper()}"
    sub = client.post(
        "/api/payments/submit",
        json={
            "full_name": "Test Aspirant",
            "phone": "9876543210",
            "email": "test@example.com",
            "plan": "pro",
            "utr_number": unique_utr,
        },
    )
    assert sub.status_code == 200
    order_data = sub.json()
    key = order_data["access_key"]
    order_id = order_data["order_id"]
    assert key.startswith("CAP-PRO-")
    assert order_data["status"] == "pending"

    # Before approval, verify returns valid=False, status=pending
    v1 = client.get(f"/api/payments/verify?access_key={key}").json()
    assert v1["valid"] is False
    assert v1["status"] == "pending"

    # Admin requires valid PIN
    unauth = client.get("/api/admin/overview", headers={"X-Admin-Pin": "000000"})
    assert unauth.status_code == 401

    ov = client.get("/api/admin/overview", headers={"X-Admin-Pin": "992062"})
    assert ov.status_code == 200
    assert any(o["access_key"] == key for o in ov.json()["orders"])

    # Approve order via Admin
    app_res = client.post(
        f"/api/admin/payments/{order_id}/status",
        headers={"X-Admin-Pin": "992062"},
        json={"status": "approved"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "approved"

    # Verify now returns valid=True and plan=pro
    v2 = client.get(f"/api/payments/verify?access_key={key}").json()
    assert v2["valid"] is True
    assert v2["plan"] == "pro"

    # Submit a counselling lead
    lead_res = client.post(
        "/api/leads",
        json={
            "full_name": "Test Parent",
            "phone": "9811122233",
            "score_info": "97.2 %ile",
            "category": "GOBCS",
            "preferred_branch": "Computer Engineering",
            "message": "Need help with Pune CS colleges",
        },
    )
    assert lead_res.status_code == 200
    lead_id = lead_res.json()["id"]

    # Clean up test records so production DB stays spotless
    db = SessionLocal()
    try:
        db.query(PaymentOrder).filter(PaymentOrder.id == order_id).delete()
        db.query(CounsellingLead).filter(CounsellingLead.id == lead_id).delete()
        db.commit()
    finally:
        db.close()



def test_verified_institute_branch_catalogs():
    # 1. Sardar Patel College of Engineering (SPCE, 3014) ONLY offers Civil, Electrical, Mechanical
    spce = client.get("/api/colleges/3014").json()
    assert set(spce["branches"]) == {
        "Civil Engineering",
        "Electrical Engineering",
        "Mechanical Engineering",
    }

    # Predicting Computer Engineering must NEVER return SPCE (3014) or ICT (3036) or GCOE Karad (6005)
    ce_pred = client.post(
        "/api/predict",
        json={"category": "GOPENS", "percentile": 98.5, "branch": "Computer Engineering"},
    ).json()
    ce_codes = {p["college_code"] for p in ce_pred["predictions"]}
    assert "3014" not in ce_codes
    assert "3036" not in ce_codes
    assert "6005" not in ce_codes

    # 2. SPIT (3215) offers CSE, Computer Engineering, ENTC (no IT)
    spit = client.get("/api/colleges/3215").json()
    assert set(spit["branches"]) == {
        "Computer Science and Engineering",
        "Computer Engineering",
        "Electronics and Telecommunication Engg",
    }

    # 3. ICT Mumbai (3036) offers Chemical/Tech programs ONLY (no CS/IT/Electrical/Mechanical)
    ict = client.get("/api/colleges/3036").json()
    assert len(ict["branches"]) == 8
    assert "Chemical Engineering" in ict["branches"]
    for forbidden in ("Computer Engineering", "Information Technology", "Electrical Engineering", "Mechanical Engineering"):
        assert forbidden not in ict["branches"]

    # 4. VJTI (3012) offers Electronics Engineering (not Instrumentation)
    vjti = client.get("/api/colleges/3012").json()
    assert "Electronics Engineering" in vjti["branches"]
    assert "Instrumentation and Control Engineering" not in vjti["branches"]

    # 5. Cummins Pune (6276) offers 5 real branches (no Electrical/Mechatronics/AIML)
    cummins = client.get("/api/colleges/6276").json()
    assert set(cummins["branches"]) == {
        "Computer Engineering",
        "Information Technology",
        "Electronics and Telecommunication Engg",
        "Instrumentation and Control Engineering",
        "Mechanical Engineering",
    }

    # 6. DJ Sanghvi (3199), VESIT (3185), KJSIT (3209), PCCOE (6175), SIES (3211) have no hallucinated Electrical
    for code in ("3199", "3185", "3209", "6175", "3211"):
        c = client.get(f"/api/colleges/{code}").json()
        assert "Electrical Engineering" not in c["branches"], f"{code} wrongly listed Electrical Engineering"



def test_predict_multi_city_and_multi_branch():
    res = client.post(
        "/api/predict",
        json={
            "category": "GOPENS",
            "percentile": 98.5,
            "branches": ["Computer Engineering", "Information Technology"],
            "cities": ["Pune", "Mumbai"],
        },
    )
    assert res.status_code == 200
    data = res.json()
    preds = data["predictions"]
    assert len(preds) >= 15

    returned_branches = {p["branch"] for p in preds}
    returned_cities = {p["city"] for p in preds}
    assert returned_branches == {"Computer Engineering", "Information Technology"}
    assert returned_cities == {"Pune", "Mumbai"}
    assert "Navi Mumbai" not in returned_cities


def test_security_controls_headers_xss_auth_and_lockout():
    import uuid
    from backend.api.database import SessionLocal
    from backend.api.models import PaymentOrder, CounsellingLead
    from backend.api.security import admin_guard

    admin_guard.reset("testclient")

    # 1. OWASP security headers & strict CORS allowlist
    health_ok = client.get("/api/health", headers={"Origin": "http://localhost:3000"})
    assert health_ok.status_code == 200
    assert health_ok.headers.get("x-content-type-options") == "nosniff"
    assert health_ok.headers.get("x-frame-options") == "DENY"
    assert "max-age=" in health_ok.headers.get("strict-transport-security", "")
    assert "frame-ancestors 'none'" in health_ok.headers.get("content-security-policy", "")
    assert health_ok.headers.get("access-control-allow-origin") == "http://localhost:3000"

    health_evil = client.get("/api/health", headers={"Origin": "https://evil-attacker.example"})
    assert health_evil.headers.get("access-control-allow-origin") is None

    # 2. Anti-DoS 64KB payload ceiling
    oversized = {"category": "GOPENS", "percentile": 95.0, "branch": "A" * 70_000}
    res_big = client.post("/api/predict", json=oversized)
    assert res_big.status_code == 413

    # 3. Pagination clamping & SQL injection safety
    res_clamp = client.get("/api/colleges?limit=999999")
    assert res_clamp.status_code == 200
    assert len(res_clamp.json()["results"]) <= 200

    res_sqli = client.get("/api/colleges?search=' OR '1'='1")
    assert res_sqli.status_code == 200
    assert res_sqli.json()["total"] == 0

    # 4. Stored XSS sanitization on counselling leads
    lead_res = client.post(
        "/api/leads",
        json={
            "full_name": "<script>alert('xss')</script>Rohan <b>Patil</b>",
            "phone": "9822001122",
            "message": "<img src=x onerror=alert(1)>Need Pune CS advice",
        },
    )
    assert lead_res.status_code == 200
    xss_lead_id = lead_res.json()["id"]

    db = SessionLocal()
    try:
        stored_lead = db.query(CounsellingLead).filter(CounsellingLead.id == xss_lead_id).first()
        assert stored_lead is not None
        assert "<script>" not in stored_lead.full_name.lower()
        assert "<" not in stored_lead.full_name and ">" not in stored_lead.full_name
        assert "<img" not in (stored_lead.message or "").lower()
    finally:
        db.close()

    # 5. Admin signed Bearer token login + forged token rejection
    login_ok = client.post("/api/admin/login", json={"pin": "992062"})
    assert login_ok.status_code == 200
    admin_token = login_ok.json()["token"]
    assert admin_token.startswith("v1.")

    ov_bearer = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {admin_token}"})
    assert ov_bearer.status_code == 200
    assert "no-store" in ov_bearer.headers.get("cache-control", "")

    ov_forged = client.get(
        "/api/admin/overview",
        headers={"Authorization": f"Bearer {admin_token[:-4]}XXXX"},
    )
    assert ov_forged.status_code == 401

    # 6. Duplicate UTR enumeration guard + UTR masking + signed entitlement verification & revocation
    sec_utr = f"SECUTR{uuid.uuid4().hex[:8].upper()}"
    sub_res = client.post(
        "/api/payments/submit",
        json={
            "full_name": "Priya Kulkarni",
            "phone": "9812345678",
            "plan": "pro",
            "utr_number": sec_utr,
        },
    )
    assert sub_res.status_code == 200
    sec_order_id = sub_res.json()["order_id"]
    sec_key = sub_res.json()["access_key"]
    assert len(sec_key) >= 20  # 48-bit cryptographic entropy key (CAP-PRO-XXXX-XXXX-XXXX)

    # Attacker probing same UTR with different phone gets 409 (no key leakage!)
    probe_res = client.post(
        "/api/payments/submit",
        json={
            "full_name": "Attacker",
            "phone": "9999999999",
            "plan": "pro",
            "utr_number": sec_utr,
        },
    )
    assert probe_res.status_code == 409
    assert sec_key not in probe_res.text

    # Approve via Bearer token, verify masked UTR + signed entitlement token
    client.post(
        f"/api/admin/payments/{sec_order_id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "approved"},
    )
    v_ok = client.get(f"/api/payments/verify?access_key={sec_key}")
    assert v_ok.status_code == 200
    assert "no-store" in v_ok.headers.get("cache-control", "")
    v_data = v_ok.json()
    assert v_data["valid"] is True
    assert v_data["utr_number"].startswith("****")
    assert sec_utr not in v_data["utr_number"]
    assert v_data["full_name"] == "Priya"  # PII minimized to first name only
    ent_token = v_data["entitlement_token"]
    assert ent_token and ent_token.startswith("v1.")

    # Server verifies genuine token and rejects tampered token
    assert client.post("/api/payments/verify-token", json={"entitlement_token": ent_token}).json()["valid"] is True
    assert client.post("/api/payments/verify-token", json={"entitlement_token": ent_token[:-3] + "AAA"}).json()["valid"] is False

    # Revoking the order immediately invalidates even a previously valid signed token
    client.post(
        f"/api/admin/payments/{sec_order_id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "rejected"},
    )
    assert client.post("/api/payments/verify-token", json={"entitlement_token": ent_token}).json()["valid"] is False

    # 7. Admin brute-force lockout after 5 wrong PINs
    admin_guard.reset("testclient")
    for _ in range(5):
        bad = client.post("/api/admin/login", json={"pin": "wrong-pin-123"})
        assert bad.status_code in (401, 429)
    locked = client.post("/api/admin/login", json={"pin": "992062"})
    assert locked.status_code == 429
    assert locked.headers.get("retry-after") is not None

    # Clean up test records & brute-force state
    admin_guard.reset("testclient")
    db = SessionLocal()
    try:
        db.query(PaymentOrder).filter(PaymentOrder.id == sec_order_id).delete()
        db.query(CounsellingLead).filter(CounsellingLead.id == xss_lead_id).delete()
        db.commit()
    finally:
        db.close()


def test_what_if_score_impact_simulator():
    res = client.post(
        "/api/what-if",
        json={
            "percentile": 94.5,
            "category": "GOPENS",
            "branches": ["Computer Engineering", "Information Technology"],
            "cities": ["Pune", "Mumbai"],
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "GOPENS"
    assert abs(data["base_percentile"] - 94.5) < 0.01
    assert data["total_courses"] >= 20
    pts = data["points"]
    assert len(pts) == 7
    # Within-range seat count must be monotonically non-decreasing as simulated score increases
    within_counts = [p["within_range"] for p in pts]
    assert within_counts == sorted(within_counts)
    base_pt = next(p for p in pts if p["delta"] == 0.0)
    assert base_pt["changed_count"] == 0
    plus2 = next(p for p in pts if p["delta"] == 2.0)
    assert plus2["within_range"] >= base_pt["within_range"]
    assert plus2["changed_count"] == plus2["within_range"] - base_pt["within_range"]

    # Rank input mode also works cleanly
    res_rank = client.post(
        "/api/what-if",
        json={"rank": 15000, "category": "GOBCS", "cities": ["Pune"]},
    )
    assert res_rank.status_code == 200
    assert res_rank.json()["base_rank"] > 0


def test_official_college_websites_and_cet_links():
    # Top premier colleges return verified direct official websites + CET Cell portal URLs
    expected = {
        "3012": "vjti.ac.in",
        "6006": "coeptech.ac.in",
        "3215": "spit.ac.in",
        "3014": "spce.ac.in",
        "6271": "pict.edu",
        "3036": "ictmumbai.edu.in",
        "6175": "pccoepune.com",
        "6273": "vit.edu",
        "6007": "walchandsangli.ac.in",
        "6276": "cumminscollege.org",
    }
    for code, expected_domain in expected.items():
        res = client.get(f"/api/colleges/{code}")
        assert res.status_code == 200
        d = res.json()
        assert d["official_website"] and expected_domain in d["official_website"]
        assert d["website_domain"] == expected_domain
        assert d["cet_portal_url"] and "mahacet.org" in d["cet_portal_url"]

    # Explorer /api/colleges and Predictor /api/predict also expose official_website
    lst = client.get("/api/colleges?search=3012").json()["results"]
    vjti_row = next(r for r in lst if r["college_code"] == "3012")
    assert vjti_row["website_domain"] == "vjti.ac.in"

    pred = client.post(
        "/api/predict",
        json={"category": "GOPENS", "percentile": 99.8, "branch": "Computer Engineering"},
    ).json()["predictions"]
    vjti_pred = next(p for p in pred if p["college_code"] == "3012")
    assert vjti_pred["official_website"] == "https://vjti.ac.in"
    assert vjti_pred["cet_portal_url"] and "03012" in vjti_pred["cet_portal_url"]


def test_verified_placements_fees_and_authentic_sources():
    # Premier college (VJTI 3012 & SPIT 3215) returns verified NIRF placements, FRA/Govt fees, ROI & authentic source URLs
    vjti = client.get("/api/colleges/3012").json()
    assert vjti["has_verified_insights"] is True
    assert vjti["placements"]["nirf_median_lpa"] >= 10.0
    assert vjti["placements"]["nirf_portal_url"] == "https://www.nirfindia.org"
    assert vjti["fees"]["annual_open_inr"] >= 80000
    assert vjti["fees"]["fra_portal_url"] == "https://mahafra.org"
    assert vjti["fees"]["mahadbt_portal_url"] == "https://mahadbt.maharashtra.gov.in"
    assert vjti["roi"]["payback_years"] < 1.0

    spit = client.get("/api/colleges/3215").json()
    assert spit["has_verified_insights"] is True
    assert "FRA" in spit["fees"]["source_label"]
    assert spit["placements"]["nirf_median_lpa"] >= 12.0

    # Predictor & Explorer also surface compact placement/fee summary
    pred = client.post(
        "/api/predict",
        json={"category": "GOPENS", "percentile": 99.8, "branch": "Computer Engineering"},
    ).json()["predictions"]
    coep_pred = next(p for p in pred if p["college_code"] == "6006")
    assert coep_pred["nirf_median_lpa"] >= 10.0
    assert coep_pred["annual_fee_inr"] >= 140000

    # Non-listed niche college never fabricates numbers — returns official verification portal links only
    niche = client.get("/api/colleges/2138").json()
    assert niche["has_verified_insights"] is False
    assert niche["placements"] is None
    assert niche["fees"] is None
    assert niche["official_sources"]["fra_portal_url"] == "https://mahafra.org"
    assert niche["official_sources"]["nirf_portal_url"] == "https://www.nirfindia.org"


def test_betterment_radar_and_roi_finder_with_pro_gating():
    import uuid
    from backend.api.database import SessionLocal
    from backend.api.models import PaymentOrder
    from backend.api.security import issue_entitlement_token

    # 1. Free call to Betterment Radar enforces server-side Top 5 preview cap
    br_free = client.post(
        "/api/betterment-radar",
        json={"percentile": 95.5, "category": "GOPENS"},
    )
    assert br_free.status_code == 200
    bf = br_free.json()
    assert bf["is_pro"] is False
    assert bf["summary"]["total_betterment_gems"] > 5
    assert len(bf["betterment_gems"]) == 5
    assert bf["summary"]["locked_betterment_count"] == bf["summary"]["total_betterment_gems"] - 5
    # Verify real R1 > R3 drop semantics
    for g in bf["betterment_gems"]:
        assert g["r1_percentile"] > g["final_percentile"]
        assert g["drop_percentile"] > 0

    # 2. Free call to Scholarship & ROI Finder calculates Girls 100% Tuition Waiver (< ₹8L)
    roi_free = client.post(
        "/api/roi-finder",
        json={
            "percentile": 97.0,
            "category": "GOBCS",
            "gender": "female",
            "income_below_8l": True,
        },
    )
    assert roi_free.status_code == 200
    rf = roi_free.json()
    assert rf["is_pro"] is False
    assert "Girls 100% Tuition Waiver" in rf["scheme_applied"]
    assert rf["summary"]["total_matches"] > 5
    assert len(rf["results"]) == 5
    assert rf["summary"]["max_four_year_savings_inr"] >= 200000
    assert rf["results"][0]["net_annual_fee_inr"] < rf["results"][0]["sticker_annual_fee_inr"]

    # 3. Create an approved Pro order & verify server-signed X-Entitlement-Token unlocks FULL data
    db = SessionLocal()
    test_key = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"
    test_utr = f"PROTEST{uuid.uuid4().hex[:8].upper()}"
    order = PaymentOrder(
        access_key=test_key,
        full_name="Paid Pro Student",
        phone="9876543210",
        plan="pro",
        amount_inr=199,
        utr_number=test_utr,
        status="approved",
    )
    db.add(order)
    db.commit()
    order_id = order.id
    db.close()

    try:
        pro_token = issue_entitlement_token(test_key, "pro")

        br_pro = client.post(
            "/api/betterment-radar",
            json={"percentile": 95.5, "category": "GOPENS"},
            headers={"X-Entitlement-Token": pro_token},
        ).json()
        assert br_pro["is_pro"] is True
        assert br_pro["summary"]["locked_betterment_count"] == 0
        assert len(br_pro["betterment_gems"]) > 5

        roi_pro = client.post(
            "/api/roi-finder",
            json={
                "percentile": 97.0,
                "category": "GOBCS",
                "gender": "female",
                "income_below_8l": True,
                "max_annual_budget_inr": 35000,
            },
            headers={"X-Entitlement-Token": pro_token},
        ).json()
        assert roi_pro["is_pro"] is True
        assert roi_pro["summary"]["locked_count"] == 0
        assert len(roi_pro["results"]) >= 5
        assert all(r["net_annual_fee_inr"] <= 35000 for r in roi_pro["results"])
    finally:
        db = SessionLocal()
        try:
            db.query(PaymentOrder).filter(PaymentOrder.id == order_id).delete()
            db.commit()
        finally:
            db.close()


def test_2026_and_round4_cutoffs():
    # 1. Verify official 2025 Round 4 and 2026 Rounds 1-4 are loaded in SQLite
    from backend.api.database import SessionLocal
    from backend.api.models import CollegeRecord
    from sqlalchemy import func

    db = SessionLocal()
    try:
        counts = dict(
            ((yr, rn), cnt)
            for yr, rn, cnt in db.query(
                CollegeRecord.year, CollegeRecord.round_number, func.count(CollegeRecord.id)
            )
            .group_by(CollegeRecord.year, CollegeRecord.round_number)
            .all()
        )
    finally:
        db.close()

    assert counts.get((2025, 4), 0) > 10000
    for rn in (1, 2, 3, 4):
        assert counts.get((2026, rn), 0) > 10000, f"Missing 2026 CAP Round {rn}"

    # 2. Predictor supports CAP Round 4 directly and returns 2026 records
    pred_r4 = client.post(
        "/api/predict",
        json={"category": "GOPENS", "percentile": 95.0, "round_number": 4},
    )
    assert pred_r4.status_code == 200
    pr = pred_r4.json()
    assert pr["count"] > 50
    assert pr["student"]["rank_scale_year"] == 2026
    assert all(p["round"] == 4 for p in pr["predictions"])
    assert any(p["year"] == 2026 for p in pr["predictions"])

    # 3. Compare endpoint supports 2026 CAP Round 4
    cmp_res = client.post(
        "/api/compare",
        json={
            "college_codes": ["3012", "6006", "6271"],
            "category": "GOPENS",
            "year": 2026,
            "round_number": 4,
        },
    )
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["comparison"]) > 10

    # 4. Betterment Radar exposes Round 4 progression fields
    br = client.post(
        "/api/betterment-radar",
        json={"percentile": 96.0, "category": "GOPENS"},
    )
    assert br.status_code == 200
    gems = br.json()["betterment_gems"]
    assert len(gems) >= 5
    assert "r4_percentile" in gems[0] and "final_round" in gems[0]


def test_google_login_portal_and_cloud_sync():
    import uuid
    from backend.api.database import SessionLocal
    from backend.api.models import UserAccount, PaymentOrder
    from backend.api.security import issue_user_token

    # 1. Config endpoint is public & returns boolean google_enabled
    cfg = client.get("/api/auth/config")
    assert cfg.status_code == 200
    assert "google_enabled" in cfg.json()

    # 2. Forged/bogus Google credential is rejected (401 when configured, 503 when unconfigured)
    bad_g = client.post("/api/auth/google", json={"credential": "x" * 60})
    assert bad_g.status_code in (401, 503)

    # 3. Unauthenticated /api/auth/me and /api/auth/sync fail with 401
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/sync", json={"saved_category": "GOPENS"}).status_code == 401

    # 4. Create test Google user + approved Pro order with matching email -> verify token, auto-restore & cloud sync
    db = SessionLocal()
    test_email = f"student_{uuid.uuid4().hex[:8]}@gmail.com"
    test_sub = f"sub_{uuid.uuid4().hex[:12]}"
    test_key = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"
    test_utr = f"GAUTH{uuid.uuid4().hex[:8].upper()}"

    user = UserAccount(
        google_sub=test_sub,
        email=test_email,
        full_name="Aarav Deshmukh",
        avatar_url="https://lh3.googleusercontent.com/a/default-user",
    )
    order = PaymentOrder(
        access_key=test_key,
        full_name="Aarav Deshmukh",
        phone="9876543210",
        email=test_email,
        plan="pro",
        amount_inr=199,
        utr_number=test_utr,
        status="approved",
    )
    db.add(user)
    db.add(order)
    db.commit()
    db.refresh(user)
    user_id = user.id
    order_id = order.id
    db.close()

    try:
        tok = issue_user_token(user_id, test_email)
        assert tok.startswith("v1.")

        # /api/auth/me returns profile + automatically restores linked Pro entitlement!
        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"})
        assert me.status_code == 200
        assert "no-store" in me.headers.get("cache-control", "")
        md = me.json()
        assert md["user"]["email"] == test_email
        assert md["entitlement"] is not None
        assert md["entitlement"]["plan"] == "pro"
        assert md["entitlement"]["entitlement_token"].startswith("v1.")

        # Tampered user token is rejected
        bad_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok[:-4]}ZZZZ"})
        assert bad_me.status_code == 401

        # /api/auth/sync persists score, category & sanitized bookmarks
        sync = client.post(
            "/api/auth/sync",
            headers={"Authorization": f"Bearer {tok}"},
            json={
                "saved_input_type": "percentile",
                "saved_score": 98.45,
                "saved_category": "GOBCS",
                "bookmarks": [
                    {
                        "key": "3012|Computer Engineering",
                        "college_code": "3012",
                        "college_name": "<b>VJTI</b> Mumbai",
                        "city": "Mumbai",
                        "branch": "Computer Engineering",
                        "historical_percentile": 99.99,
                    }
                ],
            },
        )
        assert sync.status_code == 200
        su = sync.json()["user"]
        assert su["saved_score"] == 98.45
        assert su["saved_category"] == "GOBCS"
        assert len(su["bookmarks"]) == 1
        assert "<b>" not in su["bookmarks"][0]["college_name"]
    finally:
        db = SessionLocal()
        try:
            db.query(UserAccount).filter(UserAccount.id == user_id).delete()
            db.query(PaymentOrder).filter(PaymentOrder.id == order_id).delete()
            db.commit()
        finally:
            db.close()


def test_interactive_college_map_api():
    # 1. All 400 Maharashtra colleges returned with valid lat/lng bounds & Google Maps directions URL
    res = client.get("/api/map/colleges")
    assert res.status_code == 200
    d = res.json()
    assert d["score_mode"] is False
    assert d["summary"]["total"] >= 390
    assert d["summary"]["exact_campus_count"] >= 70
    vjti = next(c for c in d["colleges"] if c["college_code"] == "3012")
    assert vjti["is_exact_campus"] is True
    assert 18.9 < vjti["lat"] < 19.2 and 72.7 < vjti["lng"] < 73.0
    assert "google.com/maps" in vjti["google_maps_url"]
    # All pins stay strictly inside Maharashtra geographic bounding box
    for c in d["colleges"]:
        assert 15.5 <= c["lat"] <= 22.5, f"Out-of-bounds lat for {c['college_code']}"
        assert 72.4 <= c["lng"] <= 81.0, f"Out-of-bounds lng for {c['college_code']}"

    # 2. Score Match Map mode returns live prediction bands per college
    sm = client.get("/api/map/colleges?percentile=97.0&category=GOPENS&city=Pune")
    assert sm.status_code == 200
    sd = sm.json()
    assert sd["score_mode"] is True
    assert sd["summary"]["total"] >= 15
    assert all(c["city"] == "Pune" for c in sd["colleges"])
    assert all(
        c["prediction_category"] in ("Historically Within Range", "Moderate", "Ambitious")
        for c in sd["colleges"]
    )

    # 3. Single college detail endpoint also includes verified campus location payload
    coep = client.get("/api/colleges/6006").json()
    assert coep["location"]["is_exact_campus"] is True
    assert 18.4 < coep["location"]["lat"] < 18.7


def test_razorpay_instant_payment_and_auto_unlock(monkeypatch):
    import hashlib
    import hmac
    import uuid
    from backend.api.database import SessionLocal
    from backend.api.models import PaymentOrder

    test_key_id = "rzp_test_CapCompass1234"
    test_secret = "super_secret_razorpay_test_key_99999"
    monkeypatch.setenv("RAZORPAY_KEY_ID", test_key_id)
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", test_secret)

    # 1. Config endpoint advertises razorpay_enabled=True with public key_id only (never secret!)
    cfg = client.get("/api/monetization/config").json()
    assert cfg["razorpay_enabled"] is True
    assert cfg["razorpay_key_id"] == test_key_id
    assert test_secret not in str(cfg)

    # 2. Seed a pending Razorpay order (simulating create-order result)
    rzp_order_id = f"order_{uuid.uuid4().hex[:14]}"
    rzp_payment_id = f"pay_{uuid.uuid4().hex[:14]}"
    access_key = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"

    db = SessionLocal()
    order = PaymentOrder(
        access_key=access_key,
        full_name="Instant Student",
        phone="9876543210",
        email="instant_student@gmail.com",
        plan="pro",
        amount_inr=199,
        utr_number=rzp_order_id,
        payment_method="Razorpay Instant (UPI/GPay/Card)",
        status="pending",
        notes=f"rzp_order:{rzp_order_id}",
    )
    db.add(order)
    db.commit()
    order_id = order.id
    db.close()

    try:
        # 3. Forged Razorpay signature MUST be rejected with 400 and order stays pending
        bad = client.post(
            "/api/payments/razorpay/verify",
            json={
                "razorpay_order_id": rzp_order_id,
                "razorpay_payment_id": rzp_payment_id,
                "razorpay_signature": "0" * 64,
            },
        )
        assert bad.status_code == 400

        # 4. Valid HMAC-SHA256 signature INSTANTLY approves order & issues signed Pro entitlement token
        valid_sig = hmac.new(
            test_secret.encode("utf-8"),
            f"{rzp_order_id}|{rzp_payment_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        ok = client.post(
            "/api/payments/razorpay/verify",
            json={
                "razorpay_order_id": rzp_order_id,
                "razorpay_payment_id": rzp_payment_id,
                "razorpay_signature": valid_sig,
            },
        )
        assert ok.status_code == 200
        vd = ok.json()
        assert vd["verified"] is True
        assert vd["status"] == "approved"
        assert vd["plan"] == "pro"
        ent_token = vd["entitlement_token"]
        assert ent_token.startswith("v1.")

        # 5. Server-enforced Pro feature unlocks IMMEDIATELY with the returned token
        br = client.post(
            "/api/betterment-radar",
            json={"percentile": 95.5, "category": "GOPENS"},
            headers={"X-Entitlement-Token": ent_token},
        ).json()
        assert br["is_pro"] is True
        assert br["summary"]["locked_betterment_count"] == 0
    finally:
        db = SessionLocal()
        try:
            db.query(PaymentOrder).filter(PaymentOrder.id == order_id).delete()
            db.commit()
        finally:
            db.close()


def test_persistent_database_layer_and_saved_option_forms():
    import uuid
    from backend.api.database import AppSessionLocal, normalize_database_url
    from backend.api.models import SavedOptionForm, UserAccount
    from backend.api.security import issue_user_token

    # 1. URL normalizer properly prepares Neon/Supabase/Render Postgres URLs with SSL
    norm = normalize_database_url("postgres://u:p@ep-cool-123.neon.tech/neondb")
    assert norm.startswith("postgresql+psycopg2://")
    assert "sslmode=require" in norm

    # 2. /api/health reports database persistence diagnostics without leaking secrets
    h = client.get("/api/health").json()
    assert h["status"] == "ok"
    assert "database" in h
    assert h["database"]["engine"] in ("postgresql", "sqlite", "sqlite_custom")

    # 3. Signed-in student can save & reload Option Forms in AppDataBase
    db = AppSessionLocal()
    email = f"optform_{uuid.uuid4().hex[:8]}@gmail.com"
    u = UserAccount(
        google_sub=f"sub_{uuid.uuid4().hex[:12]}",
        email=email,
        full_name="Meera Joshi",
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    uid = u.id
    db.close()

    try:
        tok = issue_user_token(uid, email)
        save_res = client.post(
            "/api/option-form/save",
            headers={"Authorization": f"Bearer {tok}"},
            json={
                "title": "My Pune CS Form",
                "category": "GOPENS",
                "score_label": "99.10 %ile",
                "choices": [
                    {
                        "preference_no": 1,
                        "college_code": "6006",
                        "choice_code": "600624210",
                        "college_name": "COEP Technological University",
                        "city": "Pune",
                        "branch": "Computer Science and Engineering",
                        "band": "Dream",
                        "historical_percentile": 99.98,
                        "historical_rank": 150,
                    }
                ],
            },
        )
        assert save_res.status_code == 200
        assert save_res.json()["saved"] is True
        assert save_res.json()["count"] == 1

        got = client.get(
            "/api/option-form/saved",
            headers={"Authorization": f"Bearer {tok}"},
        )
        assert got.status_code == 200
        gd = got.json()
        assert gd["found"] is True
        assert gd["form"]["title"] == "My Pune CS Form"
        assert gd["form"]["choices"][0]["college_code"] == "6006"

        # 4. Admin overview includes database status & registered Google users list
        ov = client.get("/api/admin/overview", headers={"X-Admin-Pin": "992062"}).json()
        assert "database" in ov
        assert any(row["email"] == email for row in ov["users"])
    finally:
        db = AppSessionLocal()
        try:
            db.query(SavedOptionForm).filter(SavedOptionForm.user_id == uid).delete()
            db.query(UserAccount).filter(UserAccount.id == uid).delete()
            db.commit()
        finally:
            db.close()


def test_security_audit_rbac_revocation_pbkdf2_and_audit_logs(monkeypatch):
    import uuid
    from backend.api.database import AppSessionLocal
    from backend.api.models import (
        PaymentOrder,
        RevokedToken,
        SecurityAuditLog,
        UserAccount,
    )
    from backend.api.security import (
        SecurityMiddleware,
        admin_guard,
        hash_secret,
        is_admin_pin_configured,
        issue_entitlement_token,
        issue_user_token,
        sanitize_dte_code,
        sanitize_google_avatar_url,
        verify_admin_secret,
        verify_hashed_secret,
    )

    admin_guard.reset("testclient")

    # 0. Verify sliding-window rate-limiter blocks burst abuse on /api/admin/login & /api/payments/verify
    monkeypatch.delenv("CAP_DISABLE_RATE_LIMIT", raising=False)
    rl_mw = SecurityMiddleware(app)
    for _ in range(8):
        ok_rl, _, _ = rl_mw._check_rate_limit("203.0.113.10", "/api/admin/login", "POST")
        assert ok_rl is True
    ok_rl_9, _, retry_9 = rl_mw._check_rate_limit("203.0.113.10", "/api/admin/login", "POST")
    assert ok_rl_9 is False and retry_9 > 0

    for _ in range(10):
        ok_v, _, _ = rl_mw._check_rate_limit("203.0.113.11", "/api/payments/verify", "GET")
        assert ok_v is True
    ok_v_11, _, retry_v11 = rl_mw._check_rate_limit("203.0.113.11", "/api/payments/verify", "GET")
    assert ok_v_11 is False and retry_v11 > 0

    # Isolate remaining RBAC/revocation assertions from earlier tests' IP rate buckets
    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")

    # 1. PBKDF2-HMAC-SHA256 salted password/PIN hashing verification
    strong_pin = "CapCompass#Audit2026!"
    pin_hash = hash_secret(strong_pin)
    assert pin_hash.startswith("pbkdf2:sha256:310000$")
    assert verify_hashed_secret(strong_pin, pin_hash) is True
    assert verify_hashed_secret("wrong-pin", pin_hash) is False
    assert verify_hashed_secret("992062", pin_hash) is False

    # 2. Production fail-closed: public default PIN "992062" MUST be rejected in production
    monkeypatch.setenv("CAP_ENV", "production")
    monkeypatch.delenv("CAP_ADMIN_PIN_HASH", raising=False)
    monkeypatch.delenv("CAP_ADMIN_PIN", raising=False)
    assert is_admin_pin_configured() is False
    assert verify_admin_secret("992062") is False

    locked_login = client.post("/api/admin/login", json={"pin": "992062"})
    assert locked_login.status_code == 503
    # Legacy X-Admin-Pin header MUST be rejected in production
    legacy_prod = client.get("/api/admin/overview", headers={"X-Admin-Pin": "992062"})
    assert legacy_prod.status_code == 401
    admin_guard.reset("testclient")

    # Configure PBKDF2 hash in production -> /api/admin/login succeeds, X-Admin-Pin STILL blocked!
    monkeypatch.setenv("CAP_ADMIN_PIN_HASH", pin_hash)
    assert is_admin_pin_configured() is True
    assert verify_admin_secret(strong_pin) is True

    legacy_still_blocked = client.get(
        "/api/admin/overview", headers={"X-Admin-Pin": strong_pin}
    )
    assert legacy_still_blocked.status_code == 401
    admin_guard.reset("testclient")

    prod_login = client.post("/api/admin/login", json={"pin": strong_pin})
    assert prod_login.status_code == 200
    admin_tok = prod_login.json()["token"]
    assert prod_login.json()["expires_in"] == 3600
    assert prod_login.json()["role"] == "super_admin"

    assert (
        client.get(
            "/api/admin/overview", headers={"Authorization": f"Bearer {admin_tok}"}
        ).status_code
        == 200
    )

    # 3. Server-side admin token revocation (/api/admin/logout) defeats stolen token replay
    out_admin = client.post(
        "/api/admin/logout", headers={"Authorization": f"Bearer {admin_tok}"}
    )
    assert out_admin.status_code == 200
    replay_admin = client.get(
        "/api/admin/overview", headers={"Authorization": f"Bearer {admin_tok}"}
    )
    assert replay_admin.status_code == 401
    admin_guard.reset("testclient")

    # 4. Strict server-side RBAC (student -> 403, admin -> overview 200 / role-change 403, super_admin -> 200)
    db = AppSessionLocal()
    tag = uuid.uuid4().hex[:8]
    student_u = UserAccount(
        google_sub=f"sub_stu_{tag}",
        email=f"stu_{tag}@gmail.com",
        full_name="Student User",
        role="student",
        is_active=True,
        token_version=1,
    )
    admin_u = UserAccount(
        google_sub=f"sub_adm_{tag}",
        email=f"adm_{tag}@gmail.com",
        full_name="Staff Admin",
        role="admin",
        is_active=True,
        token_version=1,
    )
    super_u = UserAccount(
        google_sub=f"sub_sup_{tag}",
        email=f"sup_{tag}@gmail.com",
        full_name="Super Owner",
        role="super_admin",
        is_active=True,
        token_version=1,
    )
    pro_key = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"
    pro_order = PaymentOrder(
        access_key=pro_key,
        full_name="Pro Tester",
        phone="9876543210",
        plan="pro",
        amount_inr=199,
        utr_number=f"SECPRO{tag.upper()}",
        status="approved",
    )
    db.add_all([student_u, admin_u, super_u, pro_order])
    db.commit()
    for obj in (student_u, admin_u, super_u, pro_order):
        db.refresh(obj)
    stu_id, adm_id, sup_id, ord_id = student_u.id, admin_u.id, super_u.id, pro_order.id
    stu_email, adm_email, sup_email = student_u.email, admin_u.email, super_u.email
    db.close()

    try:
        stu_tok = issue_user_token(stu_id, stu_email, role="student", token_version=1)
        adm_tok = issue_user_token(adm_id, adm_email, role="admin", token_version=1)
        sup_tok = issue_user_token(sup_id, sup_email, role="super_admin", token_version=1)

        # Student attempting to access admin endpoint -> 403 Forbidden (privilege escalation blocked)
        esc = client.get(
            "/api/admin/overview", headers={"Authorization": f"Bearer {stu_tok}"}
        )
        assert esc.status_code == 403

        # Regular admin can read overview (200) but CANNOT alter roles (403 Super-Admin only)
        assert (
            client.get(
                "/api/admin/overview", headers={"Authorization": f"Bearer {adm_tok}"}
            ).status_code
            == 200
        )
        adm_role_try = client.post(
            f"/api/admin/users/{stu_id}/role",
            headers={"Authorization": f"Bearer {adm_tok}"},
            json={"role": "admin"},
        )
        assert adm_role_try.status_code == 403

        # Super-admin updates student -> counsellor; token_version increments -> old student token invalidated!
        promote = client.post(
            f"/api/admin/users/{stu_id}/role",
            headers={"Authorization": f"Bearer {sup_tok}"},
            json={"role": "counsellor", "is_active": True},
        )
        assert promote.status_code == 200
        assert promote.json()["role"] == "counsellor"
        assert promote.json()["token_version"] == 2

        # Old student token (tv=1) is IMMEDIATELY rejected on /api/auth/me
        stale_stu = client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {stu_tok}"}
        )
        assert stale_stu.status_code == 401

        # Super-admin suspends user -> fresh token gets 403 Forbidden
        suspend = client.post(
            f"/api/admin/users/{stu_id}/role",
            headers={"Authorization": f"Bearer {sup_tok}"},
            json={"role": "student", "is_active": False},
        )
        assert suspend.status_code == 200
        stu_tok_v3 = issue_user_token(stu_id, stu_email, role="student", token_version=3)
        assert (
            client.get(
                "/api/auth/me", headers={"Authorization": f"Bearer {stu_tok_v3}"}
            ).status_code
            == 403
        )

        # User logout (/api/auth/logout) revokes JTI & bumps token_version immediately
        assert (
            client.post(
                "/api/auth/logout", headers={"Authorization": f"Bearer {adm_tok}"}
            ).status_code
            == 200
        )
        assert (
            client.get(
                "/api/auth/me", headers={"Authorization": f"Bearer {adm_tok}"}
            ).status_code
            == 401
        )

        # 5. Server-side Option Form Pro paywall enforcement + Export audit log
        pro_ent = issue_entitlement_token(pro_key, "pro")
        opt_pro = client.post(
            "/api/option-form/generate",
            headers={"X-Entitlement-Token": pro_ent},
            json={
                "percentile": 96.5,
                "category": "GOPENS",
                "branches": ["Computer Engineering", "Information Technology"],
                "cities": ["Pune", "Mumbai"],
                "strategy": "balanced",
                "max_choices": 25,
            },
        )
        assert opt_pro.status_code == 200
        assert opt_pro.json()["is_pro"] is True
        assert opt_pro.json()["locked_choices_count"] == 0
        assert len(opt_pro.json()["choices"]) == 25

        exp_res = client.post(
            "/api/audit/export",
            headers={"Authorization": f"Bearer {sup_tok}"},
            json={"export_type": "option_form", "format": "csv", "record_count": 25},
        )
        assert exp_res.status_code == 200
        assert exp_res.json()["recorded"] is True

        # 6. Strict URL allowlist & DTE code sanitization
        assert sanitize_google_avatar_url("https://evil.example/tracker.png") is None
        assert sanitize_google_avatar_url("javascript:alert(1)") is None
        assert (
            sanitize_google_avatar_url("https://lh3.googleusercontent.com/a/test")
            == "https://lh3.googleusercontent.com/a/test"
        )
        assert sanitize_dte_code("6006<script>") == "6006"
        assert sanitize_dte_code("not-a-code") == ""

        # 7. Verify Security Audit Logs captured all security events & leaked ZERO secrets
        logs_res = client.get(
            "/api/admin/audit-logs?limit=100",
            headers={"Authorization": f"Bearer {sup_tok}"},
        )
        assert logs_res.status_code == 200
        logs_data = logs_res.json()
        ev_types = {row["event_type"] for row in logs_data["logs"]}
        assert "rbac_privilege_escalation_blocked" in ev_types
        assert "rbac_role_changed" in ev_types
        assert "admin_logout" in ev_types
        assert "user_logout" in ev_types
        assert "data_exported" in ev_types
        # Confirm ZERO plaintext secrets or tokens ever appear in persisted audit logs
        raw_dump = str(logs_data)
        assert strong_pin not in raw_dump
        assert admin_tok not in raw_dump
        assert sup_tok not in raw_dump
    finally:
        admin_guard.reset("testclient")
        db = AppSessionLocal()
        try:
            db.query(UserAccount).filter(
                UserAccount.id.in_([stu_id, adm_id, sup_id])
            ).delete(synchronize_session=False)
            db.query(PaymentOrder).filter(PaymentOrder.id == ord_id).delete()
            db.query(RevokedToken).delete()
            db.query(SecurityAuditLog).filter(
                SecurityAuditLog.actor_identity.in_(
                    [stu_email, adm_email, sup_email, "admin_pin"]
                )
            ).delete(synchronize_session=False)
            db.query(SecurityAuditLog).filter(
                SecurityAuditLog.event_type.in_(
                    [
                        "admin_login_misconfigured",
                        "admin_auth_failed",
                        "revoked_admin_token_rejected",
                    ]
                )
            ).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()


def test_pro_option_form_auditor_and_quota_optimizer_gating(monkeypatch):
    import uuid
    from backend.api.database import AppSessionLocal
    from backend.api.models import PaymentOrder
    from backend.api.security import issue_entitlement_token

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")

    # 1. Option Form Generator exposes anonymized locked_teasers on Free without leaking college_name/choice_code
    gen_free = client.post(
        "/api/option-form/generate",
        json={
            "percentile": 96.5,
            "category": "GOPENS",
            "branches": ["Computer Engineering", "Information Technology"],
            "cities": ["Pune", "Mumbai"],
            "max_choices": 25,
        },
    ).json()
    assert gen_free["is_pro"] is False
    assert len(gen_free["locked_teasers"]) == 3
    for teaser in gen_free["locked_teasers"]:
        assert "college_name" not in teaser
        assert "choice_code" not in teaser
        assert "city" in teaser and "branch" in teaser

    # 2. Option Form Mistake Auditor (Free): detects ordering blunder + missing TFWS, hides full auto-fix
    intentionally_flawed_choices = [
        {"college_code": "6175", "branch": "Information Technology"},  # PCCOE IT placed ABOVE COEP/PICT!
        {"college_code": "6006", "branch": "Computer Science and Engineering"},
        {"college_code": "6271", "branch": "Computer Engineering"},
    ]
    aud_free = client.post(
        "/api/option-form/audit",
        json={
            "percentile": 98.5,
            "category": "GOPENS",
            "income_below_8l": True,
            "choices": intentionally_flawed_choices,
        },
    )
    assert aud_free.status_code == 200
    af = aud_free.json()
    assert af["is_pro"] is False
    assert af["summary"]["ordering_blunders"] >= 1
    assert af["summary"]["missing_tfws_codes"] >= 1
    assert len(af["issues"]) == 1
    assert af["optimized_choices"] == []
    assert af["tfws_injections"] == []

    # 3. Multi-Quota & TFWS Seat Unlocker (Free): returns Top 3 + anonymized teasers
    qo_free = client.post(
        "/api/quota-optimizer",
        json={
            "percentile": 95.5,
            "base_category": "GOBCS",
            "gender": "female",
            "home_university": "SPPU",
            "income_below_8l": True,
            "branches": ["Computer Engineering", "Information Technology"],
            "cities": ["Pune", "Mumbai"],
        },
    )
    assert qo_free.status_code == 200
    qf = qo_free.json()
    assert qf["is_pro"] is False
    assert qf["summary"]["total_opportunities"] > 3
    assert len(qf["results"]) == 3
    assert qf["summary"]["locked_count"] == qf["summary"]["total_opportunities"] - 3
    assert len(qf["locked_teasers"]) >= 1
    for lt in qf["locked_teasers"]:
        assert "college_name" not in lt and "choice_code" not in lt

    # 4. Seed approved Pro PaymentOrder & verify full server unlock for both endpoints
    db = AppSessionLocal()
    pro_key = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"
    order = PaymentOrder(
        access_key=pro_key,
        full_name="Pro Audit Student",
        phone="9876543210",
        plan="pro",
        amount_inr=199,
        utr_number=f"AUDPRO{uuid.uuid4().hex[:8].upper()}",
        status="approved",
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    ord_id = order.id
    db.close()

    try:
        pro_tok = issue_entitlement_token(pro_key, "pro")

        aud_pro = client.post(
            "/api/option-form/audit",
            headers={"X-Entitlement-Token": pro_tok},
            json={
                "percentile": 98.5,
                "category": "GOPENS",
                "income_below_8l": True,
                "choices": intentionally_flawed_choices,
            },
        ).json()
        assert aud_pro["is_pro"] is True
        assert aud_pro["summary"]["locked_issues_count"] == 0
        assert len(aud_pro["tfws_injections"]) >= 1
        assert len(aud_pro["optimized_choices"]) > len(intentionally_flawed_choices)
        assert any(c.get("basis_category") == "TFWS" for c in aud_pro["optimized_choices"])

        qo_pro = client.post(
            "/api/quota-optimizer",
            headers={"X-Entitlement-Token": pro_tok},
            json={
                "percentile": 95.5,
                "base_category": "GOBCS",
                "gender": "female",
                "home_university": "SPPU",
                "income_below_8l": True,
                "branches": ["Computer Engineering", "Information Technology"],
                "cities": ["Pune", "Mumbai"],
            },
        ).json()
        assert qo_pro["is_pro"] is True
        assert qo_pro["summary"]["locked_count"] == 0
        assert qo_pro["locked_teasers"] == []
        assert len(qo_pro["results"]) > 3

        # Compare endpoint also returns NIRF median salary & FRA annual fee enrichment
        cmp_res = client.post(
            "/api/compare",
            json={"college_codes": ["3012", "6006"], "category": "GOPENS", "year": 2026, "round_number": 1},
        ).json()["comparison"]
        vjti_cmp = next(r for r in cmp_res if r["college_code"] == "3012")
        assert vjti_cmp["nirf_median_lpa"] >= 10.0
        assert vjti_cmp["annual_fee_inr"] >= 80000
    finally:
        db = AppSessionLocal()
        try:
            db.query(PaymentOrder).filter(PaymentOrder.id == ord_id).delete()
            db.commit()
        finally:
            db.close()


def test_all_india_josaa_nirf_state_portals_and_pro_gating(monkeypatch):
    import uuid
    from backend.api.database import AppSessionLocal
    from backend.api.models import PaymentOrder
    from backend.api.security import issue_entitlement_token

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")

    # 1. All-India metadata & official government sources
    flt = client.get("/api/india/filters")
    assert flt.status_code == 200
    fd = flt.json()
    assert fd["stats"]["total_josaa_records"] > 60000
    assert fd["stats"]["total_josaa_institutes"] >= 125
    assert fd["stats"]["nirf_top_100_count"] == 100
    assert fd["official_sources"]["josaa_portal"] == "https://josaa.nic.in"
    assert "nirfindia.org" in fd["official_sources"]["nirf_portal"]

    # 2. Official MoE NIRF 2025 Top-100 Rankings & PDF URLs
    nirf = client.get("/api/india/nirf")
    assert nirf.status_code == 200
    nd = nirf.json()
    assert nd["total"] == 100
    assert nd["rankings"][0]["nirf_rank"] == 1
    assert "Madras" in nd["rankings"][0]["institute_name"]
    assert "nirfindia.org" in nd["rankings"][0]["pdf_url"]

    nirf_mh = client.get("/api/india/nirf?state=Maharashtra").json()
    assert any("Bombay" in r["institute_name"] for r in nirf_mh["rankings"])

    # 3. All-India State Counselling Portals Hub
    portals = client.get("/api/india/state-portals")
    assert portals.status_code == 200
    pd = portals.json()
    assert pd["total"] >= 18
    states_covered = " ".join(p["state"] for p in pd["portals"])
    for st in ("Maharashtra", "Delhi", "Karnataka", "Tamil Nadu", "West Bengal", "Telangana", "Uttar Pradesh"):
        assert st in states_covered

    # 4. All-India Map Pins across all Indian states
    imap = client.get("/api/india/map")
    assert imap.status_code == 200
    md = imap.json()
    assert md["summary"]["iit_count"] == 23
    assert md["summary"]["nit_count"] >= 31
    assert md["summary"]["total"] >= 140
    for pin in md["colleges"]:
        assert 8.0 <= pin["lat"] <= 35.5
        assert 68.0 <= pin["lng"] <= 97.5

    # 5. JEE Main Prediction (Free): enforces HS quota rule, MoE 2/3rd waiver, and Free Top-12 cap
    jm_free = client.post(
        "/api/india/predict",
        json={
            "exam": "JEE_MAIN",
            "input_mode": "percentile",
            "percentile": 98.2,
            "category": "OPEN",
            "gender": "Female-Only",
            "home_state": "Maharashtra",
            "income_bracket": "1l_to_5l",
        },
    )
    assert jm_free.status_code == 200
    jf = jm_free.json()
    assert jf["is_pro"] is False
    assert jf["summary"]["total_matches"] > 12
    assert len(jf["predictions"]) == 12
    assert jf["summary"]["locked_count"] == jf["summary"]["total_matches"] - 12
    assert len(jf["locked_teasers"]) == 3
    for lt in jf["locked_teasers"]:
        assert "institute_name" not in lt
    # HS quota seats can ONLY belong to Maharashtra institutes
    for row in jf["predictions"]:
        if row["quota"] == "HS":
            assert row["state"] == "Maharashtra"
        if row["institute_type"] == "NIT":
            assert row["four_year_tuition_saved_inr"] > 300000

    # 6. JEE Advanced Prediction (IITs + < ₹1L 100% MoE Tuition Waiver)
    ja_free = client.post(
        "/api/india/predict",
        json={
            "exam": "JEE_ADVANCED",
            "input_mode": "category_rank",
            "rank": 2500,
            "category": "OPEN",
            "gender": "Gender-Neutral",
            "home_state": "Delhi",
            "income_bracket": "below_1l",
        },
    ).json()
    assert ja_free["summary"]["total_matches"] > 10
    assert all(p["institute_type"] == "IIT" for p in ja_free["predictions"])
    assert all(p["net_annual_tuition_inr"] == 0 for p in ja_free["predictions"])
    assert all(p["four_year_tuition_saved_inr"] == 800000 for p in ja_free["predictions"])

    # 7. Pro X-Entitlement-Token unlocks full All-India predictions & 45-choice JoSAA Preference Sheet
    db = AppSessionLocal()
    pro_key = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"
    order = PaymentOrder(
        access_key=pro_key,
        full_name="All India Pro Aspirant",
        phone="9876543210",
        plan="pro",
        amount_inr=199,
        utr_number=f"INDPRO{uuid.uuid4().hex[:8].upper()}",
        status="approved",
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    ord_id = order.id
    db.close()

    try:
        pro_tok = issue_entitlement_token(pro_key, "pro")
        jm_pro = client.post(
            "/api/india/predict",
            headers={"X-Entitlement-Token": pro_tok},
            json={
                "exam": "JEE_MAIN",
                "input_mode": "percentile",
                "percentile": 98.2,
                "category": "OPEN",
                "gender": "Female-Only",
                "home_state": "Maharashtra",
                "income_bracket": "1l_to_5l",
            },
        ).json()
        assert jm_pro["is_pro"] is True
        assert jm_pro["summary"]["locked_count"] == 0
        assert len(jm_pro["predictions"]) > 12

        cl_pro = client.post(
            "/api/india/choice-list",
            headers={"X-Entitlement-Token": pro_tok},
            json={
                "exam": "JEE_MAIN",
                "input_mode": "percentile",
                "percentile": 98.2,
                "category": "OPEN",
                "home_state": "Maharashtra",
                "max_choices": 35,
            },
        ).json()
        assert cl_pro["is_pro"] is True
        assert cl_pro["locked_choices_count"] == 0
        assert len(cl_pro["choices"]) == 35
        ranks = [c["closing_rank"] for c in cl_pro["choices"]]
        assert ranks == sorted(ranks)
    finally:
        db = AppSessionLocal()
        try:
            db.query(PaymentOrder).filter(PaymentOrder.id == ord_id).delete()
            db.commit()
        finally:
            db.close()


def test_zero_trust_hardening_and_advanced_india_tools(monkeypatch):
    import hashlib
    import hmac
    import json
    import sqlite3
    import uuid
    from backend.api.all_india import _get_india_conn
    from backend.api.database import AppSessionLocal
    from backend.api.models import PaymentOrder
    from backend.api import security as sec_mod

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")

    # 1. HKDF scope-isolated signing keys block cross-scope token forgery
    user_subkey = sec_mod._derive_scope_key("user")
    admin_subkey = sec_mod._derive_scope_key("admin")
    assert user_subkey != admin_subkey

    forged_payload = sec_mod._b64url_encode(
        json.dumps({"scope": "admin", "role": "super_admin", "exp": 9999999999, "iat": 1700000000}).encode()
    )
    wrong_sig = hmac.new(user_subkey, forged_payload.encode("ascii"), hashlib.sha256).digest()
    forged_admin_tok = f"v1.{forged_payload}.{sec_mod._b64url_encode(wrong_sig)}"
    assert sec_mod.verify_admin_token(forged_admin_tok) is None

    # 2. Disallowed HTTP verbs, Null-Byte URIs, Form-POST CSRF, and Cross-Origin Mutations blocked
    assert client.delete("/api/colleges").status_code == 405
    assert client.put("/api/admin/overview").status_code == 405
    assert client.get("/api/colleges?search=abc%00def").status_code == 400

    csrf_form = client.post(
        "/api/leads",
        content="full_name=Attacker&phone=9876543210",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert csrf_form.status_code == 415

    evil_mut = client.post(
        "/api/admin/login",
        json={"pin": "992062"},
        headers={"Origin": "https://evil-phishing.example"},
    )
    assert evil_mut.status_code == 403

    # 3. Rightmost X-Forwarded-For IP extraction defeats spoofed leftmost header
    monkeypatch.setattr(sec_mod, "TRUST_PROXY", True)

    class _DummyReq:
        headers = {"x-forwarded-for": "1.1.1.1, 8.8.8.8, 203.0.113.77"}
        client = None

    assert sec_mod.get_client_ip(_DummyReq()) == "203.0.113.77"

    # 4. Read-only SQLite pragma blocks any write attempt on All-India cutoff DB
    ro_conn = _get_india_conn()
    try:
        with pytest.raises(sqlite3.OperationalError):
            ro_conn.execute("DELETE FROM nirf_rankings")
    finally:
        ro_conn.close()

    # 5. All-India Compare, R1->R6/CSAB Drop Radar, and JoSAA Choice Mistake Auditor
    flt = client.get("/api/india/filters").json()
    iits = [i for i in flt["institutes"] if i["institute_type"] == "IIT"][:2]
    nits = [i for i in flt["institutes"] if i["institute_type"] == "NIT"]
    assert len(iits) == 2 and len(nits) >= 10

    cmp_india = client.post(
        "/api/india/compare",
        json={
            "institute_codes": [iits[0]["code"], iits[1]["code"]],
            "category": "OPEN",
            "gender": "Gender-Neutral",
            "income_bracket": "1l_to_5l",
            "year": 2025,
        },
    )
    assert cmp_india.status_code == 200
    cd = cmp_india.json()
    assert len(cd["institutes"]) == 2
    assert len(cd["branches"]) >= 5

    drops_free = client.post(
        "/api/india/round-drops",
        json={
            "exam": "JEE_MAIN",
            "input_mode": "percentile",
            "percentile": 97.8,
            "category": "OPEN",
            "home_state": "Maharashtra",
        },
    )
    assert drops_free.status_code == 200
    dd = drops_free.json()
    assert dd["is_pro"] is False
    assert len(dd["round6_unlocks"]) <= 5
    assert len(dd["csab_watchlist"]) <= 4

    # Find 2 NITs with CSE in 2025 where one closes much later than the other, place easier one FIRST -> Blunder!
    pred_open = client.post(
        "/api/india/predict",
        json={
            "exam": "JEE_MAIN",
            "input_mode": "percentile",
            "percentile": 99.2,
            "category": "OPEN",
            "home_state": "Delhi",
            "branches": ["Computer Science"],
        },
    ).json()["predictions"]
    assert len(pred_open) >= 6
    top_nit = min(pred_open, key=lambda x: x["closing_rank"])
    lower_nit = max(pred_open, key=lambda x: x["closing_rank"])

    flawed_josaa = [
        {"institute_code": lower_nit["institute_code"], "branch": lower_nit["branch"]},
        {"institute_code": top_nit["institute_code"], "branch": top_nit["branch"]},
    ]
    jaud_free = client.post(
        "/api/india/audit-choices",
        json={
            "exam": "JEE_MAIN",
            "input_mode": "percentile",
            "percentile": 99.2,
            "category": "OPEN",
            "home_state": "Delhi",
            "choices": flawed_josaa,
        },
    ).json()
    assert jaud_free["is_pro"] is False
    assert jaud_free["summary"]["ordering_blunders"] >= 1
    assert jaud_free["optimized_choices"] == []

    # Verify Pro unlock on JoSAA Choice Auditor & R1->R6 Drop Radar
    db = AppSessionLocal()
    pro_key = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"
    order = PaymentOrder(
        access_key=pro_key,
        full_name="Security Pro Tester",
        phone="9876543210",
        plan="pro",
        amount_inr=199,
        utr_number=f"SECAUD{uuid.uuid4().hex[:8].upper()}",
        status="approved",
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    ord_id = order.id
    db.close()

    try:
        pro_tok = sec_mod.issue_entitlement_token(pro_key, "pro")
        jaud_pro = client.post(
            "/api/india/audit-choices",
            headers={"X-Entitlement-Token": pro_tok},
            json={
                "exam": "JEE_MAIN",
                "input_mode": "percentile",
                "percentile": 99.2,
                "category": "OPEN",
                "home_state": "Delhi",
                "choices": flawed_josaa,
            },
        ).json()
        assert jaud_pro["is_pro"] is True
        assert len(jaud_pro["optimized_choices"]) == 2
        assert (
            jaud_pro["optimized_choices"][0]["closing_rank"]
            <= jaud_pro["optimized_choices"][1]["closing_rank"]
        )
    finally:
        db = AppSessionLocal()
        try:
            db.query(PaymentOrder).filter(PaymentOrder.id == ord_id).delete()
            db.commit()
        finally:
            db.close()



def test_cross_email_pro_entitlement_isolation(monkeypatch):
    import uuid
    from backend.api.database import AppSessionLocal
    from backend.api.models import PaymentOrder, UserAccount
    from backend.api.security import issue_entitlement_token, issue_user_token

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")

    uid = uuid.uuid4().hex[:8]
    email_a = f"pro_owner_{uid}@example.com"
    email_b = f"second_mobile_{uid}@example.com"
    key_a = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"
    key_unbound = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"

    db = AppSessionLocal()
    user_a = UserAccount(
        google_sub=f"sub_a_{uid}",
        email=email_a,
        full_name="Owner Alpha",
        role="student",
        is_active=True,
        token_version=1,
    )
    user_b = UserAccount(
        google_sub=f"sub_b_{uid}",
        email=email_b,
        full_name="Second Account Beta",
        role="student",
        is_active=True,
        token_version=1,
    )
    order_a = PaymentOrder(
        access_key=key_a,
        full_name="Owner Alpha",
        phone="9876543210",
        email=email_a,
        plan="pro",
        amount_inr=199,
        utr_number=f"ISOL{uuid.uuid4().hex[:8].upper()}",
        status="approved",
    )
    order_unbound = PaymentOrder(
        access_key=key_unbound,
        full_name="Direct Key Buyer",
        phone="9123456789",
        email=None,
        plan="pro",
        amount_inr=199,
        utr_number=f"UNBD{uuid.uuid4().hex[:8].upper()}",
        status="approved",
    )
    db.add_all([user_a, user_b, order_a, order_unbound])
    db.commit()
    db.refresh(user_a)
    db.refresh(user_b)
    db.refresh(order_a)
    db.refresh(order_unbound)
    ua_id, ub_id = user_a.id, user_b.id
    oa_id, ou_id = order_a.id, order_unbound.id
    db.close()

    try:
        tok_user_a = issue_user_token(ua_id, email_a, role="student", token_version=1)
        tok_user_b = issue_user_token(ub_id, email_b, role="student", token_version=1)
        ent_tok_a = issue_entitlement_token(key_a, "pro", owner_email=email_a)
        legacy_unbound_ent_tok = issue_entitlement_token(key_unbound, "pro")

        # 1. /api/auth/me restores Pro ONLY for Email A, and returns entitlement=None for Email B
        me_a = client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {tok_user_a}"}
        ).json()
        assert me_a["entitlement"] is not None
        assert me_a["entitlement"]["plan"] == "pro"
        assert me_a["entitlement"]["owner_email"] == email_a

        me_b = client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {tok_user_b}"}
        ).json()
        assert me_b["entitlement"] is None

        # 2. Email A gets full Pro access when using its own Pro token
        opt_a = client.post(
            "/api/option-form/generate",
            headers={
                "Authorization": f"Bearer {tok_user_a}",
                "X-Entitlement-Token": ent_tok_a,
            },
            json={
                "percentile": 95.5,
                "category": "GOPENS",
                "branches": ["Computer Engineering"],
                "max_choices": 20,
            },
        ).json()
        assert opt_a["is_pro"] is True
        assert opt_a["tier"] == "pro"

        # 3. CRITICAL: Email B sending Email A's stale Pro token (or legacy unbound token) gets tier='free'!
        for leaked_tok in (ent_tok_a, legacy_unbound_ent_tok):
            opt_b = client.post(
                "/api/option-form/generate",
                headers={
                    "Authorization": f"Bearer {tok_user_b}",
                    "X-Entitlement-Token": leaked_tok,
                },
                json={
                    "percentile": 95.5,
                    "category": "GOPENS",
                    "branches": ["Computer Engineering"],
                    "max_choices": 20,
                },
            ).json()
            assert opt_b["is_pro"] is False
            assert opt_b["tier"] == "free"

            ind_b = client.post(
                "/api/india/predict",
                headers={
                    "Authorization": f"Bearer {tok_user_b}",
                    "X-Entitlement-Token": leaked_tok,
                },
                json={
                    "exam": "JEE_MAIN",
                    "input_mode": "percentile",
                    "percentile": 98.0,
                    "category": "OPEN",
                },
            ).json()
            assert ind_b["is_pro"] is False
            assert ind_b["tier"] == "free"

            vt_b = client.post(
                "/api/payments/verify-token",
                headers={"Authorization": f"Bearer {tok_user_b}"},
                json={"entitlement_token": leaked_tok},
            ).json()
            assert vt_b["valid"] is False

        # 4. Email B cannot manually redeem Email A's Access Key via /api/payments/verify
        redeem_b = client.get(
            f"/api/payments/verify?access_key={key_a}",
            headers={"Authorization": f"Bearer {tok_user_b}"},
        ).json()
        assert redeem_b["valid"] is False
        assert redeem_b["status"] == "email_mismatch"

        # 5. Claiming an unbound direct key while signed in as Email A binds it to Email A and blocks Email B
        claim_a = client.get(
            f"/api/payments/verify?access_key={key_unbound}",
            headers={"Authorization": f"Bearer {tok_user_a}"},
        ).json()
        assert claim_a["valid"] is True
        assert claim_a["owner_email"] == email_a

        steal_b = client.get(
            f"/api/payments/verify?access_key={key_unbound}",
            headers={"Authorization": f"Bearer {tok_user_b}"},
        ).json()
        assert steal_b["valid"] is False
        assert steal_b["status"] == "email_mismatch"
    finally:
        db = AppSessionLocal()
        try:
            db.query(PaymentOrder).filter(PaymentOrder.id.in_([oa_id, ou_id])).delete(
                synchronize_session=False
            )
            db.query(UserAccount).filter(UserAccount.id.in_([ua_id, ub_id])).delete(
                synchronize_session=False
            )
            db.commit()
        finally:
            db.close()


def test_prediction_accuracy_mhtcet_and_josaa(monkeypatch):
    from backend.api.all_india import (
        NTA_JEE_MAIN_UNIQUE_CANDIDATES,
        estimate_josaa_category_rank_from_crl,
    )

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")

    # 1. A 97.10%ile student (~Rank #12,300) must NEVER get 99.98%ile VJTI (#3012) or COEP (#6006) CS
    res_97 = client.post(
        "/api/predict",
        json={
            "category": "GOPENS",
            "percentile": 97.10,
            "branch": "Computer Engineering",
        },
    )
    assert res_97.status_code == 200
    preds_97 = res_97.json()["predictions"]
    codes_97 = {p["college_code"] for p in preds_97}
    assert "3012" not in codes_97
    assert "6006" not in codes_97

    # 2. Predictions are ordered Within Range -> Moderate -> Ambitious (not impossible dreams first)
    band_idx = {"Historically Within Range": 0, "Moderate": 1, "Ambitious": 2}
    observed_bands = [band_idx[p["prediction_category"]] for p in preds_97]
    assert observed_bands == sorted(observed_bands)

    # 3. Outside-University quota (GOPENO) must never match local-only Home-University (GOPENH) seats
    res_o = client.post(
        "/api/predict",
        json={
            "category": "GOPENO",
            "percentile": 94.0,
            "branch": "Computer Engineering",
        },
    ).json()
    assert "GOPENH" not in res_o["categories_considered"]
    assert all(p["basis_category"] != "GOPENH" for p in res_o["predictions"])

    # 4. Rank Curve exposes 2026 scale consistently alongside 2025/2024/2023
    rc = client.get("/api/rank-curve?percentile=95.0").json()
    assert rc["latest_year"] == 2026
    assert "2026" in rc["pool_sizes"]
    assert "rank_2026" in rc["curve"][0]
    assert "rank_2026" in rc["marks_table"][0]
    assert rc["marks_table"][0]["rank_2026"] > rc["marks_table"][0]["rank_2025"]

    # 5. All-India JEE Main unique appeared pool & piecewise NTA category rank accuracy
    assert NTA_JEE_MAIN_UNIQUE_CANDIDATES == 1_475_103
    sc_at_15k = estimate_josaa_category_rank_from_crl(15_000, "SC")
    st_at_15k = estimate_josaa_category_rank_from_crl(15_000, "ST")
    assert 420 <= sc_at_15k <= 560
    assert 140 <= st_at_15k <= 200



def test_seat_matrix_intake_branches_and_syllabus(monkeypatch):
    from backend.api.branch_catalog import get_branch_profile, match_branch_slug

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")

    # 1. /api/branches returns full catalog + statewide 2026-27 seat matrix summary
    res_b = client.get("/api/branches")
    assert res_b.status_code == 200
    bdata = res_b.json()
    assert bdata["total"] >= 15
    summary = bdata["statewide_seat_summary"]
    assert summary["total_sanctioned_intake"] > 180_000
    assert summary["total_acap_vacant_seats"] > 35_000
    assert summary["colleges_count"] >= 370

    # 2. /api/branches/{slug} returns 8-semester syllabus + top colleges with intake
    res_cse = client.get("/api/branches/computer-science-engineering")
    assert res_cse.status_code == 200
    cse = res_cse.json()
    assert len(cse["syllabus_semesters"]) == 8
    assert [s["sem"] for s in cse["syllabus_semesters"]] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert len(cse["top_maharashtra_colleges"]) >= 10
    assert any(
        (c.get("sanctioned_intake") or 0) >= 60
        for c in cse["top_maharashtra_colleges"]
    )

    # Every MHT-CET branch in /api/filters maps cleanly to a valid syllabus profile
    filters = client.get("/api/filters").json()
    for raw_b in filters["branches"]:
        slug = match_branch_slug(raw_b)
        prof = get_branch_profile(slug)
        assert prof is not None, f"Unmapped branch: {raw_b}"
        assert len(prof["syllabus_semesters"]) >= 6

    # 3. College profile (VJTI 3012 & SPIT 3215) exposes official intake, ILS, TFWS & seat matrix
    vjti = client.get("/api/colleges/3012").json()
    assert vjti["total_intake"] == 540
    assert vjti["seat_matrix"]["has_seat_matrix"] is True
    assert len(vjti["seat_matrix"]["courses"]) >= 9

    spit = client.get("/api/colleges/3215").json()
    assert spit["total_intake"] == 480
    assert spit["total_ils_seats"] == 96

    # 4. Predictor & Spot Vacancies expose sanctioned_intake and ACAP/ILS seats
    pred = client.post(
        "/api/predict",
        json={"category": "GOPENS", "percentile": 99.6, "branch": "Computer Engineering"},
    ).json()["predictions"]
    vjti_ce = next(p for p in pred if p["college_code"] == "3012")
    assert vjti_ce["sanctioned_intake"] == 60
    assert vjti_ce["branch_slug"] == "computer-science-engineering"

    spot = client.get("/api/spot-vacancies?mode=acap&city=Pune&limit=15").json()
    assert spot["total_matching_courses"] > 20
    assert all(r["acap_vacant_seats"] > 0 for r in spot["results"])

    ils = client.get("/api/spot-vacancies?mode=ils&city=Mumbai&limit=15").json()
    assert ils["total_matching_courses"] > 20
    assert all(r["ils_seats"] > 0 for r in ils["results"])


def test_ai_chatbot_full_website_knowledge(monkeypatch):
    from backend.api.database import AppSessionLocal
    from backend.api.models import AIChatUsage

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    try:
        # 1. Status & Quota endpoint reports complete indexed knowledge base
        st = client.get("/api/ai/status")
        assert st.status_code == 200
        sdata = st.json()
        assert sdata["status"] == "ready"
        kb = sdata["knowledge_base"]
        assert kb["maharashtra_colleges"] >= 390
        assert kb["maharashtra_cutoff_records"] > 190_000
        assert kb["josaa_central_institutes"] >= 120
        assert kb["nirf_2025_rankings"] == 100
        assert kb["branch_syllabi"] >= 20

        # 2. College details: package, fees, ROI, GPS location, official website, seat matrix & cutoffs
        r_coep = client.post(
            "/api/ai/chat",
            json={"message": "Tell me everything about COEP Pune fees package location and seats"},
        )
        assert r_coep.status_code == 200
        d_coep = r_coep.json()
        assert d_coep["intent"] == "college_detail"
        assert "6006" in d_coep["reply"]
        assert "10.5 LPA" in d_coep["reply"]
        assert "52.0 LPA" in d_coep["reply"]
        assert "google.com/maps" in d_coep["reply"]
        assert "coeptech.ac.in" in d_coep["reply"]
        assert len(d_coep["cards"]) == 1
        assert d_coep["cards"][0]["code"] == "6006"

        # 3. Side-by-side college comparison
        r_cmp = client.post("/api/ai/chat", json={"message": "Compare VJTI vs COEP vs SPIT"})
        assert r_cmp.status_code == 200
        d_cmp = r_cmp.json()
        assert d_cmp["intent"] == "college_compare"
        assert len(d_cmp["cards"]) == 3
        assert "13.0 LPA" in d_cmp["reply"]  # SPIT median
        assert "10.9 LPA" in d_cmp["reply"]  # VJTI median

        # 4. Single-college admission chance verdict
        r_ch = client.post(
            "/api/ai/chat",
            json={"message": "Can I get COEP CS with 99.5 percentile?"},
        )
        assert r_ch.status_code == 200
        assert r_ch.json()["intent"] == "college_chance"
        assert "99.50%ile" in r_ch.json()["reply"]

        # 5. Live MHT-CET prediction
        r_pred = client.post(
            "/api/ai/chat",
            json={"message": "What colleges can I get at 97.5 percentile OBC in Pune for Computer Engineering?"},
        )
        assert r_pred.status_code == 200
        d_pred = r_pred.json()
        assert d_pred["intent"] == "mhtcet_predict"
        assert "GOBCS" in d_pred["reply"]
        assert "Pune" in d_pred["reply"]

        # 6. All-India IIT/NIT & NIRF Top-100 lookup
        r_iit = client.post("/api/ai/chat", json={"message": "Tell me about IIT Bombay cutoffs and fees"})
        assert r_iit.status_code == 200
        d_iit = r_iit.json()
        assert d_iit["intent"] == "josaa_institute_detail"
        assert "Indian Institute of Technology Bombay" in d_iit["reply"]
        assert "#3" in d_iit["reply"]  # NIRF #3

        r_nirf = client.post("/api/ai/chat", json={"message": "Top 10 NIRF engineering colleges in India"})
        assert r_nirf.status_code == 200
        assert r_nirf.json()["intent"] == "nirf_ranking"
        assert "Indian Institute of Technology Madras" in r_nirf.json()["reply"]

        # 7. Branch & 8-semester syllabus
        r_br = client.post("/api/ai/chat", json={"message": "Show 8 semester syllabus of VLSI"})
        assert r_br.status_code == 200
        assert r_br.json()["intent"] == "branch_syllabus"
        assert "Sem 1" in r_br.json()["reply"]
        assert "Sem 8" in r_br.json()["reply"]

        # 8. Scholarships, CAP Documents, State Portals & Platform Pricing
        r_cap = client.post(
            "/api/ai/chat",
            json={"message": "Explain Girls 100% fee waiver, TFWS & CAP documents for OBC"},
        )
        assert r_cap.status_code == 200
        assert r_cap.json()["intent"] == "cap_guide"
        assert "MahaDBT" in r_cap.json()["reply"]
        assert "Non-Creamy Layer" in r_cap.json()["reply"]

        r_pr = client.post("/api/ai/chat", json={"message": "What is CAP Compass pricing and Pro Pass?"})
        assert r_pr.status_code == 200
        assert r_pr.json()["intent"] == "pricing_platform"
        assert "199" in r_pr.json()["reply"]
        assert "499" in r_pr.json()["reply"]

        # 9. Page-context pronoun resolution (viewing PICT /college/6271)
        r_ctx = client.post(
            "/api/ai/chat",
            json={
                "message": "What is its location and highest package?",
                "context": {"current_page": "/college/6271", "college_code": "6271"},
            },
        )
        assert r_ctx.status_code == 200
        assert r_ctx.json()["intent"] == "college_detail"
        assert "6271" in r_ctx.json()["reply"]
        assert "35.5 LPA" in r_ctx.json()["reply"]

        # 10. Multi-turn conversation history pronoun resolution
        r_hist = client.post(
            "/api/ai/chat",
            json={
                "message": "What is its location and fees?",
                "history": [
                    {"role": "user", "content": "Tell me about Walchand Sangli"},
                    {"role": "assistant", "content": "Walchand College of Engineering, Sangli (DTE 6007)..."},
                ],
            },
        )
        assert r_hist.status_code == 200
        assert "6007" in r_hist.json()["reply"]
        assert "Sangli" in r_hist.json()["reply"]

        # 11. Empty/HTML-only sanitized prompt rejected cleanly
        r_bad = client.post("/api/ai/chat", json={"message": "<script></script>"})
        assert r_bad.status_code == 400
    finally:
        db = AppSessionLocal()
        try:
            db.query(AIChatUsage).filter(AIChatUsage.actor_key == "ip:testclient").delete(
                synchronize_session=False
            )
            db.commit()
        finally:
            db.close()


def test_ai_chatbot_pro_vs_free_token_limits(monkeypatch):
    import secrets
    from backend.api.ai_assistant import DAILY_QUOTAS, _today_ist
    from backend.api.database import AppSessionLocal
    from backend.api.models import AIChatUsage, PaymentOrder
    from backend.api.security import issue_entitlement_token

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")
    monkeypatch.setenv("CAP_ENFORCE_AI_QUOTA", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    pro_key = f"CAP-TEST-PRO-{secrets.token_hex(4).upper()}"
    vip_key = f"CAP-TEST-VIP-{secrets.token_hex(4).upper()}"
    db = AppSessionLocal()
    pro_id = None
    vip_id = None
    try:
        # Clean any prior testclient usage row
        db.query(AIChatUsage).filter(
            AIChatUsage.actor_key.in_(["ip:testclient", f"key:{pro_key}", f"key:{vip_key}"])
        ).delete(synchronize_session=False)
        o_pro = PaymentOrder(
            access_key=pro_key,
            full_name="Pro Test Student",
            phone="9876543210",
            email=None,
            plan="pro",
            amount_inr=199,
            utr_number=f"UTRPRO{secrets.token_hex(4)}",
            status="approved",
        )
        o_vip = PaymentOrder(
            access_key=vip_key,
            full_name="VIP Test Student",
            phone="9876543211",
            email=None,
            plan="vip",
            amount_inr=499,
            utr_number=f"UTRVIP{secrets.token_hex(4)}",
            status="approved",
        )
        db.add_all([o_pro, o_vip])
        db.commit()
        pro_id = o_pro.id
        vip_id = o_vip.id
    finally:
        db.close()

    pro_tok = issue_entitlement_token(pro_key, "pro")
    vip_tok = issue_entitlement_token(vip_key, "vip")

    try:
        # 1. Free (Non-Pro) quota check
        q_free = client.get("/api/ai/quota").json()["quota"]
        assert q_free["tier"] == "free"
        assert q_free["is_pro"] is False
        assert q_free["tokens_limit"] == DAILY_QUOTAS["free"]["tokens"] == 3_000
        assert q_free["max_input_chars"] == 400
        assert q_free["tokens_limit"] < DAILY_QUOTAS["pro"]["tokens"]

        # 2. Forged entitlement token CANNOT elevate to Pro
        q_forged = client.get(
            "/api/ai/quota",
            headers={"X-Entitlement-Token": "v1.forged.signature"},
        ).json()["quota"]
        assert q_forged["tier"] == "free"
        assert q_forged["is_pro"] is False
        assert q_forged["tokens_limit"] == 3_000

        # 3. Verified Pro & VIP users receive much larger token budgets
        q_pro = client.get(
            "/api/ai/quota", headers={"X-Entitlement-Token": pro_tok}
        ).json()["quota"]
        assert q_pro["tier"] == "pro"
        assert q_pro["is_pro"] is True
        assert q_pro["tokens_limit"] == 75_000
        assert q_pro["max_input_chars"] == 1500
        assert q_pro["tokens_limit"] >= q_free["tokens_limit"] * 20

        q_vip = client.get(
            "/api/ai/quota", headers={"X-Entitlement-Token": vip_tok}
        ).json()["quota"]
        assert q_vip["tier"] == "vip"
        assert q_vip["is_pro"] is True
        assert q_vip["tokens_limit"] == 200_000

        # 4. Prompt length cap: 500 chars blocked on Free, allowed on Pro
        long_prompt = "Tell me about COEP Pune fees package location " + ("details " * 60)
        assert 450 < len(long_prompt) < 1400
        r_free_long = client.post("/api/ai/chat", json={"message": long_prompt})
        assert r_free_long.status_code == 400
        assert "400 characters" in r_free_long.json()["detail"]

        r_pro_long = client.post(
            "/api/ai/chat",
            json={"message": long_prompt},
            headers={"X-Entitlement-Token": pro_tok},
        )
        assert r_pro_long.status_code == 200
        assert r_pro_long.json()["is_pro"] is True
        assert r_pro_long.json()["quota"]["tokens_used"] > 0
        assert r_pro_long.json()["quota"]["tokens_remaining"] > 70_000

        # 5. Exhaust Free user's 3,000 daily token budget -> hard 429 with upgrade CTA
        db = AppSessionLocal()
        try:
            db.add(
                AIChatUsage(
                    actor_key="ip:testclient",
                    usage_date=_today_ist(),
                    plan_tier="free",
                    prompt_tokens=1000,
                    completion_tokens=2000,
                    tokens_used=3_000,
                    messages_count=4,
                )
            )
            db.commit()
        finally:
            db.close()

        r_blocked = client.post("/api/ai/chat", json={"message": "Tell me about VJTI"})
        assert r_blocked.status_code == 429
        bdata = r_blocked.json()
        assert bdata["code"] == "ai_token_limit_reached"
        assert bdata["is_pro"] is False
        assert bdata["upgrade_recommended"] is True
        assert bdata["quota"]["tokens_remaining"] == 0
        assert "75,000" in bdata["detail"]

        # 6. Meanwhile Pro user with 3,000+ tokens already used STILL chats freely!
        db = AppSessionLocal()
        try:
            pro_row = (
                db.query(AIChatUsage)
                .filter(AIChatUsage.actor_key == f"key:{pro_key}")
                .first()
            )
            assert pro_row is not None
            pro_row.tokens_used = 5_000
            db.commit()
        finally:
            db.close()

        r_pro_ok = client.post(
            "/api/ai/chat",
            json={"message": "Tell me about VJTI"},
            headers={"X-Entitlement-Token": pro_tok},
        )
        assert r_pro_ok.status_code == 200
        assert r_pro_ok.json()["quota"]["tokens_used"] > 5_000
        assert r_pro_ok.json()["quota"]["tokens_remaining"] > 65_000
    finally:
        db = AppSessionLocal()
        try:
            db.query(AIChatUsage).filter(
                AIChatUsage.actor_key.in_(["ip:testclient", f"key:{pro_key}", f"key:{vip_key}"])
            ).delete(synchronize_session=False)
            ids = [i for i in (pro_id, vip_id) if i is not None]
            if ids:
                db.query(PaymentOrder).filter(PaymentOrder.id.in_(ids)).delete(
                    synchronize_session=False
                )
            db.commit()
        finally:
            db.close()


def test_login_required_for_all_features(monkeypatch):
    import secrets
    from backend.api.database import AppSessionLocal
    from backend.api.models import AIChatUsage, RevokedToken, UserAccount
    from backend.api.security import is_login_required, issue_user_token

    monkeypatch.delenv("CAP_REQUIRE_LOGIN", raising=False)
    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")
    assert is_login_required() is True

    # 1. Public endpoints remain accessible without login
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/auth/config").status_code == 200

    # 2. Every feature endpoint MUST reject unauthenticated requests with 401 login_required
    protected_gets = [
        "/api/filters",
        "/api/colleges?limit=5",
        "/api/colleges/6006",
        "/api/branches",
        "/api/map/colleges",
        "/api/spot-vacancies?limit=5",
        "/api/india/filters",
        "/api/india/nirf",
        "/api/ai/status",
        "/api/ai/quota",
    ]
    for path in protected_gets:
        r = client.get(path)
        assert r.status_code == 401, f"Expected 401 for unauthenticated GET {path}, got {r.status_code}"
        assert r.json().get("code") == "login_required"

    protected_posts = [
        ("/api/predict", {"category": "GOPENS", "percentile": 98.0}),
        ("/api/compare", {"college_codes": ["6006", "3012"], "category": "GOPENS"}),
        ("/api/india/predict", {"exam": "JEE_MAIN", "input_mode": "percentile", "percentile": 98.0}),
        ("/api/pro/round-simulator", {"percentile": 97.5, "category": "GOPENS"}),
        ("/api/ai/chat", {"message": "Tell me about COEP"}),
    ]
    for path, body in protected_posts:
        r = client.post(path, json=body)
        assert r.status_code == 401, f"Expected 401 for unauthenticated POST {path}, got {r.status_code}"
        assert r.json().get("code") == "login_required"

    # 3. Forged Bearer token is strictly rejected
    r_forged = client.get(
        "/api/colleges?limit=2",
        headers={"Authorization": "Bearer v1.forged.signature"},
    )
    assert r_forged.status_code == 401
    assert r_forged.json().get("code") == "login_required"

    # 4. Real signed-in active Google user unlocks all features
    email = f"login-gate-{secrets.token_hex(4)}@example.com"
    db = AppSessionLocal()
    uid = None
    try:
        u = UserAccount(
            google_sub=f"sub-{secrets.token_hex(6)}",
            email=email,
            full_name="Verified Student",
            role="student",
            is_active=True,
            token_version=1,
        )
        db.add(u)
        db.commit()
        db.refresh(u)
        uid = u.id
    finally:
        db.close()

    user_tok = issue_user_token(uid, email, role="student", token_version=1)
    auth_hdr = {"Authorization": f"Bearer {user_tok}"}

    try:
        assert client.get("/api/filters", headers=auth_hdr).status_code == 200
        assert client.get("/api/colleges?limit=3", headers=auth_hdr).status_code == 200
        assert client.get("/api/colleges/6006", headers=auth_hdr).status_code == 200
        assert client.get("/api/branches", headers=auth_hdr).status_code == 200
        assert client.get("/api/india/nirf", headers=auth_hdr).status_code == 200
        assert client.get("/api/ai/status", headers=auth_hdr).status_code == 200
        assert (
            client.post(
                "/api/predict",
                json={"category": "GOPENS", "percentile": 98.5, "branch": "Computer Engineering"},
                headers=auth_hdr,
            ).status_code
            == 200
        )
        r_ai = client.post(
            "/api/ai/chat",
            json={"message": "Tell me about COEP Pune"},
            headers=auth_hdr,
        )
        assert r_ai.status_code == 200
        assert "6006" in r_ai.json()["reply"]

        # 5. Logout revokes token immediately -> subsequent feature calls return 401
        assert client.post("/api/auth/logout", headers=auth_hdr).status_code == 200
        assert client.get("/api/colleges?limit=2", headers=auth_hdr).status_code == 401
        assert client.post("/api/ai/chat", json={"message": "COEP"}, headers=auth_hdr).status_code == 401
    finally:
        db = AppSessionLocal()
        try:
            db.query(AIChatUsage).filter(AIChatUsage.actor_key == f"user:{email}").delete(
                synchronize_session=False
            )
            if uid is not None:
                db.query(UserAccount).filter(UserAccount.id == uid).delete(
                    synchronize_session=False
                )
            db.query(RevokedToken).filter(RevokedToken.scope == "user").delete(
                synchronize_session=False
            )
            db.commit()
        finally:
            db.close()


def test_admin_suspend_and_reactivate_sends_gmail_notification(monkeypatch):
    import json
    import secrets
    import smtplib
    from backend.api import mailer
    from backend.api.database import AppSessionLocal
    from backend.api.models import SecurityAuditLog, UserAccount
    from backend.api.security import issue_user_token

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")
    monkeypatch.delenv("BREVO_API_KEY", raising=False)
    monkeypatch.delenv("BREVO_SENDER_EMAIL", raising=False)
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.delenv("RESEND_FROM_EMAIL", raising=False)
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)

    tag = secrets.token_hex(4)
    super_email = f"super.owner.{tag}@gmail.com"
    student_email = f"student.target.{tag}@gmail.com"

    db = AppSessionLocal()
    sup_id = None
    stu_id = None
    try:
        sup = UserAccount(
            google_sub=f"sub-sup-mail-{tag}",
            email=super_email,
            full_name="Platform Super Admin",
            role="super_admin",
            is_active=True,
            token_version=1,
        )
        stu = UserAccount(
            google_sub=f"sub-stu-mail-{tag}",
            email=student_email,
            full_name="Rohan Deshmukh",
            role="student",
            is_active=True,
            token_version=1,
        )
        db.add_all([sup, stu])
        db.commit()
        db.refresh(sup)
        db.refresh(stu)
        sup_id = sup.id
        stu_id = stu.id
    finally:
        db.close()

    sup_tok = issue_user_token(sup_id, super_email, role="super_admin", token_version=1)
    hdrs = {"Authorization": f"Bearer {sup_tok}"}

    sent_smtp_messages = []

    class _FakeSMTPSSL:
        def __init__(self, host, port, timeout=10, context=None):
            self.host = host
            self.port = port
            self.logged_in = None

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def login(self, user, password):
            self.logged_in = (user, password)

        def send_message(self, msg):
            sent_smtp_messages.append((self.host, self.port, self.logged_in, msg))

    try:
        # 1. Gmail SMTP auto-send on account suspension
        fake_app_pw = "abcd efgh ijkl mnop"
        monkeypatch.setenv("GMAIL_SENDER_EMAIL", "capcompass.alerts@gmail.com")
        monkeypatch.setenv("GMAIL_APP_PASSWORD", fake_app_pw)
        monkeypatch.setattr(smtplib, "SMTP_SSL", _FakeSMTPSSL)

        ov = client.get("/api/admin/overview", headers=hdrs)
        assert ov.status_code == 200
        assert ov.json()["email_notifications"]["configured"] is True
        assert ov.json()["email_notifications"]["provider"] == "gmail_smtp"

        res_susp = client.post(
            f"/api/admin/users/{stu_id}/role",
            headers=hdrs,
            json={
                "role": "student",
                "is_active": False,
                "reason": "Sharing Pro Pass access key across multiple accounts",
            },
        )
        assert res_susp.status_code == 200
        sdata = res_susp.json()
        assert sdata["is_active"] is False
        assert sdata["email_notification"] is not None
        assert sdata["email_notification"]["sent"] is True
        assert sdata["email_notification"]["provider"] == "gmail_smtp"
        assert sdata["email_notification"]["recipient"] == student_email
        assert "abcd" not in json.dumps(sdata)

        assert len(sent_smtp_messages) == 1
        host, port, creds, msg = sent_smtp_messages[0]
        assert host == "smtp.gmail.com" and port == 465
        assert creds == ("capcompass.alerts@gmail.com", "abcdefghijklmnop")
        assert msg["To"] == student_email
        assert msg["Subject"] == "CAP Compass — Your Account Has Been Suspended"
        body_dump = msg.as_string()
        assert "wa.me" not in body_dump
        assert "Rohan Deshmukh" in body_dump
        assert "Sharing Pro Pass access key across multiple accounts" in body_dump

        # 2. Reactivating the suspended user automatically sends a reactivation Gmail
        res_react = client.post(
            f"/api/admin/users/{stu_id}/role",
            headers=hdrs,
            json={"role": "student", "is_active": True},
        )
        assert res_react.status_code == 200
        rdata = res_react.json()
        assert rdata["is_active"] is True
        assert rdata["email_notification"]["sent"] is True
        assert len(sent_smtp_messages) == 2
        assert (
            sent_smtp_messages[1][3]["Subject"]
            == "CAP Compass — Your Account Has Been Reactivated"
        )

        # 3. Changing role without changing active status does NOT send a spurious suspension email
        res_role_only = client.post(
            f"/api/admin/users/{stu_id}/role",
            headers=hdrs,
            json={"role": "counsellor", "is_active": True},
        )
        assert res_role_only.status_code == 200
        assert res_role_only.json()["email_notification"] is None
        assert len(sent_smtp_messages) == 2

        # 4. Brevo HTTPS API path (Render Free Tier port-443 compatible)
        brevo_calls = []

        class _FakeHTTPResp:
            status = 201

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

        def _fake_urlopen(req, timeout=10):
            brevo_calls.append(
                (req.full_url, json.loads(req.data.decode("utf-8")), dict(req.header_items()))
            )
            return _FakeHTTPResp()

        monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test-key")
        monkeypatch.setenv("BREVO_SENDER_EMAIL", "capcompass.alerts@gmail.com")
        monkeypatch.setattr(mailer.urllib.request, "urlopen", _fake_urlopen)

        res_brevo = client.post(
            f"/api/admin/users/{stu_id}/role",
            headers=hdrs,
            json={"role": "student", "is_active": False, "reason": "Policy violation"},
        )
        assert res_brevo.status_code == 200
        assert res_brevo.json()["email_notification"]["sent"] is True
        assert res_brevo.json()["email_notification"]["provider"] == "brevo_api"
        assert len(brevo_calls) == 1
        assert brevo_calls[0][0] == "https://api.brevo.com/v3/smtp/email"
        assert brevo_calls[0][1]["to"][0]["email"] == student_email

        # 5. Unconfigured fallback + XSS scrubbing: suspension still succeeds & returns 1-click Gmail Web URL
        monkeypatch.delenv("BREVO_API_KEY", raising=False)
        monkeypatch.delenv("BREVO_SENDER_EMAIL", raising=False)
        monkeypatch.delenv("GMAIL_SENDER_EMAIL", raising=False)
        monkeypatch.delenv("GMAIL_APP_PASSWORD", raising=False)

        # Reactivate first without email
        client.post(
            f"/api/admin/users/{stu_id}/role",
            headers=hdrs,
            json={"role": "student", "is_active": True, "send_email": False},
        )
        res_unconf = client.post(
            f"/api/admin/users/{stu_id}/role",
            headers=hdrs,
            json={
                "role": "student",
                "is_active": False,
                "reason": "<script>alert(1)</script>Repeated abuse",
            },
        )
        assert res_unconf.status_code == 200
        udata = res_unconf.json()
        assert udata["is_active"] is False
        assert udata["email_notification"]["sent"] is False
        assert udata["email_notification"]["provider"] == "unconfigured"
        assert "https://mail.google.com/mail/?view=cm&fs=1" in udata["email_notification"]["gmail_compose_url"]
        assert "<script>" not in udata["email_notification"]["gmail_compose_url"].lower()
    finally:
        db = AppSessionLocal()
        try:
            db.query(SecurityAuditLog).filter(
                SecurityAuditLog.target_resource == student_email
            ).delete(synchronize_session=False)
            ids = [i for i in (sup_id, stu_id) if i is not None]
            if ids:
                db.query(UserAccount).filter(UserAccount.id.in_(ids)).delete(
                    synchronize_session=False
                )
            db.commit()
        finally:
            db.close()


def test_pro_strategy_command_center_usp_engines(monkeypatch):
    import uuid
    from backend.api.database import AppSessionLocal
    from backend.api.models import PaymentOrder, UserAccount
    from backend.api.security import issue_entitlement_token, issue_user_token

    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")

    uid = uuid.uuid4().hex[:8]
    email_a = f"pro_usp_a_{uid}@gmail.com"
    email_b = f"free_usp_b_{uid}@gmail.com"
    email_vip = f"vip_usp_{uid}@gmail.com"
    pro_key = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"
    vip_key = f"CAP-VIP-{uuid.uuid4().hex[:12].upper()}"

    db = AppSessionLocal()
    ua_id = ub_id = uv_id = oa_id = ov_id = None
    try:
        ua = UserAccount(
            google_sub=f"sub_usp_a_{uid}",
            email=email_a,
            full_name="Pro Student Alpha",
            role="student",
            is_active=True,
            token_version=1,
        )
        ub = UserAccount(
            google_sub=f"sub_usp_b_{uid}",
            email=email_b,
            full_name="Free Student Beta",
            role="student",
            is_active=True,
            token_version=1,
        )
        uv = UserAccount(
            google_sub=f"sub_usp_v_{uid}",
            email=email_vip,
            full_name="VIP Student Gamma",
            role="student",
            is_active=True,
            token_version=1,
        )
        oa = PaymentOrder(
            access_key=pro_key,
            full_name="Pro Student Alpha",
            phone="9876543210",
            email=email_a,
            plan="pro",
            amount_inr=199,
            utr_number=f"USPPRO{uid.upper()}",
            status="approved",
        )
        ov = PaymentOrder(
            access_key=vip_key,
            full_name="VIP Student Gamma",
            phone="9876543211",
            email=email_vip,
            plan="vip",
            amount_inr=499,
            utr_number=f"USPVIP{uid.upper()}",
            status="approved",
        )
        db.add_all([ua, ub, uv, oa, ov])
        db.commit()
        for obj in (ua, ub, uv, oa, ov):
            db.refresh(obj)
        ua_id, ub_id, uv_id = ua.id, ub.id, uv.id
        oa_id, ov_id = oa.id, ov.id
    finally:
        db.close()

    tok_a = issue_user_token(ua_id, email_a, role="student", token_version=1)
    tok_b = issue_user_token(ub_id, email_b, role="student", token_version=1)
    tok_v = issue_user_token(uv_id, email_vip, role="student", token_version=1)
    ent_pro = issue_entitlement_token(pro_key, "pro", owner_email=email_a)
    ent_vip = issue_entitlement_token(vip_key, "vip", owner_email=email_vip)

    hdr_free = {"Authorization": f"Bearer {tok_b}"}
    hdr_forged = {
        "Authorization": f"Bearer {tok_b}",
        "X-Entitlement-Token": "v1.forged.signature",
    }
    hdr_stolen = {
        "Authorization": f"Bearer {tok_b}",
        "X-Entitlement-Token": ent_pro,
    }
    hdr_pro = {
        "Authorization": f"Bearer {tok_a}",
        "X-Entitlement-Token": ent_pro,
    }
    hdr_vip = {
        "Authorization": f"Bearer {tok_v}",
        "X-Entitlement-Token": ent_vip,
    }

    try:
        # 1. Round Simulator & Freeze-vs-Float Advisor
        sim_payload = {
            "percentile": 97.6,
            "category": "GOPENS",
            "gender": "male",
            "income_below_8l": True,
            "current_allotted_college_code": "6175",
            "current_round": 1,
        }
        r_sim_free = client.post("/api/pro/round-simulator", headers=hdr_free, json=sim_payload)
        assert r_sim_free.status_code == 200
        sf = r_sim_free.json()
        assert sf["is_pro"] is False
        assert len(sf["round_trajectory"]) == 4
        assert sf["round_trajectory"][0]["locked"] is False
        assert all(sf["round_trajectory"][i]["locked"] is True for i in (1, 2, 3))
        assert "college_code" not in sf["round_trajectory"][1]
        assert len(sf["freeze_float_advisor"]["safe_betterment_option_list"]) <= 2

        # Forged & Cross-Email Stolen Pro token stay strictly Free
        assert client.post("/api/pro/round-simulator", headers=hdr_forged, json=sim_payload).json()["is_pro"] is False
        assert client.post("/api/pro/round-simulator", headers=hdr_stolen, json=sim_payload).json()["is_pro"] is False

        r_sim_pro = client.post("/api/pro/round-simulator", headers=hdr_pro, json=sim_payload)
        assert r_sim_pro.status_code == 200
        sp = r_sim_pro.json()
        assert sp["is_pro"] is True
        assert all(step["locked"] is False and "college_code" in step for step in sp["round_trajectory"])
        ff = sp["freeze_float_advisor"]
        assert ff["custom_anchor_matched"] is True
        assert ff["verdict"] in ("FLOAT_STRONGLY_RECOMMENDED", "FLOAT_CALCULATED_SHOT", "FREEZE_RECOMMENDED")
        anchor_r1 = ff["anchor_seat"]["r1_percentile"]
        for opt in ff["safe_betterment_option_list"]:
            assert opt["prob_r1"] <= opt["prob_r2"] <= opt["prob_r3"] <= opt["prob_r4"]
            assert opt["r1_percentile"] >= anchor_r1 or opt["is_tfws"] is True

        # 2. ACAP Spot & 20% ILS Sniper + Scholarship Break-Even
        snipe_payload = {
            "percentile": 98.1,
            "category": "GOBCS",
            "gender": "male",
            "income_below_8l": True,
            "mode": "both",
        }
        r_snipe_free = client.post("/api/pro/acap-ils-sniper", headers=hdr_free, json=snipe_payload)
        assert r_snipe_free.status_code == 200
        snf = r_snipe_free.json()
        assert snf["is_pro"] is False
        assert snf["best_cap_anchor"]["four_year_net_fee_inr"] > 0
        assert len(snf["targets"]) <= 2
        for lt in snf["locked_teasers"]:
            assert "college_name" not in lt and "college_code" not in lt and "choice_code" not in lt

        r_snipe_pro = client.post("/api/pro/acap-ils-sniper", headers=hdr_pro, json=snipe_payload)
        assert r_snipe_pro.status_code == 200
        snp = r_snipe_pro.json()
        assert snp["is_pro"] is True
        assert snp["summary"]["locked_count"] == 0
        assert len(snp["targets"]) > 2
        for tgt in snp["targets"]:
            assert tgt["acap_vacant_seats"] > 0 or tgt["ils_seats"] > 0

        # 3. Dual-Board JoSAA vs CAP 5-Year Wealth Matrix & Strategy Dossier
        mat_payload = {
            "mhtcet_percentile": 98.4,
            "jee_main_percentile": 97.6,
            "mhtcet_category": "GOPENS",
            "josaa_category": "OPEN",
            "gender": "male",
            "home_state": "Maharashtra",
            "home_city": "Pune",
            "family_income_lakhs": 4.2,
            "preferred_branch_group": "cs_it_ai",
        }
        r_mat_free = client.post("/api/pro/cross-counselling-matrix", headers=hdr_free, json=mat_payload)
        assert r_mat_free.status_code == 200
        mf = r_mat_free.json()
        assert mf["is_pro"] is False
        assert mf["dossier_unlocked"] is False
        assert mf["vip_mentor_dispatch_unlocked"] is False
        assert len(mf["contenders"]) <= 2

        r_mat_pro = client.post("/api/pro/cross-counselling-matrix", headers=hdr_pro, json=mat_payload)
        assert r_mat_pro.status_code == 200
        mp = r_mat_pro.json()
        assert mp["is_pro"] is True
        assert mp["dossier_unlocked"] is True
        assert mp["vip_mentor_dispatch_unlocked"] is False
        tracks_present = {c["track"] for c in mp["contenders"]}
        assert "JOSAA_CENTRAL" in tracks_present
        assert "MHT_CET_CAP" in tracks_present
        pune_day = [c for c in mp["contenders"] if c["city"].lower() == "pune"]
        outstation = [c for c in mp["contenders"] if c["city"].lower() != "pune"]
        if pune_day and outstation:
            assert pune_day[0]["four_year_living_inr"] < outstation[0]["four_year_living_inr"]

        # VIP unlocks 1-click Mentor WhatsApp Dossier Dispatch
        r_mat_vip = client.post("/api/pro/cross-counselling-matrix", headers=hdr_vip, json=mat_payload)
        assert r_mat_vip.status_code == 200
        mv = r_mat_vip.json()
        assert mv["tier"] == "vip"
        assert mv["dossier_unlocked"] is True
        assert mv["vip_mentor_dispatch_unlocked"] is True
    finally:
        db = AppSessionLocal()
        try:
            p_ids = [i for i in (oa_id, ov_id) if i is not None]
            if p_ids:
                db.query(PaymentOrder).filter(PaymentOrder.id.in_(p_ids)).delete(
                    synchronize_session=False
                )
            u_ids = [i for i in (ua_id, ub_id, uv_id) if i is not None]
            if u_ids:
                db.query(UserAccount).filter(UserAccount.id.in_(u_ids)).delete(
                    synchronize_session=False
                )
            db.commit()
        finally:
            db.close()


def test_ai_enhanced_accuracy_data_and_caching(monkeypatch):
    from backend.api.ai_assistant import _BUNDLE_CACHE
    from backend.api.database import AppSessionLocal
    from backend.api.models import AIChatUsage

    monkeypatch.setenv("CAP_REQUIRE_LOGIN", "0")
    monkeypatch.setenv("CAP_DISABLE_RATE_LIMIT", "1")
    monkeypatch.setenv("CAP_ENFORCE_AI_QUOTA", "0")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    try:
        # 1. Expanded KB telemetry (recruiters + 2026-27 statewide seats & ACAP totals)
        st = client.get("/api/ai/status")
        assert st.status_code == 200
        kb = st.json()["knowledge_base"]
        assert kb["verified_recruiters_indexed"] >= 30
        assert kb["seat_matrix_total_intake_2026"] >= 180_000
        assert kb["seat_matrix_total_acap_2026"] >= 35_000

        # 2. Typo-tolerant fuzzy alias recovery ("coepp", "walchnd") + grounding telemetry
        r_typo = client.post("/api/ai/chat", json={"message": "Compare coepp vs walchnd"})
        assert r_typo.status_code == 200
        td = r_typo.json()
        assert td["intent"] == "college_compare"
        assert "6006" in td["reply"] and "6007" in td["reply"]
        assert isinstance(td.get("sources"), list) and len(td["sources"]) >= 1
        assert isinstance(td.get("latency_ms"), int) and td["latency_ms"] >= 1
        assert td.get("confidence") == "verified_rag"

        # 3. PCM Marks-to-Percentile prediction ("145 marks")
        r_marks = client.post(
            "/api/ai/chat",
            json={"message": "What colleges can I get with 145 marks in MHT-CET in Pune for CS?"},
        )
        assert r_marks.status_code == 200
        assert r_marks.json()["intent"] == "mhtcet_predict"
        assert "99." in r_marks.json()["reply"] or "98." in r_marks.json()["reply"]

        # 4. Inverted Recruiter Index lookup
        r_rec = client.post(
            "/api/ai/chat",
            json={"message": "Which colleges in Pune have Goldman Sachs and PhonePe placements?"},
        )
        assert r_rec.status_code == 200
        rd = r_rec.json()
        assert rd["intent"] == "recruiter_search"
        assert "6006" in rd["reply"] or "6271" in rd["reply"]
        assert len(rd["cards"]) >= 1

        # 5. Live Freeze vs Float R1->R4 Decision Advisor
        r_ff = client.post(
            "/api/ai/chat",
            json={"message": "I got allotted 6175 at 97.6 percentile GOPENS, should I freeze or float?"},
        )
        assert r_ff.status_code == 200
        ffd = r_ff.json()
        assert ffd["intent"] == "freeze_vs_float"
        assert "Upgrade Probability" in ffd["reply"]
        assert any(l["href"] == "/pro-command" for l in ffd["links"])

        # 6. Personalized ACAP / ILS Spot Sniper + Scholarship Break-Even
        r_spot = client.post(
            "/api/ai/chat",
            json={"message": "What are my ACAP spot round chances at 98.1 percentile GOBCS in Pune?"},
        )
        assert r_spot.status_code == 200
        spd = r_spot.json()
        assert spd["intent"] == "acap_ils_sniper"
        assert "Scholarship Forfeiture Warning" in spd["reply"]

        # 7. Cross-Board JoSAA vs Maharashtra CAP comparison
        r_xb = client.post(
            "/api/ai/chat",
            json={"message": "Compare VNIT Nagpur vs COEP Pune"},
        )
        assert r_xb.status_code == 200
        xbd = r_xb.json()
        assert xbd["intent"] == "cross_board_compare"
        assert "JoSAA" in xbd["reply"] and "6006" in xbd["reply"]

        # 8. Personalized Net Payable Fee (OBC Female -> Girls 100% Tuition Waiver)
        r_net = client.post(
            "/api/ai/chat",
            json={"message": "Tell me about SPIT Mumbai fees for an OBC girl"},
        )
        assert r_net.status_code == 200
        assert r_net.json()["intent"] == "college_detail"
        assert "3215" in r_net.json()["reply"]
        assert "Girls 100% Tuition Waiver" in r_net.json()["reply"]

        # 9. Multi-turn student score & category carryover ("What about Mumbai?")
        r_mem = client.post(
            "/api/ai/chat",
            json={
                "message": "What about Mumbai?",
                "history": [
                    {
                        "role": "user",
                        "content": "What colleges can I get at 98.2 percentile GOBCS in Pune for CS?",
                    },
                    {
                        "role": "assistant",
                        "content": "Here are your Pune options for 98.20%ile GOBCS...",
                    },
                ],
            },
        )
        assert r_mem.status_code == 200
        md = r_mem.json()
        assert md["intent"] == "mhtcet_predict"
        assert "98.2" in md["reply"] and "GOBCS" in md["reply"] and "Mumbai" in md["reply"]

        # 10. Bounded LRU bundle cache populated & fast on repeat lookup
        assert len(_BUNDLE_CACHE) > 0
        r_cached = client.post("/api/ai/chat", json={"message": "Tell me about COEP Pune"})
        assert r_cached.status_code == 200
        assert r_cached.json()["latency_ms"] < 250
    finally:
        db = AppSessionLocal()
        try:
            db.query(AIChatUsage).filter(AIChatUsage.actor_key == "ip:testclient").delete(
                synchronize_session=False
            )
            db.commit()
        finally:
            db.close()


def test_audit_fixes_dedup_security_payments_and_cache_invalidation(monkeypatch):
    import uuid
    import backend.api.main as main_mod
    from backend.api.database import AppSessionLocal
    from backend.api.models import PaymentOrder, UserAccount
    from backend.api.pro_strategy import WOMENS_ONLY_COLLEGES
    from backend.api.security import issue_entitlement_token, issue_user_token

    # 1. Unified Women-Only Colleges & ...F Female Division Exclusion for Male / GOPENS
    assert WOMENS_ONLY_COLLEGES == {"3035", "4304", "6276", "6285", "6938", "16372"}
    assert "4163" not in WOMENS_ONLY_COLLEGES  # 4163 is co-ed Chandrapur

    pred_male = client.post(
        "/api/predict",
        json={"percentile": 85.0, "category": "GOPENS", "gender": "male"},
    )
    assert pred_male.status_code == 200
    preds = pred_male.json()["predictions"]
    assert len(preds) > 100
    for row in preds:
        assert row["college_code"] not in WOMENS_ONLY_COLLEGES
        assert not str(row.get("choice_code") or "").upper().endswith("F")
    assert any(row["college_code"] == "4163" for row in preds)

    # Pro Round Simulator also enforces unified women-only + ...F filter for male students
    pro_key = f"CAP-PRO-{uuid.uuid4().hex[:12].upper()}"
    db = AppSessionLocal()
    pro_seed = PaymentOrder(
        access_key=pro_key,
        full_name="Audit Pro Tester",
        phone="9876500011",
        email=f"audit_pro_{uuid.uuid4().hex[:8]}@gmail.com",
        plan="pro",
        amount_inr=199,
        utr_number=f"AUDPRO{uuid.uuid4().hex[:10].upper()}",
        status="approved",
    )
    db.add(pro_seed)
    db.commit()
    pro_seed_id = pro_seed.id
    pro_owner_email = pro_seed.email
    db.close()

    user_a_id = None
    user_b_id = None
    vip_upg_order_id = None
    try:
        pro_ent_tok = issue_entitlement_token(pro_key, "pro", owner_email=pro_owner_email)
        sim_male = client.post(
            "/api/pro/round-simulator",
            headers={"X-Entitlement-Token": pro_ent_tok},
            json={"percentile": 88.0, "category": "GOPENS", "gender": "male"},
        )
        assert sim_male.status_code == 200
        sim_rows = (
            sim_male.json().get("trajectories")
            or sim_male.json().get("courses")
            or sim_male.json().get("results")
            or []
        )
        for row in sim_rows:
            assert row["college_code"] not in WOMENS_ONLY_COLLEGES
            assert not str(row.get("choice_code") or "").upper().endswith("F")

        # 2. Renumbered Choice-Code Deduplication (3211 SIES AI&DS: 321199510 in 2024 + 321126310 in 2026)
        pred_975 = client.post(
            "/api/predict",
            json={"percentile": 97.5, "category": "GOPENS", "gender": "male"},
        ).json()["predictions"]
        sies_aids = [
            row
            for row in pred_975
            if row["college_code"] == "3211"
            and row["branch"] == "Artificial Intelligence and Data Science"
            and str(row.get("choice_code") or "").upper()[-1:].isdigit()
        ]
        assert len(sies_aids) == 1
        assert sies_aids[0]["choice_code"] == "321126310"
        assert len(sies_aids[0].get("history") or []) >= 2

        # 3. Extreme High-Rank Boundary Case (Rank 400,000 never collapses to 0.0%ile / HTTP 400)
        for ep in ("/api/what-if", "/api/betterment-radar", "/api/quota-optimizer"):
            r_hi = client.post(ep, json={"rank": 400000, "category": "GOPENS"})
            assert r_hi.status_code == 200, f"{ep} failed at rank=400000: {r_hi.text}"

        # 4. Duplicate Active-Plan Guard, Pro->VIP Upgrade & Anti-IDOR My-Orders + Resend Suspension Mail
        db = AppSessionLocal()
        user_a = UserAccount(
            google_sub=f"sub_a_{uuid.uuid4().hex[:10]}",
            email=pro_owner_email,
            full_name="Audit Pro Tester",
            role="student",
            is_active=True,
        )
        user_b_email = f"audit_other_{uuid.uuid4().hex[:8]}@gmail.com"
        user_b = UserAccount(
            google_sub=f"sub_b_{uuid.uuid4().hex[:10]}",
            email=user_b_email,
            full_name="Other Student",
            role="student",
            is_active=True,
        )
        db.add_all([user_a, user_b])
        db.commit()
        db.refresh(user_a)
        db.refresh(user_b)
        user_a_id = user_a.id
        user_b_id = user_b.id
        user_a_tv = user_a.token_version
        user_b_tv = user_b.token_version
        db.close()

        tok_a = issue_user_token(user_a_id, pro_owner_email, role="student", token_version=user_a_tv)
        tok_b = issue_user_token(user_b_id, user_b_email, role="student", token_version=user_b_tv)

        # Duplicate Pro submission for already-approved Pro user -> HTTP 409
        dup_pro = client.post(
            "/api/payments/submit",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={
                "full_name": "Audit Pro Tester",
                "phone": "9876500011",
                "email": pro_owner_email,
                "plan": "pro",
                "utr_number": f"DUPPRO{uuid.uuid4().hex[:8].upper()}",
            },
        )
        assert dup_pro.status_code == 409

        # Upgrading from Pro -> VIP is allowed (HTTP 200)
        upg_vip = client.post(
            "/api/payments/submit",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={
                "full_name": "Audit Pro Tester",
                "phone": "9876500011",
                "email": pro_owner_email,
                "plan": "vip",
                "utr_number": f"UPGVIP{uuid.uuid4().hex[:8].upper()}",
            },
        )
        assert upg_vip.status_code == 200
        vip_upg_order_id = upg_vip.json()["order_id"]

        # Anti-IDOR transaction history: User A sees their masked orders; User B sees 0 of User A's orders
        my_a = client.get(
            "/api/payments/my-orders",
            headers={"Authorization": f"Bearer {tok_a}"},
        )
        assert my_a.status_code == 200
        orders_a = my_a.json()["orders"]
        assert len(orders_a) == 2
        assert all("*" in o["utr_masked"] for o in orders_a)
        assert all("utr_number" not in o for o in orders_a)

        my_b = client.get(
            "/api/payments/my-orders",
            headers={"Authorization": f"Bearer {tok_b}"},
        )
        assert my_b.status_code == 200
        assert my_b.json()["count"] == 0

        # Suspend User A, then test 1-tap resend_notice=True on already-suspended account
        sent_calls = []

        def _fake_mailer(recipient_email, full_name=None, is_suspended=True, reason=None):
            sent_calls.append((recipient_email, is_suspended, reason))
            return {
                "attempted": True,
                "sent": True,
                "provider": "brevo_api",
                "recipient": recipient_email,
                "subject": "CAP Compass — Your Account Has Been Suspended",
                "mailto_url": "mailto:test",
                "gmail_compose_url": "https://mail.google.com/",
                "error": None,
            }

        monkeypatch.setattr(main_mod, "send_account_status_email", _fake_mailer)

        susp1 = client.post(
            f"/api/admin/users/{user_a_id}/role",
            headers={"X-Admin-Pin": "992062"},
            json={"role": "student", "is_active": False, "reason": "Audit policy check"},
        )
        assert susp1.status_code == 200
        assert len(sent_calls) == 1 and sent_calls[-1][1] is True

        # Calling again WITHOUT resend_notice does not re-email; WITH resend_notice=True DOES resend!
        susp_noop = client.post(
            f"/api/admin/users/{user_a_id}/role",
            headers={"X-Admin-Pin": "992062"},
            json={"role": "student", "is_active": False},
        )
        assert susp_noop.status_code == 200
        assert len(sent_calls) == 1

        susp_resend = client.post(
            f"/api/admin/users/{user_a_id}/role",
            headers={"X-Admin-Pin": "992062"},
            json={
                "role": "student",
                "is_active": False,
                "resend_notice": True,
                "reason": "Resent suspension notice",
            },
        )
        assert susp_resend.status_code == 200
        assert len(sent_calls) == 2 and sent_calls[-1][2] == "Resent suspension notice"

        # 5. Two-Layer Admin Middleware Defense-in-Depth in Production Runtime
        monkeypatch.setenv("CAP_ENV", "production")
        monkeypatch.setenv("CAP_REQUIRE_LOGIN", "1")
        unauth_admin = client.get("/api/admin/overview")
        assert unauth_admin.status_code == 401
        assert unauth_admin.json().get("code") == "login_required"
        monkeypatch.setenv("CAP_REQUIRE_LOGIN", "0")
        monkeypatch.delenv("CAP_ENV", raising=False)

        # 6. GZip Compression + DB-Fingerprint Cache Invalidation
        gz_resp = client.post(
            "/api/predict",
            headers={"Accept-Encoding": "gzip"},
            json={"percentile": 97.5, "category": "GOPENS"},
        )
        assert gz_resp.status_code == 200
        assert gz_resp.headers.get("content-encoding") == "gzip"

        # Verify DB fingerprint change automatically invalidates _FILTERS_CACHE & _PRED_POOL_CACHE
        _ = client.get("/api/filters")
        orig_fp = main_mod._FILTERS_CACHE["fp"]
        assert orig_fp is not None
        monkeypatch.setattr(main_mod, "get_cutoff_db_fingerprint", lambda: ("synthetic-new-db-fp", 999999))
        _ = client.get("/api/filters")
        assert main_mod._FILTERS_CACHE["fp"] == ("synthetic-new-db-fp", 999999)
    finally:
        db = AppSessionLocal()
        try:
            for oid in (pro_seed_id, vip_upg_order_id):
                if oid:
                    db.query(PaymentOrder).filter(PaymentOrder.id == oid).delete()
            for uid in (user_a_id, user_b_id):
                if uid:
                    db.query(UserAccount).filter(UserAccount.id == uid).delete()
            db.commit()
        finally:
            db.close()




