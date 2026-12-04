# ☀️ UrjaMitra (ऊर्जा मित्र)

**A bilingual (English / Hindi) AI buyer's copilot for Indian rooftop solar (PM Surya Ghar Muft Bijli Yojana) and agricultural solar pumps (PM-KUSUM).**

[![Live App](https://img.shields.io/badge/Live%20App-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://urja-copilot-j2wrajqvouhrjncwgzcubn.streamlit.app)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Powered by Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![License](https://img.shields.io/badge/License-All%20Rights%20Reserved-red.svg)](LICENSE)

🏆 Built as a solo submission for **Homingo Hackathon · Edition 01** (LLM Apps Track · Track C1: *The $15-an-hour expert*).

- 🚀 **Live App:** https://urja-copilot-j2wrajqvouhrjncwgzcubn.streamlit.app
- 🎬 **Demo Video:** [Watch Demo on Google Drive](https://drive.google.com/file/d/11AaKscxr6q5X69uoQsc2874FpRuU7kM4/view?usp=drivesdk)
- 📐 **System Design:** See [`ARCHITECTURE.md`](ARCHITECTURE.md)

---

## 💡 Why UrjaMitra?

Most Indian solar websites are either basic calculators or lead-generation funnels that pass a buyer's phone number to installers. Homeowners and farmers still struggle to verify whether a vendor's quotation is overpriced, missing mandatory **DCR / ALMM** compliance, or sized incorrectly for their sanctioned load or borewell depth.

UrjaMitra acts as an independent buyer-side auditor: **deterministic Python handles every rupee, subsidy slab, payback period, and benchmark check first**, while **Gemini handles vision OCR, preliminary roof obstacle screening, plain-language engineering audits, and bilingual drafting**.

---

## ✨ Key Features

- 🏠 **PM Surya Ghar Rooftop Sizing & Subsidies:** Calculates recommended kW capacity, central CFA slabs, net cost, payback period, and 25-year cumulative savings from monthly bill, roof area, and sanctioned load.
- 🚜 **PM-KUSUM Agricultural Pump Mode + Readiness Checklist:** Sizes solar water pumps (Component-B & Component-C) by horsepower (HP) and borewell depth (ft), alongside a state rate-card and document-readiness checklist (Jamabandi/Khasra match, DBT-seeded account).
- 📸 **Vendor Quote Photo OCR + Human-in-the-Loop Confirmation:** Extracts structured quotation fields via Gemini Vision JSON schema, lets the user confirm/correct the extracted Rupee total and capacity before calculation, and runs deterministic Python markup & DCR/ALMM/SPD checks.
- 🤖 **AI Engineering Audit with Live API Telemetry:** Generates concise or detailed actionable audits displaying real Gemini API `usage_metadata` token counts (`prompt`, `candidates`, `thoughts`, `total`), plus a zero-API **Demo Mode** and **Smart-Skip** toggle.
- 🏢 **Installer Screening + Official Portal Links:** Screens corporate EPC records via the **Crustdata B2B API**, paired with clear local-dealer fallback guidance and direct links to the official **PM Surya Ghar** (Registered & Deactivated Vendors) and **PM-KUSUM** portals.
- 🛰️ **Preliminary Rooftop Obstacle Screening:** Reviews uploaded terrace photos via Gemini Vision for obvious shading obstacles (water tanks, parapets, trees) with explicit on-site survey reminders.
- 📊 **25-Year Cashflow Projection & Bill of Materials:** Interactive Plotly cumulative cashflow chart paired with a standard MNRE/BIS BoM checklist.
- 📝 **Figure-Locked DISCOM Letter & Policy Q&A:** Drafts formal DISCOM/SNA request letters with **programmatic regex digit-locking** (automatically rejects and reverts any AI edit that changes a number), plus an English/Hindi policy Q&A tab.
- ✅ **Built-in Automated Accuracy Suite (15/15 Checks):** Includes a 15-case CLI and in-app verification suite (`eval_urjamitra.py`) validating rooftop slabs, PM-KUSUM caps, and quote-audit rules.

---

## 🛠️ Tech Stack & Architecture

- 🖥️ **Frontend & Visualization:** Python, Streamlit, Plotly
- 🧠 **LLM & Vision:** Google GenAI SDK (`google-genai`) with fast 3-model failover (`gemini-3.5-flash-lite`, `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.1-flash-lite`), SHA-256 bounded image caching (`max_entries`), and live `usage_metadata` telemetry
- 🔍 **Vendor Intelligence:** Crustdata B2B API + direct verification links to `pmsuryaghar.gov.in` and `pmkusum.mnre.gov.in`
- 🧮 **Core Rule Engine:** Deterministic Python calculations (`core/solar_engine.py`) separated from the LLM layer (`core/ai_layer.py`), with regex numeric verification on polished letters

### 📂 Project Structure

```text
urja-copilot/
├── app.py                  # Main Streamlit application & bilingual UI
├── core/
│   ├── ai_layer.py         # Gemini Vision OCR, real usage_metadata, digit-lock & bounded cache
│   ├── config.py           # Versioned state tariffs, subsidy rules & official portal metadata
│   ├── solar_engine.py     # Deterministic sizing, subsidy, ROI & quote-audit math
│   ├── styles.py           # Custom UI styling
│   └── vendor_audit.py     # Crustdata installer screening & sample PIN directory
├── eval_urjamitra.py       # Automated 15-check deterministic accuracy suite
├── ARCHITECTURE.md         # Detailed architecture & data-flow documentation
├── requirements.txt        # Python dependencies
└── LICENSE                 # Copyright & hackathon evaluation terms
