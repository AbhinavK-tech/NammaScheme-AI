import re

LANGUAGE_SCRIPTS = {
    "ta": r"[\u0B80-\u0BFF]",
    "hi": r"[\u0900-\u097F]",
    "te": r"[\u0C00-\u0C7F]",
    "kn": r"[\u0C80-\u0CFF]"
}

def detect_language(text, preferred="en"):
    text = text.strip()

    for language, pattern in LANGUAGE_SCRIPTS.items():
        if re.search(pattern, text):
            return language

    # Roman-script input is ambiguous.
    # Respect the user's selected language instead
    # of incorrectly guessing Hinglish.
    return preferred if preferred in [
        "en", "ta", "hi", "te", "kn"
    ] else "en"
