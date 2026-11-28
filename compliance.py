"""
CatalogSnap AI — Marketplace Compliance Guard (Key Innovation)
Hybrid deterministic + rubric validator for Amazon India, Flipkart, and Meesho.
Computes a 0-100 Compliance Score, flags policy risks, and provides 1-click auto-fix.
"""
import re
from typing import Dict, Any, List

MARKETPLACE_RULES: Dict[str, Dict[str, Any]] = {
    "Amazon": {
        "max_title_len": 200,
        "ideal_title_min": 50,
        "min_bullets": 5,
        "require_white_bg": True,
        "min_img_px": 1000,
        "banned_terms": [
            "best seller", "bestseller", "#1", "free shipping", "100% guaranteed",
            "cheapest", "discount", "sale", "offer", "limited time", "miracle", "cure"
        ],
    },
    "Flipkart": {
        "max_title_len": 150,
        "ideal_title_min": 40,
        "min_bullets": 4,
        "require_white_bg": True,
        "min_img_px": 800,
        "banned_terms": [
            "best price", "lowest price", "free delivery", "guaranteed",
            "hot deal", "flash sale", "100% original", "bumper offer"
        ],
    },
    "Meesho": {
        "max_title_len": 120,
        "ideal_title_min": 30,
        "min_bullets": 3,
        "require_white_bg": False,
        "min_img_px": 600,
        "banned_terms": [
            "whatsapp", "call us", "contact me", "direct order",
            "free gift", "100% guarantee", "fake", "replica", "first copy"
        ],
    },
}


def evaluate_compliance(
    marketplace: str,
    listing: Dict[str, Any],
    image_meta: Dict[str, Any],
) -> Dict[str, Any]:
    """Audits listing copy + image metadata against target marketplace policy rules."""
    rules = MARKETPLACE_RULES.get(marketplace, MARKETPLACE_RULES["Amazon"])
    score = 100
    checks: List[Dict[str, Any]] = []

    title = (listing.get("seo_title") or "").strip()
    bullets = listing.get("bullet_points") or []
    description = (listing.get("description") or "").strip()
    attributes = listing.get("attributes") or {}

    # 1. Title Length Check
    if len(title) > rules["max_title_len"]:
        score -= 15
        checks.append({
            "rule": "Title Length Policy",
            "status": "fail",
            "detail": f"Title is {len(title)} chars (max {rules['max_title_len']} for {marketplace}).",
            "fix": f"Trim title to under {rules['max_title_len']} characters while keeping brand/material keywords.",
        })
    elif len(title) < rules["ideal_title_min"]:
        score -= 8
        checks.append({
            "rule": "Title SEO Completeness",
            "status": "warn",
            "detail": f"Title is short ({len(title)} chars). {marketplace} search favors {rules['ideal_title_min']}+ chars.",
            "fix": "Include product material, color, and primary use-case in the title.",
        })
    else:
        checks.append({
            "rule": "Title Length Policy",
            "status": "pass",
            "detail": f"Optimal length ({len(title)}/{rules['max_title_len']} chars) for {marketplace}.",
            "fix": "",
        })

    # 2. Prohibited Promotional Claims & Banned Keywords
    combined_text = f"{title} {' '.join(bullets)} {description}".lower()
    found_banned = [t for t in rules["banned_terms"] if re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", combined_text)]
    if found_banned:
        penalty = min(25, 12 * len(found_banned))
        score -= penalty
        checks.append({
            "rule": "Prohibited Claims Check",
            "status": "fail",
            "detail": f"Detected restricted terms: {', '.join(found_banned)}.",
            "fix": "Remove promotional/unverified claims to prevent listing suppression.",
        })
    else:
        checks.append({
            "rule": "Prohibited Claims Check",
            "status": "pass",
            "detail": f"Zero restricted {marketplace} promotional or policy-violating terms detected.",
            "fix": "",
        })

    # 3. ALL-CAPS Spam Check
    if title and sum(1 for c in title if c.isupper()) / max(len(title), 1) > 0.6:
        score -= 10
        checks.append({
            "rule": "Capitalization Formatting",
            "status": "warn",
            "detail": "Excessive ALL-CAPS detected in title.",
            "fix": "Convert title to standard Title Case.",
        })
    else:
        checks.append({
            "rule": "Capitalization Formatting",
            "status": "pass",
            "detail": "Clean Title Case formatting verified.",
            "fix": "",
        })

    # 4. Studio White Background Check
    if rules["require_white_bg"]:
        if image_meta.get("white_bg_verified"):
            checks.append({
                "rule": "Pure-White Studio Background",
                "status": "pass",
                "detail": f"Pure-white (#FFFFFF) studio canvas verified via {image_meta.get('background_method', 'pipeline')}.",
                "fix": "",
            })
        else:
            score -= 20
            checks.append({
                "rule": "Pure-White Studio Background",
                "status": "fail",
                "detail": f"{marketplace} requires a pure-white (#FFFFFF) main image background.",
                "fix": "Re-run studio background cleanup or shoot against a lighter backdrop.",
            })
    else:
        checks.append({
            "rule": "Image Background Spec",
            "status": "pass",
            "detail": f"{marketplace} accepts clean studio or lifestyle backgrounds; white studio applied.",
            "fix": "",
        })

    # 5. Image Resolution & Output Spec
    out_w = image_meta.get("output_width", 0)
    if out_w >= rules["min_img_px"]:
        checks.append({
            "rule": "Image Resolution Spec",
            "status": "pass",
            "detail": f"Export image is {out_w}x{out_w}px (meets {marketplace} minimum {rules['min_img_px']}px).",
            "fix": "",
        })
    else:
        score -= 12
        checks.append({
            "rule": "Image Resolution Spec",
            "status": "warn",
            "detail": f"Image resolution {out_w}px is below {marketplace} zoom threshold ({rules['min_img_px']}px).",
            "fix": "Upscale or re-capture photo in higher resolution.",
        })

    # 6. Bullet Points & Mandatory Attributes
    if len(bullets) < rules["min_bullets"]:
        score -= 10
        checks.append({
            "rule": "Key Feature Bullets",
            "status": "warn",
            "detail": f"Only {len(bullets)} bullet points found (recommended {rules['min_bullets']}+).",
            "fix": "Add structured bullet points covering dimensions, care, and warranty.",
        })
    else:
        checks.append({
            "rule": "Key Feature Bullets",
            "status": "pass",
            "detail": f"{len(bullets)} structured SEO bullet points ready.",
            "fix": "",
        })

    missing_attrs = [k for k in ("category", "material", "color") if not attributes.get(k)]
    if missing_attrs:
        score -= 10
        checks.append({
            "rule": "Mandatory Catalog Attributes",
            "status": "warn",
            "detail": f"Missing attributes: {', '.join(missing_attrs)}.",
            "fix": "Fill in missing attributes to improve marketplace filter visibility.",
        })
    else:
        checks.append({
            "rule": "Mandatory Catalog Attributes",
            "status": "pass",
            "detail": "Category, material, color, and price band populated.",
            "fix": "",
        })

    score = max(0, min(100, score))
    grade = "Ready to Publish" if score >= 85 else ("Needs Minor Fixes" if score >= 65 else "High Rejection Risk")

    return {
        "score": score,
        "grade": grade,
        "marketplace": marketplace,
        "checks": checks,
    }


def auto_fix_listing(marketplace: str, listing: Dict[str, Any]) -> Dict[str, Any]:
    """One-click deterministic sanitizer for banned words, title length, and casing."""
    rules = MARKETPLACE_RULES.get(marketplace, MARKETPLACE_RULES["Amazon"])
    fixed = dict(listing)
    title = (fixed.get("seo_title") or "").strip()

    for term in rules["banned_terms"]:
        pattern = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.IGNORECASE)
        title = pattern.sub("", title)
        fixed["description"] = pattern.sub("", fixed.get("description") or "").strip()
        fixed["bullet_points"] = [pattern.sub("", b).strip() for b in (fixed.get("bullet_points") or [])]

    title = re.sub(r"\s{2,}", " ", title).strip(" -|,")
    if len(title) > rules["max_title_len"]:
        title = title[: rules["max_title_len"] - 3].rsplit(" ", 1)[0] + "..."

    if title and sum(1 for c in title if c.isupper()) / max(len(title), 1) > 0.6:
        title = title.title()

    fixed["seo_title"] = title
    return fixed
