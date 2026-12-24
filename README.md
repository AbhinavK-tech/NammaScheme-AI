# NammaScheme AI

**Multilingual Government Scheme Discovery Assistant** — built for **Hack4Hack Code Clash 2026 Round 2** (*AI for Bharat*).

NammaScheme AI helps Indian citizens—students, farmers, women, artisans, and rural families—discover relevant government schemes in **English, Tamil (தமிழ்), Hindi (हिन्दी), and Tanglish**, check *potential* eligibility without sharing private IDs, view document checklists, listen to answers aloud, and browse cached scheme data even on patchy internet.

> **Disclaimer:** NammaScheme AI is an independent informational assistant—**NOT** an official government website. It never guarantees eligibility. Always confirm the latest rules, amounts, and deadlines on the linked official government portals. Never enter Aadhaar numbers, bank account numbers, or OTPs.

---

## Features

- **Multilingual UI & AI:** Full English, Tamil, and Hindi interface plus Tamil/Hindi/Tanglish/Hinglish question understanding.
- **Retrieval-Grounded AI Workflow:**
  `Question → Privacy Guard → Language Detection → Intent & Missing-Info Extraction → SQLite Scheme Retrieval → Eligibility Comparison → Gemini Grounded Answer (or Offline-Safe Fallback)`
- **Honest Eligibility Questionnaire:** Simple 6-field form with zero login and zero sensitive ID collection. Results are clearly labeled *Potential Match* or *More Info Needed*—never *Guaranteed*.
- **Interactive Document Checklist:** Tick off required documents for each scheme (stored only in the user's phone browser via `localStorage`).
- **Voice Input & Read-Aloud:** Browser Web Speech API (`en-IN`, `ta-IN`, `hi-IN`) with automatic text fallback if unsupported.
- **AI for Bharat – Offline & Low-Cost Optimization:**
  - Lightweight mobile-first CSS, minimal vanilla JS, large touch targets, high contrast.
  - Service Worker (`sw.js`) + `localStorage` scheme caching with explicit offline timestamp banners.
  - Clearly distinguishes cached offline data from live AI answers.
- **Privacy Guard:** Detects and blocks accidental Aadhaar numbers, bank account numbers, IFSC codes, or OTPs before they ever reach Gemini.

---

## Folder Structure

```text
nammascheme-ai/
├── app.py                     # Main Flask server, 5 screens, API routes, rate limiter
├── requirements.txt           # Minimal Python dependencies
├── .env.example               # Template for optional API keys
├── .gitignore                 # Keeps .env and local DB out of Git
├── data/
│   └── schemes.json           # 12 verified Central & Tamil Nadu government schemes
├── services/
│   ├── __init__.py
│   ├── language_service.py    # Language detection, UI text, Tanglish intent, privacy guard
│   ├── scheme_service.py      # SQLite setup, multilingual search, eligibility matcher
│   └── ai_service.py          # Retrieval-grounded Gemini integration + safe fallback
├── templates/
│   ├── base.html              # Header, language selector, offline banner, footer
│   ├── index.html             # Screen 1: Home page & search
│   ├── chat.html              # Screen 2: AI Assistant (text + voice)
│   ├── eligibility.html       # Screen 3: Eligibility questionnaire
│   ├── results.html           # Screen 4: Potential scheme matches
│   └── scheme.html            # Screen 5: Scheme details & document checklist
├── static/
│   ├── css/style.css          # Lightweight, high-contrast mobile-first styles
│   ├── js/app.js              # Offline cache, voice STT/TTS, chat, checklist
│   ├── sw.js                  # Service Worker for patchy internet
│   └── manifest.json          # PWA manifest
├── tests/
│   └── test_app.py            # Automated pytest suite
└── README.md
```

---

## Beginner Setup Guide (Windows PowerShell)

1. **Open the project folder:**
   ```powershell
   cd "D:\Project\Code Clash'26\nammascheme-ai"
   ```

2. **Create and activate a Python virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Create your `.env` file (optional, for live Gemini AI):**
   ```powershell
   Copy-Item .env.example .env
   ```
   Open `.env` and add your free key from Google AI Studio (`GEMINI_API_KEY=...`).
   - *No key yet?* That's completely fine! NammaScheme AI automatically runs in **Offline-Safe Verified DB Retrieval Mode** so every feature works right away.

5. **Run the app:**
   ```powershell
   python app.py
   ```
   Open your browser at **http://127.0.0.1:5000**

---

## Running Automated Tests

```powershell
pytest -v
```

This checks:
- Flask imports and SQLite seeding (12 verified schemes).
- All 5 screens (`/` , `/chat`, `/eligibility`, `/results`, `/scheme/pm-kisan`) in EN, TA, and HI.
- Search, category, and state filtering.
- Tamil, Hindi, and Tanglish detection.
- Privacy guard blocking Aadhaar numbers and OTPs.
- Eligibility matcher never claiming guaranteed eligibility.
- Grounded chat fallback and input validation.

---

## Deploying to Render (Free Tier)

1. Push the `nammascheme-ai` folder to a **GitHub repository** (confirm `.env` is NOT committed).
2. Go to [render.com](https://render.com) → **New + → Web Service** → connect your repo.
3. Use these settings:
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
4. Under **Environment Variables**, add:
   - `GEMINI_API_KEY` (your Gemini API key)
   - `FLASK_SECRET_KEY` (any long random string)
   - `FLASK_DEBUG` = `false`
5. Click **Create Web Service**. After build finishes, Render gives you a live HTTPS URL (HTTPS also enables browser microphone voice input on Android phones!).

### Optional Future Integration: BHASHINI
Browser Web Speech API works out-of-the-box for voice input/output with zero setup. If you later receive BHASHINI API credentials, store them in `.env` (`BHASHINI_USER_ID`, `BHASHINI_API_KEY`) and wire a server-side audio proxy inside `services/language_service.py`.

---

## Verified Government Schemes Included (12 Records)

| Scheme | Scope | Category | Official Portal |
|---|---|---|---|
| PM-KISAN | All India | Farmers | `pmkisan.gov.in` |
| PMFBY (Crop Insurance) | All India | Farmers | `pmfby.gov.in` |
| Ayushman Bharat PM-JAY | All India | Health | `beneficiary.nha.gov.in` |
| NSP Post-Matric Scholarship | All India | Students | `scholarships.gov.in` |
| PM Ujjwala Yojana (PMUY) | All India | Women | `pmuy.gov.in` |
| Sukanya Samriddhi Yojana (SSY) | All India | Women / Girl Child | `nsiindia.gov.in` |
| PM Mudra Yojana (PMMY) | All India | Business | `jansamarth.in` |
| PMAY-Gramin | All India | Housing | `pmayg.nic.in` |
| PM Vishwakarma | All India | Artisans | `pmvishwakarma.gov.in` |
| MGNREGA (100-Day Work) | All India | Rural Jobs | `nrega.nic.in` |
| Kalaignar Magalir Urimai Thogai | Tamil Nadu | Women | `kmut.tn.gov.in` |
| Pudhumai Penn Scheme | Tamil Nadu | Girl Students | `penkalvi.tn.gov.in` |

*Last verified: `2026-12-24`. Always confirm updates directly on official portals.*

---

## 2-Minute Hackathon Demo Script

**[0:00 – 0:20] The Problem (Hook)**
> "Imagine a farmer or first-generation college student in rural Tamil Nadu using a ₹7,000 Android phone on patchy 4G. Government portals are mostly English, packed with PDFs, and hard to trust. Meet **NammaScheme AI** — a multilingual, offline-friendly government scheme discovery assistant built for Bharat's next 100 million users."

**[0:20 – 0:50] Screen 1 — Multilingual Home & Search**
> Show the home page in English, then click **தமிழ்** (or **हिन्दी**). Search for `farmer` or tap the **Students** chip. Point out the clean high-contrast mobile layout and the **Online** badge.

**[0:50 – 1:20] Screen 2 — Tanglish AI Chat + Voice + Privacy Guard**
> Open **AI Assistant** and ask: `"Naan student, enakku scholarship irukka?"` (or tap the mic button).
> Highlight three things judges love:
> 1. It detects **Tanglish → தமிழ்**, searches SQLite, and responds in simple Tamil with official portal URLs.
> 2. It gently asks for **missing information** (state/income) instead of guessing.
> 3. Show the **Privacy Guard**: type `"My aadhaar is 1234 5678 9012"` — it immediately warns the user and refuses to send the ID to the AI!

**[1:20 – 1:45] Screens 3–5 — Eligibility Check → Honest Results → Document Checklist**
> Go to **Eligibility Check**, pick Tamil Nadu + Student + Female + Below ₹1L, and submit.
> Show the **Potential Match** badges (never *Guaranteed*). Open **Pudhumai Penn Scheme**, tick two documents in the interactive checklist, and tap **Listen** to hear it read aloud.

**[1:45 – 2:00] Offline Resilience & Close**
> Point to **Save All Schemes Offline** and the Service Worker offline banner — previously downloaded schemes stay readable when connectivity drops, clearly marked with their cached date.
> *"Simple, source-backed, privacy-first, and offline-ready — NammaScheme AI brings government welfare closer to every citizen."*
