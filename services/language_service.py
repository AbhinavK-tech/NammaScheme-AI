"""
language_service.py
-------------------
Beginner-friendly language detection, UI translations (English, Tamil, Hindi),
Tanglish/Hinglish intent extraction, missing-information detection, and
privacy protection (blocks accidental Aadhaar / OTP / bank account sharing).
"""

import re

SUPPORTED_LANGUAGES = ("en", "ta", "hi", "te")

LANGUAGE_NAMES = {
    "en": "English",
    "ta": "தமிழ் (Tamil)",
    "hi": "हिन्दी (Hindi)",
    "te": "తెలుగు (Telugu)",
}

SPEECH_LOCALES = {
    "en": "en-IN",
    "ta": "ta-IN",
    "hi": "hi-IN",
    "te": "te-IN",
}

VOICE_SPEECH_LOCALES = {
    "en": "en-IN",
    "ta": "ta-IN",
    "hi": "hi-IN",
    "te": "te-IN",
    "kn": "kn-IN",
}

# Common Tanglish & Hinglish words to recognize mixed-language questions
TANGLISH_KEYWORDS = {
    "naan", "nan", "enakku", "enaku", "irukka", "iruka", "venum", "vendum",
    "thittam", "thittangal", "vivasaayi", "vivasayi", "vivasayam", "padippu",
    "maanavar", "maanavi", "penn", "pengal", "veedu", "velai", "kadan",
    "uthavi", "udavi", "kidaikkum", "sollunga", "ennakku", "thozhil",
    "magalir", "urimai", "pudhumai", "pudumai", "panam", "aruvai", "arasa",
    "arasu", "kaappidu", "kappidu", "selvamagal", "magal",
}

HINGLISH_KEYWORDS = {
    "mujhe", "mera", "mere", "meri", "kya", "yojana", "yojna", "sarkari",
    "chahiye", "milega", "milegi", "kisan", "kheti", "chhatra", "chhatravritti",
    "mahila", "beti", "ghar", "makaan", "kaam", "rojgar", "karz", "bima",
    "swasthya", "aspatal", "madad", "batao", "bataiye", "paise", "paisa",
    "vyapar", "dukaan", "padhai",
}

# UI translation dictionary for all 5 screens
UI_TEXT = {
    "en": {
        "app_name": "NammaScheme AI",
        "tagline": "Simple Government Scheme Discovery in Your Language",
        "nav_home": "Home",
        "nav_chat": "AI Assistant",
        "nav_eligibility": "Eligibility Check",
        "nav_schemes": "Schemes",
        "online_status": "Online",
        "offline_status": "Offline Mode (Cached Data)",
        "cached_notice": "Showing offline cached schemes saved on",
        "cached_warning": "Cached info may be outdated. Reconnect to verify live details.",
        "hero_title": "Find Government Schemes Made for You",
        "hero_subtitle": "Ask in English, Tamil, Hindi, or Tanglish. Simple answers, document checklists, and official links.",
        "search_placeholder": "Search e.g. farmer, scholarship, women, house...",
        "search_btn": "Search Schemes",
        "ask_ai_btn": "Ask AI Assistant",
        "check_elig_btn": "Check Eligibility",
        "browse_categories": "Browse by Category",
        "cat_all": "All",
        "cat_farmers": "Farmers",
        "cat_students": "Students",
        "cat_women": "Women & Girls",
        "cat_health": "Health",
        "cat_housing": "Housing",
        "cat_business": "Business & Artisans",
        "cat_employment": "Rural Jobs",
        "featured_schemes": "Verified Scheme Directory",
        "view_details": "View Details & Documents",
        "official_portal": "Official Portal",
        "last_verified": "Last verified",
        "demo_disclaimer": "Independent informational assistant — NOT an official government website. Always confirm latest rules on official portals.",
        "privacy_notice": "Privacy: Never enter Aadhaar numbers, bank account numbers, or OTPs.",
        "chat_title": "AI Scheme Assistant",
        "chat_subtitle": "Ask by typing or voice in Tamil, Hindi, English, or Tanglish.",
        "chat_placeholder": "Type your question... e.g. Naan student, scholarship irukka?",
        "send_btn": "Send",
        "voice_btn": "Speak",
        "voice_listening": "Listening... tap again to stop",
        "voice_unsupported": "Voice input is not supported on this browser. You can type your question below.",
        "listen_btn": "Listen",
        "stop_listen_btn": "Stop",
        "mode_live": "Live AI (Gemini • Grounded)",
        "mode_fallback": "Offline-Safe Retrieval Mode",
        "quick_prompts": "Try asking:",
        "elig_title": "Quick Eligibility Questionnaire",
        "elig_subtitle": "No login, no Aadhaar, no bank details. Just 5 simple fields to find potential matches.",
        "field_age": "Age range",
        "field_state": "State",
        "field_occupation": "Occupation / Role",
        "field_gender": "Gender",
        "field_income": "Annual family income",
        "field_rural": "Do you live in a rural area?",
        "submit_elig": "Find Potential Matches",
        "results_title": "Potential Scheme Matches",
        "results_subtitle": "These are possible matches based on your answers — NOT guaranteed eligibility. Confirm on official portals.",
        "status_potential": "Potential Match",
        "status_more_info": "More Info Needed",
        "status_unlikely": "Unlikely Match",
        "status_note": "Why this match?",
        "pending_checks": "Verify on official portal:",
        "docs_heading": "Required Document Checklist",
        "extra_docs_heading": "Additional Documents (if applicable)",
        "apply_steps_heading": "How to Apply (Step-by-Step)",
        "benefits_heading": "Key Benefits",
        "elig_heading": "Eligibility Criteria",
        "source_heading": "Official Reference & Source",
        "save_offline_btn": "Save All Schemes Offline",
        "saved_offline_msg": "Schemes saved on this phone for offline viewing!",
        "no_results": "No schemes matched your search. Try a simpler word or ask the AI assistant.",
        "back_home": "Back to Home",
        "edit_answers": "Change Answers",
        "checklist_tip": "Tick items as you collect them (saved only on this device).",
        "any_option": "Select / Not sure",
        "retry_btn": "Retry",
    },
    "ta": {
        "app_name": "நம்மஸ்கீம் AI",
        "tagline": "உங்கள் மொழியில் எளிய அரசு திட்டத் தேடல்",
        "nav_home": "முகப்பு",
        "nav_chat": "AI உதவியாளர்",
        "nav_eligibility": "தகுதி சரிபார்ப்பு",
        "nav_schemes": "திட்டங்கள்",
        "online_status": "இணையம் இணைந்துள்ளது",
        "offline_status": "ஆஃப்லைன் நிலை (சேமித்த தகவல்)",
        "cached_notice": "சேமிக்கப்பட்ட ஆஃப்லைன் திட்டங்கள் — தேதி:",
        "cached_warning": "சேமித்த தகவல் பழையதாக இருக்கலாம். அதிகாரப்பூர்வ தளத்தில் சரிபார்க்கவும்.",
        "hero_title": "உங்களுக்குப் பொருத்தமான அரசு திட்டங்களைக் கண்டறியுங்கள்",
        "hero_subtitle": "தமிழ், ஆங்கிலம், இந்தி அல்லது Tanglish-இல் கேளுங்கள். எளிய பதில், ஆவணப் பட்டியல் மற்றும் அதிகாரப்பூர்வ இணைப்புகள்.",
        "search_placeholder": "தேடுங்கள்: விவசாயி, கல்வி உதவி, பெண்கள், வீடு...",
        "search_btn": "திட்டங்களைத் தேடு",
        "ask_ai_btn": "AI உதவியாளரிடம் கேள்",
        "check_elig_btn": "தகுதியைச் சரிபார்",
        "browse_categories": "பிரிவு வாரியாகப் பாருங்கள்",
        "cat_all": "அனைத்தும்",
        "cat_farmers": "விவசாயிகள்",
        "cat_students": "மாணவர்கள்",
        "cat_women": "பெண்கள் & குழந்தைகள்",
        "cat_health": "மருத்துவம்",
        "cat_housing": "வீட்டு வசதி",
        "cat_business": "தொழில் & கைவினைஞர்",
        "cat_employment": "கிராம வேலை",
        "featured_schemes": "சரிபார்க்கப்பட்ட அரசு திட்டங்கள்",
        "view_details": "விவரம் & ஆவணங்கள்",
        "official_portal": "அதிகாரப்பூர்வ தளம்",
        "last_verified": "சரிபார்க்கப்பட்ட தேதி",
        "demo_disclaimer": "இது ஒரு சுயாதீன தகவல் உதவியாளர் — அதிகாரப்பூர்வ அரசு தளம் அல்ல. விண்ணப்பிக்கும் முன் அரசு தளத்தில் விவரங்களை உறுதி செய்யவும்.",
        "privacy_notice": "பாதுகாப்பு: ஆதார் எண், வங்கிக் கணக்கு எண் அல்லது OTP-ஐ ஒருபோதும் உள்ளிடாதீர்கள்.",
        "chat_title": "AI திட்ட உதவியாளர்",
        "chat_subtitle": "தமிழ், Tanglish, ஆங்கிலம் அல்லது இந்தியில் தட்டச்சு செய்யலாம் அல்லது பேசலாம்.",
        "chat_placeholder": "உங்கள் கேள்வியை எழுதுங்கள்... எ.கா. எனக்கு என்ன உதவித்தொகை கிடைக்கும்?",
        "send_btn": "அனுப்பு",
        "voice_btn": "பேசு",
        "voice_listening": "கேட்கிறது... நிறுத்த மீண்டும் தட்டவும்",
        "voice_unsupported": "இந்த உலாவியில் குரல் உள்ளீடு இல்லை. கீழே தட்டச்சு செய்யவும்.",
        "listen_btn": "கேட்க",
        "stop_listen_btn": "நிறுத்து",
        "mode_live": "நேரடி AI (Gemini • ஆதார அடிப்படையில்)",
        "mode_fallback": "பாதுகாப்பான ஆஃப்லைன் தேடல் முறை",
        "quick_prompts": "இவற்றைக் கேட்டுப் பாருங்கள்:",
        "elig_title": "எளிய தகுதி கேள்வித்தாள்",
        "elig_subtitle": "உள்நுழைவு, ஆதார், வங்கி விவரம் தேவையில்லை. 5 எளிய விவரங்களை நிரப்பவும்.",
        "field_age": "வயது வரம்பு",
        "field_state": "மாநிலம்",
        "field_occupation": "தொழில் / நிலை",
        "field_gender": "பாலினம்",
        "field_income": "ஆண்டு குடும்ப வருமானம்",
        "field_rural": "நீங்கள் கிராமப்புறத்தில் வசிக்கிறீர்களா?",
        "submit_elig": "பொருந்தக்கூடிய திட்டங்களைக் காட்டு",
        "results_title": "பொருந்தக்கூடிய திட்டங்கள்",
        "results_subtitle": "இவை சாத்தியமான பொருத்தங்கள் மட்டுமே — உறுதியான தகுதி அல்ல. அதிகாரப்பூர்வ தளத்தில் சரிபார்க்கவும்.",
        "status_potential": "சாத்தியமான பொருத்தம்",
        "status_more_info": "மேலும் தகவல் தேவை",
        "status_unlikely": "பொருந்த வாய்ப்பு குறைவு",
        "status_note": "காரணம்:",
        "pending_checks": "அதிகாரப்பூர்வ தளத்தில் சரிபார்க்க வேண்டியவை:",
        "docs_heading": "தேவையான ஆவணப் பட்டியல்",
        "extra_docs_heading": "கூடுதல் ஆவணங்கள் (பொருந்தினால்)",
        "apply_steps_heading": "விண்ணப்பிக்கும் முறை",
        "benefits_heading": "முக்கியப் பலன்கள்",
        "elig_heading": "தகுதி நிபந்தனைகள்",
        "source_heading": "அதிகாரப்பூர்வ ஆதாரம்",
        "save_offline_btn": "ஆஃப்லைனில் சேமி",
        "saved_offline_msg": "திட்டங்கள் இந்த போனில் ஆஃப்லைனுக்காக சேமிக்கப்பட்டன!",
        "no_results": "பொருத்தமான திட்டங்கள் கிடைக்கவில்லை. எளிய சொல் மூலம் தேடவும்.",
        "back_home": "முகப்பிற்குத் திரும்பு",
        "edit_answers": "பதில்களை மாற்று",
        "checklist_tip": "ஆவணங்களைச் சேகரிக்கும்போது டிக் செய்யவும் (இந்த சாதனத்தில் மட்டும் சேமிக்கப்படும்).",
        "any_option": "தேர்வு செய்க / தெரியவில்லை",
        "retry_btn": "மீண்டும் முயற்சி",
    },
    "hi": {
        "app_name": "नम्मास्कीम AI",
        "tagline": "आपकी भाषा में सरकारी योजनाओं की सरल जानकारी",
        "nav_home": "होम",
        "nav_chat": "AI सहायक",
        "nav_eligibility": "पात्रता जांच",
        "nav_schemes": "योजनाएं",
        "online_status": "ऑनलाइन",
        "offline_status": "ऑफ़लाइन मोड (सहेजा गया डेटा)",
        "cached_notice": "ऑफ़लाइन सहेजी गई योजनाएं — दिनांक:",
        "cached_warning": "सहेजी गई जानकारी पुरानी हो सकती है। आधिकारिक पोर्टल पर जांचें।",
        "hero_title": "अपने लिए सही सरकारी योजनाएं खोजें",
        "hero_subtitle": "हिन्दी, तमिल, अंग्रेज़ी या मिक्स भाषा में पूछें। सरल जवाब, दस्तावेज़ सूची और आधिकारिक लिंक।",
        "search_placeholder": "खोजें: किसान, छात्रवृत्ति, महिला, घर...",
        "search_btn": "योजनाएं खोजें",
        "ask_ai_btn": "AI सहायक से पूछें",
        "check_elig_btn": "पात्रता जांचें",
        "browse_categories": "श्रेणी के अनुसार देखें",
        "cat_all": "सभी",
        "cat_farmers": "किसान",
        "cat_students": "छात्र",
        "cat_women": "महिलाएं एवं बालिकाएं",
        "cat_health": "स्वास्थ्य",
        "cat_housing": "आवास",
        "cat_business": "व्यापार एवं कारीगर",
        "cat_employment": "ग्रामीण रोजगार",
        "featured_schemes": "सत्यापित योजना सूची",
        "view_details": "विवरण एवं दस्तावेज़ देखें",
        "official_portal": "आधिकारिक पोर्टल",
        "last_verified": "अंतिम सत्यापन",
        "demo_disclaimer": "यह एक स्वतंत्र जानकारी सहायक है — आधिकारिक सरकारी वेबसाइट नहीं। आवेदन से पहले आधिकारिक पोर्टल पर नियम अवश्य जांचें।",
        "privacy_notice": "गोपनीयता: आधार नंबर, बैंक खाता नंबर या OTP कभी भी न लिखें।",
        "chat_title": "AI योजना सहायक",
        "chat_subtitle": "हिन्दी, तमिल, अंग्रेज़ी में लिखकर या बोलकर पूछें।",
        "chat_placeholder": "अपना प्रश्न लिखें... जैसे मुझे किसान योजना बताइए",
        "send_btn": "भेजें",
        "voice_btn": "बोलें",
        "voice_listening": "सुन रहा है... रोकने के लिए फिर टैप करें",
        "voice_unsupported": "इस ब्राउज़र में वॉइस इनपुट उपलब्ध नहीं है। कृपया नीचे लिखकर पूछें।",
        "listen_btn": "सुनें",
        "stop_listen_btn": "रोकें",
        "mode_live": "लाइव AI (Gemini • स्रोत आधारित)",
        "mode_fallback": "ऑफ़लाइन-सुरक्षित खोज मोड",
        "quick_prompts": "यह पूछकर देखें:",
        "elig_title": "सरल पात्रता प्रश्नावली",
        "elig_subtitle": "लॉगिन, आधार या बैंक विवरण नहीं चाहिए। बस 5 सरल जानकारी भरें।",
        "field_age": "आयु वर्ग",
        "field_state": "राज्य",
        "field_occupation": "पेशा / भूमिका",
        "field_gender": "लिंग",
        "field_income": "वार्षिक पारिवारिक आय",
        "field_rural": "क्या आप ग्रामीण क्षेत्र में रहते हैं?",
        "submit_elig": "संभावित योजनाएं दिखाएं",
        "results_title": "संभावित योजना मिलान",
        "results_subtitle": "ये आपके उत्तरों पर आधारित संभावित मिलान हैं — पक्की पात्रता नहीं। आधिकारिक पोर्टल पर पुष्टि करें।",
        "status_potential": "संभावित मिलान",
        "status_more_info": "और जानकारी चाहिए",
        "status_unlikely": "कम संभावना",
        "status_note": "कारण:",
        "pending_checks": "आधिकारिक पोर्टल पर जांचें:",
        "docs_heading": "आवश्यक दस्तावेज़ सूची",
        "extra_docs_heading": "अतिरिक्त दस्तावेज़ (यदि लागू हो)",
        "apply_steps_heading": "आवेदन कैसे करें",
        "benefits_heading": "मुख्य लाभ",
        "elig_heading": "पात्रता शर्तें",
        "source_heading": "आधिकारिक स्रोत",
        "save_offline_btn": "ऑफ़लाइन सहेजें",
        "saved_offline_msg": "योजनाएं इस फ़ोन पर ऑफ़लाइन देखने के लिए सहेजी गईं!",
        "no_results": "कोई योजना नहीं मिली। आसान शब्द से खोजें या AI सहायक से पूछें।",
        "back_home": "होम पर लौटें",
        "edit_answers": "उत्तर बदलें",
        "checklist_tip": "दस्तावेज़ जमा करने पर टिक लगाएं (केवल इसी डिवाइस पर सहेजा जाएगा)।",
        "any_option": "चुनें / पता नहीं",
        "retry_btn": "पुनः प्रयास करें",
    },
    "te": {
        "app_name": "నమ్మాస్కీమ్ AI",
        "tagline": "మీ భాషలో ప్రభుత్వ పథకాల సులభ సమాచారం",
        "nav_home": "హోమ్",
        "nav_chat": "AI సహాయకుడు",
        "nav_eligibility": "అర్హత తనిఖీ",
        "nav_schemes": "పథకాలు",
        "online_status": "ఆన్‌లైన్",
        "offline_status": "ఆఫ్‌లైన్ మోడ్ (సేవ్ చేసిన డేటా)",
        "cached_notice": "ఆఫ్‌లైన్ పథకాల సేవ్ తేదీ:",
        "cached_warning": "సేవ్ చేసిన సమాచారం పాతది కావచ్చు. తాజా వివరాల కోసం మళ్లీ కనెక్ట్ చేయండి.",
        "hero_title": "మీకు సరిపోయే ప్రభుత్వ పథకాలను కనుగొనండి",
        "hero_subtitle": "తెలుగు, తమిళం, హిందీ లేదా ఇంగ్లీష్‌లో అడగండి. సులభ సమాధానాలు, పత్రాల జాబితా మరియు అధికారిక లింకులు.",
        "search_placeholder": "వెతకండి: రైతు, స్కాలర్‌షిప్, మహిళలు, ఇల్లు...",
        "search_btn": "పథకాలు వెతకండి",
        "ask_ai_btn": "AI సహాయకుడిని అడగండి",
        "check_elig_btn": "అర్హత తనిఖీ చేయండి",
        "browse_categories": "వర్గాల వారీగా చూడండి",
        "cat_all": "అన్నీ",
        "cat_farmers": "రైతులు",
        "cat_students": "విద్యార్థులు",
        "cat_women": "మహిళలు & బాలికలు",
        "cat_health": "ఆరోగ్యం",
        "cat_housing": "గృహ వసతి",
        "cat_business": "వ్యాపారం & కళాకారులు",
        "cat_employment": "గ్రామీణ ఉపాధి",
        "featured_schemes": "ధృవీకరించిన ప్రభుత్వ పథకాలు",
        "view_details": "వివరాలు & పత్రాలు",
        "official_portal": "అధికారిక పోర్టల్",
        "last_verified": "చివరిగా ధృవీకరించిన తేదీ",
        "demo_disclaimer": "ఇది స్వతంత్ర సమాచార సహాయకుడు — అధికారిక ప్రభుత్వ వెబ్‌సైట్ కాదు. దరఖాస్తు చేసే ముందు అధికారిక పోర్టల్‌లో నియమాలను నిర్ధారించండి.",
        "privacy_notice": "గోప్యత: ఆధార్ నంబర్, బ్యాంక్ ఖాతా నంబర్ లేదా OTP ని ఎప్పుడూ నమోదు చేయవద్దు.",
        "chat_title": "AI పథకాల సహాయకుడు",
        "chat_subtitle": "తెలుగు, తమిళం, హిందీ, ఇంగ్లీష్ లేదా Tanglish లో టైప్ చేసి లేదా మాట్లాడి అడగండి.",
        "chat_placeholder": "మీ ప్రశ్న టైప్ చేయండి... ఉదా. రైతులకు ఏ పథకాలు ఉన్నాయి?",
        "send_btn": "పంపు",
        "voice_btn": "మాట్లాడు",
        "voice_listening": "వింటోంది... ఆపడానికి మళ్లీ నొక్కండి",
        "voice_unsupported": "ఈ బ్రౌజర్‌లో వాయిస్ ఇన్‌పుట్ అందుబాటులో లేదు. దయచేసి క్రింద టైప్ చేయండి.",
        "listen_btn": "వినండి",
        "stop_listen_btn": "ఆపు",
        "mode_live": "లైవ్ AI (Gemini • ఆధారితం)",
        "mode_fallback": "ఆఫ్‌లైన్-సురక్షిత శోధన మోడ్",
        "quick_prompts": "ఇవి అడిగి చూడండి:",
        "elig_title": "సులభ అర్హత ప్రశ్నావళి",
        "elig_subtitle": "లాగిన్, ఆధార్, బ్యాంక్ వివరాలు అవసరం లేదు. సంభావ్య పథకాల కోసం 5 సులభ వివరాలు నమోదు చేయండి.",
        "field_age": "వయస్సు వర్గం",
        "field_state": "రాష్ట్రం",
        "field_occupation": "వృత్తి / పాత్ర",
        "field_gender": "లింగం",
        "field_income": "వార్షిక కుటుంబ ఆదాయం",
        "field_rural": "మీరు గ్రామీణ ప్రాంతంలో నివసిస్తున్నారా?",
        "submit_elig": "సంభావ్య పథకాలు చూపించు",
        "results_title": "సంభావ్య పథకాల సరిపోలికలు",
        "results_subtitle": "ఇవి మీ సమాధానాల ఆధారంగా సంభావ్య సరిపోలికలు మాత్రమే — ఖచ్చితమైన అర్హత కాదు. అధికారిక పోర్టల్‌లో తనిఖీ చేయండి.",
        "status_potential": "సంభావ్య సరిపోలిక",
        "status_more_info": "మరింత సమాచారం అవసరం",
        "status_unlikely": "సరిపోలే అవకాశం తక్కువ",
        "status_note": "కారణం:",
        "pending_checks": "అధికారిక పోర్టల్‌లో తనిఖీ చేయాల్సినవి:",
        "docs_heading": "అవసరమైన పత్రాల జాబితా",
        "extra_docs_heading": "అదనపు పత్రాలు (వర్తిస్తే)",
        "apply_steps_heading": "దరఖాస్తు చేసే విధానం",
        "benefits_heading": "ముఖ్య ప్రయోజనాలు",
        "elig_heading": "అర్హత నియమాలు",
        "source_heading": "అధికారిక ఆధారం",
        "save_offline_btn": "ఆఫ్‌లైన్ కోసం సేవ్ చేయండి",
        "saved_offline_msg": "ఆఫ్‌లైన్‌లో చూడటానికి పథకాలు ఈ ఫోన్‌లో సేవ్ చేయబడ్డాయి!",
        "no_results": "సరిపోయే పథకాలు దొరకలేదు. సులభమైన పదంతో వెతకండి లేదా AI సహాయకుడిని అడగండి.",
        "back_home": "హోమ్‌కు తిరిగి వెళ్ళండి",
        "edit_answers": "సమాధానాలు మార్చండి",
        "checklist_tip": "పత్రాలను సేకరించిన తర్వాత టిక్ చేయండి (ఈ పరికరంలో మాత్రమే సేవ్ అవుతుంది).",
        "any_option": "ఎంచుకోండి / తెలియదు",
        "retry_btn": "మళ్లీ ప్రయత్నించండి",
    },
}

QUICK_PROMPTS = {
    "en": [
        "What government schemes are available for me?",
        "What schemes are available for farmers?",
        "I am a student, is there any scholarship?",
        "Schemes for women in Tamil Nadu",
    ],
    "ta": [
        "எனக்கு என்ன அரசு உதவித்தொகை கிடைக்கும்?",
        "Naan student, enakku scholarship irukka?",
        "விவசாயிகளுக்கு என்ன திட்டங்கள் உள்ளன?",
        "தமிழ்நாட்டில் பெண்களுக்கான திட்டங்கள்",
    ],
    "hi": [
        "मेरे लिए कौन सी सरकारी योजनाएं हैं?",
        "किसानों के लिए सरकारी योजना बताएं",
        "मैं छात्र हूं, क्या छात्रवृत्ति मिलेगी?",
        "महिलाओं के लिए सरकारी योजनाएं",
    ],
    "te": [
        "నాకు ఏ ప్రభుత్వ పథకాలు అందుబాటులో ఉన్నాయి?",
        "రైతులకు ఏ పథకాలు ఉన్నాయి?",
        "నేను విద్యార్థిని, స్కాలర్‌షిప్ ఉందా?",
        "మహిళల కోసం ప్రభుత్వ పథకాలు",
    ],
}

# Sensitive-data patterns to protect citizens from sharing IDs/OTPs in chat
AADHAAR_PATTERN = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
BANK_ACCOUNT_PATTERN = re.compile(r"\b\d{11,18}\b")
IFSC_PATTERN = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", re.IGNORECASE)
OTP_PATTERN = re.compile(r"\botp\s*(?:is|:|-)?\s*\d{4,8}\b", re.IGNORECASE)


def normalize_lang(lang: str | None) -> str:
    if not lang:
        return "en"
    lang = lang.strip().lower()[:2]
    return lang if lang in SUPPORTED_LANGUAGES else "en"


def get_ui_text(lang: str) -> dict:
    return UI_TEXT.get(normalize_lang(lang), UI_TEXT["en"])


def detect_language(text: str, preferred: str = "en") -> dict:
    """Detect script/language of user message (supports Tamil, Hindi, English, Tanglish, Hinglish)."""
    preferred = normalize_lang(preferred)
    if not text or not text.strip():
        return {"code": preferred, "label": LANGUAGE_NAMES[preferred], "script": preferred, "mixed": False}

    # Check Unicode scripts first
    if re.search(r"[\u0B80-\u0BFF]", text):
        return {"code": "ta", "label": "தமிழ் (Tamil)", "script": "tamil", "mixed": False}
    if re.search(r"[\u0900-\u097F]", text):
        return {"code": "hi", "label": "हिन्दी (Hindi)", "script": "devanagari", "mixed": False}
    if re.search(r"[\u0C00-\u0C7F]", text):
        return {"code": "te", "label": "తెలుగు (Telugu)", "script": "telugu", "mixed": False}
    if re.search(r"[\u0C80-\u0CFF]", text):
        return {"code": "kn", "label": "ಕನ್ನಡ (Kannada)", "script": "kannada", "mixed": False}

    words = set(re.findall(r"[a-zA-Z]+", text.lower()))
    if words & TANGLISH_KEYWORDS:
        return {"code": "ta", "label": "Tanglish → தமிழ்", "script": "tanglish", "mixed": True}
    if words & HINGLISH_KEYWORDS:
        return {"code": "hi", "label": "Hinglish → हिन्दी", "script": "hinglish", "mixed": True}

    return {"code": preferred, "label": LANGUAGE_NAMES[preferred], "script": "latin", "mixed": False}


def check_sensitive_data(text: str, lang: str = "en") -> tuple[bool, str | None, str]:
    """
    Detect Aadhaar-like numbers, bank account numbers, IFSC codes, or OTPs.
    Returns (is_sensitive, warning_message, redacted_text).
    """
    if not text:
        return False, None, ""

    found = (
        bool(AADHAAR_PATTERN.search(text))
        or bool(BANK_ACCOUNT_PATTERN.search(text))
        or bool(IFSC_PATTERN.search(text))
        or bool(OTP_PATTERN.search(text))
    )
    if not found:
        return False, None, text

    redacted = OTP_PATTERN.sub("[REDACTED_OTP]", text)
    redacted = AADHAAR_PATTERN.sub("[REDACTED_ID]", redacted)
    redacted = IFSC_PATTERN.sub("[REDACTED_IFSC]", redacted)
    redacted = BANK_ACCOUNT_PATTERN.sub("[REDACTED_NUMBER]", redacted)

    warnings = {
        "en": (
            "For your safety, please do NOT share Aadhaar numbers, bank account details, IFSC codes, or OTPs here. "
            "I did not store or send those numbers. Please ask your question without personal ID numbers."
        ),
        "ta": (
            "உங்கள் பாதுகாப்பிற்காக ஆதார் எண், வங்கிக் கணக்கு எண், IFSC அல்லது OTP-ஐ இங்கே பகிர வேண்டாம். "
            "அந்த எண்களை நாங்கள் சேமிக்கவில்லை / அனுப்பவில்லை. தனிப்பட்ட எண்கள் இன்றி கேள்வி கேளுங்கள்."
        ),
        "hi": (
            "आपकी सुरक्षा के लिए कृपया आधार नंबर, बैंक खाता नंबर, IFSC कोड या OTP यहाँ साझा न करें। "
            "हमने वे नंबर सहेजे या भेजे नहीं हैं। कृपया व्यक्तिगत नंबरों के बिना अपना प्रश्न पूछें।"
        ),
        "te": (
            "మీ భద్రత కోసం ఆధార్ నంబర్, బ్యాంక్ ఖాతా నంబర్, IFSC కోడ్ లేదా OTP ని ఇక్కడ పంచుకోవద్దు. "
            "ఆ నంబర్లను మేము సేవ్ చేయలేదు లేదా పంపలేదు. దయచేసి వ్యక్తిగత నంబర్లు లేకుండా అడగండి."
        ),
        "kn": (
            "ನಿಮ್ಮ ಸುರಕ್ಷತೆಗಾಗಿ ಆಧಾರ್ ಸಂಖ್ಯೆ, ಬ್ಯಾಂಕ್ ಖಾತೆ ಸಂಖ್ಯೆ, IFSC ಕೋಡ್ ಅಥವಾ OTP ಅನ್ನು ಇಲ್ಲಿ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ. "
            "ಆ ಸಂಖ್ಯೆಗಳನ್ನು ನಾವು ಉಳಿಸಿಲ್ಲ ಅಥವಾ ಕಳುಹಿಸಿಲ್ಲ. ದಯವಿಟ್ಟು ವೈಯಕ್ತಿಕ ಸಂಖ್ಯೆಗಳಿಲ್ಲದೆ ಪ್ರಶ್ನೆ ಕೇಳಿ."
        ),
    }
    key = lang.strip().lower()[:2] if lang else "en"
    return True, warnings.get(key, warnings["en"]), redacted


def extract_intent_and_profile(text: str, existing_profile: dict | None = None) -> dict:
    """
    Lightweight rule-based intent extraction & missing-information detection.
    Works offline and prepares structured context before Gemini generation.
    """
    lower = (text or "").lower()
    profile = dict(existing_profile or {})

    # Intent detection
    intent = "discover_schemes"
    if any(w in lower for w in ("document", "documents", "proof", "certificate", "ஆவணம்", "ஆவணங்கள்", "दस्तावेज़", "कागज़", "పత్రాలు", "డాక్యుమెంట్లు", "ದಾಖಲೆ", "ದಾಖಲೆಗಳು")):
        intent = "document_checklist"
    elif any(w in lower for w in ("how to apply", "apply", "portal", "step", "விண்ணப்ப", "आवेदन", "దరఖాస్తు", "అప్లై", "ಅರ್ಜಿ")):
        intent = "application_steps"
    elif any(w in lower for w in ("eligible", "eligibility", "qualify", "தகுதி", "पात्र", "అర్హత", "ಅರ್ಹತೆ")):
        intent = "eligibility_check"
    elif re.fullmatch(r"\s*(hi|hello|hey|vanakkam|namaste|namaskaram|namaskara|வணக்கம்|नमस्ते|నమస్కారం|నమస్తే|ನಮಸ್ಕಾರ)[!.\s]*", lower):
        intent = "greeting"

    # Extract category / occupation clues from natural language (EN/TA/HI/TE/KN/Tanglish/Hinglish)
    categories = []
    if any(k in lower for k in ("student", "scholarship", "college", "school", "study", "iti", "diploma", "மாணவ", "உதவித்தொகை", "கல்லூரி", "கல்வி", "छात्र", "छात्रवृत्ति", "पढ़ाई", "padippu", "maanavar", "pudhumai", "pudumai", "విద్యార్థి", "స్కాలర్‌షిప్", "ఉపకార వేతనం", "కాలేజీ", "చదువు", "ವಿದ್ಯಾರ್ಥಿ", "ವಿದ್ಯಾರ್ಥಿವೇತನ", "ಸ್ಕಾಲರ್‌ಶಿಪ್", "ಕಾಲೇಜು", "ಶಿಕ್ಷಣ")):
        categories.append("students")
        profile.setdefault("occupation", "student")
    if any(k in lower for k in ("farmer", "farming", "crop", "agri", "kisan", "fasal", "bima", "land", "விவசாய", "பயிர்", "நிலம்", "किसान", "खेती", "फसल", "vivasaayi", "vivasayi", "payir", "రైతు", "వ్యవసాయం", "పంట", "భూమి", "ರೈತ", "ಕೃಷಿ", "ಬೆಳೆ", "ಭೂಮಿ")):
        categories.append("farmers")
        profile.setdefault("occupation", "farmer")
    if any(k in lower for k in ("woman", "women", "female", "girl", "daughter", "mother", "housewife", "homemaker", "lpg", "gas", "ujjwala", "sukanya", "magalir", "kmut", "பெண்", "மகளிர்", "மகள்", "சிலிண்டர்", "महिला", "बेटी", "गैस", "उज्ज्वला", "सुकन्या", "penn", "magal", "మహిళ", "స్త్రీ", "అమ్మాయి", "కూతురు", "గ్యాస్", "సిలిండర్", "మహిళల", "ಮಹಿಳೆ", "ಮಹಿಳೆಯರು", "ಹೆಣ್ಣು", "ಮಗಳು", "ಗ್ಯಾಸ್", "ಸಿಲಿಂಡರ್")):
        categories.append("women")
        profile.setdefault("gender", "female")
    if any(k in lower for k in ("health", "hospital", "medical", "insurance", "doctor", "treatment", "ayushman", "pmjay", "மருத்துவ", "சிகிச்சை", "स्वास्थ्य", "अस्पताल", "इलाज", "maruthuvam", "ఆరోగ్య", "ఆసుపత్రి", "వైద్యం", "చికిత్స", "ఆయుష్మాన్", "ಆರೋಗ್ಯ", "ಆಸ್ಪತ್ರೆ", "ಚಿಕಿತ್ಸೆ", "ವೈದ್ಯಕೀಯ", "ಆಯುಷ್ಮಾನ್")):
        categories.append("health")
    if any(k in lower for k in ("house", "home", "housing", "kutcha", "pmay", "வீடு", "घर", "आवास", "मकान", "veedu", "ఇల్లు", "గృహ", "ఇంటి", "మನೆ", "ವಸತಿ", "ಮನೆಗಾಗಿ")):
        categories.append("housing")
    if any(k in lower for k in ("business", "loan", "shop", "mudra", "artisan", "carpenter", "tailor", "barber", "potter", "mason", "vishwakarma", "தொழில்", "கடன்", "கைவினைஞர்", "व्यापार", "लोन", "ऋण", "कारीगर", "दुकान", "kadan", "thozhil", "వ్యాపారం", "రుణం", "లోన్", "దుకాణం", "వడ్రంగి", "విశ్వకర్మ", "వ్యాపార", "ವ್ಯಾಪಾರ", "ಸಾಲ", "ಅಂಗಡಿ", "ಕಸುಬು", "ವಿಶ್ವಕರ್ಮ", "ಕುಶಲಕರ್ಮಿ")):
        categories.append("business")
        if any(k in lower for k in ("artisan", "carpenter", "tailor", "barber", "potter", "mason", "vishwakarma", "கைவினைஞர்", "தச்சர்", "कारीगर", "दर्जी", "వడ్రంగి", "విశ్వకర్మ", "ಕುಶಲಕರ್ಮಿ", "ವಿಶ್ವಕರ್ಮ")):
            profile.setdefault("occupation", "artisan")
        else:
            profile.setdefault("occupation", "self_employed")
    if any(k in lower for k in ("job", "work", "employment", "100 day", "mgnrega", "nrega", "wage", "labour", "வேலை", "கூலி", "रोजगार", "काम", "मनरेगा", "मजदूरी", "velai", "ఉద్యోగం", "పని", "కూలి", "ఉపాధి", "నరేగా", "ಕೆಲಸ", "ಉದ್ಯೋಗ", "ಕೂಲಿ", "ನರೇಗಾ")):
        categories.append("employment")
        profile.setdefault("occupation", "rural_worker")

    # State clues
    states_map = {
        "tamil nadu": "Tamil Nadu",
        "tamilnadu": "Tamil Nadu",
        "tn": "Tamil Nadu",
        "தமிழ்நாடு": "Tamil Nadu",
        "तमिलनाडु": "Tamil Nadu",
        "chennai": "Tamil Nadu",
        "madurai": "Tamil Nadu",
        "coimbatore": "Tamil Nadu",
        "kerala": "Kerala",
        "karnataka": "Karnataka",
        "ಕರ್ನಾಟಕ": "Karnataka",
        "andhra": "Andhra Pradesh",
        "ఆంధ్ర": "Andhra Pradesh",
        "telangana": "Telangana",
        "తెలంగాణ": "Telangana",
        "maharashtra": "Maharashtra",
        "uttar pradesh": "Uttar Pradesh",
        "bihar": "Bihar",
        "rajasthan": "Rajasthan",
        "gujarat": "Gujarat",
        "west bengal": "West Bengal",
        "madhya pradesh": "Madhya Pradesh",
        "odisha": "Odisha",
        "punjab": "Punjab",
        "assam": "Assam",
    }
    for token, state_name in states_map.items():
        if re.search(rf"\b{re.escape(token)}\b", lower) if token.isascii() else token in lower:
            profile["state"] = state_name
            break

    # Auto-infer Tamil Nadu if user asked specifically for TN schemes
    if any(k in lower for k in ("magalir", "kmut", "pudhumai", "pudumai", "புதுமைப் பெண்", "கலைஞர் மகளிர்")):
        profile.setdefault("state", "Tamil Nadu")

    # Rural clue
    if any(k in lower for k in ("rural", "village", "panchayat", "gram", "கிராமம்", "गांव", "ग्रामीण", "గ్రామం", "పల్లె", "ಗ್ರಾಮ", "ಹಳ್ಳಿ")):
        profile["is_rural"] = "yes"

    # Age extraction (simple safe pattern like "age 22" or "22 years")
    age_match = re.search(r"\b(?:age|aged|வயது|उम्र)\s*(\d{1,2})\b|\b(\d{1,2})\s*(?:years old|yr old|yrs old)\b", lower)
    if age_match:
        age_val = int(age_match.group(1) or age_match.group(2))
        if 0 <= age_val <= 100:
            profile["age"] = age_val

    # Missing-information detection (so AI knows what to ask gently)
    missing = []
    if not profile.get("state"):
        missing.append("state")
    if not profile.get("occupation") and not categories:
        missing.append("occupation")
    if not profile.get("income_range"):
        missing.append("income_range")
    if not profile.get("age_range") and profile.get("age") is None:
        missing.append("age_range")

    return {
        "intent": intent,
        "categories": categories,
        "extracted_profile": profile,
        "missing_info": missing,
    }


def format_missing_info_question(missing_fields: list[str], lang: str = "en") -> str:
    """Return one short, friendly follow-up question asking for missing details."""
    if not missing_fields:
        return ""
    key = lang.strip().lower()[:2] if lang else "en"
    all_labels = {
        "en": {
            "state": "your state",
            "occupation": "your role (student, farmer, worker, homemaker, or business)",
            "income_range": "your approximate annual family income",
            "age_range": "your age range",
        },
        "ta": {
            "state": "உங்கள் மாநிலம்",
            "occupation": "உங்கள் தொழில் (மாணவர், விவசாயி, தொழிலாளி, இல்லத்தரசி)",
            "income_range": "ஆண்டு குடும்ப வருமானம்",
            "age_range": "உங்கள் வயது வரம்பு",
        },
        "hi": {
            "state": "आपका राज्य",
            "occupation": "आपका काम (छात्र, किसान, मजदूर, गृहिणी या व्यापार)",
            "income_range": "वार्षिक पारिवारिक आय",
            "age_range": "आपका आयु वर्ग",
        },
        "te": {
            "state": "మీ రాష్ట్రం",
            "occupation": "మీ వృత్తి (విద్యార్థి, రైతు, కార్మికుడు, గృహిణి లేదా వ్యాపారం)",
            "income_range": "వార్షిక కుటుంబ ఆదాయం",
            "age_range": "మీ వయస్సు",
        },
        "kn": {
            "state": "ನಿಮ್ಮ ರಾಜ್ಯ",
            "occupation": "ನಿಮ್ಮ ವೃತ್ತಿ (ವಿದ್ಯಾರ್ಥಿ, ರೈತ, ಕಾರ್ಮಿಕ, ಗೃಹಿಣಿ ಅಥವಾ ವ್ಯಾಪಾರ)",
            "income_range": "ವಾರ್ಷಿಕ ಕುಟುಂಬ ಆದಾಯ",
            "age_range": "ನಿಮ್ಮ ವಯಸ್ಸು",
        },
    }
    if key not in all_labels:
        key = "en"
    labels = all_labels[key]
    chosen = [labels[f] for f in missing_fields[:3] if f in labels]
    if not chosen:
        return ""
    joined = ", ".join(chosen)
    templates = {
        "en": f"To narrow these down further, please share {joined} (never share Aadhaar, bank details, or OTP).",
        "ta": f"மேலும் துல்லியமாக உதவ, {joined} ஆகியவற்றைத் தெரிவிக்கவும் (ஆதார், வங்கி எண், OTP பகிர வேண்டாம்).",
        "hi": f"बेहतर सुझाव के लिए कृपया {joined} बताएं (आधार, बैंक विवरण या OTP कभी न साझा करें)।",
        "te": f"మరింత ఖచ్చితంగా సూచించడానికి దయచేసి {joined} తెలియజేయండి (ఆధార్, బ్యాంక్ వివరాలు, OTP పంచుకోవద్దు).",
        "kn": f"ಇನ್ನಷ್ಟು ನಿಖರವಾಗಿ ತಿಳಿಸಲು ದಯವಿಟ್ಟು {joined} ತಿಳಿಸಿ (ಆಧಾರ್, ಬ್ಯಾಂಕ್ ವಿವರ, OTP ಹಂಚಿಕೊಳ್ಳಬೇಡಿ).",
    }
    return templates[key]
