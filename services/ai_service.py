"""
ai_service.py
-------------
Retrieval-grounded AI workflow for NammaScheme AI:
  User question
  → Privacy guard (blocks Aadhaar / bank details / OTP)
  → Language identification (EN / TA / HI / Tanglish / Hinglish)
  → Intent & missing-info extraction
  → Scheme database retrieval (SQLite)
  → Eligibility comparison
  → Gemini API grounded generation (or clean offline/no-key fallback)
  → Source-backed multilingual answer
"""

import json
import os
import re
from services.language_service import (
    VOICE_SPEECH_LOCALES,
    check_sensitive_data,
    detect_language,
    extract_intent_and_profile,
    format_missing_info_question,
    normalize_lang,
)
from services.scheme_service import evaluate_eligibility, get_all_schemes

# Generic "what schemes are available for me?" trigger words
BROAD_QUERY_MARKERS = (
    "available for me",
    "schemes for me",
    "what schemes",
    "government schemes",
    "all schemes",
    "list schemes",
    "enakku enna",
    "uthavithogai",
    "உதவித்தொகை",
    "அரசு திட்ட",
    "सरकारी योजना",
    "मेरे लिए",
)


def _retrieve_relevant_schemes(user_query: str, intent_info: dict, lang: str) -> list[dict]:
    """Search SQLite using extracted categories, state, and multilingual keywords."""
    categories = intent_info.get("categories", [])
    profile = intent_info.get("extracted_profile", {})
    state = profile.get("state")

    matched: dict[str, dict] = {}

    # 1. Category matches
    for cat in categories:
        for s in get_all_schemes(category=cat, state=state, lang=lang):
            matched[s["scheme_id"]] = s

    # 2. Direct keyword search across all schemes
    for s in get_all_schemes(state=state, query=user_query, lang=lang):
        matched.setdefault(s["scheme_id"], s)

    # 3. Broad query fallback — return a balanced starter selection
    lower = (user_query or "").lower()
    if not matched or (not categories and any(m in lower for m in BROAD_QUERY_MARKERS)):
        for s in get_all_schemes(state=state, lang=lang)[:5]:
            matched.setdefault(s["scheme_id"], s)

    # Score by category relevance + profile match and keep top 4 concise grounded records
    cat_set = set(categories)
    ranked = []
    for scheme in matched.values():
        ev = evaluate_eligibility(scheme, profile)
        relevance = ev["score"] + (5 if scheme["category"] in cat_set else 0)
        ranked.append((relevance, scheme, ev))
    ranked.sort(key=lambda item: (-item[0], item[1]["scheme_name"]))
    return [{"scheme": item[1], "evaluation": item[2]} for item in ranked[:4]]


def _build_grounded_fallback_answer(
    lang: str,
    retrieved: list[dict],
    intent_info: dict,
    missing_question: str,
) -> str:
    """
    Reliable, source-backed answer used when GEMINI_API_KEY is not configured
    or when the external Gemini API is temporarily unreachable.
    """
    key = (lang or "en").strip().lower()[:2]
    if key not in ("en", "ta", "hi", "te", "kn"):
        key = "en"
    intent = intent_info.get("intent")

    if intent == "greeting":
        greetings = {
            "en": "Hello! I am NammaScheme AI. Ask me about Indian government schemes for farmers, students, women, health, housing, or small businesses. You can also try the Eligibility Check!",
            "ta": "வணக்கம்! நான் நம்மஸ்கீம் AI. விவசாயிகள், மாணவர்கள், பெண்கள், மருத்துவம், வீடு அல்லது சிறு தொழில் தொடர்பான அரசு திட்டங்களைக் கேளுங்கள்.",
            "hi": "नमस्ते! मैं नम्मास्कीम AI हूँ। किसान, छात्र, महिलाएं, स्वास्थ्य, आवास या लघु व्यापार की सरकारी योजनाओं के बारे में पूछें।",
            "te": "నమస్కారం! నేను నమ్మాస్కీమ్ AI. రైతులు, విద్యార్థులు, మహిళలు, ఆరోగ్యం, గృహ లేదా చిన్న వ్యాపార ప్రభుత్వ పథకాల గురించి అడగండి.",
            "kn": "ನಮಸ್ಕಾರ! ನಾನು ನಮ್ಮಸ್ಕೀಮ್ AI. ರೈತರು, ವಿದ್ಯಾರ್ಥಿಗಳು, ಮಹಿಳೆಯರು, ಆರೋಗ್ಯ, ವಸತಿ ಅಥವಾ ಸಣ್ಣ ವ್ಯಾಪಾರದ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ಬಗ್ಗೆ ಕೇಳಿ.",
        }
        return greetings[key]

    if not retrieved:
        empty_msgs = {
            "en": "I could not find a matching verified scheme in the current offline database. Try asking about farmers, students, women, health, housing, rural jobs, or business loans — or check official portals like myscheme.gov.in.",
            "ta": "தற்போதைய திட்டத் தரவுத்தளத்தில் பொருத்தமான திட்டம் கிடைக்கவில்லை. விவசாயிகள், மாணவர்கள், பெண்கள், மருத்துவம் அல்லது தொழில் கடன் பற்றி கேட்டுப் பாருங்கள்.",
            "hi": "वर्तमान योजना डेटाबेस में सटीक मिलान नहीं मिला। कृपया किसान, छात्र, महिला, स्वास्थ्य, आवास या व्यापार ऋण के बारे में पूछें।",
            "te": "ప్రస్తుత డేటాబేస్‌లో సరిపోయే పథకం దొరకలేదు. దయచేసి రైతులు, విద్యార్థులు, మహిళలు, ఆరోగ్యం లేదా వ్యాపార రుణాల గురించి అడగండి.",
            "kn": "ಪ್ರಸ್ತುತ ಡೇಟಾಬೇಸ್‌ನಲ್ಲಿ ಹೊಂದಾಣಿಕೆಯ ಯೋಜನೆ ಸಿಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ರೈತರು, ವಿದ್ಯಾರ್ಥಿಗಳು, ಮಹಿಳೆಯರು, ಆರೋಗ್ಯ ಅಥವಾ ವ್ಯಾಪಾರ ಸಾಲಗಳ ಬಗ್ಗೆ ಕೇಳಿ.",
        }
        return empty_msgs[key]

    intro = {
        "en": "Here are potentially relevant schemes from our verified database (eligibility is NOT guaranteed — please verify on the official portal):",
        "ta": "உங்கள் கேள்விக்குப் பொருந்தக்கூடிய சரிபார்க்கப்பட்ட திட்டங்கள் (தகுதி உறுதியானது அல்ல — அதிகாரப்பூர்வ தளத்தில் சரிபார்க்கவும்):",
        "hi": "आपके प्रश्न से संबंधित सत्यापित योजनाएं (यह पक्की पात्रता नहीं है — कृपया आधिकारिक पोर्टल पर पुष्टि करें):",
        "te": "మీ ప్రశ్నకు సరిపోలే ధృవీకరించబడిన పథకాలు (ఇది ఖచ్చితమైన అర్హత కాదు — అధికారిక పోర్టల్‌లో తనిఖీ చేయండి):",
        "kn": "ನಿಮ್ಮ ಪ್ರಶ್ನೆಗೆ ಸಂಬಂಧಿಸಿದ ಪರಿಶೀಲಿಸಿದ ಯೋಜನೆಗಳು (ಇದು ಖಚಿತ ಅರ್ಹತೆಯಲ್ಲ — ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ದೃಢೀಕರಿಸಿ):",
    }[key]

    lines = [intro]
    for idx, item in enumerate(retrieved, 1):
        s = item["scheme"]
        name = s["display_name"]
        benefit = s["display_benefits"]
        if intent == "document_checklist":
            docs = "; ".join(s["required_documents"][:4])
            label = {"en": "Key documents", "ta": "முக்கிய ஆவணங்கள்", "hi": "मुख्य दस्तावेज़", "te": "ముఖ్య పత్రాలు", "kn": "ಮುಖ್ಯ ದಾಖಲೆಗಳು"}[key]
            lines.append(f"\n{idx}. {name}\n   - {label}: {docs}\n   - Portal: {s['application_url']}")
        elif intent == "application_steps":
            step1 = s["application_process"][0] if s.get("application_process") else s["application_url"]
            label = {"en": "How to start", "ta": "தொடங்கும் வழி", "hi": "शुरुआत कैसे करें", "te": "దరఖాస్తు విధానం", "kn": "ಅರ್ಜಿ ವಿಧಾನ"}[key]
            lines.append(f"\n{idx}. {name}\n   - {label}: {step1}\n   - Portal: {s['application_url']}")
        else:
            label = {"en": "Benefit", "ta": "பலன்", "hi": "लाभ", "te": "ప్రయోజనం", "kn": "ಪ್ರಯೋಜನ"}[key]
            doc_label = {"en": "Docs", "ta": "ஆவணங்கள்", "hi": "दस्तावेज़", "te": "పత్రాలు", "kn": "ದಾಖಲೆಗಳು"}[key]
            docs_short = ", ".join(s["required_documents"][:2])
            lines.append(
                f"\n{idx}. {name}\n"
                f"   - {label}: {benefit}\n"
                f"   - {doc_label}: {docs_short}\n"
                f"   - Portal: {s['application_url']}"
            )

    if missing_question:
        lines.append(f"\n{missing_question}")

    return "\n".join(lines)


def _call_gemini_grounded(user_query: str, lang: str, retrieved: list[dict], missing_question: str) -> str | None:
    """
    Call the Google Gemini API using ONLY retrieved scheme records as grounding context.
    Returns None if API key is missing or call fails (caller falls back safely).
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return None

    model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    lang_map = {
        "en": "English",
        "ta": "simple Tamil (தமிழ்)",
        "hi": "simple Hindi (हिन्दी)",
        "te": "simple Telugu (తెలుగు)",
        "kn": "simple Kannada (ಕನ್ನಡ)",
    }
    lang_full = lang_map.get((lang or "en").strip().lower()[:2], "English")

    context_records = []
    for item in retrieved:
        s = item["scheme"]
        context_records.append(
            {
                "scheme_name": s["scheme_name"],
                "department": s["department"],
                "state": s["state"],
                "eligibility_summary": s["eligibility"]["summary"],
                "benefits": s["benefits"],
                "required_documents": s["required_documents"],
                "application_process": s["application_process"],
                "official_url": s["application_url"],
                "verified_date": s["verified_date"],
                "tentative_match_status": item["evaluation"]["status"],
                "matched_reasons": item["evaluation"]["matched_reasons"],
                "pending_checks": item["evaluation"]["pending_checks"],
                "mismatch_reasons": item["evaluation"]["mismatch_reasons"],
            }
        )

    system_prompt = (
        "You are NammaScheme AI, a friendly, accessible Indian government scheme discovery assistant "
        "built for citizens using low-cost smartphones.\n"
        "STRICT RULES:\n"
        "1. Answer ONLY using the VERIFIED SCHEMES JSON provided below.\n"
        "2. NEVER invent scheme names, benefit amounts, eligibility rules, deadlines, or URLs.\n"
        "3. The Python eligibility status is authoritative. "
            "Never upgrade more_info_needed to potential_match. "
            "Never override unlikely_match. "
            "Explain pending checks before suggesting eligibility.\n"
        "4. Include official portal URLs from the JSON.\n"
        "5. If the requested scheme is not in the JSON, clearly state it is not in the current database.\n"
        "6. NEVER ask the user for Aadhaar numbers, bank account numbers, or OTPs.\n"
        f"7. Respond in {lang_full} using very simple, short sentences and clear bullet points suitable for mobile reading.\n"
        "8. Keep the entire answer under 180 words."
    )

    user_prompt = (
        f"User question: {user_query}\n\n"
        f"VERIFIED SCHEMES JSON:\n{json.dumps(context_records, ensure_ascii=False, indent=2)}\n\n"
        f"Suggested follow-up if helpful: {missing_question or 'None'}"
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.2,
                max_output_tokens=512,
            ),
        )
        text = (getattr(response, "text", None) or "").strip()
        if text:
            # Clean heavy markdown symbols slightly for cleaner TTS reading on mobile
            return re.sub(r"\n{3,}", "\n\n", text)
    except Exception:
        return None
    return None


def answer_user_query(user_query: str, preferred_lang: str = "en", user_profile: dict | None = None) -> dict:
    """Execute the full retrieval-grounded AI pipeline and return structured JSON."""
    preferred_lang = normalize_lang(preferred_lang)
    cleaned_query = (user_query or "").strip()

    # Step 1: Detect language
    detected = detect_language(cleaned_query, preferred=preferred_lang)
    # Respond in user's explicitly selected UI language if they switched it; otherwise follow detected script
    reply_lang = preferred_lang if preferred_lang in ("ta", "hi", "te") else detected["code"]
    if detected["script"] in ("tamil", "devanagari", "telugu", "kannada", "tanglish", "hinglish"):
        reply_lang = detected["code"]
    reply_locale = VOICE_SPEECH_LOCALES.get(reply_lang, "en-IN")

    # Step 2: Privacy guard (never forward Aadhaar / OTP / bank numbers)
    is_sensitive, warning_msg, safe_query = check_sensitive_data(cleaned_query, lang=reply_lang)
    if is_sensitive:
        return {
            "answer": warning_msg,
            "reply_lang": reply_lang,
            "reply_locale": reply_locale,
            "mode": "privacy_guard",
            "mode_label": "Privacy Protection",
            "privacy_warning": True,
            "schemes": [],
            "pipeline": {
                "detected_language": detected["label"],
                "intent": "privacy_warning",
                "matched_count": 0,
                "missing_info": [],
            },
        }

    # Step 3: Intent extraction & missing-information detection
    intent_info = extract_intent_and_profile(safe_query, existing_profile=user_profile)
    missing_question = format_missing_info_question(intent_info["missing_info"], lang=reply_lang)

    # Step 4: Database retrieval + eligibility comparison
    retrieved = _retrieve_relevant_schemes(safe_query, intent_info, lang=reply_lang)

    # Step 5: Gemini grounded generation (or safe local fallback)
    gemini_answer = None
    if intent_info["intent"] != "greeting":
        gemini_answer = _call_gemini_grounded(safe_query, reply_lang, retrieved, missing_question)

    if gemini_answer:
        answer = gemini_answer
        mode = "gemini_live"
        mode_label = "Live AI (Gemini • Grounded)"
    else:
        answer = _build_grounded_fallback_answer(reply_lang, retrieved, intent_info, missing_question)
        mode = "fallback"
        mode_label = "Verified DB Retrieval Mode"

    # Compact cards for UI rendering alongside the chat bubble
    scheme_cards = [
        {
            "scheme_id": item["scheme"]["scheme_id"],
            "name": item["scheme"]["display_name"],
            "category": item["scheme"]["category"],
            "state": item["scheme"]["state"],
            "benefits": item["scheme"]["display_benefits"],
            "application_url": item["scheme"]["application_url"],
            "source_url": item["scheme"]["source_url"],
            "verified_date": item["scheme"]["verified_date"],
            "status": item["evaluation"]["status"],
            "required_documents": item["scheme"]["required_documents"][:4],
        }
        for item in retrieved
    ]

    return {
        "answer": answer,
        "reply_lang": reply_lang,
        "reply_locale": reply_locale,
        "mode": mode,
        "mode_label": mode_label,
        "privacy_warning": False,
        "schemes": scheme_cards,
        "pipeline": {
            "detected_language": detected["label"],
            "intent": intent_info["intent"],
            "matched_count": len(scheme_cards),
            "missing_info": intent_info["missing_info"],
        },
    }
