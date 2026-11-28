"""
CatalogSnap AI — FastAPI Backend Server
Team devx | Solo Builder: Jaydeep Dey
Unstop AI x E-Commerce Buildathon (Round 2 Prototype)
"""
import csv
import io
import os
from typing import Dict, Any
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool
import whatsapp
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from PIL import UnidentifiedImageError

from ai_engine import generate_marketplace_listing
from compliance import auto_fix_listing, evaluate_compliance
from database import CatalogDatabase
from image_processor import process_product_image

load_dotenv()

app = FastAPI(
    title="CatalogSnap AI — Team devx",
    description="Multimodal AI copilot converting raw smartphone photos into marketplace-ready, compliant, multilingual e-commerce listings.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
SAMPLES_DIR = os.path.join(STATIC_DIR, "samples")

GEN_DIR = os.path.join("/tmp" if not os.access(BASE_DIR, os.W_OK) else BASE_DIR, "generated")
os.makedirs(GEN_DIR, exist_ok=True)
MAX_UPLOAD = 10 * 1024 * 1024
db = CatalogDatabase()

SAMPLE_MAP = {
    "bottle": ("sample_bottle.png", "Insulated Water Bottle"),
    "headphones": ("sample_headphones.png", "Wireless Headphones"),
    "sneaker": ("sample_sneaker.png", "Mesh Running Sneaker"),
}


class AutoFixRequest(BaseModel):
    marketplace: str
    listing: Dict[str, Any]
    image_meta: Dict[str, Any]


class ExportCsvRequest(BaseModel):
    marketplace: str
    listing: Dict[str, Any]
    compliance_score: int


@app.get("/api/health")
def health_check():
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    gemini_ready = bool(api_key and api_key != "your_gemini_api_key_here")
    return {
        "status": "ok",
        "team": "devx",
        "builder": "Jaydeep Dey",
        "database_engine": db.engine_name,
        "gemini_configured": gemini_ready,
        "whatsapp": {
            "enabled": True,
            "number": os.getenv("WHATSAPP_DISPLAY_NUMBER", ""),
            "join_code": os.getenv("WHATSAPP_JOIN_CODE", ""),
        },
    }


@app.post("/api/generate")
async def generate_catalog(
    marketplace: str = Form("Amazon"),
    file: UploadFile = File(...),
):
    if marketplace not in ("Amazon", "Flipkart", "Meesho"):
        marketplace = "Amazon"

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")

    if len(image_bytes) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="Image too large (max 10 MB).")
    try:
        return await run_in_threadpool(_run_pipeline, image_bytes, marketplace, file.filename or "upload.png")
    except UnidentifiedImageError:
        raise HTTPException(status_code=400, detail="That file isn't a readable image. Use JPG or PNG.")


@app.post("/api/generate-sample")
def generate_from_sample(
    sample_id: str = Form("bottle"),
    marketplace: str = Form("Amazon"),
):
    if marketplace not in ("Amazon", "Flipkart", "Meesho"):
        marketplace = "Amazon"
    if sample_id not in SAMPLE_MAP:
        raise HTTPException(status_code=404, detail="Unknown sample product.")
    fname, _ = SAMPLE_MAP[sample_id]
    fpath = os.path.join(SAMPLES_DIR, fname)
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail="Sample image file missing.")
    with open(fpath, "rb") as f:
        image_bytes = f.read()
    return _run_pipeline(image_bytes, marketplace, fname)


def _run_pipeline(image_bytes: bytes, marketplace: str, filename: str) -> Dict[str, Any]:
    # Step 1: Studio white-background cleanup & validation
    img_result = process_product_image(image_bytes)

    # Step 2: Multimodal Vision-LLM SEO + Vernacular listing generation
    listing = generate_marketplace_listing(
        img_result["cleaned_bytes"],
        marketplace=marketplace,
        filename=filename,
    )

    # Step 3: Marketplace Compliance Guard (0-100 score + actionable fixes)
    compliance = evaluate_compliance(marketplace, listing, img_result["meta"])

    # Step 4: Persist to MySQL / SQLite catalog history
    listing_id = db.save_listing(marketplace, listing, compliance, img_result["meta"])
    with open(os.path.join(GEN_DIR, f"{listing_id}.png"), "wb") as f:
        f.write(img_result["cleaned_bytes"])
    for old in sorted(os.listdir(GEN_DIR), key=lambda n: os.path.getmtime(os.path.join(GEN_DIR, n)))[:-150]:
        os.remove(os.path.join(GEN_DIR, old))

    return {
        "id": listing_id,
        "marketplace": marketplace,
        "original_image": img_result["original_b64"],
        "cleaned_image": f"/api/media/{listing_id}.png",
        "image_meta": img_result["meta"],
        "listing": listing,
        "compliance": compliance,
        "database_engine": db.engine_name,
    }


@app.post("/api/autofix")
def apply_autofix(req: AutoFixRequest):
    fixed_listing = auto_fix_listing(req.marketplace, req.listing)
    updated_compliance = evaluate_compliance(req.marketplace, fixed_listing, req.image_meta)
    return {
        "listing": fixed_listing,
        "compliance": updated_compliance,
    }


@app.post("/api/compare")
def compare_marketplaces(req: AutoFixRequest):
    """Score the same listing against every marketplace at once."""
    return {mp: evaluate_compliance(mp, req.listing, req.image_meta) for mp in ("Amazon", "Flipkart", "Meesho")}


@app.get("/api/media/{listing_id}.png")
def get_media(listing_id: int):
    path = os.path.join(GEN_DIR, f"{listing_id}.png")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Image expired.")
    return FileResponse(path, media_type="image/png")


@app.post("/api/export-csv")
def export_marketplace_csv(req: ExportCsvRequest):
    """Exports a seller-ready CSV mapped to marketplace upload columns."""
    buf = io.StringIO()
    writer = csv.writer(buf)

    attrs = req.listing.get("attributes") or {}
    bullets = req.listing.get("bullet_points") or []
    translations = req.listing.get("translations") or {}

    writer.writerow([
        "Marketplace",
        "Product_Title_EN",
        "Category",
        "Material",
        "Color",
        "Suggested_Price_INR",
        "Bullet_1",
        "Bullet_2",
        "Bullet_3",
        "Bullet_4",
        "Bullet_5",
        "Description_EN",
        "Title_Hindi",
        "Title_Bengali",
        "Title_Tamil",
        "Title_Marathi",
        "Compliance_Score",
    ])

    padded_bullets = (bullets + ["", "", "", "", ""])[:5]
    writer.writerow([
        req.marketplace,
        req.listing.get("seo_title", ""),
        attrs.get("category", ""),
        attrs.get("material", ""),
        attrs.get("color", ""),
        attrs.get("suggested_price_inr", ""),
        *padded_bullets,
        req.listing.get("description", ""),
        (translations.get("Hindi") or {}).get("title", ""),
        (translations.get("Bengali") or {}).get("title", ""),
        (translations.get("Tamil") or {}).get("title", ""),
        (translations.get("Marathi") or {}).get("title", ""),
        req.compliance_score,
    ])

    buf.seek(0)
    filename = f"catalogsnap_{req.marketplace.lower()}_listing.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.get("/api/history")
def get_history():
    return {"database_engine": db.engine_name, "items": db.list_recent(limit=12)}


@app.get("/api/history/{listing_id}")
def get_history_item(listing_id: int):
    item = db.get_listing(listing_id)
    if not item:
        raise HTTPException(status_code=404, detail="Listing not found.")
    return item


whatsapp.setup(_run_pipeline)
app.include_router(whatsapp.router)

# Serve static files & main web UI
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def serve_index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))
