# CatalogSnap AI — Team devx

> **From a single raw smartphone photo to a studio-cleaned, SEO-optimized, multilingual, and policy-compliant marketplace listing in 15 seconds.**

Built solo by **Jaydeep Dey** (**Team devx**) for the **Unstop AI x E-Commerce Buildathon**.

---

## The Problem
Indian MSME and SMB sellers spend 30–45 minutes per SKU manually writing SEO titles, cleaning product backgrounds, translating copy for regional shoppers, and fixing rejected Amazon/Flipkart/Meesho listings—or pay agencies ₹500–₹2,000 per SKU.

## Key Features
1. **Automated Studio Image Cleanup:** Uses `rembg` + `Pillow` to isolate products onto a pure-white (`#FFFFFF`) 1000×1000px marketplace canvas with a live Before/After preview.
2. **Multimodal SEO Listing Engine:** Powered by **Gemini Multimodal API (`google-genai`)** with strict Pydantic JSON schemas to extract attributes (category, material, color, suggested INR price), SEO titles, and 5 bullet points.
3. **Marketplace Compliance Guard (Key Innovation):** Audits image and text against **Amazon, Flipkart, and Meesho** policies (title limits, prohibited claims, pure-white background, resolution) and outputs a **0–100 Compliance Score** with **1-Click Auto-Fix**.
4. **Vernacular-First Localization:** Generates natural regional listings in **English, Hindi, Bengali, Tamil, and Marathi**.
5. **1-Click CSV Export & Catalog History:** Exports marketplace-mapped CSV files and persists catalog history in **MySQL** (with automatic local **SQLite** fallback).
6. **Quick-Test Sample Mode:** Includes 3 built-in sample products so judges can test the full pipeline in one click.

---

## Architecture
```
[Raw Smartphone Photo]
        │
        ▼
[image_processor.py]  ──► rembg + Pillow (Pure-White #FFFFFF Studio Canvas)
        │
        ▼
[ai_engine.py]        ──► Gemini Multimodal API (Strict Pydantic JSON + 4 Indian Languages)
        │
        ▼
[compliance.py]       ──► Amazon / Flipkart / Meesho Rule Engine (0-100 Score + Auto-Fix)
        │
        ▼
[database.py + UI]    ──► MySQL / SQLite Catalog History + 1-Click Marketplace CSV Export
```

---

## Quick Start (Windows / Local)

```bash
# 1. Clone the repository
git clone https://github.com/deyjaydeep40-arch/catalogsnap-ai.git
cd catalogsnap-ai

# 2. Create & activate virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
copy .env.example .env
# Open .env and add your GEMINI_API_KEY (and optional MySQL credentials)

# 5. Run the FastAPI server
uvicorn main:app --reload
```
Open **http://127.0.0.1:8000** in your browser.

### Optional: MySQL Setup
Run `schema.sql` in **MySQL Workbench** or CLI, then fill in `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` in `.env`. If left blank, the app automatically uses local SQLite with zero configuration.

---

## Live Deployment (Render / Railway)
1. Push this folder to your GitHub repository.
2. Create a new **Web Service** on [Render](https://render.com) connected to your repo.
3. **Build Command:** `pip install -r requirements.txt`
4. **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add `GEMINI_API_KEY` under **Environment Variables** and deploy!

---
## WhatsApp bot (Twilio)
1. Twilio Console > Messaging > Try WhatsApp > join the sandbox from your phone.
2. Sandbox settings > "When a message comes in": `https://YOUR-APP.onrender.com/api/whatsapp` (POST).
3. On Render set `PUBLIC_BASE_URL`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` (optional: `WHATSAPP_DISPLAY_NUMBER`, `WHATSAPP_JOIN_CODE` to show them on the site).
4. Send a product photo with a caption like `flipkart hindi`. Without `TWILIO_ACCOUNT_SID` the bot replies synchronously (fine for demos).

## Notes
- `rembg` is opt-in (`USE_REMBG=1`, then `pip install rembg onnxruntime`); the default Pillow cutout runs on free 512 MB hosts.
- Free Render disks are ephemeral: history and generated images reset on redeploy.
