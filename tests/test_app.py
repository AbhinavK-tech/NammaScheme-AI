"""
tests/test_app.py
-----------------
Automated smoke & logic tests for NammaScheme AI.
Run with: pytest -v
"""

import os
import sys
from pathlib import Path

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest
from app import app
from services.language_service import (
    check_sensitive_data,
    detect_language,
    extract_intent_and_profile,
)
from services.scheme_service import get_all_schemes, init_db, match_schemes_for_profile


@pytest.fixture()
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test_nammascheme.db"
    monkeypatch.setenv("NAMMASCHEME_DB_PATH", str(test_db))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    init_db(test_db, force_reseed=True)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"


def test_all_five_screens_render(client):
    for url in ("/", "/chat", "/eligibility", "/results", "/scheme/pm-kisan"):
        res = client.get(url)
        assert res.status_code == 200, f"Failed for {url}"

    # Multilingual switch renders Tamil and Hindi text cleanly
    ta_res = client.get("/?lang=ta")
    assert ta_res.status_code == 200
    assert "நம்மஸ்கீம் AI" in ta_res.get_data(as_text=True)

    hi_res = client.get("/?lang=hi")
    assert hi_res.status_code == 200
    assert "नम्मास्कीम AI" in hi_res.get_data(as_text=True)

    te_res = client.get("/?lang=te")
    assert te_res.status_code == 200
    te_html = te_res.get_data(as_text=True)
    assert "నమ్మాస్కీమ్ AI" in te_html
    assert "పీఎం-కిసాన్" in te_html

    te_elig = client.get("/eligibility?lang=te")
    assert te_elig.status_code == 200
    assert "విద్యార్థి / విద్యార్థిని" in te_elig.get_data(as_text=True)


def test_scheme_404_and_sw(client):
    assert client.get("/scheme/nonexistent-id").status_code == 404
    assert client.get("/api/schemes/nonexistent-id").status_code == 404
    assert client.get("/sw.js").status_code == 200
    assert client.get("/manifest.json").status_code == 200


def test_api_schemes_and_search(client):
    all_res = client.get("/api/schemes?lang=en")
    assert all_res.status_code == 200
    payload = all_res.get_json()
    assert payload["count"] == 12

    farmer_res = client.get("/api/schemes?q=farmer")
    farmer_ids = [s["scheme_id"] for s in farmer_res.get_json()["schemes"]]
    assert "pm-kisan" in farmer_ids
    assert "pmfby" in farmer_ids

    tn_res = client.get("/api/schemes?category=students&state=Tamil%20Nadu")
    tn_ids = [s["scheme_id"] for s in tn_res.get_json()["schemes"]]
    assert "tn-pudhumai-penn" in tn_ids
    assert "nsp-post-matric" in tn_ids


def test_language_and_tanglish_detection():
    assert detect_language("எனக்கு என்ன அரசு உதவித்தொகை கிடைக்கும்?")["code"] == "ta"
    assert detect_language("मुझे किसान योजना बताइए")["code"] == "hi"
    assert detect_language("రైతులకు ఏ ప్రభుత్వ పథకాలు ఉన్నాయి?")["code"] == "te"
    assert detect_language("ರೈತರಿಗೆ ಯಾವ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳಿವೆ?")["code"] == "kn"
    tanglish = detect_language("Naan student, enakku scholarship irukka?")
    assert tanglish["code"] == "ta"
    assert tanglish["mixed"] is True
    assert detect_language("What schemes are available for farmers?")["code"] == "en"


def test_telugu_and_kannada_voice_chat(client):
    res_te = client.post("/api/chat", json={"message": "రైతులకు ఏ పథకాలు ఉన్నాయి?", "lang": "en"})
    assert res_te.status_code == 200
    d_te = res_te.get_json()
    assert d_te["reply_lang"] == "te"
    assert d_te["reply_locale"] == "te-IN"
    assert any(s["scheme_id"] == "pm-kisan" for s in d_te["schemes"])

    res_kn = client.post("/api/chat", json={"message": "ರೈತರಿಗೆ ಯಾವ ಯೋಜನೆಗಳಿವೆ?", "lang": "en"})
    assert res_kn.status_code == 200
    d_kn = res_kn.get_json()
    assert d_kn["reply_lang"] == "kn"
    assert d_kn["reply_locale"] == "kn-IN"
    assert any(s["scheme_id"] == "pm-kisan" for s in d_kn["schemes"])


def test_privacy_guard_blocks_sensitive_numbers(client):
    sensitive, warning, redacted = check_sensitive_data("My Aadhaar is 1234 5678 9012", "en")
    assert sensitive is True
    assert "1234 5678 9012" not in redacted
    assert "Aadhaar" in warning

    otp_flag, _, _ = check_sensitive_data("OTP is 458912", "en")
    assert otp_flag is True

    # API must refuse to forward Aadhaar numbers and show warning
    res = client.post("/api/chat", json={"message": "My aadhaar is 1234 5678 9012 help me", "lang": "en"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["privacy_warning"] is True
    assert data["mode"] == "privacy_guard"
    assert data["schemes"] == []


def test_intent_and_missing_info_extraction():
    info = extract_intent_and_profile("Naan student, enakku scholarship irukka?")
    assert "students" in info["categories"]
    assert info["extracted_profile"]["occupation"] == "student"
    assert "state" in info["missing_info"]
    assert "income_range" in info["missing_info"]


def test_eligibility_matching_never_guarantees(client):
    res = client.post(
        "/api/eligibility",
        json={
            "lang": "en",
            "age_range": "18_25",
            "state": "Tamil Nadu",
            "occupation": "student",
            "gender": "female",
            "income_range": "below_100k",
            "is_rural": "yes",
        },
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["count"] >= 2
    assert "not guaranteed" in data["disclaimer"].lower()
    statuses = {item["status"] for item in data["results"]}
    assert "confirmed" not in statuses
    assert "guaranteed" not in statuses
    ids = [item["scheme"]["scheme_id"] for item in data["results"]]
    assert "tn-pudhumai-penn" in ids
    assert "nsp-post-matric" in ids


def test_chat_pipeline_fallback_multilingual(client):
    # Tanglish student query
    res_ta = client.post("/api/chat", json={"message": "Naan student, enakku scholarship irukka?", "lang": "en"})
    assert res_ta.status_code == 200
    d_ta = res_ta.get_json()
    assert d_ta["reply_lang"] == "ta"
    assert d_ta["mode"] == "fallback"
    assert any(s["scheme_id"] == "nsp-post-matric" for s in d_ta["schemes"])

    # Empty input validation
    bad_res = client.post("/api/chat", json={"message": "   "})
    assert bad_res.status_code == 400
