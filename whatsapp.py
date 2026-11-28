"""
CatalogSnap AI - WhatsApp bot (Twilio WhatsApp Sandbox / Business API).
Seller sends a product photo (caption = marketplace and/or language) -> gets the
listing, compliance score and the studio-clean image back in the same chat.
"""
import base64, hashlib, hmac, os
from xml.sax.saxutils import escape
import httpx
from fastapi import APIRouter, BackgroundTasks, Request, Response

router = APIRouter()
_run = None  # injected by main.py: fn(image_bytes, marketplace, filename) -> dict

LANGS = ["hindi", "bengali", "tamil", "marathi"]
HELP = ("👋 *CatalogSnap AI*\nSend a product photo and I'll reply with a studio-clean image, "
        "SEO listing and marketplace compliance score.\n\nAdd a caption to choose:\n"
        "• amazon / flipkart / meesho\n• hindi / bengali / tamil / marathi")


def setup(run_pipeline):
    global _run
    _run = run_pipeline


def _base(req: Request) -> str:
    return (os.getenv("PUBLIC_BASE_URL") or str(req.base_url)).rstrip("/")


def _valid_signature(req: Request, form: dict) -> bool:
    token = os.getenv("TWILIO_AUTH_TOKEN", "")
    if not token or os.getenv("TWILIO_SKIP_SIGNATURE") == "1":
        return True
    data = _base(req) + req.url.path + "".join(k + form[k] for k in sorted(form))
    mac = base64.b64encode(hmac.new(token.encode(), data.encode(), hashlib.sha1).digest()).decode()
    return hmac.compare_digest(mac, req.headers.get("X-Twilio-Signature", ""))


def format_reply(res: dict, lang: str) -> str:
    l, c = res["listing"], res["compliance"]
    tr = (l.get("translations") or {}).get(lang.title(), {})
    icon = "✅" if c["score"] >= 85 else "⚠️" if c["score"] >= 65 else "❌"
    lines = [f"*{l['seo_title']}*", ""] + [f"• {b}" for b in l["bullet_points"]]
    a = l.get("attributes", {})
    lines += ["", f"💰 {a.get('suggested_price_inr', '')}  |  🏷️ {a.get('category', '')}",
              f"{icon} *{res['marketplace']} compliance: {c['score']}/100* - {c['grade']}"]
    fails = [x["fix"] for x in c["checks"] if x["status"] != "pass" and x["fix"]]
    lines += [f"   ↳ {f}" for f in fails[:2]]
    if tr:
        lines += ["", f"🌐 *{lang.title()}*", tr.get("title", "")] + [f"• {b}" for b in tr.get("bullets", [])]
    if "demo" in l.get("ai_mode", "") or "fallback" in l.get("ai_mode", ""):
        lines += ["", "_(demo mode - set GEMINI_API_KEY for live AI)_"]
    return "\n".join(lines)


def _twiml(body: str, media: str = "") -> Response:
    m = f"<Media>{escape(media)}</Media>" if media else ""
    return Response(f"<Response><Message><Body>{escape(body)}</Body>{m}</Message></Response>",
                    media_type="application/xml")


async def _process(form: dict, base: str):
    """Returns (text, media_url). Runs the pipeline in a worker thread."""
    from starlette.concurrency import run_in_threadpool
    caption = (form.get("Body") or "").lower()
    mp = next((m for m in ("Amazon", "Flipkart", "Meesho") if m.lower() in caption), "Amazon")
    lang = next((x for x in LANGS if x in caption), "hindi")
    if int(form.get("NumMedia", "0") or 0) < 1:
        return HELP, ""
    sid, tok = os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN")
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as c:
            r = await c.get(form["MediaUrl0"], auth=(sid, tok) if sid and tok else None)
            r.raise_for_status()
        res = await run_in_threadpool(_run, r.content, mp, "whatsapp.jpg")
        return format_reply(res, lang), f"{base}{res['cleaned_image']}"
    except Exception as exc:
        return f"Sorry, I couldn't process that image ({type(exc).__name__}). Please send a clear JPG/PNG photo.", ""


async def _send_rest(to: str, text: str, media: str):
    sid, tok = os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN")
    data = {"From": os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886"), "To": to, "Body": text[:1500]}
    if media:
        data["MediaUrl"] = media
    async with httpx.AsyncClient(timeout=30) as c:
        await c.post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json", data=data, auth=(sid, tok))


async def _bg(form: dict, base: str):
    text, media = await _process(form, base)
    await _send_rest(form["From"], text, media)


@router.post("/api/whatsapp")
async def whatsapp_webhook(req: Request, bg: BackgroundTasks):
    form = dict((await req.form()).items())
    if not _valid_signature(req, form):
        return Response("invalid signature", status_code=403)
    base = _base(req)
    if os.getenv("TWILIO_ACCOUNT_SID") and os.getenv("TWILIO_AUTH_TOKEN"):
        # Reply asynchronously so slow AI calls never hit Twilio's 15s webhook timeout
        has_media = int(form.get("NumMedia", "0") or 0) > 0
        bg.add_task(_bg, form, base)
        return _twiml("📸 Got it! Building your listing - ~15 seconds..." if has_media else HELP)
    text, media = await _process(form, base)  # sandbox/no-REST mode: synchronous TwiML reply
    return _twiml(text, media)
