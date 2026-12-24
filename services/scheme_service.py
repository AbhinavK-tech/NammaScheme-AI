"""
scheme_service.py
-----------------
Manages the SQLite government scheme database (auto-created and seeded from
data/schemes.json), multilingual search, and transparent eligibility comparison.

IMPORTANT: This service NEVER claims guaranteed or confirmed eligibility.
"""

import json
import os
import re
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "schemes.json"
DEFAULT_DB_PATH = BASE_DIR / "data" / "nammascheme.db"

AGE_RANGE_BOUNDS = {
    "under_10": (0, 9),
    "10_17": (10, 17),
    "18_25": (18, 25),
    "26_40": (26, 40),
    "41_60": (41, 60),
    "above_60": (61, 100),
}

INCOME_RANGE_MAX = {
    "below_100k": 100000,
    "100k_250k": 250000,
    "250k_500k": 500000,
    "above_500k": 1000000,
}

INDIAN_STATES = [
    "Tamil Nadu",
    "Andhra Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Delhi",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Telangana",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
    "Other State / UT",
]

OCCUPATION_OPTIONS = [
    ("student", {"en": "Student", "ta": "மாணவர் / மாணவி", "hi": "छात्र / छात्रा", "te": "విద్యార్థి / విద్యార్థిని"}),
    ("farmer", {"en": "Farmer", "ta": "விவசாயி", "hi": "किसान", "te": "రైతు"}),
    ("homemaker", {"en": "Homemaker", "ta": "இல்லத்தரசி", "hi": "गृहिणी", "te": "గృహిణి"}),
    ("daily_wage", {"en": "Daily Wage / Rural Worker", "ta": "கூலி / கிராமப்புற தொழிலாளி", "hi": "दैनिक मजदूर / ग्रामीण श्रमिक", "te": "రోజువారీ కూలీ / గ్రామీణ కార్మికుడు"}),
    ("artisan", {"en": "Artisan / Craftsperson", "ta": "கைவினைஞர்", "hi": "कारीगर / शिल्पकार", "te": "కళాకారుడు / వృత్తి నిపుణుడు"}),
    ("self_employed", {"en": "Small Business / Self-Employed", "ta": "சிறு தொழில் / சுயதொழில்", "hi": "लघु व्यापार / स्वरोजगार", "te": "చిన్న వ్యాపారం / స్వయం ఉపాధి"}),
    ("unemployed", {"en": "Looking for Work", "ta": "வேலை தேடுபவர்", "hi": "रोजगार की तलाश में", "te": "ఉద్యోగం కోసం చూస్తున్నవారు"}),
    ("other", {"en": "Other", "ta": "மற்றவை", "hi": "अन्य", "te": "ఇతరులు"}),
]

CATEGORY_LIST = ["all", "farmers", "students", "women", "health", "housing", "business", "employment"]


def _get_db_path(db_path: str | Path | None = None) -> Path:
    return Path(db_path or os.environ.get("NAMMASCHEME_DB_PATH") or DEFAULT_DB_PATH)


def init_db(db_path: str | Path | None = None, force_reseed: bool = False) -> Path:
    """Create the SQLite table if missing and load verified records from schemes.json."""
    path = _get_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    json_newer = (
        DATA_FILE.exists()
        and path.exists()
        and DATA_FILE.stat().st_mtime > path.stat().st_mtime
    )

    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schemes (
                scheme_id TEXT PRIMARY KEY,
                scheme_name TEXT NOT NULL,
                localized_names_json TEXT NOT NULL,
                department TEXT NOT NULL,
                state TEXT NOT NULL,
                category TEXT NOT NULL,
                target_beneficiaries TEXT NOT NULL,
                keywords_json TEXT NOT NULL,
                eligibility_json TEXT NOT NULL,
                benefits TEXT NOT NULL,
                benefits_localized_json TEXT NOT NULL,
                required_documents_json TEXT NOT NULL,
                additional_documents_json TEXT NOT NULL,
                application_process_json TEXT NOT NULL,
                application_url TEXT NOT NULL,
                source_url TEXT NOT NULL,
                verified_date TEXT NOT NULL,
                is_demo_sample INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        existing_count = conn.execute("SELECT COUNT(*) FROM schemes").fetchone()[0]
        if existing_count == 0 or force_reseed or json_newer:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                records = json.load(f)
            conn.execute("DELETE FROM schemes")
            for item in records:
                conn.execute(
                    """
                    INSERT INTO schemes (
                        scheme_id, scheme_name, localized_names_json, department, state,
                        category, target_beneficiaries, keywords_json, eligibility_json,
                        benefits, benefits_localized_json, required_documents_json,
                        additional_documents_json, application_process_json,
                        application_url, source_url, verified_date, is_demo_sample
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["scheme_id"],
                        item["scheme_name"],
                        json.dumps(item.get("localized_names", {}), ensure_ascii=False),
                        item["department"],
                        item["state"],
                        item["category"],
                        item["target_beneficiaries"],
                        json.dumps(item.get("keywords", []), ensure_ascii=False),
                        json.dumps(item.get("eligibility", {}), ensure_ascii=False),
                        item["benefits"],
                        json.dumps(item.get("benefits_localized", {}), ensure_ascii=False),
                        json.dumps(item.get("required_documents", []), ensure_ascii=False),
                        json.dumps(item.get("additional_documents", []), ensure_ascii=False),
                        json.dumps(item.get("application_process", []), ensure_ascii=False),
                        item["application_url"],
                        item["source_url"],
                        item["verified_date"],
                        1 if item.get("is_demo_sample") else 0,
                    ),
                )
        conn.commit()
    return path


def _row_to_scheme(row: sqlite3.Row) -> dict:
    return {
        "scheme_id": row["scheme_id"],
        "scheme_name": row["scheme_name"],
        "localized_names": json.loads(row["localized_names_json"]),
        "department": row["department"],
        "state": row["state"],
        "category": row["category"],
        "target_beneficiaries": row["target_beneficiaries"],
        "keywords": json.loads(row["keywords_json"]),
        "eligibility": json.loads(row["eligibility_json"]),
        "benefits": row["benefits"],
        "benefits_localized": json.loads(row["benefits_localized_json"]),
        "required_documents": json.loads(row["required_documents_json"]),
        "additional_documents": json.loads(row["additional_documents_json"]),
        "application_process": json.loads(row["application_process_json"]),
        "application_url": row["application_url"],
        "source_url": row["source_url"],
        "verified_date": row["verified_date"],
        "is_demo_sample": bool(row["is_demo_sample"]),
    }


def localize_scheme(scheme: dict, lang: str = "en") -> dict:
    """Attach display_name and display_benefits matching the user's selected language."""
    copy = dict(scheme)
    copy["display_name"] = scheme.get("localized_names", {}).get(lang) or scheme["scheme_name"]
    copy["display_benefits"] = scheme.get("benefits_localized", {}).get(lang) or scheme["benefits"]
    return copy


def get_all_schemes(
    category: str | None = None,
    state: str | None = None,
    query: str | None = None,
    lang: str = "en",
    db_path: str | Path | None = None,
) -> list[dict]:
    """Retrieve schemes from SQLite with optional category, state, and multilingual keyword filtering."""
    path = init_db(db_path)
    with sqlite3.connect(path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM schemes ORDER BY scheme_name ASC").fetchall()

    schemes = [localize_scheme(_row_to_scheme(r), lang) for r in rows]

    if category and category.lower() != "all":
        cat_clean = category.strip().lower()
        schemes = [s for s in schemes if s["category"].lower() == cat_clean]

    if state and state.strip() and state.lower() != "all":
        st_clean = state.strip().lower()
        schemes = [
            s for s in schemes
            if s["state"].lower() == "all india" or st_clean in s["state"].lower()
        ]

    if query and query.strip():
        q_clean = query.strip().lower()
        tokens = [t for t in re.split(r"[\s,?.!]+", q_clean) if len(t) >= 2]
        scored = []
        for s in schemes:
            haystack = " ".join(
                [
                    s["scheme_name"],
                    " ".join(s.get("localized_names", {}).values()),
                    s["department"],
                    s["state"],
                    s["category"],
                    s["target_beneficiaries"],
                    s["benefits"],
                    s["eligibility"].get("summary", ""),
                    " ".join(s.get("keywords", [])),
                ]
            ).lower()
            score = 0
            if q_clean in haystack:
                score += 6
            for tok in tokens:
                if tok in haystack:
                    score += 2
                elif tok in " ".join(s.get("keywords", [])).lower():
                    score += 3
            if score > 0:
                scored.append((score, s))
        scored.sort(key=lambda pair: (-pair[0], pair[1]["scheme_name"]))
        schemes = [s for _, s in scored]

    return schemes


def get_scheme_by_id(scheme_id: str, lang: str = "en", db_path: str | Path | None = None) -> dict | None:
    path = init_db(db_path)
    with sqlite3.connect(path) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM schemes WHERE scheme_id = ?", (scheme_id.strip(),)).fetchone()
    return localize_scheme(_row_to_scheme(row), lang) if row else None


def evaluate_eligibility(scheme: dict, profile: dict) -> dict:
    """
    Compare a user's questionnaire answers against verified criteria.
    Always labels results honestly as potential_match, more_info_needed, or unlikely_match.
    """
    elig = scheme.get("eligibility", {})
    matched_reasons = []
    pending_checks = list(elig.get("extra_conditions", []))
    mismatch_reasons = []
    score = 0

    # 1. State check
    user_state = (profile.get("state") or "").strip()
    scheme_states = [st.lower() for st in elig.get("states", ["All India"])]
    if "all india" in scheme_states:
        matched_reasons.append("Available across India")
        score += 2
    elif user_state:
        if user_state.lower() in scheme_states:
            matched_reasons.append(f"State matches ({user_state})")
            score += 4
        else:
            mismatch_reasons.append(f"Scheme is currently for {', '.join(elig.get('states', []))}")
            score -= 6
    else:
        pending_checks.insert(0, f"Confirm residence in {', '.join(elig.get('states', []))}")

    # 2. Age check
    age_val = profile.get("age")
    age_range = profile.get("age_range") or ""
    min_age = elig.get("min_age")
    max_age = elig.get("max_age")
    user_bounds = None
    if isinstance(age_val, int):
        user_bounds = (age_val, age_val)
    elif age_range in AGE_RANGE_BOUNDS:
        user_bounds = AGE_RANGE_BOUNDS[age_range]

    if user_bounds and (min_age is not None or max_age is not None):
        low, high = user_bounds
        if min_age is not None and high < min_age:
            mismatch_reasons.append(f"Minimum age is {min_age}")
            score -= 5
        elif max_age is not None and low > max_age:
            mismatch_reasons.append(f"Maximum age criterion is {max_age} (note: parents can apply for a girl child under 10)")
            score -= 4
        else:
            matched_reasons.append("Age range appears compatible")
            score += 2

    # 3. Gender check
    req_gender = (elig.get("gender") or "any").lower()
    user_gender = (profile.get("gender") or "").strip().lower()
    if req_gender != "any":
        if user_gender == req_gender:
            matched_reasons.append(f"Intended for {req_gender} beneficiaries")
            score += 3
        elif user_gender and user_gender not in ("any", "prefer_not"):
            mismatch_reasons.append(f"Primarily intended for {req_gender} applicants")
            score -= 5
        else:
            pending_checks.insert(0, f"Applies to {req_gender} applicants (or parent/guardian for girl child)")

    # 4. Occupation check
    allowed_occ = [o.lower() for o in elig.get("occupations", ["any"])]
    user_occ = (profile.get("occupation") or "").strip().lower()
    if "any" in allowed_occ:
        score += 1
    elif user_occ:
        if user_occ in allowed_occ or (user_occ == "daily_wage" and "rural_worker" in allowed_occ):
            matched_reasons.append(f"Matches your role ({user_occ.replace('_', ' ')})")
            score += 4
        else:
            mismatch_reasons.append("Targeted mainly at: " + ", ".join(o.replace("_", " ") for o in allowed_occ))
            score -= 3

    # 5. Income check
    max_income = elig.get("max_income")
    income_range = (profile.get("income_range") or "").strip()
    if max_income is not None:
        if income_range in INCOME_RANGE_MAX:
            est_income = INCOME_RANGE_MAX[income_range]
            if est_income <= max_income:
                matched_reasons.append(f"Income range appears within ₹{max_income:,}/year limit")
                score += 3
            elif income_range == "250k_500k" and max_income == 250000:
                pending_checks.insert(0, f"Verify exact annual income against ₹{max_income:,} ceiling")
            else:
                mismatch_reasons.append(f"Annual family income limit is generally up to ₹{max_income:,}")
                score -= 4
        else:
            pending_checks.insert(0, f"Income limit generally applies (check ₹{max_income:,}/year rule)")

    # 6. Rural hint for PMAY-G / MGNREGA
    is_rural = (profile.get("is_rural") or "").lower()
    if scheme["scheme_id"] in ("pmay-gramin", "mgnrega") and is_rural == "yes":
        matched_reasons.append("Rural residence matches scheme focus")
        score += 2
    elif scheme["scheme_id"] in ("pmay-gramin", "mgnrega") and is_rural == "no":
        mismatch_reasons.append("Scheme is for rural households only")
        score -= 5

    # Determine honest status (NEVER "confirmed" or "guaranteed")
    if mismatch_reasons:
    status = "unlikely_match"

    elif pending_checks:
        status = "more_info_needed"
    
    elif score >= 5 and len(matched_reasons) >= 2:
        status = "potential_match"
    
    else:
        status = "more_info_needed"

    return {
        "scheme": scheme,
        "status": status,
        "score": score,
        "matched_reasons": matched_reasons,
        "pending_checks": pending_checks[:3],
        "mismatch_reasons": mismatch_reasons,
    }


def match_schemes_for_profile(
    profile: dict,
    lang: str = "en",
    include_unlikely: bool = False,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Evaluate all schemes against user profile and sort best potential matches first."""
    all_schemes = get_all_schemes(lang=lang, db_path=db_path)
    results = [evaluate_eligibility(s, profile) for s in all_schemes]
    if not include_unlikely:
        results = [r for r in results if r["status"] != "unlikely_match"]

    status_rank = {"potential_match": 0, "more_info_needed": 1, "unlikely_match": 2}
    results.sort(key=lambda r: (status_rank[r["status"]], -r["score"], r["scheme"]["scheme_name"]))
    return results
