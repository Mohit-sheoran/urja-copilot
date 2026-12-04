# ☀️ UrjaMitra (ऊर्जा मित्र)

**A bilingual (English / Hindi) AI buyer's copilot for Indian rooftop solar (PM Surya Ghar Muft Bijli Yojana) and agricultural solar pumps (PM-KUSUM).**

[![Live App](https://img.shields.io/badge/Live%20App-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://urja-copilot-j2wrajqvouhrjncwgzcubn.streamlit.app)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Powered by Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![License](https://img.shields.io/badge/License-All%20Rights%20Reserved-red.svg)](LICENSE)

- 🎬 **Demo Video:** [Watch Demo on Google Drive](https://drive.google.com/file/d/11AaKscxr6q5X69uoQsc2874FpRuU7kM4/view?usp=drivesdk)


🏆 Built as a solo submission for **Homingo Hackathon · Edition 01** (LLM Apps Track · Track C1: *The $15-an-hour expert*).

- 🚀 **Live App:** https://urja-copilot-j2wrajqvouhrjncwgzcubn.streamlit.app
- 🎬 **Demo Video:** <ADD_YOUR_DEMO_VIDEO_LINK>
- 📐 **System Design:** See [`ARCHITECTURE.md`](ARCHITECTURE.md)

---

## 💡 Why UrjaMitra?

Most Indian solar websites are either basic calculators or lead-generation funnels that pass a buyer's phone number to installers. Homeowners and farmers still struggle to verify whether a vendor's quotation is overpriced, missing mandatory **DCR / ALMM** compliance, or sized incorrectly for their sanctioned load or borewell depth.

UrjaMitra acts as an independent buyer-side auditor: **deterministic Python handles every rupee, subsidy slab, payback period, and benchmark check first**, while **Gemini handles vision OCR, roof shading review, plain-language engineering audits, and bilingual paperwork**.

---

## ✨ Key Features

- 🏠 **PM Surya Ghar Rooftop Sizing & Subsidies:** Calculates recommended kW capacity, central/state subsidies, net cost, payback period, and 25-year cumulative savings from monthly bill, roof area, and sanctioned load.
- 🚜 **PM-KUSUM Agricultural Pump Mode:** Sizes solar water pumps by horsepower (HP) and borewell depth (ft), updating MNRE benchmark costs, central/state subsidies, and 25-year net savings live.
- 📸 **Vendor Quote Photo OCR & Markup Audit:** Extracts structured quotation fields (gross cost, capacity, panel/inverter specs, DCR, ALMM, earthing/SPD) via Gemini Vision JSON schema, then runs deterministic Python rules to flag markups and capacity mismatches.
- 🤖 **AI Engineering & Compliance Report:** Generates concise or detailed actionable audits with live latency and token-efficiency tracking, plus a zero-API **Demo Mode** for instant deterministic previews.
- 🏢 **Installer & EPC Credibility Audit:** Verifies solar vendor legitimacy and institutional footprint using the **Crustdata API** alongside a 5-step subsidy & installation roadmap.
- 🛰️ **Roof Shading Analyzer & Local Installer Lookup:** Reviews uploaded roof photos for shading/obstacles via Gemini Vision and searches local solar/agri-pump installers by Indian PIN code.
- 📊 **25-Year Cashflow Projection & Bill of Materials:** Interactive Plotly cumulative cashflow chart paired with a standard BoM checklist.
- 📝 **DISCOM Application Letter & Policy Q&A:** Generates downloadable application drafts with AI wording polish that preserves every numeric figure verbatim, plus an English/Hindi solar policy assistant.
- ✅ **Built-in Automated Accuracy Suite:** Includes a 15-check verification suite (`eval_urjamitra.py`) validating rooftop slabs, PM-KUSUM caps, and quote audit rules before AI runs.

---

## 🛠️ Tech Stack & Architecture

- 🖥️ **Frontend & Visualization:** Python, Streamlit, Plotly
- 🧠 **LLM & Vision:** Google GenAI SDK (`google-genai`) with automatic fallback across active Gemini 3 Flash models (`gemini-3.5-flash-lite`, `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.1-flash-lite`) and response caching
- 🔍 **Vendor Intelligence:** Crustdata B2B API
- 🧮 **Core Rule Engine:** Deterministic Python calculations (`core/solar_engine.py`) separated from the LLM layer (`core/ai_layer.py`) so financial math is never hallucinated

### 📂 Project Structure

```text
urja-copilot/
├── app.py                  # Main Streamlit application & bilingual UI
├── core/
│   ├── ai_layer.py         # Gemini Vision OCR, audit generation, caching & fallback
│   ├── config.py           # State tariffs, subsidy rules & benchmark constants
│   ├── solar_engine.py     # Deterministic sizing, subsidy, ROI & quote-audit math
│   ├── styles.py           # Custom UI styling
│   └── vendor_audit.py     # Crustdata installer verification integration
├── eval_urjamitra.py       # Automated deterministic accuracy test suite
├── ARCHITECTURE.md         # Detailed architecture & data-flow documentation
├── requirements.txt        # Python dependencies
└── LICENSE                 # Copyright & hackathon evaluation terms
```

---

## ⚡ Local Setup

1. **Clone the repository and install dependencies:**
   ```bash
   git clone [https://github.com/Mohit-sheoran/urja-copilot.git](https://github.com/Mohit-sheoran/urja-copilot.git)
   cd urja-copilot
   pip install -r requirements.txt
   ```

2. **Configure API secrets** in `.streamlit/secrets.toml`:
   ```toml
   GEMINI_API_KEY = "your_gemini_api_key"
   CRUSTDATA_API_KEY = "your_crustdata_api_key"
   ```

3. **Run the app:**
   ```bash
   streamlit run app.py
   ```

4. **Run the deterministic accuracy suite:**
   ```bash
   python eval_urjamitra.py
   ```

---

## 🤝 AI Tools, APIs & Credits

- ✨ **Google Gemini API (`google-genai`):** Powers quotation photo structured extraction, roof shading analysis, engineering audit insights, letter wording polish, and bilingual policy Q&A.
- 🔎 **Crustdata API:** Powers solar installer and EPC vendor credibility checks.
- 📦 **Open-Source Libraries:** Built with Streamlit, Plotly, and Python standard libraries.
- 🙌 **Development Transparency:** This project was developed with AI coding assistance from **Google Gemini**. All product design, Indian solar policy and subsidy rules (PM Surya Ghar & PM-KUSUM), deterministic audit logic, UI workflows, and evaluation checks were designed, integrated, and verified by the author.

---

## 📜 Copyright & License

© 2026 Mohit. **All Rights Reserved.**

See the [`LICENSE`](LICENSE) file for full terms. Unauthorized copying, modification, redistribution, commercial use, or public deployment of this software, via any medium, is strictly prohibited without prior written permission from the copyright holder.

⚖️ Permission is granted to **Homingo Hackathon · Edition 01** organizers and judges solely to view, clone, and test this repository for competition evaluation.
