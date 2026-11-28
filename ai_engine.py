"""
CatalogSnap AI — Multimodal Vision & Vernacular Listing Engine
Uses the official Google GenAI SDK (`google-genai`) with strict Pydantic JSON
schemas to guarantee deterministic e-commerce outputs. Includes a high-fidelity
local fallback mode if GEMINI_API_KEY is not configured so demos never fail.
"""
import os
from typing import Dict, Any, List
from pydantic import BaseModel, Field

try:
    from google import genai
    from google.genai import types
    GENAI_SDK_AVAILABLE = True
except Exception:
    GENAI_SDK_AVAILABLE = False


class LocalizedListing(BaseModel):
    title: str = Field(description="Natural, search-friendly product title in the target language")
    bullets: List[str] = Field(description="3 to 5 concise localized bullet points")


class ProductAttributes(BaseModel):
    category: str = Field(description="Marketplace product category, e.g., Kitchen & Dining > Water Bottles")
    material: str = Field(description="Primary material, e.g., Stainless Steel, Mesh & Rubber")
    color: str = Field(description="Primary color(s)")
    suggested_price_inr: str = Field(description="Realistic Indian marketplace price range in INR, e.g., ₹599 - ₹899")
    target_audience: str = Field(description="Ideal buyer persona, e.g., Office commuters, fitness enthusiasts")


class CatalogOutputSchema(BaseModel):
    seo_title: str = Field(description="Marketplace-compliant English SEO title without banned promotional claims")
    bullet_points: List[str] = Field(description="5 crisp, benefit-driven e-commerce bullet points")
    description: str = Field(description="2-3 sentence persuasive, policy-safe product description")
    attributes: ProductAttributes
    hindi: LocalizedListing = Field(description="Natural Hindi (Devanagari) localization for Tier-2/3 Indian shoppers")
    bengali: LocalizedListing = Field(description="Natural Bengali (Bangla) localization")
    tamil: LocalizedListing = Field(description="Natural Tamil localization")
    marathi: LocalizedListing = Field(description="Natural Marathi localization")


def _demo_fallback_listing(filename: str, marketplace: str) -> Dict[str, Any]:
    """High-fidelity fallback listings for offline/no-API-key testing."""
    name = (filename or "").lower()

    if "headphone" in name or "ear" in name or "audio" in name:
        return {
            "seo_title": f"Matte Black Wireless Over-Ear Bluetooth Headphones with Cushioned Ear Cups & Gold Accents",
            "bullet_points": [
                "Deep Bass & Clear Vocals: 40mm dynamic drivers engineered for balanced music, calls, and gaming audio.",
                "All-Day Comfort Fit: Soft memory-foam ear cushions and adjustable padded headband reduce ear fatigue.",
                "Long Battery Backup: Up to 30 hours of continuous playback on a single Type-C fast charge.",
                "Dual Connectivity: Seamless Bluetooth 5.3 pairing with backup 3.5mm AUX support for laptops and phones.",
                "Foldable Travel Design: Lightweight matte-black frame with brushed gold accents fits easily in backpacks.",
            ],
            "description": "Upgrade your daily commute and work-from-home audio with these matte-black over-ear wireless headphones. Built with cushioned ear cups, crisp 40mm drivers, and long-lasting battery life for uninterrupted listening.",
            "attributes": {
                "category": "Electronics > Headphones & Audio",
                "material": "ABS Polymer, Faux Leather Cushions, Metal Hinges",
                "color": "Matte Black & Brushed Gold",
                "suggested_price_inr": "₹1,299 - ₹1,799",
                "target_audience": "Students, remote professionals, commuters",
            },
            "translations": {
                "Hindi": {
                    "title": "मैट ब्लैक वायरलेस ओवर-ईयर ब्लूटूथ हेडफ़ोन – मुलायम कुशन और 30 घंटे बैटरी बैकअप",
                    "bullets": [
                        "40mm ड्राइवर के साथ दमदार बेस और साफ साउंड क्वालिटी।",
                        "लंबे समय तक पहनने के लिए आरामदायक मेमोरी-फोम ईयर कुशन।",
                        "एक बार चार्ज करने पर 30 घंटे तक नॉन-स्टॉप म्यूजिक और कॉलिंग।",
                    ],
                },
                "Bengali": {
                    "title": "ম্যাট ব্ল্যাক ওয়্যারলেস ওভার-ইয়ার ব্লুটুথ হেডফোন – নরম কুশন ও ৩০ ঘণ্টা ব্যাটারি",
                    "bullets": [
                        "৪০ মিমি ড্রাইভার সহ স্পষ্ট সাউন্ড এবং গভীর বেস।",
                        "দীর্ঘক্ষণ ব্যবহারের জন্য আরামদায়ক মেমোরি-ফোম ইয়ার কুশন।",
                        "একবার চার্জে ৩০ ঘণ্টা পর্যন্ত একটানা গান ও কলিং সুবিধা।",
                    ],
                },
                "Tamil": {
                    "title": "மேட் பிளாக் வயர்லெஸ் ஓவர்-இயர் புளூடூத் ஹெட்ஃபோன் – 30 மணி நேர பேட்டரி",
                    "bullets": [
                        "40mm டிரைவர்களுடன் தெளிவான ஒலி மற்றும் ஆழமான பேஸ்.",
                        "நீண்ட நேரம் அணிய வசதியான மென்மையான இயர் குஷன்கள்.",
                        "ஒருமுறை சார்ஜ் செய்தால் 30 மணி நேரம் வரை பயன்படுத்தலாம்.",
                    ],
                },
                "Marathi": {
                    "title": "मॅट ब्लॅक वायरलेस ओव्हर-इअर ब्लूटूथ हेडफोन – मऊ कुशन आणि ३० तास बॅटरी",
                    "bullets": [
                        "40mm ड्रायव्हर्ससह स्पष्ट आवाज आणि दमदार बेस.",
                        "दिवसभर आरामात वापरण्यासाठी मऊ मेमरी-फोम इअर कुशन.",
                        "एका चार्जमध्ये ३० तासांपर्यंत संगीत आणि कॉलिंग.",
                    ],
                },
            },
            "ai_mode": "demo-fallback",
        }

    if "sneaker" in name or "shoe" in name or "foot" in name:
        return {
            "seo_title": "Crimson & Charcoal Breathable Mesh Running Sneakers with Cushioned EVA Sole for Men & Women",
            "bullet_points": [
                "Breathable Mesh Upper: Keeps feet cool and sweat-free during morning runs, gym workouts, and daily walks.",
                "Shock-Absorbing EVA Sole: Thick white cushioned midsole reduces heel impact on concrete and treadmill surfaces.",
                "Anti-Slip Rubber Outsole: Textured grip pattern ensures steady traction on wet and dry city roads.",
                "Lightweight Athletic Build: Ergonomic ankle collar and secure lace-up closure prevent slipping.",
                "Versatile Everyday Style: Bold crimson red and charcoal finish pairs effortlessly with sportswear or denim.",
            ],
            "description": "Designed for daily comfort and active lifestyles, these crimson and charcoal mesh running shoes combine lightweight breathability with a high-rebound cushioned sole.",
            "attributes": {
                "category": "Footwear > Sports & Running Shoes",
                "material": "Breathable Knit Mesh & EVA Foam Sole",
                "color": "Crimson Red, Charcoal & White",
                "suggested_price_inr": "₹999 - ₹1,499",
                "target_audience": "Runners, gym-goers, college students",
            },
            "translations": {
                "Hindi": {
                    "title": "क्रिमसन और चारकोल ब्रीदेबल मेश रनिंग स्नीकर्स – हल्के और आरामदायक सोल के साथ",
                    "bullets": [
                        "हवादार मेश अपर जो दौड़ते समय पैरों को ठंडा और पसीने से मुक्त रखता है।",
                        "झटका सोखने वाला हल्का EVA सोल, जिम और रोज़ाना वॉक के लिए बेहतरीन।",
                        "मजबूत एंटी-स्लिप ग्रिप जो गीली सड़कों पर भी सुरक्षित पकड़ देती है।",
                    ],
                },
                "Bengali": {
                    "title": "ক্রিমসন ও চারকোল ব্রিদেবল মেশ রানিং স্নিকার্স – হালকা ও আরামদায়ক সোল",
                    "bullets": [
                        "বাতাস চলাচলযোগ্য মেশ ফ্যাব্রিক যা পা ঠান্ডা ও ঘামমুক্ত রাখে।",
                        "নরম EVA ফোম সোল দৌড়ানো ও প্রতিদিনের হাঁটার জন্য দারুণ আরামদায়ক।",
                        "অ্যান্টি-স্লিপ রাবার গ্রিপ যা ভেজা রাস্তাতেও ভালো ভারসাম্য দেয়।",
                    ],
                },
                "Tamil": {
                    "title": "கிரிம்சன் & சார்கோல் மெஷ் ரன்னிங் ஸ்னீக்கர்ஸ் – இலகுரக குஷன் சோல்",
                    "bullets": [
                        "காற்றோட்டமான மெஷ் வடிவமைப்பு கால்களை குளிர்ச்சியாக வைத்திருக்கும்.",
                        "அதிர்வைத் தாங்கும் மென்மையான EVA சோல் நடை மற்றும் ஓட்டத்திற்கு சிறந்தது.",
                        "வழுக்காத ரப்பர் அடிப்பாகம் அனைத்து சாலைகளிலும் உறுதியான பிடிப்பைத் தரும்.",
                    ],
                },
                "Marathi": {
                    "title": "क्रिमसन आणि चारकोल ब्रीदेबल मेश रनिंग स्नीकर्स – हलके व आरामदायक सोल",
                    "bullets": [
                        "हवेशीर मेश डिझाइनमुळे पाय थंड आणि घाममुक्त राहतात.",
                        "शॉक-अ‍ॅब्झॉर्बिंग EVA सोलमुळे धावताना आणि चालताना पूर्ण आराम मिळतो.",
                        "मजबूत अँटी-स्लिप ग्रिप ओल्या रस्त्यावरही सुरक्षित पकड देते.",
                    ],
                },
            },
            "ai_mode": "demo-fallback",
        }

    return {
        "seo_title": "Navy Blue Vacuum Insulated Stainless Steel Water Bottle (750ml) – Leak-Proof Hot & Cold Flask",
        "bullet_points": [
            "Double-Wall Vacuum Insulation: Keeps water ice-cold for up to 24 hours and tea/coffee piping hot for 12 hours.",
            "Food-Grade 304 Stainless Steel: Rust-free, BPA-free interior preserves pure taste with zero metallic odor.",
            "100% Leak-Proof Screw Cap: Silicone-sealed lid with integrated carry loop prevents spills inside office or school bags.",
            "Sweat-Free Matte Finish: Powder-coated navy blue exterior offers a firm grip without condensation rings on desks.",
            "Wide-Mouth Design: Easy to drop in ice cubes, pour smoothly, and clean effortlessly after daily use.",
        ],
        "description": "Stay hydrated all day with this 750ml matte navy blue stainless steel insulated flask. Engineered with double-wall vacuum insulation and a leak-proof carry cap, it is ideal for office, gym, school, and travel.",
        "attributes": {
            "category": "Home & Kitchen > Insulated Water Bottles & Flasks",
            "material": "304 Food-Grade Stainless Steel",
            "color": "Matte Navy Blue & Silver",
            "suggested_price_inr": "₹549 - ₹799",
            "target_audience": "Office commuters, students, gym & travel users",
        },
        "translations": {
            "Hindi": {
                "title": "नेवी ब्लू वैक्यूम इंसुलेटेड स्टेनलेस स्टील वॉटर बॉटल (750ml) – लीक-प्रूफ हॉट एंड कोल्ड फ्लास्क",
                "bullets": [
                    "डबल-वॉल इंसुलेशन पानी को 24 घंटे ठंडा और चाय/कॉफी को 12 घंटे गर्म रखता है।",
                    "फूड-ग्रेड 304 स्टेनलेस स्टील – जंग-मुक्त, BPA-फ्री और पूरी तरह सुरक्षित।",
                    "100% लीक-प्रूफ ढक्कन और कैरी लूप, ऑफिस और स्कूल बैग के लिए एकदम सही।",
                ],
            },
            "Bengali": {
                "title": "নেভি ব্লু ভ্যাকুয়াম ইনসুলেটেড স্টেইনলেস স্টিল ওয়াটার বটল (৭৫০ মিলি) – লিক-প্রুফ ফ্লাস্ক",
                "bullets": [
                    "ডাবল-ওয়াল ইনসুলেশন জল ২৪ ঘণ্টা ঠান্ডা এবং চা/কফি ১২ ঘণ্টা গরম রাখে।",
                    "ফুড-গ্রেড ৩০৪ স্টেইনলেস স্টিল – মরিচা-মুক্ত ও BPA-ফ্রি।",
                    "১০০% লিক-প্রুফ ঢাকনা ও ক্যারি হ্যান্ডেল, অফিস ও ভ্রমণের জন্য আদর্শ।",
                ],
            },
            "Tamil": {
                "title": "நேவி ப்ளூ இன்சுலேட்டட் ஸ்டெயின்லெஸ் ஸ்டீல் வாட்டர் பாட்டில் (750ml) – ஹாட் & கோல்ட் பிளாஸ்க்",
                "bullets": [
                    "தண்ணீரை 24 மணி நேரம் குளிர்ச்சியாகவும், தேநீரை 12 மணி நேரம் சூடாகவும் வைத்திருக்கும்.",
                    "துருப்பிடிக்காத ஃபுட்-கிரேடு 304 ஸ்டெயின்லெஸ் ஸ்டீல் மற்றும் BPA-இல்லாதது.",
                    "கசிவு இல்லாத மூடி மற்றும் எடுத்துச் செல்ல எளிதான கைப்பிடி.",
                ],
            },
            "Marathi": {
                "title": "नेव्ही ब्लू व्हॅक्यूम इन्सुलेटेड स्टेनलेस स्टील वॉटर बॉटल (750ml) – लीक-प्रूफ फ्लास्क",
                "bullets": [
                    "डबल-वॉल इन्सुलेशनमुळे पाणी २४ तास थंड आणि चहा/कॉफी १२ तास गरम राहते.",
                    "फूड-ग्रेड 304 स्टेनलेस स्टील – गंज-मुक्त आणि BPA-फ्री.",
                    "१००% लीक-प्रूफ झाकण, ऑफिस, शाळा आणि प्रवासासाठी उत्तम.",
                ],
            },
        },
        "ai_mode": "demo-fallback",
    }


def generate_marketplace_listing(
    image_bytes: bytes,
    marketplace: str,
    filename: str = "product.png",
) -> Dict[str, Any]:
    """Calls Gemini Multimodal API with strict JSON schema; falls back gracefully if key is missing."""
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    model_name = (os.getenv("GEMINI_MODEL") or "gemini-2.5-flash").strip()

    if not api_key or api_key == "your_gemini_api_key_here" or not GENAI_SDK_AVAILABLE:
        return _demo_fallback_listing(filename, marketplace)

    try:
        client = genai.Client(api_key=api_key)
        prompt = (
            f"You are an expert Indian e-commerce catalog strategist for {marketplace}. "
            "Analyze this product image carefully and generate a complete, accurate, policy-compliant listing.\n"
            "Rules:\n"
            "1. Do NOT use banned promotional claims like 'Best Seller', '#1', 'Free Shipping', 'Cheapest', '100% Guaranteed', or 'WhatsApp'.\n"
            "2. Keep the English SEO title descriptive, Title Case, and under 120 characters.\n"
            "3. Provide exactly 5 informative, buyer-friendly bullet points.\n"
            "4. Provide natural, search-friendly localizations (not stiff literal translations) in Hindi, Bengali, Tamil, and Marathi.\n"
            "5. Estimate a realistic Indian marketplace price range in INR (₹)."
        )

        response = client.models.generate_content(
            model=model_name,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                prompt,
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=CatalogOutputSchema,
                temperature=0.3,
            ),
        )

        parsed = CatalogOutputSchema.model_validate_json(response.text)
        return {
            "seo_title": parsed.seo_title,
            "bullet_points": parsed.bullet_points,
            "description": parsed.description,
            "attributes": parsed.attributes.model_dump(),
            "translations": {
                "Hindi": parsed.hindi.model_dump(),
                "Bengali": parsed.bengali.model_dump(),
                "Tamil": parsed.tamil.model_dump(),
                "Marathi": parsed.marathi.model_dump(),
            },
            "ai_mode": f"gemini-live ({model_name})",
        }
    except Exception as exc:
        fallback = _demo_fallback_listing(filename, marketplace)
        fallback["ai_mode"] = f"fallback ({type(exc).__name__})"
        return fallback
