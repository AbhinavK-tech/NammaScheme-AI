"""
app.py
------
Main Flask web server for NammaScheme AI – Multilingual Government Scheme
Discovery Assistant (Hack4Hack Code Clash 2026 Round 2).

Serves:
  - 5 mobile-first screens: Home, AI Assistant, Eligibility Check, Results, Scheme Details
  - Lightweight JSON APIs for search, eligibility matching, offline caching, and grounded AI chat
  - Service Worker & PWA manifest for patchy-internet offline access
"""

import os
import time
from collections import defaultdict, deque
from flask import (
    Flask,
    jsonify,
    make_response,
    render_template,
    request,
    send_from_directory,
    session,
)
from dotenv import load_dotenv

from services.ai_service import answer_user_query
from services.language_service import (
    LANGUAGE_NAMES,
    QUICK_PROMPTS,
    SPEECH_LOCALES,
    get_ui_text,
    normalize_lang,
)
from services.scheme_service import (
    CATEGORY_LIST,
    INDIAN_STATES,
    OCCUPATION_OPTIONS,
    get_all_schemes,
    get_scheme_by_id,
    init_db,
    match_schemes_for_profile,
)

# Load optional variables from .env (never fails if .env is missing)
load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "dev-only-nammascheme-key-change-in-prod")
app.config["JSON_AS_ASCII"] = False

# Ensure SQLite DB exists and is seeded from data/schemes.json at startup
init_db()

# Lightweight in-memory rate limiter for /api/chat (20 requests / 60s per IP)
_CHAT_RATE_WINDOW = 60
_CHAT_RATE_LIMIT = 20
_chat_requests: dict[str, deque] = defaultdict(deque)


def _is_rate_limited(client_ip: str) -> bool:
    now = time.time()
    bucket = _chat_requests[client_ip]
    while bucket and now - bucket[0] > _CHAT_RATE_WINDOW:
        bucket.popleft()
    if len(bucket) >= _CHAT_RATE_LIMIT:
        return True
    bucket.append(now)
    return False


def _current_lang() -> str:
    """Resolve user language from query string (?lang=ta) or session cookie."""
    q_lang = request.args.get("lang")
    if q_lang:
        lang = normalize_lang(q_lang)
        session["lang"] = lang
        return lang
    return normalize_lang(session.get("lang", "en"))


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.context_processor
def inject_globals():
    lang = _current_lang()
    return {
        "lang": lang,
        "t": get_ui_text(lang),
        "lang_names": LANGUAGE_NAMES,
        "speech_locale": SPEECH_LOCALES[lang],
        "gemini_enabled": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
    }


# ---------------------------------------------------------------------------
# Web Screens (5 Mobile-First Pages)
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    lang = _current_lang()
    query = request.args.get("q", "").strip()[:120]
    category = request.args.get("category", "all").strip().lower()
    if category not in CATEGORY_LIST:
        category = "all"

    schemes = get_all_schemes(category=category, query=query or None, lang=lang)
    return render_template(
        "index.html",
        schemes=schemes,
        query=query,
        selected_category=category,
        categories=CATEGORY_LIST,
        quick_prompts=QUICK_PROMPTS[lang],
    )


@app.route("/chat")
def chat_page():
    lang = _current_lang()
    prefill = request.args.get("q", "").strip()[:200]
    return render_template(
        "chat.html",
        quick_prompts=QUICK_PROMPTS[lang],
        prefill=prefill,
    )


@app.route("/eligibility")
def eligibility_page():
    lang = _current_lang()
    occupations = [(code, labels[lang]) for code, labels in OCCUPATION_OPTIONS]
    saved_profile = session.get("profile", {})
    return render_template(
        "eligibility.html",
        states=INDIAN_STATES,
        occupations=occupations,
        profile=saved_profile,
    )


@app.route("/results")
def results_page():
    lang = _current_lang()
    profile = {
        "age_range": request.args.get("age_range", "").strip(),
        "state": request.args.get("state", "").strip(),
        "occupation": request.args.get("occupation", "").strip(),
        "gender": request.args.get("gender", "").strip(),
        "income_range": request.args.get("income_range", "").strip(),
        "is_rural": request.args.get("is_rural", "").strip(),
    }
    # Remember non-sensitive questionnaire filters for smooth back-navigation
    if any(profile.values()):
        session["profile"] = profile
    else:
        profile = session.get("profile", profile)

    matches = match_schemes_for_profile(profile, lang=lang, include_unlikely=False)
    return render_template(
        "results.html",
        matches=matches,
        profile=profile,
    )


@app.route("/scheme/<scheme_id>")
def scheme_detail(scheme_id: str):
    lang = _current_lang()
    scheme = get_scheme_by_id(scheme_id, lang=lang)
    if not scheme:
        return render_template("scheme.html", scheme=None), 404
    return render_template("scheme.html", scheme=scheme)


# ---------------------------------------------------------------------------
# Offline PWA Support Routes
# ---------------------------------------------------------------------------

@app.route("/sw.js")
def service_worker():
    response = make_response(send_from_directory("static", "sw.js"))
    response.headers["Content-Type"] = "application/javascript"
    response.headers["Service-Worker-Allowed"] = "/"
    return response


@app.route("/manifest.json")
def web_manifest():
    return send_from_directory("static", "manifest.json", mimetype="application/manifest+json")


# ---------------------------------------------------------------------------
# Lightweight JSON APIs
# ---------------------------------------------------------------------------

@app.route("/health")
def health_check():
    return jsonify(
        {
            "status": "ok",
            "app": "NammaScheme AI",
            "gemini_configured": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
        }
    )


@app.route("/api/schemes", methods=["GET"])
def api_schemes():
    lang = normalize_lang(request.args.get("lang") or session.get("lang", "en"))
    query = (request.args.get("q") or "").strip()[:120]
    category = (request.args.get("category") or "all").strip().lower()
    state = (request.args.get("state") or "").strip()[:60]
    if category not in CATEGORY_LIST:
        category = "all"

    schemes = get_all_schemes(category=category, state=state or None, query=query or None, lang=lang)
    return jsonify(
        {
            "count": len(schemes),
            "lang": lang,
            "source": "verified_local_sqlite",
            "note": "Always confirm latest rules on the linked official government portals.",
            "schemes": schemes,
        }
    )


@app.route("/api/schemes/<scheme_id>", methods=["GET"])
def api_scheme_detail(scheme_id: str):
    lang = normalize_lang(request.args.get("lang") or session.get("lang", "en"))
    scheme = get_scheme_by_id(scheme_id, lang=lang)
    if not scheme:
        return jsonify({"error": "Scheme not found"}), 404
    return jsonify({"scheme": scheme})


@app.route("/api/eligibility", methods=["POST"])
def api_eligibility():
    data = request.get_json(silent=True) or {}
    lang = normalize_lang(data.get("lang") or session.get("lang", "en"))
    profile = {
        "age_range": str(data.get("age_range", "")).strip()[:20],
        "state": str(data.get("state", "")).strip()[:50],
        "occupation": str(data.get("occupation", "")).strip()[:40],
        "gender": str(data.get("gender", "")).strip()[:20],
        "income_range": str(data.get("income_range", "")).strip()[:20],
        "is_rural": str(data.get("is_rural", "")).strip()[:10],
    }
    matches = match_schemes_for_profile(profile, lang=lang, include_unlikely=bool(data.get("include_unlikely")))
    return jsonify(
        {
            "count": len(matches),
            "disclaimer": "These are potential matches only — not guaranteed eligibility.",
            "results": matches,
        }
    )


@app.route("/api/chat", methods=["POST"])
def api_chat():
    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "local").split(",")[0].strip()
    if _is_rate_limited(client_ip):
        return (
            jsonify(
                {
                    "error": "Too many messages right now. Please wait a minute and try again.",
                }
            ),
            429,
        )

    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Please enter a question."}), 400
    if len(message) > 500:
        return jsonify({"error": "Question is too long. Please keep it under 500 characters."}), 400

    lang = normalize_lang(data.get("lang") or session.get("lang", "en"))
    user_profile = data.get("profile") if isinstance(data.get("profile"), dict) else session.get("profile", {})

    result = answer_user_query(message, preferred_lang=lang, user_profile=user_profile)
    return jsonify(result)


@app.errorhandler(404)
def not_found(_err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Endpoint not found"}), 404
    return render_template("scheme.html", scheme=None), 404


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
