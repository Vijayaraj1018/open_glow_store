# =============================================================================
#  OPEN GLOW COSMETICS — முழு இ-காமர்ஸ் வெப்சைட் + Admin ஆப் (ஒரே ஃபைல்)
#  Renew • Hydrate • Radiate
# -----------------------------------------------------------------------------
#  எப்படி ரன் பண்றது (VS Code Terminal-ல):
#      1)  pip install -r requirements.txt
#      2)  python app.py
#      3)  Browser-ல திறங்க:  http://127.0.0.1:5000        (கஸ்டமர் வெப்சைட்)
#                               http://127.0.0.1:5000/admin  (உங்க Admin ஆப்)
#
#  இந்த ஃபைல்ல என்ன இருக்கு (மேல இருந்து கீழ):
#      பகுதி 1  — Imports & அடிப்படை Config (.env படிக்கிறது)
#      பகுதி 2  — Logging (எரர் வந்தா errors.log ஃபைல்ல எழுதும்)
#      பகுதி 3  — Database Models (டேபிள்கள்)
#      பகுதி 4  — Default டேட்டா (முதல் ரன்ல 3 ப்ராடக்ட், செட்டிங்ஸ் போடுறது)
#      பகுதி 5  — Helper ஃபங்க்ஷன்கள் (Settings, Cart, விலை கணக்கு, CSRF)
#      பகுதி 6  — கஸ்டமர் பக்கங்கள் (Home, Shop, Product, Cart, Checkout...)
#      பகுதி 7  — Payment (COD, WhatsApp, Razorpay + Webhook)
#      பகுதி 8  — SEO (sitemap.xml, robots.txt, Schema) + PWA (ஆப் install)
#      பகுதி 9  — Admin பேனல் (Login, Dashboard, Products, Orders, Settings...)
#      பகுதி 10 — Error பக்கங்கள் (404/500) + Health check
#      பகுதி 11 — HTML Templates + CSS (டிசைன்)
#      பகுதி 12 — ஆப் ஸ்டார்ட்
#
#  முக்கியம்: போன் நம்பர், அட்ரஸ், ஈமெயில், Instagram, விலை, ஸ்டாக், டெலிவரி சார்ஜ்,
#  பாலிசி — எல்லாமே Admin → Settings / Products-லயே மாத்தலாம். கோடு தொட வேண்டாம்.
# =============================================================================


# =============================================================================
# பகுதி 1 — Imports & அடிப்படை Config
# =============================================================================
import os
import re
import io
import csv
import hmac
import json
import uuid
import zlib
import struct
import secrets
import hashlib
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime, timedelta
from functools import wraps

from flask import (Flask, request, session, redirect, url_for, render_template,
                   flash, abort, jsonify, Response, g, send_from_directory)
from flask_sqlalchemy import SQLAlchemy
from jinja2 import DictLoader
from markupsafe import Markup, escape
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# .env ஃபைல் இருந்தா அதுல இருக்கிற ரகசிய மதிப்புகளை (DB லிங்க், Razorpay key) படிக்கும்.
# python-dotenv இன்ஸ்டால் ஆகலனாலும் ஆப் கிராஷ் ஆகாது.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# requests — Razorpay API-க்கு மட்டும் தேவை. இல்லனா online payment மட்டும் off ஆகும்.
try:
    import requests
except ImportError:
    requests = None

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(STATIC_DIR, "uploads")   # Admin அப்லோட் பண்ற படங்கள் இங்க சேவ் ஆகும்
IMAGES_DIR = os.path.join(STATIC_DIR, "images")    # ஆரம்ப லோகோ/ப்ராடக்ட் படங்கள்
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(IMAGES_DIR, exist_ok=True)


def get_secret_key():
    """Session-ஐ பாதுகாக்க ஒரு ரகசிய key. .env-ல SECRET_KEY இல்லனா, ஒருமுறை உருவாக்கி
    .secret_key ஃபைல்ல சேவ் பண்ணும் (அதனால ரீஸ்டார்ட் பண்ணாலும் லாகின் போகாது)."""
    key = os.environ.get("SECRET_KEY")
    if key:
        return key
    path = os.path.join(BASE_DIR, ".secret_key")
    if os.path.exists(path):
        with open(path) as f:
            return f.read().strip()
    key = secrets.token_hex(32)
    with open(path, "w") as f:
        f.write(key)
    return key


def get_database_url():
    """எந்த டேட்டாபேஸ் யூஸ் பண்ணணும்னு முடிவு பண்றது.
    - .env-ல DATABASE_URL=postgresql://... இருந்தா → PostgreSQL
    - இல்லனா → open_glow.db ங்கிற SQLite ஃபைல் (இன்ஸ்டால் எதுவும் தேவையில்ல)"""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return "sqlite:///" + os.path.join(BASE_DIR, "open_glow.db")
    # சில hosting சர்வீஸ் 'postgres://' னு தருவாங்க — SQLAlchemy-க்கு 'postgresql://' வேணும்
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    # PostgreSQL driver-ஐ தெளிவா சொல்றோம் (psycopg v3 — requirements.txt-ல இருக்கு)
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="/static")
app.config.update(
    SECRET_KEY=get_secret_key(),
    SQLALCHEMY_DATABASE_URI=get_database_url(),
    SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},   # DB கனெக்ஷன் drop ஆனா தானா reconnect
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,                    # அப்லோட் max 5 MB
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("FLASK_ENV") == "production",
    PERMANENT_SESSION_LIFETIME=timedelta(days=14),
)
db = SQLAlchemy(app)

# Razorpay keys — .env-ல மட்டும் வைக்கணும் (கோடுல எழுதக்கூடாது — பாதுகாப்பு)
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "").strip()
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "").strip()
RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "").strip()

ALLOWED_IMAGE_EXT = {"png", "jpg", "jpeg", "webp"}
ORDER_STATUSES = ["pending", "confirmed", "packed", "shipped", "delivered", "cancelled"]
PAYMENT_STATUSES = ["unpaid", "pending", "paid", "failed", "refunded"]


# =============================================================================
# பகுதி 2 — Logging: எல்லா எரரும் errors.log ஃபைல்ல நேரத்தோட எழுதப்படும்.
# பிரச்சனை வந்தா முதல்ல இந்த ஃபைலை திறந்து கடைசி வரிகளை பாருங்க.
# =============================================================================
log_handler = RotatingFileHandler(os.path.join(BASE_DIR, "errors.log"),
                                  maxBytes=1_000_000, backupCount=3, encoding="utf-8")
log_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
log_handler.setLevel(logging.WARNING)
app.logger.addHandler(log_handler)
app.logger.setLevel(logging.INFO)


# =============================================================================
# பகுதி 3 — Database Models (ஒவ்வொரு class = ஒரு டேபிள்)
# =============================================================================
class Setting(db.Model):
    """ஸ்டோர் செட்டிங்ஸ் (போன், அட்ரஸ், டெலிவரி சார்ஜ்...) — key/value ஆக சேவ் ஆகும்."""
    __tablename__ = "settings"
    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.Text, default="")


class Category(db.Model):
    """ப்ராடக்ட் கேட்டகிரி (எ.கா: Serums, Cleansers, Sun Care)."""
    __tablename__ = "categories"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.Text, default="")
    sort_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    products = db.relationship("Product", backref="category", lazy=True)


class Product(db.Model):
    """ப்ராடக்ட் டேபிள். Admin-ல புது ப்ராடக்ட் சேர்த்தா தானா ஷாப்ல வரும்."""
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(170), unique=True, nullable=False)   # URL-ல வரும் பெயர் (SEO)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"))
    tagline = db.Column(db.String(200), default="")
    short_desc = db.Column(db.String(300), default="")
    description = db.Column(db.Text, default="")
    key_ingredients = db.Column(db.Text, default="")
    how_to_use = db.Column(db.Text, default="")
    ingredients = db.Column(db.Text, default="")
    benefits = db.Column(db.Text, default="")          # ஒவ்வொரு வரியும் ஒரு benefit
    size = db.Column(db.String(50), default="")
    mrp = db.Column(db.Integer, default=0)             # ரூபாயில் (முழு எண்)
    price = db.Column(db.Integer, default=0)           # விற்பனை விலை
    stock = db.Column(db.Integer, default=0)
    image_path = db.Column(db.String(255), default="")
    badge = db.Column(db.String(40), default="")       # எ.கா: Bestseller, New
    is_active = db.Column(db.Boolean, default=True)
    is_featured = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)
    meta_title = db.Column(db.String(160), default="")
    meta_description = db.Column(db.String(300), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviews = db.relationship("Review", backref="product", lazy=True)

    @property
    def image_url(self):
        """படம் அப்லோட் பண்ணியிருந்தா அது, இல்லனா ஒரு அழகான default படம்."""
        if self.image_path:
            return url_for("static", filename=self.image_path)
        return url_for("placeholder_image", pid=self.id or 0)

    @property
    def discount_percent(self):
        if self.mrp and self.price and self.mrp > self.price:
            return round((self.mrp - self.price) * 100 / self.mrp)
        return 0

    @property
    def in_stock(self):
        return (self.stock or 0) > 0

    def approved_reviews(self):
        return [r for r in self.reviews if r.is_approved]

    def rating(self):
        """Approve ஆன ரிவ்யூக்கள் மட்டும் வச்சு சராசரி ரேட்டிங் (போலி ரிவ்யூ இல்ல)."""
        rs = self.approved_reviews()
        if not rs:
            return None
        return round(sum(r.rating for r in rs) / len(rs), 1)


class Order(db.Model):
    """கஸ்டமர் ஆர்டர். total/subtotal எல்லாம் சர்வர்லயே கணக்கு பண்ணப்படும்."""
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(30), unique=True, nullable=False)
    customer_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(150), default="")
    address_line = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(80), nullable=False)
    state = db.Column(db.String(80), nullable=False)
    pincode = db.Column(db.String(10), nullable=False)
    notes = db.Column(db.Text, default="")
    subtotal = db.Column(db.Integer, default=0)
    discount = db.Column(db.Integer, default=0)
    shipping = db.Column(db.Integer, default=0)
    total = db.Column(db.Integer, default=0)
    coupon_code = db.Column(db.String(40), default="")
    payment_method = db.Column(db.String(20), default="cod")    # cod / whatsapp / razorpay
    payment_status = db.Column(db.String(20), default="unpaid")
    status = db.Column(db.String(20), default="pending")
    razorpay_order_id = db.Column(db.String(80), default="")
    razorpay_payment_id = db.Column(db.String(80), default="")
    tracking_info = db.Column(db.String(255), default="")      # கூரியர் பெயர் / tracking நம்பர்
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    items = db.relationship("OrderItem", backref="order", lazy=True, cascade="all, delete-orphan")


class OrderItem(db.Model):
    """ஒரு ஆர்டர்ல இருக்கிற ஒவ்வொரு ப்ராடக்ட்டும் (அப்போ இருந்த விலையோட சேவ் ஆகும்)."""
    __tablename__ = "order_items"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"))
    product_name = db.Column(db.String(150))
    unit_price = db.Column(db.Integer)
    qty = db.Column(db.Integer)
    line_total = db.Column(db.Integer)


class Coupon(db.Model):
    """டிஸ்கவுண்ட் கூப்பன் (எ.கா: WELCOME10 = 10% off)."""
    __tablename__ = "coupons"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False)
    kind = db.Column(db.String(10), default="percent")   # percent / flat
    value = db.Column(db.Integer, default=0)
    min_order = db.Column(db.Integer, default=0)
    max_uses = db.Column(db.Integer, default=0)          # 0 = unlimited
    used_count = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    expires_at = db.Column(db.Date, nullable=True)


class Review(db.Model):
    """கஸ்டமர் ரிவ்யூ — Admin approve பண்ணா மட்டும் வெப்சைட்ல தெரியும்."""
    __tablename__ = "reviews"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    rating = db.Column(db.Integer, default=5)
    comment = db.Column(db.Text, default="")
    is_approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ContactMessage(db.Model):
    """Contact பக்கத்துல கஸ்டமர் அனுப்புற மெசேஜ்."""
    __tablename__ = "contact_messages"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(150))
    message = db.Column(db.Text)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Subscriber(db.Model):
    """Newsletter / ஆஃபர் லிஸ்ட்ல சேர்ந்த கஸ்டமர்கள் (மார்க்கெட்டிங்க்கு)."""
    __tablename__ = "subscribers"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class AdminUser(db.Model):
    """Admin லாகின். பாஸ்வேர்ட் hash ஆக மட்டும் சேவ் ஆகும் (plain text இல்ல)."""
    __tablename__ = "admin_users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(60), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# =============================================================================
# பகுதி 4 — Default டேட்டா (முதல் முறை ரன் பண்ணும்போது மட்டும் சேரும்)
# =============================================================================
DEFAULT_SETTINGS = {
    "store_name": "OPEN GLOW COSMETICS",
    "tagline": "Renew • Hydrate • Radiate",
    "owner_name": "",
    "phone": "9943167946",
    "whatsapp": "919943167946",          # நாட்டு கோடு 91 சேர்த்து, + இல்லாம
    "email": "openglowcosmetic@gmail.com",
    "address": "4/32, Sivakasi, Tamil Nadu - 626131",
    "show_address": "1",
    "instagram_handle": "openglowcosmetics",
    "instagram_url": "https://instagram.com/openglowcosmetics",
    "facebook_url": "",
    "youtube_url": "",
    "free_shipping_min": "499",
    "shipping_fee": "50",
    "delivery_text": "Pan-India delivery in 3–7 working days",
    "announcement": "Free shipping on orders above ₹499  •  Use code WELCOME10 for 10% off your first order",
    "cod_enabled": "1",
    "whatsapp_order_enabled": "1",
    "logo_path": "images/logo.png",
    "logo_mark_path": "images/logo-mark.png",
    "hero_image_path": "images/hero.jpg",
    "hero_title": "Skincare that lets your glow open up.",
    "hero_subtitle": "Thoughtfully formulated daily essentials — cleanse, treat and protect, in three simple steps.",
    "meta_description": "OPEN GLOW COSMETICS — premium daily skincare essentials: Niacinamide Serum, Salicylic Acid Face Wash and Sunscreen SPF 30 PA+++. Free shipping above ₹499, pan-India delivery.",
    "site_url": "",                       # லைவ் போனதும் https://yourdomain.com போடுங்க (SEO-க்கு)
    "ga_id": "",                          # Google Analytics ID (G-XXXX) — விருப்பம் இருந்தா
    "about_text": "OPEN GLOW COSMETICS was born in Sivakasi with one simple belief: good skin days should be easy. We create a focused range of daily essentials — a gentle cleanser, a targeted serum and everyday sun protection — so your routine stays simple, consistent and kind to your skin.",
    "shipping_policy": "We ship across India. Orders are dispatched within 1–2 working days and usually arrive in 3–7 working days, depending on your location.\n\nShipping is FREE on orders above ₹499. A flat delivery charge of ₹50 applies to orders below ₹499.\n\nOnce your order is shipped, tracking details will be shared on WhatsApp / SMS. You can also track your order anytime on our Track Order page.",
    "return_policy": "For hygiene and safety reasons, all skincare products are non-returnable and non-refundable once sold.\n\nWe do not accept returns or exchanges. Please read the product details carefully before placing your order.\n\nFor any questions about your order, contact us on WhatsApp before placing the order — we are happy to help you choose the right product.",
    "privacy_policy": "We collect only the information needed to process and deliver your order: your name, phone number, email (optional) and delivery address.\n\nWe never sell or share your personal information with third parties, except our delivery and payment partners strictly to fulfil your order.\n\nOnline payments are processed securely by our payment partner. We never see or store your card, UPI or bank details.\n\nTo update or delete your information, contact us at our official email or WhatsApp number.",
    "terms": "By placing an order on this website you agree to our shipping, return and privacy policies.\n\nPrices are in Indian Rupees (INR) and include all taxes unless stated otherwise. Prices and offers may change without prior notice.\n\nProduct images are for representation. Always do a patch test before using a new skincare product. For external use only.",
}

DEFAULT_CATEGORIES = [
    ("Serums", "serums", "Targeted treatments for visible results.", 1),
    ("Cleansers", "cleansers", "Gentle daily face washes.", 2),
    ("Sun Care", "sun-care", "Everyday broad-spectrum protection.", 3),
]

# ⚠️ ப்ராடக்ட் விவரங்கள் PRD-ல இருக்கிற பேக்கேஜிங் சாம்பிள்ல இருந்து எடுத்தது.
#    லைவ் போறதுக்கு முன்னாடி Admin → Products-ல சரிபார்த்து மாத்துங்க.
DEFAULT_PRODUCTS = [
    dict(name="Niacinamide Serum", slug="niacinamide-serum", cat="serums", size="15 ml",
         mrp=399, price=349, stock=100, badge="Bestseller", sort_order=2,
         tagline="Reveal Your Natural Glow", short_desc="10% Niacinamide + Zinc PCA — a lightweight serum for a smoother, even-looking glow.",
         description="A lightweight, fast-absorbing serum with 10% Niacinamide and Zinc PCA to help control excess oil, refine the look of pores and support an even-looking, healthy glow.",
         key_ingredients="Niacinamide 10% — helps even out skin tone\nZinc PCA — helps balance excess oil",
         benefits="Controls excess oil\nRefines the look of pores\nEvens skin tone",
         how_to_use="Apply 2–3 drops on clean, dry skin. Gently massage until absorbed. Use daily, morning and night. Follow with sunscreen in the morning.",
         ingredients="Aqua, Niacinamide (10%), Zinc PCA, Glycerin, Hyaluronic Acid, Panthenol, Allantoin, Preservative (as permitted).",
         image="images/niacinamide-serum.jpg"),
    dict(name="Salicylic Acid Face Wash", slug="salicylic-acid-face-wash", cat="cleansers", size="30 g",
         mrp=349, price=300, stock=100, badge="", sort_order=1,
         tagline="Cleanse • Purify • Refresh", short_desc="1% Salicylic Acid + Tea Tree + Aloe Vera — a gentle yet effective daily cleanser.",
         description="A gentle yet effective face wash with 1% Salicylic Acid, Tea Tree Extract and Aloe Vera to deep cleanse, remove excess oil and help keep skin clear and refreshed.",
         key_ingredients="Salicylic Acid 1% — deep cleansing\nTea Tree Extract — purifies & clarifies\nAloe Vera — soothes & hydrates",
         benefits="Deep cleansing\nRemoves excess oil\nHelps prevent breakouts",
         how_to_use="Take a small amount, lather with water and massage on wet face for 30–60 seconds. Rinse thoroughly. Use twice daily.",
         ingredients="Aqua, Salicylic Acid (1%), Cocamidopropyl Betaine, Sodium Lauroyl Sarcosinate, Aloe Vera Extract, Tea Tree Extract, Glycerin, Allantoin, Preservative (as permitted).",
         image="images/salicylic-acid-face-wash.jpg"),
    dict(name="Sunscreen SPF 30 PA+++", slug="sunscreen-spf-30-pa", cat="sun-care", size="50 ml",
         mrp=400, price=350, stock=100, badge="New", sort_order=3,
         tagline="Your Daily Shield", short_desc="Broad spectrum UVA & UVB protection — lightweight, non-greasy, for everyday use.",
         description="A lightweight, non-greasy sunscreen that provides broad spectrum UVA & UVB protection with SPF 30 PA+++, helping to protect skin from sun damage and premature ageing.",
         key_ingredients="Broad spectrum filters — UVA & UVB protection\nVitamin E — antioxidant care\nAloe Vera — soothing comfort",
         benefits="Protects from sun damage\nLightweight & non-greasy\nFor everyday use",
         how_to_use="Apply a generous amount on clean skin 15 minutes before sun exposure. Reapply every 2–3 hours, especially after sweating or washing.",
         ingredients="Aqua, Octocrylene, Homosalate, Avobenzone, Titanium Dioxide, Zinc Oxide, Glycerin, Vitamin E, Aloe Vera Extract, Preservative (as permitted).",
         image="images/sunscreen-spf-30-pa.jpg"),
]


def seed_database():
    """டேபிள்கள் இல்லனா உருவாக்கும்; காலியா இருந்தா default டேட்டா போடும்.
    ஏற்கனவே டேட்டா இருந்தா எதையும் மாத்தாது (உங்க மாற்றங்கள் பத்திரம்)."""
    db.create_all()
    # புது setting key இருந்தா மட்டும் சேர்க்கும் (பழைய மதிப்புகளை தொடாது)
    existing = {s.key for s in Setting.query.all()}
    for k, v in DEFAULT_SETTINGS.items():
        if k not in existing:
            db.session.add(Setting(key=k, value=v))
    if Category.query.count() == 0:
        for name, slug, desc, order in DEFAULT_CATEGORIES:
            db.session.add(Category(name=name, slug=slug, description=desc, sort_order=order))
        db.session.flush()
    if Product.query.count() == 0:
        for p in DEFAULT_PRODUCTS:
            p = dict(p)
            cat = Category.query.filter_by(slug=p.pop("cat")).first()
            img = p.pop("image")
            if not os.path.exists(os.path.join(STATIC_DIR, img)):
                img = ""   # படம் ஃபைல் இல்லனா default படம் வரும்
            db.session.add(Product(category_id=cat.id if cat else None, image_path=img, **p))
    if Coupon.query.count() == 0:
        db.session.add(Coupon(code="WELCOME10", kind="percent", value=10, min_order=0))
    db.session.commit()
    # லோகோ ஃபைல் இல்லனா setting-ஐ காலி பண்ணும் (அப்போ text லோகோ வரும்)
    for key in ("logo_path", "logo_mark_path", "hero_image_path"):
        val = get_setting(key)
        if val and not os.path.exists(os.path.join(STATIC_DIR, val)):
            set_setting(key, "")
    db.session.commit()


# =============================================================================
# பகுதி 5 — Helper ஃபங்க்ஷன்கள்
# =============================================================================
def get_setting(key, default=""):
    """ஒரு setting மதிப்பை எடுக்கும். ஒரே request-ல பலமுறை DB-க்கு போகாம cache பண்ணும்."""
    cache = g.setdefault("_settings", None) if has_g() else None
    if cache is None:
        cache = {s.key: s.value for s in Setting.query.all()}
        if has_g():
            g._settings = cache
    return cache.get(key, DEFAULT_SETTINGS.get(key, default)) or default


def has_g():
    from flask import has_app_context
    return has_app_context()


def set_setting(key, value):
    """Setting மதிப்பை மாத்தும் (Admin → Settings-ல இருந்து)."""
    s = db.session.get(Setting, key)
    if s:
        s.value = value
    else:
        db.session.add(Setting(key=key, value=value))
    if has_g():
        g.pop("_settings", None)


def slugify(text):
    """'Niacinamide Serum 15ml' → 'niacinamide-serum-15ml' (SEO-க்கு நல்ல URL)."""
    text = re.sub(r"[^a-zA-Z0-9\s-]", "", (text or "").lower()).strip()
    return re.sub(r"[\s-]+", "-", text) or "item"


def unique_slug(model, text, exclude_id=None):
    """அதே slug இன்னொரு ப்ராடக்ட்க்கு இருந்தா -2, -3 சேர்க்கும்."""
    base = slugify(text)
    slug, n = base, 2
    while True:
        q = model.query.filter_by(slug=slug)
        if exclude_id:
            q = q.filter(model.id != exclude_id)
        if not q.first():
            return slug
        slug = f"{base}-{n}"
        n += 1


def to_int(value, default=0):
    """Form-ல இருந்து வர்ற மதிப்பை பாதுகாப்பா எண்ணா மாத்தும் (எரர் வராது)."""
    try:
        return int(float(str(value).strip()))
    except (ValueError, TypeError):
        return default


def save_upload(file_storage):
    """அப்லோட் பண்ண படத்தை static/uploads-ல சேவ் பண்ணி, path-ஐ return பண்ணும்."""
    if not file_storage or not file_storage.filename:
        return None
    ext = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in file_storage.filename else ""
    if ext not in ALLOWED_IMAGE_EXT:
        raise ValueError("PNG, JPG, JPEG, WEBP படங்கள் மட்டும் அப்லோட் பண்ணலாம்.")
    name = f"{uuid.uuid4().hex[:12]}_{secure_filename(file_storage.filename)}"
    file_storage.save(os.path.join(UPLOAD_DIR, name))
    return f"uploads/{name}"


# ---------- CSRF பாதுகாப்பு (போலி form submit-ஐ தடுக்கும்) ----------
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


CSRF_EXEMPT = {"razorpay_webhook"}


@app.before_request
def csrf_protect():
    """ஒவ்வொரு POST request-லயும் சரியான CSRF token இருக்கான்னு செக் பண்ணும்."""
    if request.method == "POST" and request.endpoint not in CSRF_EXEMPT:
        token = request.form.get("_csrf") or request.headers.get("X-CSRF-Token")
        if not token or not hmac.compare_digest(token, session.get("_csrf", "")):
            app.logger.warning("CSRF failed on %s", request.path)
            flash("உங்க session காலாவதி ஆயிடுச்சு. மீண்டும் முயற்சி செய்யுங்க. / Session expired, please try again.", "error")
            return redirect(request.referrer or url_for("home"))


@app.after_request
def security_headers(resp):
    """Browser பாதுகாப்பு headers (clickjacking, sniffing தடுக்க)."""
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return resp


# ---------- Cart (session-ல சேவ் ஆகும்: {product_id: qty}) ----------
def get_cart():
    return session.get("cart", {})


def save_cart(cart):
    session["cart"] = cart
    session.modified = True


def cart_count():
    return sum(get_cart().values())


def validate_coupon(code, subtotal):
    """கூப்பன் சரியா இருக்கான்னு பார்த்து (coupon, error_message) தரும்."""
    if not code:
        return None, None
    c = Coupon.query.filter(db.func.upper(Coupon.code) == code.upper().strip()).first()
    if not c or not c.is_active:
        return None, "இந்த கூப்பன் செல்லாது. / Invalid coupon code."
    if c.expires_at and c.expires_at < datetime.utcnow().date():
        return None, "இந்த கூப்பன் காலாவதி ஆயிடுச்சு. / This coupon has expired."
    if c.max_uses and c.used_count >= c.max_uses:
        return None, "இந்த கூப்பன் லிமிட் முடிஞ்சிடுச்சு. / Coupon usage limit reached."
    if subtotal < (c.min_order or 0):
        return None, f"குறைந்தபட்ச ஆர்டர் ₹{c.min_order} வேணும். / Minimum order ₹{c.min_order}."
    return c, None


def compute_cart():
    """Cart-ன் முழு கணக்கு — விலை எப்பவும் DB-ல இருந்து எடுக்கப்படும் (கஸ்டமர் மாத்த முடியாது).
    Return: dict(items, subtotal, discount, shipping, total, coupon, coupon_error)"""
    cart = get_cart()
    items, subtotal, changed = [], 0, False
    for pid, qty in list(cart.items()):
        p = db.session.get(Product, to_int(pid))
        if not p or not p.is_active:
            cart.pop(pid); changed = True
            continue
        qty = min(max(1, to_int(qty, 1)), max(p.stock or 0, 0), 20)   # ஸ்டாக்கை தாண்டக்கூடாது
        if qty <= 0:
            cart.pop(pid); changed = True
            continue
        if qty != cart[pid]:
            cart[pid] = qty; changed = True
        line = p.price * qty
        subtotal += line
        items.append({"product": p, "qty": qty, "line_total": line})
    if changed:
        save_cart(cart)
    coupon, coupon_error = validate_coupon(session.get("coupon", ""), subtotal)
    discount = 0
    if coupon:
        discount = (subtotal * coupon.value // 100) if coupon.kind == "percent" else coupon.value
        discount = min(discount, subtotal)
    after = subtotal - discount
    free_min = to_int(get_setting("free_shipping_min"), 499)
    fee = to_int(get_setting("shipping_fee"), 50)
    shipping = 0 if (after >= free_min or not items) else fee
    return dict(items=items, subtotal=subtotal, discount=discount, shipping=shipping,
                total=after + shipping, coupon=coupon, coupon_error=coupon_error,
                free_min=free_min, to_free=max(0, free_min - after))


def new_order_no():
    """ஆர்டர் நம்பர்: OG + தேதி + 4 random எழுத்து (எ.கா: OG261221-7K2Q)."""
    return "OG" + datetime.now().strftime("%y%m%d") + "-" + secrets.token_hex(2).upper()


def whatsapp_link(text=""):
    """WhatsApp chat லிங்க் உருவாக்கும் (Settings-ல இருக்கிற நம்பருக்கு)."""
    from urllib.parse import quote
    num = re.sub(r"\D", "", get_setting("whatsapp"))
    return f"https://wa.me/{num}" + (f"?text={quote(text)}" if text else "")


def order_whatsapp_text(order):
    """ஆர்டர் விவரத்தை WhatsApp மெசேஜா மாத்தும்."""
    lines = [f"Hi {get_setting('store_name')}! New order {order.order_no}", ""]
    for it in order.items:
        lines.append(f"• {it.product_name} × {it.qty} = ₹{it.line_total}")
    lines += ["", f"Total: ₹{order.total} ({order.payment_method.upper()})",
              f"Name: {order.customer_name}", f"Phone: {order.phone}",
              f"Address: {order.address_line}, {order.city}, {order.state} - {order.pincode}"]
    return "\n".join(lines)


def restock_order(order):
    """ஆர்டர் cancel ஆனா ஸ்டாக்கை திரும்ப சேர்க்கும்."""
    for it in order.items:
        p = db.session.get(Product, it.product_id) if it.product_id else None
        if p:
            p.stock = (p.stock or 0) + it.qty


def razorpay_enabled():
    return bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET and requests)


def site_url():
    """SEO-க்கு வெப்சைட் முழு முகவரி. Settings-ல site_url இல்லனா தற்போதைய host."""
    return (get_setting("site_url") or request.url_root).rstrip("/")


# ---------- Template-ல எங்கயும் யூஸ் பண்ணக்கூடிய மதிப்புகள் ----------
@app.context_processor
def inject_globals():
    return dict(
        S=get_setting, csrf_token=csrf_token, cart_count=cart_count,
        whatsapp_link=whatsapp_link, nav_categories=lambda: Category.query.filter_by(is_active=True).order_by(Category.sort_order).all(),
        razorpay_enabled=razorpay_enabled, now=datetime.utcnow(), site_url=site_url,
        is_admin=bool(session.get("admin_id")),
    )


@app.template_filter("inr")
def inr(value):
    """₹ வடிவில் விலை: 1499 → ₹1,499"""
    try:
        return f"₹{int(value):,}"
    except (ValueError, TypeError):
        return "₹0"


@app.template_filter("nl2br")
def nl2br(value):
    return Markup("<br>".join(escape(value or "").split("\n")))


@app.template_filter("lines")
def lines_filter(value):
    return [l.strip() for l in (value or "").split("\n") if l.strip()]


@app.template_filter("ist")
def ist(dt):
    """UTC நேரத்தை இந்திய நேரமா (IST) காட்டும்."""
    if not dt:
        return ""
    return (dt + timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p")


# =============================================================================
# பகுதி 6 — கஸ்டமர் பக்கங்கள்
# =============================================================================
@app.route("/")
def home():
    """முகப்பு பக்கம்: Hero, Featured ப்ராடக்ட்ஸ், 3-step routine, ரிவ்யூ, Newsletter."""
    products = Product.query.filter_by(is_active=True, is_featured=True).order_by(Product.sort_order).limit(8).all()
    reviews = Review.query.filter_by(is_approved=True).order_by(Review.created_at.desc()).limit(6).all()
    return render_template("home.html", products=products, reviews=reviews,
                           page_title=f"{get_setting('store_name')} | Premium Daily Skincare Essentials",
                           page_desc=get_setting("meta_description"))


@app.route("/shop")
@app.route("/shop/<cat_slug>")
def shop(cat_slug=None):
    """ஷாப் பக்கம்: Search, Category filter, Sort எல்லாம் இருக்கு."""
    q = request.args.get("q", "").strip()
    sort = request.args.get("sort", "featured")
    query = Product.query.filter_by(is_active=True)
    category = None
    if cat_slug:
        category = Category.query.filter_by(slug=cat_slug, is_active=True).first_or_404()
        query = query.filter_by(category_id=category.id)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Product.name.ilike(like), Product.short_desc.ilike(like),
                                    Product.key_ingredients.ilike(like)))
    order = {"price_low": Product.price.asc(), "price_high": Product.price.desc(),
             "new": Product.created_at.desc()}.get(sort, Product.sort_order.asc())
    products = query.order_by(order).all()
    title = category.name if category else ("Search: " + q if q else "Shop All Skincare")
    return render_template("shop.html", products=products, category=category, q=q, sort=sort,
                           page_title=f"{title} | {get_setting('store_name')}",
                           page_desc=(category.description if category else "Shop OPEN GLOW daily skincare essentials — serum, face wash and sunscreen. Free shipping above ₹499."))


@app.route("/product/<slug>")
def product_detail(slug):
    """ஒரு ப்ராடக்ட்டோட முழு விவரம் + ரிவ்யூ + Schema (Google-க்கு)."""
    p = Product.query.filter_by(slug=slug, is_active=True).first_or_404()
    related = Product.query.filter(Product.is_active == True, Product.id != p.id).order_by(Product.sort_order).limit(4).all()
    return render_template("product.html", p=p, related=related,
                           page_title=p.meta_title or f"{p.name} {p.size} | {get_setting('store_name')}",
                           page_desc=p.meta_description or p.short_desc,
                           og_image=p.image_url)


@app.route("/product/<slug>/review", methods=["POST"])
def add_review(slug):
    """கஸ்டமர் ரிவ்யூ சேவ் பண்ணும் — Admin approve பண்ணதுக்கு அப்புறம் தான் தெரியும்."""
    p = Product.query.filter_by(slug=slug).first_or_404()
    if request.form.get("website"):       # honeypot — spam bot-ஐ பிடிக்க
        return redirect(url_for("product_detail", slug=slug))
    name = request.form.get("name", "").strip()[:80]
    comment = request.form.get("comment", "").strip()[:1000]
    rating = max(1, min(5, to_int(request.form.get("rating"), 5)))
    if not name or len(comment) < 5:
        flash("பெயரும் கமெண்டும் கொடுங்க. / Please add your name and a short review.", "error")
    else:
        db.session.add(Review(product_id=p.id, name=name, rating=rating, comment=comment))
        db.session.commit()
        flash("Thank you! Your review will appear after verification.", "success")
    return redirect(url_for("product_detail", slug=slug) + "#reviews")


@app.route("/cart")
def cart_view():
    return render_template("cart.html", c=compute_cart(), page_title="Your Bag | " + get_setting("store_name"), noindex=True)


@app.route("/cart/add", methods=["POST"])
def cart_add():
    """Cart-ல ப்ராடக்ட் சேர்க்கும் (ஸ்டாக் இருந்தா மட்டும்)."""
    pid = str(to_int(request.form.get("product_id")))
    qty = max(1, to_int(request.form.get("qty"), 1))
    p = db.session.get(Product, int(pid))
    if not p or not p.is_active:
        abort(404)
    if not p.in_stock:
        flash(f"{p.name} is currently out of stock.", "error")
        return redirect(request.referrer or url_for("shop"))
    cart = get_cart()
    cart[pid] = min(cart.get(pid, 0) + qty, p.stock, 20)
    save_cart(cart)
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(ok=True, count=cart_count(), name=p.name)
    flash(f"{p.name} added to your bag.", "success")
    if request.form.get("buy_now"):
        return redirect(url_for("checkout"))
    return redirect(request.referrer or url_for("cart_view"))


@app.route("/cart/update", methods=["POST"])
def cart_update():
    """Cart-ல அளவை மாத்த / நீக்க."""
    cart = get_cart()
    pid = str(to_int(request.form.get("product_id")))
    qty = to_int(request.form.get("qty"), 1)
    if qty <= 0:
        cart.pop(pid, None)
    elif pid in cart:
        cart[pid] = qty
    save_cart(cart)
    return redirect(url_for("cart_view"))


@app.route("/cart/coupon", methods=["POST"])
def cart_coupon():
    code = request.form.get("code", "").strip().upper()
    if request.form.get("remove"):
        session.pop("coupon", None)
        return redirect(url_for("cart_view"))
    subtotal = compute_cart()["subtotal"]
    c, err = validate_coupon(code, subtotal)
    if err:
        flash(err, "error")
    else:
        session["coupon"] = c.code
        flash(f"Coupon {c.code} applied!", "success")
    return redirect(request.referrer or url_for("cart_view"))


PHONE_RE = re.compile(r"^[6-9]\d{9}$")
PIN_RE = re.compile(r"^[1-9]\d{5}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
INDIAN_STATES = ["Andaman and Nicobar Islands", "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chandigarh",
                 "Chhattisgarh", "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Goa", "Gujarat", "Haryana",
                 "Himachal Pradesh", "Jammu and Kashmir", "Jharkhand", "Karnataka", "Kerala", "Ladakh", "Lakshadweep",
                 "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Puducherry",
                 "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
                 "West Bengal"]


def validate_checkout(form):
    """Checkout form-ஐ செக் பண்ணும். (cleaned_data, errors) தரும்."""
    d = {k: (form.get(k) or "").strip() for k in
         ["customer_name", "phone", "email", "address_line", "city", "state", "pincode", "notes", "payment_method"]}
    d["phone"] = re.sub(r"\D", "", d["phone"])[-10:]
    errors = {}
    if len(d["customer_name"]) < 2: errors["customer_name"] = "Please enter your full name."
    if not PHONE_RE.match(d["phone"]): errors["phone"] = "Enter a valid 10-digit mobile number."
    if d["email"] and not EMAIL_RE.match(d["email"]): errors["email"] = "Enter a valid email address."
    if len(d["address_line"]) < 8: errors["address_line"] = "Please enter your complete address."
    if len(d["city"]) < 2: errors["city"] = "Please enter your city."
    if d["state"] not in INDIAN_STATES: errors["state"] = "Please select your state."
    if not PIN_RE.match(d["pincode"]): errors["pincode"] = "Enter a valid 6-digit pincode."
    allowed = []
    if get_setting("cod_enabled") == "1": allowed.append("cod")
    if get_setting("whatsapp_order_enabled") == "1": allowed.append("whatsapp")
    if razorpay_enabled(): allowed.append("razorpay")
    if d["payment_method"] not in allowed: errors["payment_method"] = "Please choose a payment method."
    for k in d:
        d[k] = d[k][:500]
    return d, errors


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    """Checkout: அட்ரஸ் வாங்கி, ஆர்டர் உருவாக்கி, payment-க்கு அனுப்பும்."""
    c = compute_cart()
    if not c["items"]:
        flash("Your bag is empty.", "error")
        return redirect(url_for("shop"))
    form, errors = {}, {}
    if request.method == "POST":
        form, errors = validate_checkout(request.form)
        if not errors:
            try:
                order = create_order(form, c)
            except ValueError as e:
                flash(str(e), "error")
                return redirect(url_for("cart_view"))
            except Exception:
                db.session.rollback()
                app.logger.exception("Order creation failed")
                flash("Sorry, something went wrong while placing your order. Please try again or order on WhatsApp.", "error")
                return redirect(url_for("checkout"))
            session["last_order"] = order.order_no
            if order.payment_method == "razorpay":
                return redirect(url_for("pay_online", order_no=order.order_no))
            return redirect(url_for("order_success", order_no=order.order_no))
    return render_template("checkout.html", c=c, form=form, errors=errors, states=INDIAN_STATES,
                           page_title="Checkout | " + get_setting("store_name"), noindex=True)


def create_order(form, c):
    """ஆர்டரை DB-ல சேவ் பண்ணும். ஸ்டாக்கை குறைக்கும். கூப்பன் count ஏத்தும்.
    எல்லாம் ஒரே transaction — ஏதாவது தப்பா போனா எதுவும் சேவ் ஆகாது."""
    # ஸ்டாக் மீண்டும் செக் (இன்னொருத்தர் வாங்கியிருக்கலாம்)
    for it in c["items"]:
        p = db.session.get(Product, it["product"].id)
        if p.stock < it["qty"]:
            raise ValueError(f"Sorry, only {p.stock} left of {p.name}. Please update your bag.")
    order = Order(order_no=new_order_no(), subtotal=c["subtotal"], discount=c["discount"],
                  shipping=c["shipping"], total=c["total"],
                  coupon_code=c["coupon"].code if c["coupon"] else "",
                  payment_status="pending" if form["payment_method"] == "razorpay" else "unpaid",
                  status="pending",
                  **{k: form[k] for k in ["customer_name", "phone", "email", "address_line", "city",
                                          "state", "pincode", "notes", "payment_method"]})
    db.session.add(order)
    for it in c["items"]:
        p = it["product"]
        order.items.append(OrderItem(product_id=p.id, product_name=f"{p.name} ({p.size})",
                                     unit_price=p.price, qty=it["qty"], line_total=it["line_total"]))
        p.stock -= it["qty"]
    if c["coupon"]:
        c["coupon"].used_count = (c["coupon"].used_count or 0) + 1
    db.session.commit()
    save_cart({})
    session.pop("coupon", None)
    app.logger.info("New order %s total %s", order.order_no, order.total)
    return order


@app.route("/order/<order_no>")
def order_success(order_no):
    """ஆர்டர் முடிஞ்ச பக்கம். இந்த browser-ல போட்ட ஆர்டர் மட்டும் பார்க்க முடியும் (privacy)."""
    if session.get("last_order") != order_no and not session.get("admin_id"):
        return redirect(url_for("track_order"))
    order = Order.query.filter_by(order_no=order_no).first_or_404()
    return render_template("order_success.html", order=order, wa_text=order_whatsapp_text(order),
                           page_title="Order Placed | " + get_setting("store_name"), noindex=True)


@app.route("/track", methods=["GET", "POST"])
def track_order():
    """ஆர்டர் நம்பர் + போன் நம்பர் கொடுத்து ஆர்டர் ஸ்டேட்டஸ் பார்க்கலாம்."""
    order, error = None, None
    if request.method == "POST":
        no = request.form.get("order_no", "").strip().upper()
        phone = re.sub(r"\D", "", request.form.get("phone", ""))[-10:]
        order = Order.query.filter_by(order_no=no, phone=phone).first()
        if not order:
            error = "No order found with these details. Please check and try again."
    return render_template("track.html", order=order, error=error, statuses=ORDER_STATUSES[:5],
                           page_title="Track Your Order | " + get_setting("store_name"))


@app.route("/contact", methods=["GET", "POST"])
def contact():
    """Contact பக்கம் + மெசேஜ் form (Admin → Messages-ல வரும்)."""
    if request.method == "POST":
        if request.form.get("website"):
            return redirect(url_for("contact"))
        name = request.form.get("name", "").strip()[:100]
        msg = request.form.get("message", "").strip()[:2000]
        if not name or len(msg) < 5:
            flash("Please fill in your name and message.", "error")
        else:
            db.session.add(ContactMessage(name=name, phone=request.form.get("phone", "")[:20],
                                          email=request.form.get("email", "")[:150], message=msg))
            db.session.commit()
            flash("Thank you! We'll get back to you shortly.", "success")
            return redirect(url_for("contact"))
    return render_template("contact.html", page_title="Contact Us | " + get_setting("store_name"),
                           page_desc="Contact OPEN GLOW COSMETICS on WhatsApp, phone or email.")


@app.route("/about")
def about():
    return render_template("page.html", heading="Our Story", body=get_setting("about_text"),
                           page_title="About Us | " + get_setting("store_name"))


POLICY_PAGES = {"shipping-policy": ("Shipping Policy", "shipping_policy"),
                "return-policy": ("Return & Refund Policy", "return_policy"),
                "privacy-policy": ("Privacy Policy", "privacy_policy"),
                "terms": ("Terms & Conditions", "terms")}


@app.route("/policy/<name>")
def policy(name):
    """பாலிசி பக்கங்கள் — உள்ளடக்கம் Admin → Settings-ல மாத்தலாம்."""
    if name not in POLICY_PAGES:
        abort(404)
    heading, key = POLICY_PAGES[name]
    return render_template("page.html", heading=heading, body=get_setting(key),
                           page_title=f"{heading} | {get_setting('store_name')}")


@app.route("/subscribe", methods=["POST"])
def subscribe():
    """Newsletter-ல சேர்ந்தா WELCOME10 கூப்பன் காட்டும் (கஸ்டமர் பிடிக்க)."""
    email = request.form.get("email", "").strip().lower()[:150]
    if not EMAIL_RE.match(email):
        flash("Please enter a valid email.", "error")
    else:
        if not Subscriber.query.filter_by(email=email).first():
            db.session.add(Subscriber(email=email))
            db.session.commit()
        flash("Welcome to the Glow Club! Use code WELCOME10 for 10% off your first order.", "success")
    return redirect((request.referrer or url_for("home")).split("#")[0] + "#newsletter")


# =============================================================================
# பகுதி 7 — Payment: Razorpay (UPI / Card / NetBanking)
#   * .env-ல keys இல்லனா இந்த ஆப்ஷன் வெப்சைட்ல தெரியாது — COD/WhatsApp மட்டும் வரும்.
#   * "Paid"-னு மார்க் ஆகுறது Razorpay signature verify ஆனா மட்டும் தான் (போலி success தடுக்க).
# =============================================================================
@app.route("/pay/<order_no>")
def pay_online(order_no):
    """Razorpay payment பக்கம். Razorpay-ல ஒரு order உருவாக்கி checkout popup திறக்கும்."""
    if session.get("last_order") != order_no:
        return redirect(url_for("track_order"))
    order = Order.query.filter_by(order_no=order_no).first_or_404()
    if order.payment_status == "paid":
        return redirect(url_for("order_success", order_no=order_no))
    if not razorpay_enabled():
        flash("Online payment is not available right now. Please choose Cash on Delivery.", "error")
        return redirect(url_for("order_success", order_no=order_no))
    try:
        if not order.razorpay_order_id:
            r = requests.post("https://api.razorpay.com/v1/orders", timeout=15,
                              auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET),
                              json={"amount": order.total * 100, "currency": "INR", "receipt": order.order_no})
            r.raise_for_status()
            order.razorpay_order_id = r.json()["id"]
            db.session.commit()
    except Exception:
        app.logger.exception("Razorpay order create failed for %s", order_no)
        flash("Payment service is temporarily unavailable. Your order is saved — you can pay on delivery or contact us on WhatsApp.", "error")
        return redirect(url_for("order_success", order_no=order_no))
    return render_template("pay.html", order=order, key_id=RAZORPAY_KEY_ID,
                           page_title="Secure Payment | " + get_setting("store_name"), noindex=True)


def verify_razorpay_signature(order_id, payment_id, signature):
    """Razorpay அனுப்புற signature உண்மையானதான்னு HMAC-SHA256 வச்சு செக் பண்ணும்."""
    msg = f"{order_id}|{payment_id}".encode()
    expected = hmac.new(RAZORPAY_KEY_SECRET.encode(), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


@app.route("/pay/verify", methods=["POST"])
def pay_verify():
    """Payment முடிஞ்சதும் Razorpay தரும் விவரத்தை verify பண்ணி 'paid' ஆக்கும்."""
    rz_order = request.form.get("razorpay_order_id", "")
    rz_pay = request.form.get("razorpay_payment_id", "")
    rz_sig = request.form.get("razorpay_signature", "")
    order = Order.query.filter_by(razorpay_order_id=rz_order).first_or_404()
    if verify_razorpay_signature(rz_order, rz_pay, rz_sig):
        order.payment_status = "paid"
        order.razorpay_payment_id = rz_pay
        if order.status == "pending":
            order.status = "confirmed"
        db.session.commit()
        flash("Payment successful! Thank you.", "success")
    else:
        app.logger.warning("Razorpay signature mismatch for %s", order.order_no)
        order.payment_status = "failed"
        db.session.commit()
        flash("We couldn't verify your payment. If money was debited, contact us with your order number.", "error")
    return redirect(url_for("order_success", order_no=order.order_no))


@app.route("/webhooks/razorpay", methods=["POST"])
def razorpay_webhook():
    """Razorpay சர்வர் நேரா அனுப்புற confirmation (browser மூடிட்டாலும் payment சேவ் ஆகும்).
    Razorpay Dashboard → Webhooks-ல இந்த URL + secret கொடுக்கணும்."""
    if not RAZORPAY_WEBHOOK_SECRET:
        return "webhook not configured", 400
    body = request.get_data()
    sig = request.headers.get("X-Razorpay-Signature", "")
    expected = hmac.new(RAZORPAY_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        app.logger.warning("Invalid Razorpay webhook signature")
        return "invalid signature", 400
    try:
        data = json.loads(body)
        event = data.get("event", "")
        pay = data.get("payload", {}).get("payment", {}).get("entity", {})
        order = Order.query.filter_by(razorpay_order_id=pay.get("order_id", "")).first()
        if order:
            if event in ("payment.captured", "order.paid"):
                order.payment_status = "paid"
                order.razorpay_payment_id = pay.get("id", "")
                if order.status == "pending":
                    order.status = "confirmed"
            elif event == "payment.failed" and order.payment_status != "paid":
                order.payment_status = "failed"
            db.session.commit()
    except Exception:
        db.session.rollback()
        app.logger.exception("Webhook processing error")
        return "error", 500
    return "ok", 200


# =============================================================================
# பகுதி 8 — SEO + PWA (மொபைல்ல ஆப் மாதிரி install பண்ண)
# =============================================================================
@app.route("/robots.txt")
def robots():
    body = f"User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /cart\nDisallow: /checkout\nDisallow: /pay\nDisallow: /order\n\nSitemap: {site_url()}/sitemap.xml\n"
    return Response(body, mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap():
    """Google-க்கு எல்லா பக்கங்களோட லிஸ்ட் (புது ப்ராடக்ட் தானா சேரும்)."""
    base = site_url()
    urls = [base + "/", base + "/shop", base + "/about", base + "/contact", base + "/track"]
    urls += [base + url_for("shop", cat_slug=c.slug) for c in Category.query.filter_by(is_active=True)]
    urls += [base + url_for("product_detail", slug=p.slug) for p in Product.query.filter_by(is_active=True)]
    urls += [base + url_for("policy", name=n) for n in POLICY_PAGES]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    xml += [f"<url><loc>{escape(u)}</loc></url>" for u in urls]
    xml.append("</urlset>")
    return Response("\n".join(xml), mimetype="application/xml")


def make_png_icon(size):
    """PWA ஆப் ஐகான் (PNG) — எந்த library-யும் இல்லாம கோடுலயே வரையும்.
    லோகோ இருந்தா Admin → Settings-ல 'App icon' அப்லோட் பண்ணலாம்."""
    plum, lav, white = (59, 15, 79), (196, 160, 226), (255, 255, 255)
    rows = []
    c = size / 2
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5 / size
            if 0.26 < d < 0.31:
                col = lav
            elif d < 0.08:
                col = white
            else:
                t = y / size
                col = tuple(int(plum[i] * (1 - t) + (107, 44, 145)[i] * t) for i in range(3))
            row += bytes(col)
        rows.append(bytes(row))
    raw = zlib.compress(b"".join(rows), 9)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


_ICON_CACHE = {}


@app.route("/icon-<int:size>.png")
def app_icon(size):
    if size not in (192, 512):
        abort(404)
    custom = get_setting("app_icon_path")
    if custom and os.path.exists(os.path.join(STATIC_DIR, custom)):
        return send_from_directory(STATIC_DIR, custom)
    if size not in _ICON_CACHE:
        _ICON_CACHE[size] = make_png_icon(size)
    return Response(_ICON_CACHE[size], mimetype="image/png", headers={"Cache-Control": "public, max-age=86400"})


@app.route("/manifest.webmanifest")
def manifest_store():
    """கஸ்டமர் ஆப் — 'Add to Home Screen' பண்ணா ஆப் மாதிரி திறக்கும்."""
    return jsonify(name=get_setting("store_name"), short_name="Open Glow", start_url="/", scope="/",
                   display="standalone", background_color="#ffffff", theme_color="#3B0F4F",
                   icons=[{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                          {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}])


@app.route("/admin/manifest.webmanifest")
def manifest_admin():
    """உங்க Admin ஆப் — போன்ல install பண்ணி ஆர்டர்களை மேனேஜ் பண்ணலாம்."""
    return jsonify(name="Open Glow Admin", short_name="OG Admin", start_url="/admin", scope="/admin",
                   display="standalone", background_color="#3B0F4F", theme_color="#3B0F4F",
                   icons=[{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                          {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}])


SERVICE_WORKER = """
// சின்ன Service Worker — ஆப் install ஆக தேவை. இன்டர்நெட் இல்லனா offline பக்கம் காட்டும்.
const CACHE = 'og-v1';
self.addEventListener('install', e => { self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(clients.claim()); });
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const url = new URL(e.request.url);
  if (url.pathname.startsWith('/static/')) {
    e.respondWith(caches.open(CACHE).then(c => c.match(e.request).then(r => r || fetch(e.request).then(resp => { c.put(e.request, resp.clone()); return resp; }))));
    return;
  }
  if (e.request.mode === 'navigate') {
    e.respondWith(fetch(e.request).catch(() => new Response('<meta name=viewport content="width=device-width"><body style="font-family:sans-serif;text-align:center;padding:60px;color:#3B0F4F"><h2>You are offline</h2><p>Please check your internet connection.</p></body>', {headers: {'Content-Type': 'text/html'}})));
  }
});
"""


@app.route("/sw.js")
def service_worker():
    return Response(SERVICE_WORKER, mimetype="application/javascript", headers={"Cache-Control": "no-cache"})


@app.route("/media/placeholder/<int:pid>.svg")
def placeholder_image(pid):
    """படம் இல்லாத ப்ராடக்ட்க்கு ஒரு அழகான பர்பிள் பாட்டில் படம் (SVG) உருவாக்கும்."""
    p = db.session.get(Product, pid)
    name = escape(p.name if p else "Open Glow")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 500">
<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4ECFA"/><stop offset="1" stop-color="#E3D2F1"/></linearGradient>
<linearGradient id="b" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#EFE6F7"/></linearGradient></defs>
<rect width="400" height="500" fill="url(#bg)"/><ellipse cx="200" cy="430" rx="110" ry="14" fill="#3B0F4F" opacity=".08"/>
<rect x="150" y="70" width="100" height="60" rx="10" fill="#6B2C91"/><rect x="125" y="125" width="150" height="300" rx="26" fill="url(#b)" stroke="#D9C6EA"/>
<text x="200" y="215" font-family="Georgia,serif" font-size="40" fill="#6B2C91" text-anchor="middle">OG</text>
<text x="200" y="245" font-family="Arial" font-size="11" letter-spacing="3" fill="#3B0F4F" text-anchor="middle">OPEN GLOW</text>
<foreignObject x="135" y="270" width="130" height="80"><div xmlns="http://www.w3.org/1999/xhtml" style="font:600 13px Arial;color:#3B0F4F;text-align:center">{name}</div></foreignObject>
<rect x="125" y="370" width="150" height="55" rx="0" fill="#6B2C91" opacity=".9"/></svg>"""
    return Response(svg, mimetype="image/svg+xml", headers={"Cache-Control": "public, max-age=3600"})


# =============================================================================
# பகுதி 9 — Admin பேனல் (/admin)
# =============================================================================
def admin_required(view):
    """Admin லாகின் பண்ணாம இந்த பக்கங்களை திறக்க முடியாது."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            if AdminUser.query.count() == 0:
                return redirect(url_for("admin_setup"))
            return redirect(url_for("admin_login", next=request.path))
        return view(*args, **kwargs)
    return wrapper


@app.route("/admin/setup", methods=["GET", "POST"])
def admin_setup():
    """முதல் முறை மட்டும்: Admin username + password உருவாக்கும் பக்கம்."""
    if AdminUser.query.count() > 0:
        return redirect(url_for("admin_login"))
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p1, p2 = request.form.get("password", ""), request.form.get("password2", "")
        if len(u) < 3:
            flash("Username குறைந்தது 3 எழுத்து வேணும்.", "error")
        elif len(p1) < 8:
            flash("Password குறைந்தது 8 எழுத்து வேணும்.", "error")
        elif p1 != p2:
            flash("இரண்டு password-ம் ஒரே மாதிரி இல்ல.", "error")
        else:
            a = AdminUser(username=u, password_hash=generate_password_hash(p1))
            db.session.add(a)
            db.session.commit()
            session["admin_id"] = a.id
            session.permanent = True
            flash("Admin account ரெடி! வெல்கம் 🎉", "success")
            return redirect(url_for("admin_dashboard"))
    return render_template("admin_login.html", setup=True)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """Admin லாகின். 5 முறை தப்பா போட்டா 10 நிமிஷம் lock ஆகும்."""
    if AdminUser.query.count() == 0:
        return redirect(url_for("admin_setup"))
    locked_until = session.get("login_lock_until")
    if locked_until and datetime.utcnow().timestamp() < locked_until:
        flash("பல முறை தவறான password. 10 நிமிஷம் கழிச்சு முயற்சி செய்யுங்க.", "error")
        return render_template("admin_login.html", setup=False)
    if request.method == "POST":
        u = AdminUser.query.filter_by(username=request.form.get("username", "").strip()).first()
        if u and check_password_hash(u.password_hash, request.form.get("password", "")):
            session.pop("login_fails", None)
            session["admin_id"] = u.id
            session.permanent = True
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/admin") else url_for("admin_dashboard"))
        session["login_fails"] = session.get("login_fails", 0) + 1
        if session["login_fails"] >= 5:
            session["login_lock_until"] = (datetime.utcnow() + timedelta(minutes=10)).timestamp()
            session["login_fails"] = 0
        app.logger.warning("Failed admin login from %s", request.remote_addr)
        flash("Username அல்லது password தவறு.", "error")
    return render_template("admin_login.html", setup=False)


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    """Dashboard: இன்றைய / மொத்த விற்பனை, புது ஆர்டர்கள், குறைந்த ஸ்டாக்."""
    today = datetime.utcnow().date()
    valid = Order.query.filter(Order.status != "cancelled")
    all_orders = valid.all()
    stats = dict(
        orders_total=len(all_orders),
        revenue=sum(o.total for o in all_orders),
        today_orders=sum(1 for o in all_orders if (o.created_at + timedelta(hours=5, minutes=30)).date() == today),
        pending=Order.query.filter_by(status="pending").count(),
        products=Product.query.count(),
        unread=ContactMessage.query.filter_by(is_read=False).count(),
        reviews_pending=Review.query.filter_by(is_approved=False).count(),
        subscribers=Subscriber.query.count(),
    )
    # கடைசி 7 நாள் விற்பனை (chart-க்கு)
    days = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        amt = sum(o.total for o in all_orders if (o.created_at + timedelta(hours=5, minutes=30)).date() == d)
        days.append({"label": d.strftime("%a"), "amount": amt})
    max_amt = max([d["amount"] for d in days] + [1])
    recent = Order.query.order_by(Order.created_at.desc()).limit(8).all()
    low_stock = Product.query.filter(Product.stock <= 10).order_by(Product.stock).all()
    return render_template("admin_dashboard.html", stats=stats, recent=recent, low_stock=low_stock,
                           days=days, max_amt=max_amt, active="dashboard")


@app.route("/admin/orders")
@admin_required
def admin_orders():
    status = request.args.get("status", "")
    q = request.args.get("q", "").strip()
    query = Order.query
    if status:
        query = query.filter_by(status=status)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Order.order_no.ilike(like), Order.customer_name.ilike(like), Order.phone.ilike(like)))
    orders = query.order_by(Order.created_at.desc()).limit(300).all()
    return render_template("admin_orders.html", orders=orders, status=status, q=q,
                           statuses=ORDER_STATUSES, active="orders")


@app.route("/admin/orders/<int:oid>", methods=["GET", "POST"])
@admin_required
def admin_order_detail(oid):
    """ஒரு ஆர்டரோட முழு விவரம் + ஸ்டேட்டஸ் மாத்துறது."""
    order = db.session.get(Order, oid) or abort(404)
    if request.method == "POST":
        new_status = request.form.get("status", order.status)
        new_pay = request.form.get("payment_status", order.payment_status)
        if new_status in ORDER_STATUSES:
            if new_status == "cancelled" and order.status != "cancelled":
                restock_order(order)              # cancel → ஸ்டாக் திரும்ப
            elif order.status == "cancelled" and new_status != "cancelled":
                for it in order.items:            # மீண்டும் active → ஸ்டாக் குறைக்க
                    p = db.session.get(Product, it.product_id) if it.product_id else None
                    if p:
                        p.stock = max(0, p.stock - it.qty)
            order.status = new_status
        # Online payment-ஐ கையால 'paid' ஆக்க முடியாது (Razorpay verify தான் பண்ணணும்)
        if new_pay in PAYMENT_STATUSES and not (order.payment_method == "razorpay" and new_pay == "paid" and not order.razorpay_payment_id):
            order.payment_status = new_pay
        order.tracking_info = request.form.get("tracking_info", "")[:255]
        db.session.commit()
        flash("ஆர்டர் அப்டேட் ஆயிடுச்சு.", "success")
        return redirect(url_for("admin_order_detail", oid=oid))
    from urllib.parse import quote
    cust_wa = f"https://wa.me/91{order.phone}?text=" + quote(
        f"Hi {order.customer_name}, your {get_setting('store_name')} order {order.order_no} is now {order.status.upper()}."
        + (f" Tracking: {order.tracking_info}" if order.tracking_info else ""))
    return render_template("admin_order_detail.html", order=order, statuses=ORDER_STATUSES,
                           pay_statuses=PAYMENT_STATUSES, cust_wa=cust_wa, active="orders")


@app.route("/admin/orders/export.csv")
@admin_required
def admin_orders_export():
    """எல்லா ஆர்டர்களையும் Excel-ல திறக்கக்கூடிய CSV ஃபைலா டவுன்லோட் பண்ணும்."""
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Order No", "Date (IST)", "Name", "Phone", "Email", "Address", "City", "State", "Pincode",
                "Items", "Subtotal", "Discount", "Shipping", "Total", "Payment", "Payment Status", "Status"])
    for o in Order.query.order_by(Order.created_at.desc()).all():
        w.writerow([o.order_no, ist(o.created_at), o.customer_name, o.phone, o.email, o.address_line, o.city,
                    o.state, o.pincode, "; ".join(f"{i.product_name} x{i.qty}" for i in o.items),
                    o.subtotal, o.discount, o.shipping, o.total, o.payment_method, o.payment_status, o.status])
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=open_glow_orders.csv"})


@app.route("/admin/products")
@admin_required
def admin_products():
    products = Product.query.order_by(Product.sort_order, Product.id).all()
    return render_template("admin_products.html", products=products, active="products")


@app.route("/admin/products/new", methods=["GET", "POST"])
@app.route("/admin/products/<int:pid>/edit", methods=["GET", "POST"])
@admin_required
def admin_product_form(pid=None):
    """ப்ராடக்ட் சேர்க்க / எடிட் பண்ண. இங்க சேர்த்தா தானா ஷாப்ல வரும் — கோடு தேவையில்ல."""
    p = db.session.get(Product, pid) if pid else Product()
    if pid and not p.id:
        abort(404)
    if request.method == "POST":
        f = request.form
        name = f.get("name", "").strip()
        if not name:
            flash("ப்ராடக்ட் பெயர் கொடுங்க.", "error")
            return render_template("admin_product_form.html", p=p, categories=Category.query.all(), active="products")
        p.name = name
        p.slug = unique_slug(Product, f.get("slug") or name, exclude_id=p.id)
        p.category_id = to_int(f.get("category_id")) or None
        for field in ["tagline", "short_desc", "description", "key_ingredients", "benefits", "how_to_use",
                      "ingredients", "size", "badge", "meta_title", "meta_description"]:
            setattr(p, field, f.get(field, "").strip())
        p.mrp = max(0, to_int(f.get("mrp")))
        p.price = max(0, to_int(f.get("price")))
        p.stock = max(0, to_int(f.get("stock")))
        p.sort_order = to_int(f.get("sort_order"))
        p.is_active = bool(f.get("is_active"))
        p.is_featured = bool(f.get("is_featured"))
        if p.mrp and p.price > p.mrp:
            p.mrp = p.price
        try:
            img = save_upload(request.files.get("image"))
            if img:
                p.image_path = img
        except ValueError as e:
            flash(str(e), "error")
        if f.get("remove_image"):
            p.image_path = ""
        if not p.id:
            db.session.add(p)
        db.session.commit()
        flash(f"'{p.name}' சேவ் ஆயிடுச்சு.", "success")
        return redirect(url_for("admin_products"))
    return render_template("admin_product_form.html", p=p, categories=Category.query.order_by(Category.sort_order).all(), active="products")


@app.route("/admin/products/<int:pid>/delete", methods=["POST"])
@admin_required
def admin_product_delete(pid):
    """ப்ராடக்ட் நீக்க. ஆர்டர் இருந்தா நீக்காம 'hide' மட்டும் பண்ணும் (பழைய ஆர்டர் பாதுகாப்பா)."""
    p = db.session.get(Product, pid) or abort(404)
    if OrderItem.query.filter_by(product_id=pid).first():
        p.is_active = False
        flash(f"'{p.name}'-க்கு ஆர்டர்கள் இருக்கிறதால, நீக்காம மறைச்சிருக்கேன் (hidden).", "success")
    else:
        Review.query.filter_by(product_id=pid).delete()
        db.session.delete(p)
        flash("ப்ராடக்ட் நீக்கப்பட்டது.", "success")
    db.session.commit()
    return redirect(url_for("admin_products"))


@app.route("/admin/categories", methods=["GET", "POST"])
@admin_required
def admin_categories():
    """கேட்டகிரி சேர்க்க / எடிட் / நீக்க (ஒரே பக்கத்துல)."""
    if request.method == "POST":
        action = request.form.get("action")
        cid = to_int(request.form.get("id"))
        if action == "delete":
            c = db.session.get(Category, cid)
            if c:
                if c.products:
                    flash("இந்த கேட்டகிரியில ப்ராடக்ட் இருக்கு. முதல்ல அவங்களை வேற கேட்டகிரிக்கு மாத்துங்க.", "error")
                else:
                    db.session.delete(c); db.session.commit(); flash("நீக்கப்பட்டது.", "success")
        else:
            name = request.form.get("name", "").strip()
            if name:
                c = db.session.get(Category, cid) if cid else Category()
                c.name = name
                c.slug = unique_slug(Category, request.form.get("slug") or name, exclude_id=c.id)
                c.description = request.form.get("description", "").strip()
                c.sort_order = to_int(request.form.get("sort_order"))
                c.is_active = bool(request.form.get("is_active"))
                if not c.id:
                    db.session.add(c)
                db.session.commit()
                flash("சேவ் ஆயிடுச்சு.", "success")
        return redirect(url_for("admin_categories"))
    return render_template("admin_categories.html", categories=Category.query.order_by(Category.sort_order).all(), active="categories")


@app.route("/admin/coupons", methods=["GET", "POST"])
@admin_required
def admin_coupons():
    """கூப்பன் சேர்க்க / on-off பண்ண / நீக்க."""
    if request.method == "POST":
        action = request.form.get("action")
        cid = to_int(request.form.get("id"))
        if action == "delete":
            c = db.session.get(Coupon, cid)
            if c:
                db.session.delete(c)
        elif action == "toggle":
            c = db.session.get(Coupon, cid)
            if c:
                c.is_active = not c.is_active
        else:
            code = re.sub(r"[^A-Z0-9]", "", request.form.get("code", "").upper())
            if not code:
                flash("கூப்பன் கோடு கொடுங்க (A-Z, 0-9).", "error")
                return redirect(url_for("admin_coupons"))
            if Coupon.query.filter_by(code=code).first():
                flash("இந்த கோடு ஏற்கனவே இருக்கு.", "error")
                return redirect(url_for("admin_coupons"))
            exp = request.form.get("expires_at")
            db.session.add(Coupon(code=code, kind=request.form.get("kind", "percent"),
                                  value=max(0, to_int(request.form.get("value"))),
                                  min_order=max(0, to_int(request.form.get("min_order"))),
                                  max_uses=max(0, to_int(request.form.get("max_uses"))),
                                  expires_at=datetime.strptime(exp, "%Y-%m-%d").date() if exp else None))
        db.session.commit()
        flash("சேவ் ஆயிடுச்சு.", "success")
        return redirect(url_for("admin_coupons"))
    return render_template("admin_coupons.html", coupons=Coupon.query.order_by(Coupon.id.desc()).all(), active="coupons")


@app.route("/admin/reviews", methods=["GET", "POST"])
@admin_required
def admin_reviews():
    """கஸ்டமர் ரிவ்யூக்களை approve / நீக்க."""
    if request.method == "POST":
        r = db.session.get(Review, to_int(request.form.get("id")))
        if r:
            if request.form.get("action") == "approve":
                r.is_approved = True
            elif request.form.get("action") == "hide":
                r.is_approved = False
            elif request.form.get("action") == "delete":
                db.session.delete(r)
            db.session.commit()
        return redirect(url_for("admin_reviews"))
    return render_template("admin_reviews.html", reviews=Review.query.order_by(Review.is_approved, Review.created_at.desc()).all(), active="reviews")


@app.route("/admin/messages", methods=["GET", "POST"])
@admin_required
def admin_messages():
    """Contact form மெசேஜ்கள் + Newsletter subscribers."""
    if request.method == "POST":
        m = db.session.get(ContactMessage, to_int(request.form.get("id")))
        if m:
            if request.form.get("action") == "delete":
                db.session.delete(m)
            else:
                m.is_read = True
            db.session.commit()
        return redirect(url_for("admin_messages"))
    return render_template("admin_messages.html", messages=ContactMessage.query.order_by(ContactMessage.created_at.desc()).all(),
                           subscribers=Subscriber.query.order_by(Subscriber.created_at.desc()).all(), active="messages")


# Settings பக்கத்துல காட்டுற fields: (key, லேபிள், வகை)
SETTINGS_FORM = [
    ("🏪 ஸ்டோர் விவரம்", [("store_name", "Store பெயர்", "text"), ("tagline", "Tagline", "text"),
                         ("owner_name", "Owner பெயர் (விருப்பம்)", "text")]),
    ("📞 தொடர்பு விவரம்", [("phone", "போன் நம்பர் (Call பட்டன்)", "text"),
                         ("whatsapp", "WhatsApp நம்பர் (91 சேர்த்து, எ.கா: 919943167946)", "text"),
                         ("email", "ஈமெயில்", "text"), ("address", "அட்ரஸ்", "textarea"),
                         ("show_address", "அட்ரஸ் வெப்சைட்ல காட்டணுமா?", "bool")]),
    ("📱 சோஷியல் மீடியா", [("instagram_handle", "Instagram username (@ இல்லாம)", "text"),
                          ("instagram_url", "Instagram லிங்க்", "text"), ("facebook_url", "Facebook லிங்க்", "text"),
                          ("youtube_url", "YouTube லிங்க்", "text")]),
    ("🚚 டெலிவரி & பேமெண்ட்", [("free_shipping_min", "இதுக்கு மேல ஃப்ரீ டெலிவரி (₹)", "number"),
                              ("shipping_fee", "டெலிவரி சார்ஜ் (₹)", "number"),
                              ("delivery_text", "டெலிவரி டெக்ஸ்ட்", "text"),
                              ("cod_enabled", "Cash on Delivery ஆன்", "bool"),
                              ("whatsapp_order_enabled", "WhatsApp ஆர்டர் ஆன்", "bool")]),
    ("🏠 முகப்பு பக்கம்", [("announcement", "மேல வர்ற அறிவிப்பு பட்டை", "text"), ("hero_title", "Hero தலைப்பு", "text"),
                         ("hero_subtitle", "Hero துணை வரி", "textarea"), ("about_text", "About Us", "textarea")]),
    ("🔍 SEO & Analytics", [("meta_description", "Google-ல வர்ற விவரம் (150 எழுத்துக்குள்)", "textarea"),
                           ("site_url", "வெப்சைட் முகவரி (லைவ் ஆனதும், எ.கா: https://openglow.in)", "text"),
                           ("ga_id", "Google Analytics ID (G-XXXX, விருப்பம்)", "text")]),
    ("📜 பாலிசிகள்", [("shipping_policy", "Shipping Policy", "textarea"), ("return_policy", "Return Policy", "textarea"),
                    ("privacy_policy", "Privacy Policy", "textarea"), ("terms", "Terms & Conditions", "textarea")]),
]


@app.route("/admin/settings", methods=["GET", "POST"])
@admin_required
def admin_settings():
    """எல்லா ஸ்டோர் விவரமும் இங்க மாத்தலாம் — போன், அட்ரஸ், லோகோ, டெலிவரி சார்ஜ், பாலிசி..."""
    if request.method == "POST":
        for _, fields in SETTINGS_FORM:
            for key, _, kind in fields:
                if kind == "bool":
                    set_setting(key, "1" if request.form.get(key) else "0")
                else:
                    set_setting(key, request.form.get(key, "").strip())
        # Instagram username மட்டும் கொடுத்து URL காலியா இருந்தா தானா உருவாக்கும்
        handle = request.form.get("instagram_handle", "").strip().lstrip("@")
        if handle and not request.form.get("instagram_url", "").strip():
            set_setting("instagram_url", f"https://instagram.com/{handle}")
        try:
            for key, field in [("logo_path", "logo"), ("logo_mark_path", "logo_mark"),
                               ("hero_image_path", "hero_image"), ("app_icon_path", "app_icon")]:
                path = save_upload(request.files.get(field))
                if path:
                    set_setting(key, path)
        except ValueError as e:
            flash(str(e), "error")
        db.session.commit()
        flash("Settings சேவ் ஆயிடுச்சு ✓ வெப்சைட்ல உடனே மாறும்.", "success")
        return redirect(url_for("admin_settings"))
    return render_template("admin_settings.html", form=SETTINGS_FORM, active="settings",
                           rz=razorpay_enabled(), rz_webhook=bool(RAZORPAY_WEBHOOK_SECRET),
                           db_kind="PostgreSQL" if "postgresql" in app.config["SQLALCHEMY_DATABASE_URI"] else "SQLite")


@app.route("/admin/password", methods=["POST"])
@admin_required
def admin_password():
    """Admin password மாத்த."""
    a = db.session.get(AdminUser, session["admin_id"])
    if not a or not check_password_hash(a.password_hash, request.form.get("current", "")):
        flash("இப்போதைய password தவறு.", "error")
    elif len(request.form.get("new", "")) < 8:
        flash("புது password குறைந்தது 8 எழுத்து வேணும்.", "error")
    else:
        a.password_hash = generate_password_hash(request.form["new"])
        db.session.commit()
        flash("Password மாறிடுச்சு.", "success")
    return redirect(url_for("admin_settings"))


# =============================================================================
# பகுதி 10 — Error பக்கங்கள் + Health Check
# =============================================================================
@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, title="Page not found",
                           message="The page you're looking for doesn't exist or has moved.",
                           page_title="Page not found", noindex=True), 404


@app.errorhandler(413)
def too_large(e):
    flash("படம் ரொம்ப பெரிசு (max 5 MB). சின்னதா ஆக்கி அப்லோட் பண்ணுங்க.", "error")
    return redirect(request.referrer or url_for("home"))


@app.errorhandler(500)
def server_error(e):
    """எதிர்பாராத எரர்: DB-ஐ rollback பண்ணி, errors.log-ல எழுதி, அழகான பக்கம் காட்டும்."""
    db.session.rollback()
    app.logger.exception("500 error on %s", request.path)
    return render_template("error.html", code=500, title="Something went wrong",
                           message="We're fixing it. Please try again in a moment or contact us on WhatsApp.",
                           page_title="Error", noindex=True), 500


@app.route("/health")
def health():
    """வெப்சைட்டும் DB-யும் சரியா வேலை செய்யுதான்னு செக் பண்ண: /health திறந்து பாருங்க."""
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify(status="ok", database="connected",
                       db_type="PostgreSQL" if "postgresql" in app.config["SQLALCHEMY_DATABASE_URI"] else "SQLite",
                       razorpay="enabled" if razorpay_enabled() else "disabled")
    except Exception as e:
        app.logger.exception("Health check failed")
        return jsonify(status="error", database="NOT connected", hint="Check DATABASE_URL in .env", detail=str(e)[:200]), 500


# =============================================================================
# பகுதி 11 — HTML Templates + CSS (டிசைன்)
#   CSS-ல மேல இருக்கிற :root கலர்களை மாத்தினா முழு வெப்சைட் கலர் மாறும்.
# =============================================================================
SITE_CSS = r"""
:root{
  --plum:#3B0F4F; --plum-2:#4E1868; --purple:#6B2C91; --violet:#8E4DB8; --lav:#C9AEE3;
  --lav-2:#E9DDF5; --lav-3:#F6F0FB; --white:#fff; --ink:#24112F; --muted:#6E5D7B; --line:#E7DCF0;
  --gold:#C9A86A; --ok:#1E7F4F; --err:#B3261E;
  --serif:'Cormorant Garamond',Georgia,serif; --sans:'Manrope',system-ui,-apple-system,Segoe UI,sans-serif;
  --r:18px; --shadow:0 10px 40px -12px rgba(59,15,79,.18); --shadow-lg:0 30px 80px -20px rgba(59,15,79,.30);
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font-family:var(--sans);color:var(--ink);background:#fff;line-height:1.6;-webkit-font-smoothing:antialiased}
img{max-width:100%;display:block}
a{color:inherit;text-decoration:none}
button,input,select,textarea{font:inherit;color:inherit}
:focus-visible{outline:3px solid var(--violet);outline-offset:3px;border-radius:6px}
.container{width:min(1240px,92%);margin-inline:auto}
.skip{position:absolute;left:-999px;top:0;background:var(--plum);color:#fff;padding:10px 16px;z-index:999}
.skip:focus{left:10px}
h1,h2,h3{font-family:var(--serif);font-weight:600;line-height:1.1;color:var(--plum);letter-spacing:-.01em}
.eyebrow{font-size:.75rem;letter-spacing:.28em;text-transform:uppercase;color:var(--purple);font-weight:700}
.section{padding:96px 0}
.section-head{text-align:center;max-width:640px;margin:0 auto 52px}
.section-head h2{font-size:clamp(2.1rem,4vw,3.2rem);margin:10px 0 12px}
.section-head p{color:var(--muted)}

/* Announcement + Header */
.announce{background:var(--plum);color:#EBDDF7;font-size:.8rem;text-align:center;padding:9px 12px;letter-spacing:.04em}
.header{position:sticky;top:0;z-index:50;background:rgba(255,255,255,.88);backdrop-filter:saturate(1.4) blur(14px);border-bottom:1px solid var(--line)}
.header .bar{display:flex;align-items:center;gap:28px;height:78px}
.brand{display:flex;align-items:center;gap:12px}
.brand img{height:48px;width:auto}
.brand .wm{display:flex;flex-direction:column;line-height:1}
.brand .wm b{font-family:var(--serif);font-size:1.45rem;color:var(--plum);letter-spacing:.04em;font-weight:600}
.brand .wm small{font-size:.58rem;letter-spacing:.42em;color:var(--purple);margin-top:4px}
.nav{display:flex;gap:28px;margin-left:12px}
.nav a{font-size:.92rem;font-weight:600;color:var(--ink);position:relative;padding:6px 0}
.nav a::after{content:"";position:absolute;left:0;bottom:0;height:2px;width:0;background:var(--purple);transition:width .3s}
.nav a:hover::after,.nav a.on::after{width:100%}
.h-actions{margin-left:auto;display:flex;align-items:center;gap:8px}
.search{display:flex;align-items:center;background:var(--lav-3);border:1px solid var(--line);border-radius:99px;padding:0 6px 0 16px}
.search input{border:0;background:none;outline:none;padding:10px 4px;width:180px;font-size:.88rem}
.icon-btn{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;border:0;background:none;cursor:pointer;position:relative;color:var(--plum)}
.icon-btn:hover{background:var(--lav-3)}
.icon-btn svg{width:22px;height:22px}
.badge-count{position:absolute;top:4px;right:2px;background:var(--purple);color:#fff;font-size:.68rem;font-weight:700;min-width:19px;height:19px;border-radius:99px;display:grid;place-items:center;padding:0 5px}
.menu-btn{display:none}
.mobile-nav{display:none}

/* Buttons */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:10px;padding:15px 30px;border-radius:99px;font-weight:700;font-size:.92rem;letter-spacing:.02em;border:1.5px solid transparent;cursor:pointer;transition:transform .2s,box-shadow .2s,background .2s}
.btn-primary{background:linear-gradient(135deg,var(--purple),var(--plum));color:#fff;box-shadow:0 12px 30px -10px rgba(107,44,145,.6)}
.btn-primary:hover{transform:translateY(-2px);box-shadow:0 18px 36px -10px rgba(107,44,145,.7)}
.btn-ghost{border-color:var(--plum);color:var(--plum);background:transparent}
.btn-ghost:hover{background:var(--plum);color:#fff}
.btn-wa{background:#1FAF55;color:#fff}
.btn svg{width:20px;height:20px;flex:none}
.btn-block{width:100%}
.btn[disabled]{opacity:.5;cursor:not-allowed;transform:none}

/* Hero */
.hero{position:relative;overflow:hidden;background:radial-gradient(1200px 600px at 85% 10%,#EBDCF8 0,transparent 60%),radial-gradient(900px 500px at 0% 100%,#F3EAFB 0,transparent 60%),#fff}
.hero .grid{display:grid;grid-template-columns:1.05fr 1fr;gap:56px;align-items:center;padding:72px 0 96px}
.hero h1{font-size:clamp(2.8rem,6vw,5.2rem);font-weight:500}
.hero h1 em{font-style:italic;color:var(--purple)}
.hero p.lead{font-size:1.12rem;color:var(--muted);max-width:520px;margin:22px 0 34px}
.hero .ctas{display:flex;gap:14px;flex-wrap:wrap}
.hero .promise{display:flex;gap:26px;margin-top:44px;flex-wrap:wrap}
.hero .promise div{font-family:var(--serif);font-size:1.25rem;color:var(--plum);display:flex;align-items:center;gap:10px}
.hero .promise span{width:8px;height:8px;border-radius:50%;background:var(--lav)}
.hero-visual{position:relative}
.hero-visual .arch{border-radius:300px 300px 28px 28px;overflow:hidden;box-shadow:var(--shadow-lg);aspect-ratio:4/4.3;background:var(--lav-2)}
.hero-visual .arch img{width:100%;height:100%;object-fit:cover;object-position:62% center}
.hero-visual .float{position:absolute;background:#fff;border-radius:16px;padding:14px 18px;box-shadow:var(--shadow);display:flex;gap:12px;align-items:center;font-size:.85rem;animation:float 6s ease-in-out infinite}
.hero-visual .float b{display:block;color:var(--plum);font-size:.95rem}
.hero-visual .f1{left:-34px;bottom:60px}
.hero-visual .f2{right:-20px;top:40px;animation-delay:-3s}
.dot-ic{width:40px;height:40px;border-radius:12px;background:var(--lav-2);display:grid;place-items:center;color:var(--purple)}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}

/* Trust strip */
.trust{background:var(--plum);color:#EBDDF7}
.trust .row{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;padding:26px 0}
.trust .item{display:flex;align-items:center;gap:14px;font-size:.9rem}
.trust .item b{display:block;color:#fff;font-size:.95rem}
.trust svg{width:30px;height:30px;flex:none;color:var(--lav)}

/* Product cards */
.grid-products{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:28px}
.card{background:#fff;border:1px solid var(--line);border-radius:var(--r);overflow:hidden;display:flex;flex-direction:column;transition:transform .35s,box-shadow .35s}
.card:hover{transform:translateY(-6px);box-shadow:var(--shadow-lg)}
.card .media{position:relative;aspect-ratio:4/4.6;background:linear-gradient(180deg,#F7F1FC,#EBDDF6);overflow:hidden}
.card .media img{width:100%;height:100%;object-fit:cover;transition:transform .8s}
.card:hover .media img{transform:scale(1.06)}
.card .tag{position:absolute;top:14px;left:14px;background:var(--plum);color:#fff;font-size:.7rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;padding:6px 12px;border-radius:99px}
.card .off{position:absolute;top:14px;right:14px;background:#fff;color:var(--purple);font-size:.72rem;font-weight:800;padding:6px 10px;border-radius:99px}
.card .body{padding:20px 20px 22px;display:flex;flex-direction:column;gap:6px;flex:1}
.card .cat{font-size:.7rem;letter-spacing:.2em;text-transform:uppercase;color:var(--purple);font-weight:700}
.card h3{font-size:1.45rem}
.card .desc{font-size:.88rem;color:var(--muted);flex:1}
.price-row{display:flex;align-items:baseline;gap:10px;margin:8px 0 12px}
.price{font-size:1.25rem;font-weight:800;color:var(--plum)}
.mrp{color:#9C8DA8;text-decoration:line-through;font-size:.9rem}
.save{color:var(--ok);font-size:.8rem;font-weight:700}
.stars{color:var(--gold);letter-spacing:2px;font-size:.9rem}
.card .add{width:100%}
.oos{font-size:.85rem;color:var(--err);font-weight:700}

/* Pillars */
.pillars{display:grid;grid-template-columns:repeat(3,1fr);gap:26px}
.pillar{padding:40px 32px;border-radius:var(--r);background:linear-gradient(160deg,var(--lav-3),#fff);border:1px solid var(--line);text-align:center}
.pillar .num{font-family:var(--serif);font-size:3.4rem;color:var(--lav);line-height:1}
.pillar h3{font-size:1.9rem;margin:6px 0 10px}
.pillar p{color:var(--muted);font-size:.95rem}
.pillar a{display:inline-block;margin-top:16px;color:var(--purple);font-weight:700;font-size:.9rem}

/* Routine band */
.routine{background:linear-gradient(135deg,var(--plum),#5B1F7C);color:#fff;border-radius:32px;padding:70px 60px;display:grid;grid-template-columns:1fr 1.2fr;gap:50px;align-items:center;position:relative;overflow:hidden}
.routine::after{content:"";position:absolute;right:-120px;top:-120px;width:380px;height:380px;border-radius:50%;background:radial-gradient(circle,rgba(201,174,227,.35),transparent 70%)}
.routine h2{color:#fff;font-size:clamp(2rem,4vw,3rem)}
.routine p{color:#DCCBEA;margin-top:14px}
.steps{display:grid;gap:14px;position:relative;z-index:1}
.step{display:flex;gap:18px;align-items:center;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);padding:16px 20px;border-radius:16px;transition:background .3s}
.step:hover{background:rgba(255,255,255,.15)}
.step .n{width:44px;height:44px;border-radius:50%;background:#fff;color:var(--plum);display:grid;place-items:center;font-weight:800;flex:none}
.step b{font-family:var(--serif);font-size:1.3rem;display:block}
.step small{color:#DCCBEA}

/* Reviews */
.reviews{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:22px}
.review{background:var(--lav-3);border-radius:var(--r);padding:28px}
.review p{font-family:var(--serif);font-size:1.2rem;color:var(--plum);margin:10px 0 14px}
.review small{color:var(--muted)}

/* Newsletter */
.newsletter{background:var(--lav-2);border-radius:32px;padding:64px 40px;text-align:center}
.newsletter h2{font-size:clamp(2rem,4vw,2.8rem)}
.newsletter form{display:flex;gap:10px;max-width:480px;margin:26px auto 0}
.newsletter input{flex:1;padding:15px 22px;border-radius:99px;border:1px solid var(--lav);background:#fff;outline:none}

/* Insta band */
.insta{text-align:center;padding:70px 0 90px}
.insta a.handle{font-family:var(--serif);font-size:clamp(1.8rem,4vw,2.6rem);color:var(--purple);font-style:italic}

/* Footer */
.footer{background:#22092F;color:#CDB9DD;padding:72px 0 26px;font-size:.9rem}
.footer .cols{display:grid;grid-template-columns:1.4fr 1fr 1fr 1.3fr;gap:40px}
.footer h4{color:#fff;font-family:var(--sans);font-size:.78rem;letter-spacing:.22em;text-transform:uppercase;margin-bottom:18px}
.footer a:hover{color:#fff}
.footer ul{list-style:none;display:grid;gap:10px}
.footer .brand-f img{height:70px;background:#fff;border-radius:14px;padding:6px 10px}
.footer .socials{display:flex;gap:10px;margin-top:18px}
.footer .socials a{width:40px;height:40px;border-radius:50%;border:1px solid rgba(255,255,255,.2);display:grid;place-items:center}
.footer .socials svg{width:18px;height:18px}
.footer .bottom{border-top:1px solid rgba(255,255,255,.1);margin-top:50px;padding-top:22px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;font-size:.8rem}

/* Floating WhatsApp */
.wa-float{position:fixed;right:22px;bottom:22px;z-index:60;width:58px;height:58px;border-radius:50%;background:#25D366;display:grid;place-items:center;box-shadow:0 12px 30px -8px rgba(37,211,102,.6);transition:transform .2s}
.wa-float:hover{transform:scale(1.08)}
.wa-float svg{width:30px;height:30px;color:#fff}

/* Page head */
.page-head{background:linear-gradient(180deg,var(--lav-3),#fff);padding:56px 0 40px;text-align:center}
.page-head h1{font-size:clamp(2.4rem,5vw,3.8rem)}
.crumbs{font-size:.82rem;color:var(--muted);margin-bottom:10px}
.crumbs a:hover{color:var(--purple)}

/* Shop toolbar */
.toolbar{display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin-bottom:34px}
.chips{display:flex;gap:10px;flex-wrap:wrap}
.chip{padding:9px 18px;border-radius:99px;border:1px solid var(--line);font-size:.86rem;font-weight:600;background:#fff}
.chip.on,.chip:hover{background:var(--plum);color:#fff;border-color:var(--plum)}
select.sort{padding:10px 16px;border-radius:99px;border:1px solid var(--line);background:#fff}

/* Product detail */
.pd{display:grid;grid-template-columns:1.05fr 1fr;gap:64px;padding:40px 0 80px;align-items:start}
.pd .gallery{position:sticky;top:110px;border-radius:28px;overflow:hidden;background:linear-gradient(180deg,#F7F1FC,#EBDDF6);aspect-ratio:1/1.05}
.pd .gallery img{width:100%;height:100%;object-fit:cover}
.pd h1{font-size:clamp(2.4rem,4.5vw,3.6rem)}
.pd .tagline{font-family:var(--serif);font-style:italic;font-size:1.35rem;color:var(--purple);margin:6px 0 14px}
.pd .price{font-size:1.8rem}
.pd .tax{font-size:.8rem;color:var(--muted)}
.benefits{list-style:none;display:grid;gap:10px;margin:22px 0}
.benefits li{display:flex;gap:12px;align-items:center}
.benefits li::before{content:"✓";width:24px;height:24px;border-radius:50%;background:var(--lav-2);color:var(--purple);display:grid;place-items:center;font-weight:800;font-size:.8rem;flex:none}
.qty{display:inline-flex;align-items:center;border:1px solid var(--line);border-radius:99px;overflow:hidden}
.qty button{width:44px;height:48px;border:0;background:#fff;font-size:1.2rem;cursor:pointer}
.qty input{width:46px;text-align:center;border:0;outline:none;-moz-appearance:textfield}
.qty input::-webkit-outer-spin-button,.qty input::-webkit-inner-spin-button{-webkit-appearance:none}
.buy-row{display:flex;gap:12px;flex-wrap:wrap;margin:22px 0}
.buy-row .btn{flex:1;min-width:160px}
.perks{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:20px 0;font-size:.8rem;text-align:center}
.perks div{background:var(--lav-3);border-radius:14px;padding:14px 8px}
.perks b{display:block;color:var(--plum);font-size:.86rem}
details.acc{border-top:1px solid var(--line);padding:18px 0}
details.acc:last-of-type{border-bottom:1px solid var(--line)}
details.acc summary{cursor:pointer;font-weight:700;list-style:none;display:flex;justify-content:space-between;color:var(--plum)}
details.acc summary::after{content:"+";font-size:1.3rem}
details.acc[open] summary::after{content:"–"}
details.acc .in{padding-top:12px;color:var(--muted);font-size:.95rem}

/* Forms */
.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.field{display:flex;flex-direction:column;gap:6px}
.field.full{grid-column:1/-1}
.field label{font-size:.82rem;font-weight:700;color:var(--plum)}
.field input,.field select,.field textarea{padding:13px 16px;border:1px solid var(--line);border-radius:12px;background:#fff;outline:none;transition:border .2s,box-shadow .2s}
.field input:focus,.field select:focus,.field textarea:focus{border-color:var(--violet);box-shadow:0 0 0 4px rgba(142,77,184,.12)}
.field .err{color:var(--err);font-size:.78rem}
.field.has-err input,.field.has-err select,.field.has-err textarea{border-color:var(--err)}
.hp{position:absolute;left:-9999px}

/* Cart + checkout */
.two-col{display:grid;grid-template-columns:1.5fr 1fr;gap:40px;align-items:start;padding:30px 0 90px}
.panel{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:28px}
.summary{background:var(--lav-3);border:0;position:sticky;top:110px}
.line-item{display:grid;grid-template-columns:90px 1fr auto;gap:18px;align-items:center;padding:18px 0;border-bottom:1px solid var(--line)}
.line-item:last-child{border:0}
.line-item img{width:90px;height:100px;object-fit:cover;border-radius:12px;background:var(--lav-2)}
.line-item h3{font-size:1.25rem}
.sum-row{display:flex;justify-content:space-between;padding:8px 0;font-size:.95rem}
.sum-row.total{border-top:1px solid var(--lav);margin-top:8px;padding-top:16px;font-size:1.2rem;font-weight:800;color:var(--plum)}
.progress{height:8px;background:#fff;border-radius:99px;overflow:hidden;margin:8px 0 4px}
.progress span{display:block;height:100%;background:linear-gradient(90deg,var(--violet),var(--plum))}
.link-btn{background:none;border:0;color:var(--purple);font-weight:700;cursor:pointer;font-size:.85rem}
.pay-opt{display:flex;gap:14px;align-items:flex-start;padding:16px;border:1.5px solid var(--line);border-radius:14px;cursor:pointer;margin-bottom:10px}
.pay-opt:has(input:checked){border-color:var(--purple);background:var(--lav-3)}
.pay-opt input{margin-top:4px;accent-color:var(--purple)}
.pay-opt small{color:var(--muted);display:block}

/* Flash */
.flashes{position:fixed;top:96px;right:20px;z-index:80;display:grid;gap:10px;max-width:380px}
.flash{padding:14px 18px;border-radius:14px;background:#fff;box-shadow:var(--shadow-lg);border-left:4px solid var(--ok);font-size:.9rem;animation:slide .4s}
.flash.error{border-color:var(--err)}
@keyframes slide{from{opacity:0;transform:translateX(30px)}}
.toast{position:fixed;left:50%;bottom:30px;transform:translateX(-50%) translateY(120px);background:var(--plum);color:#fff;padding:14px 24px;border-radius:99px;z-index:90;transition:transform .4s;font-size:.9rem;box-shadow:var(--shadow-lg)}
.toast.show{transform:translateX(-50%) translateY(0)}

/* Misc */
.prose{max-width:760px;margin:0 auto;padding:20px 0 90px;font-size:1.02rem;color:#3d2b49}
.prose p{margin-bottom:18px}
.center{text-align:center}
.status-track{display:flex;justify-content:space-between;margin:30px 0;position:relative}
.status-track::before{content:"";position:absolute;top:16px;left:5%;right:5%;height:3px;background:var(--line)}
.status-track div{position:relative;text-align:center;flex:1;font-size:.78rem;text-transform:capitalize}
.status-track i{width:34px;height:34px;border-radius:50%;background:#fff;border:3px solid var(--line);display:grid;place-items:center;margin:0 auto 8px;font-style:normal;font-weight:800;color:var(--muted)}
.status-track .done i{background:var(--purple);border-color:var(--purple);color:#fff}
.success-ic{width:84px;height:84px;border-radius:50%;background:var(--lav-2);color:var(--purple);display:grid;place-items:center;margin:0 auto 18px;font-size:2.4rem}
.cookie{position:fixed;left:20px;bottom:20px;max-width:360px;background:#fff;box-shadow:var(--shadow-lg);border-radius:16px;padding:18px;z-index:70;font-size:.85rem;display:none}
.reveal{opacity:0;transform:translateY(24px);transition:opacity .9s,transform .9s}
.reveal.in{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.reveal{opacity:1;transform:none}html{scroll-behavior:auto}}

/* Responsive */
@media (max-width:1024px){
  .nav,.search{display:none}
  .menu-btn{display:grid}
  .mobile-nav.open{display:block;border-top:1px solid var(--line);padding:12px 0 20px}
  .mobile-nav a{display:block;padding:12px 4%;font-weight:600}
  .mobile-nav form{padding:8px 4%}
  .mobile-nav input{width:100%;padding:12px 16px;border-radius:99px;border:1px solid var(--line)}
  .hero .grid,.pd,.two-col,.routine{grid-template-columns:1fr}
  .hero .grid{padding:40px 0 70px;gap:40px}
  .pd .gallery,.summary{position:static}
  .trust .row{grid-template-columns:1fr 1fr}
  .footer .cols{grid-template-columns:1fr 1fr}
  .pillars{grid-template-columns:1fr}
}
@media (max-width:640px){
  .section{padding:64px 0}
  .header .bar{height:66px}
  .brand img{height:40px}
  .brand .wm b{font-size:1.15rem}
  .hero-visual .f1{left:8px;bottom:14px}.hero-visual .f2{right:8px;top:14px}
  .routine{padding:44px 24px;border-radius:24px}
  .form-grid{grid-template-columns:1fr}
  .footer .cols{grid-template-columns:1fr}
  .newsletter form{flex-direction:column}
  .grid-products{grid-template-columns:1fr 1fr;gap:14px}
  .card .body{padding:14px}
  .card h3{font-size:1.15rem}
  .card .desc{display:none}
  .card .add{padding:12px 10px;font-size:.8rem}
  .trust .row{grid-template-columns:1fr}
  .line-item{grid-template-columns:70px 1fr;}
  .line-item img{width:70px;height:80px}
  .line-item .lt{grid-column:2}
  .perks{grid-template-columns:1fr}
}
"""

ADMIN_CSS = r"""
:root{--plum:#3B0F4F;--purple:#6B2C91;--lav:#C9AEE3;--lav-2:#EFE6F7;--bg:#F7F4FA;--line:#E7DCF0;--ink:#24112F;--muted:#776884;--ok:#1E7F4F;--err:#B3261E;--warn:#B26A00}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Manrope',system-ui,sans-serif;background:var(--bg);color:var(--ink);font-size:14px}
a{color:inherit;text-decoration:none}
button,input,select,textarea{font:inherit}
.layout{display:grid;grid-template-columns:250px 1fr;min-height:100vh}
.side{background:linear-gradient(180deg,var(--plum),#2A0A39);color:#D9C8E8;padding:24px 16px;position:sticky;top:0;height:100vh}
.side .logo{display:flex;align-items:center;gap:10px;padding:0 10px 26px;color:#fff;font-family:'Cormorant Garamond',serif;font-size:1.4rem;font-weight:600}
.side .logo span{width:40px;height:40px;border-radius:12px;background:#fff;display:grid;place-items:center;overflow:hidden}
.side .logo img{width:34px}
.side nav a{display:flex;align-items:center;gap:12px;padding:12px 14px;border-radius:12px;margin-bottom:4px;font-weight:600}
.side nav a:hover{background:rgba(255,255,255,.08)}
.side nav a.on{background:#fff;color:var(--plum)}
.side nav .pill{margin-left:auto;background:var(--lav);color:var(--plum);border-radius:99px;font-size:.7rem;padding:1px 8px}
.main{padding:28px 34px 100px;min-width:0}
.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:24px;gap:12px;flex-wrap:wrap}
.top h1{font-family:'Cormorant Garamond',serif;font-size:2.1rem;color:var(--plum)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:16px;margin-bottom:24px}
.stat{background:#fff;border-radius:16px;padding:20px;border:1px solid var(--line)}
.stat small{color:var(--muted);font-weight:600}
.stat b{display:block;font-size:1.7rem;color:var(--plum);margin-top:6px}
.box{background:#fff;border-radius:16px;border:1px solid var(--line);padding:22px;margin-bottom:20px}
.box h2{font-size:1rem;color:var(--plum);margin-bottom:14px}
.grid2{display:grid;grid-template-columns:2fr 1fr;gap:20px}
table{width:100%;border-collapse:collapse}
th{text-align:left;font-size:.72rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);padding:10px;border-bottom:1px solid var(--line)}
td{padding:12px 10px;border-bottom:1px solid var(--line);vertical-align:middle}
tr:hover td{background:#FBF8FD}
.table-wrap{overflow-x:auto}
.st{display:inline-block;padding:4px 10px;border-radius:99px;font-size:.72rem;font-weight:700;text-transform:capitalize;background:var(--lav-2);color:var(--purple)}
.st.delivered,.st.paid{background:#E2F4EA;color:var(--ok)}
.st.cancelled,.st.failed{background:#FBE4E2;color:var(--err)}
.st.pending,.st.unpaid{background:#FFF1DC;color:var(--warn)}
.btn{display:inline-flex;align-items:center;gap:8px;padding:10px 18px;border-radius:10px;border:1px solid var(--line);background:#fff;cursor:pointer;font-weight:700;color:var(--plum)}
.btn.primary{background:var(--purple);border-color:var(--purple);color:#fff}
.btn.danger{color:var(--err)}
.btn.sm{padding:6px 12px;font-size:.8rem}
.btn.wa{background:#1FAF55;color:#fff;border-color:#1FAF55}
.f{display:flex;flex-direction:column;gap:6px;margin-bottom:14px}
.f label{font-weight:700;font-size:.82rem;color:var(--plum)}
.f input,.f select,.f textarea{padding:11px 14px;border:1px solid var(--line);border-radius:10px;background:#fff;outline:none;width:100%}
.f input:focus,.f select:focus,.f textarea:focus{border-color:var(--purple)}
.f textarea{min-height:90px;resize:vertical}
.f small{color:var(--muted)}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px}
.check{display:flex;align-items:center;gap:10px;font-weight:600;margin-bottom:12px}
.check input{width:18px;height:18px;accent-color:var(--purple)}
.thumb{width:48px;height:54px;object-fit:cover;border-radius:8px;background:var(--lav-2)}
.flashes{margin-bottom:16px;display:grid;gap:8px}
.flash{padding:12px 16px;border-radius:12px;background:#E2F4EA;color:var(--ok);font-weight:600}
.flash.error{background:#FBE4E2;color:var(--err)}
.bars{display:flex;align-items:flex-end;gap:10px;height:160px;padding-top:10px}
.bars div{flex:1;display:flex;flex-direction:column;align-items:center;gap:6px;height:100%;justify-content:flex-end;font-size:.72rem;color:var(--muted)}
.bars span{width:100%;background:linear-gradient(180deg,#8E4DB8,var(--plum));border-radius:8px 8px 4px 4px;min-height:4px}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
.filters a{padding:7px 14px;border-radius:99px;background:#fff;border:1px solid var(--line);font-weight:600;font-size:.8rem;text-transform:capitalize}
.filters a.on{background:var(--plum);color:#fff;border-color:var(--plum)}
.login{min-height:100vh;display:grid;place-items:center;background:radial-gradient(800px 500px at 80% 0,#EBDCF8,transparent),var(--bg);padding:20px}
.login .box{width:min(420px,100%);padding:36px}
.login img{height:80px;margin:0 auto 16px;display:block}
.login h1{font-family:'Cormorant Garamond',serif;color:var(--plum);text-align:center;font-size:2rem;margin-bottom:6px}
.muted{color:var(--muted)}
.bottom-nav{display:none}
@media (max-width:860px){
  .layout{grid-template-columns:1fr}
  .side{display:none}
  .main{padding:18px 14px 100px}
  .grid2{grid-template-columns:1fr}
  .bottom-nav{display:flex;position:fixed;bottom:0;left:0;right:0;background:#fff;border-top:1px solid var(--line);z-index:50;padding:6px 4px calc(6px + env(safe-area-inset-bottom))}
  .bottom-nav a{flex:1;text-align:center;font-size:.68rem;font-weight:700;color:var(--muted);padding:6px 0;display:flex;flex-direction:column;align-items:center;gap:2px}
  .bottom-nav a .i{font-size:1.25rem}
  .bottom-nav a.on{color:var(--purple)}
  .hide-m{display:none}
  .cards{grid-template-columns:1fr 1fr;gap:10px}
  .stat{padding:14px}
  .stat b{font-size:1.3rem}
}
"""

# சின்ன SVG ஐகான்கள் (வெளி library தேவையில்ல)
ICONS = {
    "bag": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M5 8h14l-1.2 12H6.2L5 8z"/><path d="M9 8V6a3 3 0 016 0v2"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="18" height="18"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    "wa": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 00-8.6 15.1L2 22l5-1.3A10 10 0 1012 2zm0 18.2c-1.5 0-3-.4-4.3-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1112 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1-.2-.1-1-.4-2-1.2-.7-.7-1.2-1.5-1.4-1.7-.1-.2 0-.4.1-.5l.4-.4.2-.4v-.4l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.4.1-.7.3-.2.2-.9.9-.9 2.2s.9 2.5 1 2.7c.1.2 1.8 2.8 4.4 3.9 1.6.7 2.3.8 3.1.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.1-1.2l-.5-.2z"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg>',
    "truck": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M2 6h12v10H2zM14 9h4l4 4v3h-8z"/><circle cx="6" cy="18" r="2"/><circle cx="18" cy="18" r="2"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/></svg>',
    "cash": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="3"/></svg>',
    "chat": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M4 5h16v11H8l-4 4z"/></svg>',
    "phone": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2"/></svg>',
    "mail": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/></svg>',
    "fb": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M14 8h3V4h-3c-2.8 0-4 1.8-4 4.4V11H7v4h3v7h4v-7h3l1-4h-4V8.6c0-.4.3-.6 1-.6z"/></svg>',
    "yt": '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M22 8.2c-.2-1.5-1-2.5-2.5-2.7C17.3 5.2 12 5.2 12 5.2s-5.3 0-7.5.3C3 5.7 2.2 6.7 2 8.2 1.8 9.8 1.8 12 1.8 12s0 2.2.2 3.8c.2 1.5 1 2.5 2.5 2.7 2.2.3 7.5.3 7.5.3s5.3 0 7.5-.3c1.5-.2 2.3-1.2 2.5-2.7.2-1.6.2-3.8.2-3.8s0-2.2-.2-3.8zM10 15V9l5.2 3z"/></svg>',
}

TEMPLATES = {}

# ---------------------------------------------------------------- Base layout
TEMPLATES["base.html"] = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ page_title or S('store_name') }}</title>
<meta name="description" content="{{ (page_desc or S('meta_description'))[:300] }}">
{% if noindex %}<meta name="robots" content="noindex,nofollow">{% endif %}
<link rel="canonical" href="{{ site_url() }}{{ request.path }}">
<meta name="theme-color" content="#3B0F4F">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{{ S('store_name') }}">
<meta property="og:title" content="{{ page_title or S('store_name') }}">
<meta property="og:description" content="{{ (page_desc or S('meta_description'))[:300] }}">
<meta property="og:url" content="{{ site_url() }}{{ request.path }}">
{% set ogi = og_image or (url_for('static', filename=S('hero_image_path')) if S('hero_image_path') else '') %}
{% if ogi %}<meta property="og:image" content="{{ site_url() }}{{ ogi }}">{% endif %}
<meta name="twitter:card" content="summary_large_image">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="{{ url_for('static', filename=S('logo_mark_path')) if S('logo_mark_path') else '/icon-192.png' }}">
<link rel="apple-touch-icon" href="/icon-192.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/site.css">
<script type="application/ld+json">{{ {
  "@context":"https://schema.org","@type":"Organization","name":S('store_name'),"url":site_url(),
  "logo": site_url() ~ (url_for('static', filename=S('logo_path')) if S('logo_path') else '/icon-512.png'),
  "contactPoint":{"@type":"ContactPoint","telephone":"+91" ~ S('phone')[-10:],"contactType":"customer service","areaServed":"IN"},
  "sameAs":[S('instagram_url'),S('facebook_url'),S('youtube_url')]|select|list
} | tojson }}</script>
{% block head %}{% endblock %}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{% if S('announcement') %}<div class="announce">{{ S('announcement') }}</div>{% endif %}
<header class="header">
  <div class="container bar">
    <a class="brand" href="/" aria-label="{{ S('store_name') }} home">
      {% if S('logo_mark_path') %}<img src="{{ url_for('static', filename=S('logo_mark_path')) }}" alt="{{ S('store_name') }} logo" width="80" height="48">{% endif %}
      <span class="wm"><b>OPEN GLOW</b><small>COSMETICS</small></span>
    </a>
    <nav class="nav" aria-label="Main">
      <a href="/" class="{{ 'on' if request.path == '/' }}">Home</a>
      <a href="{{ url_for('shop') }}" class="{{ 'on' if request.path.startswith('/shop') or request.path.startswith('/product') }}">Shop</a>
      <a href="{{ url_for('about') }}" class="{{ 'on' if request.path == '/about' }}">Our Story</a>
      <a href="{{ url_for('track_order') }}" class="{{ 'on' if request.path == '/track' }}">Track Order</a>
      <a href="{{ url_for('contact') }}" class="{{ 'on' if request.path == '/contact' }}">Contact</a>
    </nav>
    <div class="h-actions">
      <form class="search" action="{{ url_for('shop') }}" role="search">
        <input name="q" placeholder="Search skincare…" aria-label="Search products" value="{{ request.args.get('q','') }}">
        <button class="icon-btn" aria-label="Search">{{ ICONS.search|safe }}</button>
      </form>
      <a class="icon-btn" href="{{ url_for('cart_view') }}" aria-label="Shopping bag">{{ ICONS.bag|safe }}
        <span class="badge-count" id="cartCount" {% if not cart_count() %}hidden{% endif %}>{{ cart_count() }}</span></a>
      <button class="icon-btn menu-btn" aria-label="Open menu" aria-expanded="false" onclick="let m=document.getElementById('mnav');m.classList.toggle('open');this.setAttribute('aria-expanded',m.classList.contains('open'))">{{ ICONS.menu|safe }}</button>
    </div>
  </div>
  <div class="mobile-nav" id="mnav">
    <form action="{{ url_for('shop') }}"><input name="q" placeholder="Search skincare…" aria-label="Search"></form>
    <a href="/">Home</a><a href="{{ url_for('shop') }}">Shop All</a>
    {% for c in nav_categories() %}<a href="{{ url_for('shop', cat_slug=c.slug) }}">— {{ c.name }}</a>{% endfor %}
    <a href="{{ url_for('about') }}">Our Story</a><a href="{{ url_for('track_order') }}">Track Order</a><a href="{{ url_for('contact') }}">Contact</a>
  </div>
</header>

{% with msgs = get_flashed_messages(with_categories=true) %}{% if msgs %}
<div class="flashes" role="status">{% for cat, m in msgs %}<div class="flash {{ cat }}">{{ m }}</div>{% endfor %}</div>
{% endif %}{% endwith %}

<main id="main">{% block content %}{% endblock %}</main>

<footer class="footer">
  <div class="container">
    <div class="cols">
      <div>
        <div class="brand-f">{% if S('logo_path') %}<img src="{{ url_for('static', filename=S('logo_path')) }}" alt="{{ S('store_name') }}" loading="lazy">{% else %}<h3 style="color:#fff">{{ S('store_name') }}</h3>{% endif %}</div>
        <p style="margin-top:18px;max-width:300px">{{ S('tagline') }}. Thoughtful daily skincare essentials, made for real routines.</p>
        <div class="socials">
          {% if S('instagram_url') %}<a href="{{ S('instagram_url') }}" target="_blank" rel="noopener" aria-label="Instagram">{{ ICONS.ig|safe }}</a>{% endif %}
          {% if S('facebook_url') %}<a href="{{ S('facebook_url') }}" target="_blank" rel="noopener" aria-label="Facebook">{{ ICONS.fb|safe }}</a>{% endif %}
          {% if S('youtube_url') %}<a href="{{ S('youtube_url') }}" target="_blank" rel="noopener" aria-label="YouTube">{{ ICONS.yt|safe }}</a>{% endif %}
          <a href="{{ whatsapp_link() }}" target="_blank" rel="noopener" aria-label="WhatsApp">{{ ICONS.wa|safe }}</a>
        </div>
      </div>
      <div><h4>Shop</h4><ul>
        <li><a href="{{ url_for('shop') }}">All Products</a></li>
        {% for c in nav_categories() %}<li><a href="{{ url_for('shop', cat_slug=c.slug) }}">{{ c.name }}</a></li>{% endfor %}
      </ul></div>
      <div><h4>Help</h4><ul>
        <li><a href="{{ url_for('track_order') }}">Track Order</a></li>
        <li><a href="{{ url_for('policy', name='shipping-policy') }}">Shipping Policy</a></li>
        <li><a href="{{ url_for('policy', name='return-policy') }}">Return Policy</a></li>
        <li><a href="{{ url_for('policy', name='privacy-policy') }}">Privacy Policy</a></li>
        <li><a href="{{ url_for('policy', name='terms') }}">Terms & Conditions</a></li>
      </ul></div>
      <div><h4>Get in touch</h4><ul>
        <li><a href="tel:+91{{ S('phone')[-10:] }}">📞 +91 {{ S('phone')[-10:] }}</a></li>
        <li><a href="{{ whatsapp_link('Hi! I have a question about Open Glow products.') }}" target="_blank" rel="noopener">💬 WhatsApp us</a></li>
        <li><a href="mailto:{{ S('email') }}">✉️ {{ S('email') }}</a></li>
        {% if S('show_address') == '1' and S('address') %}<li>📍 {{ S('address') }}</li>{% endif %}
      </ul></div>
    </div>
    <div class="bottom"><span>© {{ now.year }} {{ S('store_name') }}. All rights reserved.</span><span>{{ S('tagline') }}</span></div>
  </div>
</footer>

<a class="wa-float" href="{{ whatsapp_link('Hi! I would like to know more about Open Glow products.') }}" target="_blank" rel="noopener" aria-label="Chat on WhatsApp">{{ ICONS.wa|safe }}</a>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
{% if S('ga_id') %}<div class="cookie" id="cookie"><p>We use analytics cookies to improve your experience.</p><div style="display:flex;gap:8px;margin-top:12px"><button class="btn btn-primary" style="padding:10px 18px" onclick="consent(true)">Accept</button><button class="btn btn-ghost" style="padding:10px 18px" onclick="consent(false)">Decline</button></div></div>{% endif %}
<script>
// Scroll-ல மெதுவா தோன்றும் animation
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{threshold:.12});
document.querySelectorAll('.reveal').forEach(el=>io.observe(el));
// Flash மெசேஜ் 5 செகண்ட்ல மறையும்
setTimeout(()=>document.querySelectorAll('.flash').forEach(f=>f.remove()),5000);
// பக்கம் reload ஆகாம Cart-ல சேர்க்க (AJAX)
document.querySelectorAll('form.ajax-add').forEach(f=>f.addEventListener('submit',async ev=>{
  if(ev.submitter && ev.submitter.name==='buy_now') return;
  ev.preventDefault();
  try{
    const r=await fetch(f.action,{method:'POST',body:new FormData(f),headers:{'X-Requested-With':'fetch'}});
    const d=await r.json(); const c=document.getElementById('cartCount');
    c.textContent=d.count; c.hidden=false; showToast('✓ '+d.name+' added to your bag');
  }catch(e){f.submit()}
}));
function showToast(t){const el=document.getElementById('toast');el.textContent=t;el.classList.add('show');setTimeout(()=>el.classList.remove('show'),2600)}
// PWA — ஆப் மாதிரி install பண்ண
if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js').catch(()=>{})}
{% if S('ga_id') %}
// Analytics — கஸ்டமர் Accept பண்ணா மட்டும் load ஆகும் (privacy)
function loadGA(){const s=document.createElement('script');s.src='https://www.googletagmanager.com/gtag/js?id={{ S("ga_id") }}';s.async=1;document.head.appendChild(s);window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};gtag('js',new Date());gtag('config','{{ S("ga_id") }}')}
function consent(y){try{localStorage.setItem('og_consent',y?'1':'0')}catch(e){}document.getElementById('cookie').style.display='none';if(y)loadGA()}
let cv=null;try{cv=localStorage.getItem('og_consent')}catch(e){}
if(cv==='1')loadGA();else if(cv===null)document.getElementById('cookie').style.display='block';
{% endif %}
</script>
{% block scripts %}{% endblock %}
</body></html>"""

# ---------------------------------------------------------------- Product card (macro)
TEMPLATES["_macros.html"] = r"""
{% macro product_card(p) %}
<article class="card reveal">
  <a class="media" href="{{ url_for('product_detail', slug=p.slug) }}" aria-label="{{ p.name }}">
    <img src="{{ p.image_url }}" alt="{{ p.name }} {{ p.size }} by Open Glow Cosmetics" loading="lazy" width="400" height="460">
    {% if p.badge %}<span class="tag">{{ p.badge }}</span>{% endif %}
    {% if p.discount_percent %}<span class="off">{{ p.discount_percent }}% OFF</span>{% endif %}
  </a>
  <div class="body">
    <span class="cat">{{ p.category.name if p.category else 'Skincare' }} · {{ p.size }}</span>
    <h3><a href="{{ url_for('product_detail', slug=p.slug) }}">{{ p.name }}</a></h3>
    {% set r = p.rating() %}{% if r %}<span class="stars" aria-label="Rated {{ r }} out of 5">{{ '★' * (r|round|int) }}{{ '☆' * (5 - (r|round|int)) }} <small style="color:var(--muted)">({{ p.approved_reviews()|length }})</small></span>{% endif %}
    <p class="desc">{{ p.short_desc }}</p>
    <div class="price-row"><span class="price">{{ p.price|inr }}</span>{% if p.mrp > p.price %}<span class="mrp">{{ p.mrp|inr }}</span>{% endif %}</div>
    {% if p.in_stock %}
    <form class="ajax-add" method="post" action="{{ url_for('cart_add') }}">
      <input type="hidden" name="_csrf" value="{{ csrf_token() }}"><input type="hidden" name="product_id" value="{{ p.id }}">
      <button class="btn btn-primary add">Add to Bag</button>
    </form>
    {% else %}<span class="oos">Out of stock</span>{% endif %}
  </div>
</article>
{% endmacro %}
"""

# ---------------------------------------------------------------- Home
TEMPLATES["home.html"] = r"""{% extends "base.html" %}{% from "_macros.html" import product_card with context %}
{% block content %}
<section class="hero">
  <div class="container grid">
    <div class="reveal">
      <span class="eyebrow">Daily Skincare Essentials</span>
      <h1 style="margin-top:16px">{{ S('hero_title')|e|replace('glow', '<em>glow</em>'|safe) }}</h1>
      <p class="lead">{{ S('hero_subtitle') }}</p>
      <div class="ctas">
        <a class="btn btn-primary" href="{{ url_for('shop') }}">Shop the Collection →</a>
        <a class="btn btn-ghost" href="#routine">Build My Routine</a>
      </div>
      <div class="promise"><div><span></span>Renew</div><div><span></span>Hydrate</div><div><span></span>Radiate</div></div>
    </div>
    <div class="hero-visual reveal">
      <div class="arch">{% if S('hero_image_path') %}<img src="{{ url_for('static', filename=S('hero_image_path')) }}" alt="Open Glow Niacinamide Serum, Salicylic Acid Face Wash and Sunscreen SPF 30" fetchpriority="high">{% endif %}</div>
      <div class="float f1"><span class="dot-ic">{{ ICONS.truck|safe }}</span><div><b>Free delivery</b>on orders above {{ S('free_shipping_min')|inr }}</div></div>
      <div class="float f2"><span class="dot-ic">{{ ICONS.cash|safe }}</span><div><b>Cash on Delivery</b>Pay when it arrives</div></div>
    </div>
  </div>
</section>

<section class="trust" aria-label="Why shop with us">
  <div class="container row">
    <div class="item">{{ ICONS.truck|safe }}<div><b>Pan-India Delivery</b>{{ S('delivery_text') }}</div></div>
    <div class="item">{{ ICONS.cash|safe }}<div><b>Cash on Delivery</b>Available across India</div></div>
    <div class="item">{{ ICONS.shield|safe }}<div><b>Secure Checkout</b>Your details stay private</div></div>
    <div class="item">{{ ICONS.chat|safe }}<div><b>WhatsApp Support</b>Real people, quick replies</div></div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head reveal"><span class="eyebrow">The Collection</span><h2>Essentials your skin will love</h2><p>Three focused formulas that work together — a gentle cleanser, a targeted serum and everyday sun protection.</p></div>
    <div class="grid-products">{% for p in products %}{{ product_card(p) }}{% endfor %}</div>
    <div class="center" style="margin-top:44px"><a class="btn btn-ghost" href="{{ url_for('shop') }}">View All Products</a></div>
  </div>
</section>

<section class="section" style="padding-top:0">
  <div class="container pillars">
    <div class="pillar reveal"><div class="num">01</div><h3>Renew</h3><p>Start fresh every day with a cleanse that clears away oil and impurities without stripping.</p><a href="{{ url_for('shop', cat_slug='cleansers') }}">Shop Cleansers →</a></div>
    <div class="pillar reveal"><div class="num">02</div><h3>Hydrate</h3><p>Lightweight treatments that sink in fast and keep skin feeling balanced and comfortable.</p><a href="{{ url_for('shop', cat_slug='serums') }}">Shop Serums →</a></div>
    <div class="pillar reveal"><div class="num">03</div><h3>Radiate</h3><p>Protect your glow from daily sun exposure with a non-greasy, everyday sunscreen.</p><a href="{{ url_for('shop', cat_slug='sun-care') }}">Shop Sun Care →</a></div>
  </div>
</section>

<section class="section" id="routine" style="padding-top:0">
  <div class="container">
    <div class="routine reveal">
      <div><span class="eyebrow" style="color:var(--lav)">Your 3-Step Routine</span><h2 style="margin-top:12px">Simple steps.<br><em style="font-style:italic;color:var(--lav)">Visible care.</em></h2>
        <p>Great skin is about consistency, not complexity. Follow these three steps every morning for a routine that's easy to stick with.</p>
        <a class="btn" style="background:#fff;color:var(--plum);margin-top:26px" href="{{ url_for('shop') }}">Shop the Routine</a></div>
      <div class="steps">
        {% for p in products[:3] %}
        <a class="step" href="{{ url_for('product_detail', slug=p.slug) }}"><span class="n">{{ loop.index }}</span><div><b>{{ ['Cleanse','Treat','Protect'][loop.index0] }} — {{ p.name }}</b><small>{{ p.tagline }} · {{ p.price|inr }}</small></div></a>
        {% endfor %}
      </div>
    </div>
  </div>
</section>

{% if reviews %}
<section class="section" style="padding-top:0">
  <div class="container">
    <div class="section-head reveal"><span class="eyebrow">Verified Reviews</span><h2>Loved by our customers</h2></div>
    <div class="reviews">{% for r in reviews %}<div class="review reveal"><span class="stars">{{ '★' * r.rating }}{{ '☆' * (5 - r.rating) }}</span><p>“{{ r.comment }}”</p><small>— {{ r.name }} on {{ r.product.name }}</small></div>{% endfor %}</div>
  </div>
</section>
{% endif %}

<section class="section" id="newsletter" style="padding-top:0">
  <div class="container"><div class="newsletter reveal">
    <span class="eyebrow">Join the Glow Club</span>
    <h2 style="margin-top:10px">Get 10% off your first order</h2>
    <p style="color:var(--muted);margin-top:10px">Skincare tips, early access to new launches and members-only offers.</p>
    <form method="post" action="{{ url_for('subscribe') }}"><input type="hidden" name="_csrf" value="{{ csrf_token() }}">
      <input type="email" name="email" required placeholder="Your email address" aria-label="Email address"><button class="btn btn-primary">Subscribe</button></form>
  </div></div>
</section>

{% if S('instagram_handle') %}
<section class="insta"><span class="eyebrow">Follow our glow</span><br><a class="handle" href="{{ S('instagram_url') }}" target="_blank" rel="noopener">@{{ S('instagram_handle') }}</a></section>
{% endif %}
{% endblock %}"""

# ---------------------------------------------------------------- Shop
TEMPLATES["shop.html"] = r"""{% extends "base.html" %}{% from "_macros.html" import product_card with context %}
{% block content %}
<section class="page-head"><div class="container">
  <div class="crumbs"><a href="/">Home</a> / <a href="{{ url_for('shop') }}">Shop</a>{% if category %} / {{ category.name }}{% endif %}</div>
  <h1>{{ category.name if category else ('Results for “' ~ q ~ '”' if q else 'Shop All') }}</h1>
  {% if category and category.description %}<p style="color:var(--muted);margin-top:10px">{{ category.description }}</p>{% endif %}
</div></section>
<section class="container" style="padding-bottom:90px">
  <div class="toolbar">
    <div class="chips"><a class="chip {{ 'on' if not category }}" href="{{ url_for('shop') }}">All</a>
      {% for c in nav_categories() %}<a class="chip {{ 'on' if category and category.id == c.id }}" href="{{ url_for('shop', cat_slug=c.slug) }}">{{ c.name }}</a>{% endfor %}</div>
    <form><input type="hidden" name="q" value="{{ q }}"><select class="sort" name="sort" aria-label="Sort products" onchange="this.form.submit()">
      {% for v, l in [('featured','Featured'),('price_low','Price: Low to High'),('price_high','Price: High to Low'),('new','Newest')] %}<option value="{{ v }}" {{ 'selected' if sort == v }}>{{ l }}</option>{% endfor %}
    </select></form>
  </div>
  {% if products %}<div class="grid-products">{% for p in products %}{{ product_card(p) }}{% endfor %}</div>
  {% else %}<div class="center" style="padding:60px 0"><h2>No products found</h2><p style="color:var(--muted);margin:10px 0 24px">Try a different search or browse all products.</p><a class="btn btn-primary" href="{{ url_for('shop') }}">Browse All</a></div>{% endif %}
</section>
{% endblock %}"""

# ---------------------------------------------------------------- Product detail
TEMPLATES["product.html"] = r"""{% extends "base.html" %}{% from "_macros.html" import product_card with context %}
{% block head %}
{% set r = p.rating() %}
<script type="application/ld+json">{{ {
 "@context":"https://schema.org/","@type":"Product","name":p.name ~ " " ~ p.size,"image":[site_url() ~ p.image_url],
 "description":p.description or p.short_desc,"sku":"OG-" ~ p.id,"brand":{"@type":"Brand","name":"Open Glow Cosmetics"},
 "offers":{"@type":"Offer","url":site_url() ~ url_for('product_detail', slug=p.slug),"priceCurrency":"INR","price":p.price,
   "availability":"https://schema.org/" ~ ("InStock" if p.in_stock else "OutOfStock"),"itemCondition":"https://schema.org/NewCondition"}
} | tojson }}</script>
{% if r %}<script type="application/ld+json">{{ {"@context":"https://schema.org/","@type":"Product","name":p.name,"aggregateRating":{"@type":"AggregateRating","ratingValue":r,"reviewCount":p.approved_reviews()|length}} | tojson }}</script>{% endif %}
<script type="application/ld+json">{{ {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
 {"@type":"ListItem","position":1,"name":"Home","item":site_url() ~ "/"},
 {"@type":"ListItem","position":2,"name":"Shop","item":site_url() ~ url_for('shop')},
 {"@type":"ListItem","position":3,"name":p.name,"item":site_url() ~ url_for('product_detail', slug=p.slug)}]} | tojson }}</script>
{% endblock %}
{% block content %}
<div class="container">
  <div class="crumbs" style="padding-top:26px"><a href="/">Home</a> / <a href="{{ url_for('shop') }}">Shop</a>{% if p.category %} / <a href="{{ url_for('shop', cat_slug=p.category.slug) }}">{{ p.category.name }}</a>{% endif %} / {{ p.name }}</div>
  <div class="pd">
    <div class="gallery"><img src="{{ p.image_url }}" alt="{{ p.name }} {{ p.size }} — Open Glow Cosmetics" width="600" height="630"></div>
    <div>
      <span class="eyebrow">{{ p.category.name if p.category else 'Skincare' }} · {{ p.size }}</span>
      <h1 style="margin-top:10px">{{ p.name }}</h1>
      {% if p.tagline %}<p class="tagline">{{ p.tagline }}</p>{% endif %}
      {% set r = p.rating() %}{% if r %}<a href="#reviews" class="stars">{{ '★' * (r|round|int) }}{{ '☆' * (5 - (r|round|int)) }} <small style="color:var(--muted)">{{ r }} · {{ p.approved_reviews()|length }} reviews</small></a>{% endif %}
      <div class="price-row" style="margin-top:14px"><span class="price">{{ p.price|inr }}</span>
        {% if p.mrp > p.price %}<span class="mrp">MRP {{ p.mrp|inr }}</span><span class="save">Save {{ (p.mrp - p.price)|inr }} ({{ p.discount_percent }}%)</span>{% endif %}</div>
      <p class="tax">Inclusive of all taxes</p>
      <p style="margin-top:16px;color:#4b3a57">{{ p.short_desc }}</p>
      {% if p.benefits %}<ul class="benefits">{% for b in p.benefits|lines %}<li>{{ b }}</li>{% endfor %}</ul>{% endif %}
      {% if p.in_stock %}
      <form method="post" action="{{ url_for('cart_add') }}" class="ajax-add">
        <input type="hidden" name="_csrf" value="{{ csrf_token() }}"><input type="hidden" name="product_id" value="{{ p.id }}">
        <div class="qty" aria-label="Quantity"><button type="button" onclick="q.stepDown()" aria-label="Decrease">−</button><input id="q" name="qty" type="number" value="1" min="1" max="{{ [p.stock, 20]|min }}" aria-label="Quantity"><button type="button" onclick="q.stepUp()" aria-label="Increase">+</button></div>
        {% if p.stock <= 10 %}<span style="margin-left:14px;color:var(--err);font-weight:700;font-size:.85rem">Only {{ p.stock }} left!</span>{% endif %}
        <div class="buy-row"><button class="btn btn-ghost">Add to Bag</button><button class="btn btn-primary" name="buy_now" value="1">Buy Now</button></div>
      </form>
      {% else %}<p class="oos" style="margin:20px 0">Currently out of stock</p>{% endif %}
      <a class="btn btn-wa btn-block" href="{{ whatsapp_link('Hi! I want to order ' ~ p.name ~ ' (' ~ p.size ~ ')') }}" target="_blank" rel="noopener">{{ ICONS.wa|safe }} Order on WhatsApp</a>
      <div class="perks"><div><b>Free Shipping</b>above {{ S('free_shipping_min')|inr }}</div><div><b>Cash on Delivery</b>available</div><div><b>3–7 Days</b>pan-India</div></div>
      {% if p.description %}<details class="acc" open><summary>Description</summary><div class="in">{{ p.description|nl2br }}</div></details>{% endif %}
      {% if p.key_ingredients %}<details class="acc"><summary>Key Ingredients</summary><div class="in">{{ p.key_ingredients|nl2br }}</div></details>{% endif %}
      {% if p.how_to_use %}<details class="acc"><summary>How to Use</summary><div class="in">{{ p.how_to_use|nl2br }}</div></details>{% endif %}
      {% if p.ingredients %}<details class="acc"><summary>Full Ingredients</summary><div class="in">{{ p.ingredients|nl2br }}<br><br><small>For external use only. Do a patch test before first use.</small></div></details>{% endif %}
    </div>
  </div>

  <section id="reviews" style="padding-bottom:70px">
    <div class="section-head" style="margin-bottom:30px"><span class="eyebrow">Reviews</span><h2>What customers say</h2></div>
    <div class="two-col" style="padding:0">
      <div>{% for r in p.approved_reviews() %}<div class="review" style="margin-bottom:14px"><span class="stars">{{ '★' * r.rating }}{{ '☆' * (5 - r.rating) }}</span><p>“{{ r.comment }}”</p><small>— {{ r.name }}</small></div>
        {% else %}<p style="color:var(--muted)">No reviews yet. Be the first to share your experience!</p>{% endfor %}</div>
      <form class="panel" method="post" action="{{ url_for('add_review', slug=p.slug) }}">
        <h3 style="margin-bottom:14px">Write a review</h3><input type="hidden" name="_csrf" value="{{ csrf_token() }}"><input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
        <div class="field" style="margin-bottom:12px"><label for="rn">Your name</label><input id="rn" name="name" required maxlength="80"></div>
        <div class="field" style="margin-bottom:12px"><label for="rr">Rating</label><select id="rr" name="rating">{% for i in [5,4,3,2,1] %}<option value="{{ i }}">{{ '★' * i }} ({{ i }})</option>{% endfor %}</select></div>
        <div class="field" style="margin-bottom:16px"><label for="rc">Your review</label><textarea id="rc" name="comment" rows="4" required minlength="5"></textarea></div>
        <button class="btn btn-primary btn-block">Submit Review</button>
      </form>
    </div>
  </section>

  {% if related %}<section style="padding-bottom:90px"><div class="section-head"><span class="eyebrow">Complete your routine</span><h2>You may also like</h2></div>
  <div class="grid-products">{% for x in related %}{{ product_card(x) }}{% endfor %}</div></section>{% endif %}
</div>
{% endblock %}"""

# ---------------------------------------------------------------- Cart
TEMPLATES["cart.html"] = r"""{% extends "base.html" %}
{% block content %}
<section class="page-head"><div class="container"><h1>Your Bag</h1></div></section>
<div class="container">
{% if c['items'] %}
<div class="two-col">
  <div class="panel">
    {% for it in c['items'] %}{% set p = it.product %}
    <div class="line-item">
      <a href="{{ url_for('product_detail', slug=p.slug) }}"><img src="{{ p.image_url }}" alt="{{ p.name }}" loading="lazy"></a>
      <div><h3>{{ p.name }}</h3><small style="color:var(--muted)">{{ p.size }} · {{ p.price|inr }} each</small>
        <form method="post" action="{{ url_for('cart_update') }}" style="display:flex;gap:10px;align-items:center;margin-top:10px">
          <input type="hidden" name="_csrf" value="{{ csrf_token() }}"><input type="hidden" name="product_id" value="{{ p.id }}">
          <div class="qty"><button name="qty" value="{{ it.qty - 1 }}" aria-label="Decrease">−</button><input value="{{ it.qty }}" readonly aria-label="Quantity"><button name="qty" value="{{ it.qty + 1 }}" aria-label="Increase" {% if it.qty >= p.stock %}disabled{% endif %}>+</button></div>
          <button class="link-btn" name="qty" value="0">Remove</button>
        </form></div>
      <div class="lt price">{{ it.line_total|inr }}</div>
    </div>
    {% endfor %}
  </div>
  <aside class="panel summary">
    <h3 style="margin-bottom:14px">Order Summary</h3>
    {% if c.to_free > 0 %}<p style="font-size:.85rem">Add <b>{{ c.to_free|inr }}</b> more for <b>FREE delivery</b></p><div class="progress"><span style="width:{{ ((c.free_min - c.to_free) * 100 / c.free_min)|int }}%"></span></div>
    {% else %}<p style="font-size:.85rem;color:var(--ok);font-weight:700">🎉 You've unlocked FREE delivery!</p>{% endif %}
    <form method="post" action="{{ url_for('cart_coupon') }}" style="display:flex;gap:8px;margin:18px 0">
      <input type="hidden" name="_csrf" value="{{ csrf_token() }}">
      {% if c.coupon %}<div style="flex:1;font-size:.9rem">Coupon <b>{{ c.coupon.code }}</b> applied ✓</div><button class="link-btn" name="remove" value="1">Remove</button>
      {% else %}<input name="code" placeholder="Coupon code" aria-label="Coupon code" style="flex:1;padding:12px 14px;border-radius:12px;border:1px solid var(--line)"><button class="btn btn-ghost" style="padding:10px 18px">Apply</button>{% endif %}
    </form>
    <div class="sum-row"><span>Subtotal</span><span>{{ c.subtotal|inr }}</span></div>
    {% if c.discount %}<div class="sum-row" style="color:var(--ok)"><span>Discount</span><span>− {{ c.discount|inr }}</span></div>{% endif %}
    <div class="sum-row"><span>Delivery</span><span>{{ 'FREE' if c.shipping == 0 else c.shipping|inr }}</span></div>
    <div class="sum-row total"><span>Total</span><span>{{ c.total|inr }}</span></div>
    <a class="btn btn-primary btn-block" style="margin-top:18px" href="{{ url_for('checkout') }}">Proceed to Checkout →</a>
    <a class="btn btn-ghost btn-block" style="margin-top:10px" href="{{ url_for('shop') }}">Continue Shopping</a>
  </aside>
</div>
{% else %}
<div class="center" style="padding:60px 0 100px"><div class="success-ic">{{ ICONS.bag|safe }}</div><h2>Your bag is empty</h2><p style="color:var(--muted);margin:10px 0 26px">Discover our daily skincare essentials.</p><a class="btn btn-primary" href="{{ url_for('shop') }}">Start Shopping</a></div>
{% endif %}
</div>
{% endblock %}"""

# ---------------------------------------------------------------- Checkout
TEMPLATES["checkout.html"] = r"""{% extends "base.html" %}
{% macro f(name, label, type='text', full=false, ph='', auto='') %}
<div class="field {{ 'full' if full }} {{ 'has-err' if errors.get(name) }}"><label for="{{ name }}">{{ label }}</label>
{% if type == 'textarea' %}<textarea id="{{ name }}" name="{{ name }}" rows="3" placeholder="{{ ph }}" autocomplete="{{ auto }}">{{ form.get(name,'') }}</textarea>
{% else %}<input id="{{ name }}" name="{{ name }}" type="{{ type }}" value="{{ form.get(name,'') }}" placeholder="{{ ph }}" autocomplete="{{ auto }}">{% endif %}
{% if errors.get(name) %}<span class="err">{{ errors[name] }}</span>{% endif %}</div>
{% endmacro %}
{% block content %}
<section class="page-head" style="padding-bottom:20px"><div class="container"><h1>Checkout</h1><p style="color:var(--muted);margin-top:8px">🔒 Secure checkout · Your details are only used to deliver your order</p></div></section>
<div class="container">
<form method="post" class="two-col" novalidate>
  <input type="hidden" name="_csrf" value="{{ csrf_token() }}">
  <div class="panel">
    <h3 style="margin-bottom:18px">Delivery Details</h3>
    <div class="form-grid">
      {{ f('customer_name', 'Full name *', full=true, auto='name') }}
      {{ f('phone', 'Mobile number *', 'tel', ph='10-digit mobile', auto='tel') }}
      {{ f('email', 'Email (for order updates)', 'email', auto='email') }}
      {{ f('address_line', 'Address (House no, street, area, landmark) *', 'textarea', full=true, auto='street-address') }}
      {{ f('city', 'City / Town *', auto='address-level2') }}
      {{ f('pincode', 'Pincode *', ph='6 digits', auto='postal-code') }}
      <div class="field full {{ 'has-err' if errors.get('state') }}"><label for="state">State *</label>
        <select id="state" name="state"><option value="">Select state</option>{% for s in states %}<option {{ 'selected' if form.get('state', 'Tamil Nadu') == s }}>{{ s }}</option>{% endfor %}</select>
        {% if errors.get('state') %}<span class="err">{{ errors.state }}</span>{% endif %}</div>
      {{ f('notes', 'Order notes (optional)', 'textarea', full=true) }}
    </div>
    <h3 style="margin:28px 0 14px">Payment Method</h3>
    {% set pm = form.get('payment_method', 'cod') %}
    {% if razorpay_enabled() %}<label class="pay-opt"><input type="radio" name="payment_method" value="razorpay" {{ 'checked' if pm == 'razorpay' }}><div><b>Pay Online — UPI / Cards / NetBanking</b><small>Secured by Razorpay. Instant confirmation.</small></div></label>{% endif %}
    {% if S('cod_enabled') == '1' %}<label class="pay-opt"><input type="radio" name="payment_method" value="cod" {{ 'checked' if pm == 'cod' }}><div><b>Cash on Delivery</b><small>Pay in cash or UPI when your order arrives.</small></div></label>{% endif %}
    {% if S('whatsapp_order_enabled') == '1' %}<label class="pay-opt"><input type="radio" name="payment_method" value="whatsapp" {{ 'checked' if pm == 'whatsapp' }}><div><b>Confirm on WhatsApp</b><small>We'll message you to confirm and share payment options.</small></div></label>{% endif %}
    {% if errors.get('payment_method') %}<span class="err" style="color:var(--err)">{{ errors.payment_method }}</span>{% endif %}
  </div>
  <aside class="panel summary">
    <h3 style="margin-bottom:10px">Your Order</h3>
    {% for it in c['items'] %}<div class="sum-row"><span>{{ it.product.name }} × {{ it.qty }}</span><span>{{ it.line_total|inr }}</span></div>{% endfor %}
    <div class="sum-row" style="border-top:1px solid var(--lav);margin-top:8px;padding-top:14px"><span>Subtotal</span><span>{{ c.subtotal|inr }}</span></div>
    {% if c.discount %}<div class="sum-row" style="color:var(--ok)"><span>Discount ({{ c.coupon.code }})</span><span>− {{ c.discount|inr }}</span></div>{% endif %}
    <div class="sum-row"><span>Delivery</span><span>{{ 'FREE' if c.shipping == 0 else c.shipping|inr }}</span></div>
    <div class="sum-row total"><span>Total</span><span>{{ c.total|inr }}</span></div>
    <button class="btn btn-primary btn-block" style="margin-top:18px" onclick="this.disabled=true;this.textContent='Placing order…';this.form.submit()">Place Order</button>
    <p style="font-size:.78rem;color:var(--muted);margin-top:12px">By placing your order you agree to our <a href="{{ url_for('policy', name='terms') }}" style="text-decoration:underline">Terms</a> and <a href="{{ url_for('policy', name='return-policy') }}" style="text-decoration:underline">Return Policy</a>.</p>
  </aside>
</form>
</div>
{% endblock %}"""

# ---------------------------------------------------------------- Razorpay payment page
TEMPLATES["pay.html"] = r"""{% extends "base.html" %}
{% block content %}
<section class="container center" style="padding:80px 0 110px;max-width:560px">
  <div class="success-ic">🔒</div><h1 style="font-size:2.6rem">Complete your payment</h1>
  <p style="color:var(--muted);margin:12px 0 26px">Order <b>{{ order.order_no }}</b> · Amount <b>{{ order.total|inr }}</b></p>
  <button id="payBtn" class="btn btn-primary">Pay {{ order.total|inr }} securely</button>
  <p style="margin-top:20px;font-size:.85rem"><a href="{{ url_for('order_success', order_no=order.order_no) }}" style="text-decoration:underline">Having trouble? View your order</a></p>
  <form id="vf" method="post" action="{{ url_for('pay_verify') }}"><input type="hidden" name="_csrf" value="{{ csrf_token() }}">
    <input type="hidden" name="razorpay_order_id"><input type="hidden" name="razorpay_payment_id"><input type="hidden" name="razorpay_signature"></form>
</section>
{% endblock %}
{% block scripts %}
<script src="https://checkout.razorpay.com/v1/checkout.js"></script>
<script>
const opts={key:"{{ key_id }}",amount:{{ order.total * 100 }},currency:"INR",name:{{ S('store_name')|tojson }},
  description:"Order {{ order.order_no }}",order_id:"{{ order.razorpay_order_id }}",
  prefill:{name:{{ order.customer_name|tojson }},contact:"{{ order.phone }}",email:{{ order.email|tojson }}},theme:{color:"#6B2C91"},
  handler:function(r){const f=document.getElementById('vf');f.razorpay_order_id.value=r.razorpay_order_id;f.razorpay_payment_id.value=r.razorpay_payment_id;f.razorpay_signature.value=r.razorpay_signature;f.submit()}};
function openPay(){try{new Razorpay(opts).open()}catch(e){showToast('Payment window could not open. Please refresh.')}}
document.getElementById('payBtn').onclick=openPay; window.addEventListener('load',openPay);
</script>
{% endblock %}"""

# ---------------------------------------------------------------- Order success
TEMPLATES["order_success.html"] = r"""{% extends "base.html" %}
{% block content %}
<section class="container" style="padding:70px 0 100px;max-width:760px">
  <div class="center"><div class="success-ic">✓</div>
    <h1 style="font-size:clamp(2.2rem,5vw,3.2rem)">Thank you, {{ order.customer_name.split()[0] }}!</h1>
    <p style="color:var(--muted);margin-top:10px">Your order <b>{{ order.order_no }}</b> has been placed. Save this number to track your order.</p></div>
  <div class="panel" style="margin-top:34px">
    {% for it in order['items'] %}<div class="sum-row"><span>{{ it.product_name }} × {{ it.qty }}</span><span>{{ it.line_total|inr }}</span></div>{% endfor %}
    <div class="sum-row" style="border-top:1px solid var(--line);margin-top:8px;padding-top:12px"><span>Subtotal</span><span>{{ order.subtotal|inr }}</span></div>
    {% if order.discount %}<div class="sum-row" style="color:var(--ok)"><span>Discount</span><span>− {{ order.discount|inr }}</span></div>{% endif %}
    <div class="sum-row"><span>Delivery</span><span>{{ 'FREE' if order.shipping == 0 else order.shipping|inr }}</span></div>
    <div class="sum-row total"><span>Total</span><span>{{ order.total|inr }}</span></div>
    <p style="margin-top:16px;font-size:.92rem"><b>Payment:</b> {{ {'cod':'Cash on Delivery','whatsapp':'Confirm on WhatsApp','razorpay':'Online'}[order.payment_method] }} —
      <span style="text-transform:capitalize;font-weight:700;color:{{ 'var(--ok)' if order.payment_status == 'paid' else 'var(--purple)' }}">{{ order.payment_status }}</span></p>
    <p style="font-size:.92rem;margin-top:6px"><b>Deliver to:</b> {{ order.address_line }}, {{ order.city }}, {{ order.state }} - {{ order.pincode }}</p>
  </div>
  <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:24px">
    {% if order.payment_method == 'razorpay' and order.payment_status != 'paid' and razorpay_enabled() %}<a class="btn btn-primary" href="{{ url_for('pay_online', order_no=order.order_no) }}">Retry Payment</a>{% endif %}
    <a class="btn btn-wa" href="{{ whatsapp_link(wa_text) }}" target="_blank" rel="noopener">{{ 'Confirm order on WhatsApp' if order.payment_method == 'whatsapp' else 'Share order on WhatsApp' }}</a>
    <a class="btn btn-ghost" href="{{ url_for('shop') }}">Continue Shopping</a>
  </div>
</section>
{% endblock %}"""

# ---------------------------------------------------------------- Track
TEMPLATES["track.html"] = r"""{% extends "base.html" %}
{% block content %}
<section class="page-head"><div class="container"><h1>Track Your Order</h1><p style="color:var(--muted);margin-top:8px">Enter your order number and the mobile number used at checkout.</p></div></section>
<section class="container" style="max-width:720px;padding-bottom:100px">
  <form class="panel" method="post"><input type="hidden" name="_csrf" value="{{ csrf_token() }}">
    <div class="form-grid"><div class="field"><label for="on">Order number</label><input id="on" name="order_no" placeholder="OG261221-XXXX" required value="{{ request.form.get('order_no','') }}"></div>
      <div class="field"><label for="ph">Mobile number</label><input id="ph" name="phone" type="tel" required value="{{ request.form.get('phone','') }}"></div></div>
    <button class="btn btn-primary" style="margin-top:18px">Track Order</button>
    {% if error %}<p style="color:var(--err);margin-top:12px">{{ error }}</p>{% endif %}
  </form>
  {% if order %}
  <div class="panel" style="margin-top:22px">
    <h3>Order {{ order.order_no }}</h3><p style="color:var(--muted);font-size:.88rem">Placed on {{ order.created_at|ist }} · Total {{ order.total|inr }}</p>
    {% if order.status == 'cancelled' %}<p style="color:var(--err);font-weight:700;margin-top:16px">This order has been cancelled.</p>
    {% else %}{% set idx = statuses.index(order.status) if order.status in statuses else 0 %}
    <div class="status-track">{% for s in statuses %}<div class="{{ 'done' if loop.index0 <= idx }}"><i>{{ '✓' if loop.index0 <= idx else loop.index }}</i>{{ s }}</div>{% endfor %}</div>{% endif %}
    {% if order.tracking_info %}<p><b>Courier / Tracking:</b> {{ order.tracking_info }}</p>{% endif %}
  </div>{% endif %}
</section>
{% endblock %}"""

# ---------------------------------------------------------------- Contact
TEMPLATES["contact.html"] = r"""{% extends "base.html" %}
{% block content %}
<section class="page-head"><div class="container"><h1>We'd love to hear from you</h1><p style="color:var(--muted);margin-top:8px">Questions about products, orders or your routine? Reach out anytime.</p></div></section>
<section class="container two-col">
  <form class="panel" method="post"><input type="hidden" name="_csrf" value="{{ csrf_token() }}"><input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <div class="form-grid">
      <div class="field"><label for="cn">Name *</label><input id="cn" name="name" required></div>
      <div class="field"><label for="cp">Phone</label><input id="cp" name="phone" type="tel"></div>
      <div class="field full"><label for="ce">Email</label><input id="ce" name="email" type="email"></div>
      <div class="field full"><label for="cm">Message *</label><textarea id="cm" name="message" rows="5" required></textarea></div>
    </div><button class="btn btn-primary" style="margin-top:18px">Send Message</button>
  </form>
  <aside class="panel summary">
    <h3 style="margin-bottom:16px">Contact details</h3>
    <p style="margin-bottom:14px"><b>WhatsApp / Phone</b><br><a href="tel:+91{{ S('phone')[-10:] }}">+91 {{ S('phone')[-10:] }}</a></p>
    <p style="margin-bottom:14px"><b>Email</b><br><a href="mailto:{{ S('email') }}">{{ S('email') }}</a></p>
    {% if S('show_address') == '1' and S('address') %}<p style="margin-bottom:14px"><b>Address</b><br>{{ S('address') }}</p>{% endif %}
    {% if S('instagram_handle') %}<p style="margin-bottom:18px"><b>Instagram</b><br><a href="{{ S('instagram_url') }}" target="_blank" rel="noopener">@{{ S('instagram_handle') }}</a></p>{% endif %}
    <a class="btn btn-wa btn-block" href="{{ whatsapp_link('Hi! I have a question.') }}" target="_blank" rel="noopener">Chat on WhatsApp</a>
  </aside>
</section>
{% endblock %}"""

TEMPLATES["page.html"] = r"""{% extends "base.html" %}
{% block content %}
<section class="page-head"><div class="container"><h1>{{ heading }}</h1></div></section>
<article class="container prose">{% for para in body.split('\n\n') %}<p>{{ para|nl2br }}</p>{% endfor %}</article>
{% endblock %}"""

TEMPLATES["error.html"] = r"""{% extends "base.html" %}
{% block content %}
<section class="container center" style="padding:100px 0 120px"><p class="eyebrow">Error {{ code }}</p><h1 style="font-size:3rem;margin:12px 0">{{ title }}</h1>
<p style="color:var(--muted);margin-bottom:28px">{{ message }}</p><a class="btn btn-primary" href="/">Back to Home</a> <a class="btn btn-ghost" href="{{ whatsapp_link() }}">WhatsApp Us</a></section>
{% endblock %}"""

# ================================================================ ADMIN TEMPLATES
TEMPLATES["admin_base.html"] = r"""<!doctype html><html lang="ta"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Open Glow Admin</title><meta name="robots" content="noindex,nofollow"><meta name="theme-color" content="#3B0F4F">
<link rel="manifest" href="/admin/manifest.webmanifest"><link rel="apple-touch-icon" href="/icon-192.png"><meta name="apple-mobile-web-app-capable" content="yes">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600&family=Manrope:wght@400;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/admin.css"></head><body>
{% set links = [('dashboard','admin_dashboard','📊','Dashboard'),('orders','admin_orders','📦','Orders'),('products','admin_products','🧴','Products'),('categories','admin_categories','🗂️','Categories'),('coupons','admin_coupons','🏷️','Coupons'),('reviews','admin_reviews','⭐','Reviews'),('messages','admin_messages','💬','Messages'),('settings','admin_settings','⚙️','Settings')] %}
<div class="layout">
<aside class="side"><div class="logo"><span>{% if S('logo_mark_path') %}<img src="{{ url_for('static', filename=S('logo_mark_path')) }}" alt="">{% else %}OG{% endif %}</span>Admin</div>
<nav>{% for key, ep, ic, label in links %}<a href="{{ url_for(ep) }}" class="{{ 'on' if active == key }}">{{ ic }} {{ label }}</a>{% endfor %}
<a href="/" target="_blank">🌐 வெப்சைட் பார்க்க</a><a href="{{ url_for('admin_logout') }}">🚪 Logout</a></nav></aside>
<main class="main">
{% with msgs = get_flashed_messages(with_categories=true) %}{% if msgs %}<div class="flashes">{% for cat, m in msgs %}<div class="flash {{ cat }}">{{ m }}</div>{% endfor %}</div>{% endif %}{% endwith %}
{% block content %}{% endblock %}
</main></div>
<nav class="bottom-nav">{% for key, ep, ic, label in links[:3] + [links[6], links[7]] %}<a href="{{ url_for(ep) }}" class="{{ 'on' if active == key }}"><span class="i">{{ ic }}</span>{{ label }}</a>{% endfor %}</nav>
<script>if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js').catch(()=>{})}</script>
</body></html>"""

TEMPLATES["admin_login.html"] = r"""<!doctype html><html lang="ta"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Admin Login</title><meta name="robots" content="noindex"><link rel="manifest" href="/admin/manifest.webmanifest"><meta name="theme-color" content="#3B0F4F">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600&family=Manrope:wght@400;600;700&display=swap" rel="stylesheet"><link rel="stylesheet" href="/admin.css"></head>
<body><div class="login"><form class="box" method="post">
{% if S('logo_path') %}<img src="{{ url_for('static', filename=S('logo_path')) }}" alt="Open Glow">{% endif %}
<h1>{{ 'Admin அக்கவுண்ட் உருவாக்குங்க' if setup else 'Admin Login' }}</h1>
<p class="muted" style="text-align:center;margin-bottom:22px">{{ 'முதல் முறை மட்டும். இந்த username/password-ஐ நினைவுல வச்சுக்குங்க.' if setup else 'உங்க ஸ்டோரை மேனேஜ் பண்ண லாகின் பண்ணுங்க' }}</p>
{% with msgs = get_flashed_messages(with_categories=true) %}{% if msgs %}<div class="flashes">{% for cat, m in msgs %}<div class="flash {{ cat }}">{{ m }}</div>{% endfor %}</div>{% endif %}{% endwith %}
<input type="hidden" name="_csrf" value="{{ csrf_token() }}">
<div class="f"><label>Username</label><input name="username" required autocomplete="username"></div>
<div class="f"><label>Password</label><input name="password" type="password" required autocomplete="{{ 'new-password' if setup else 'current-password' }}">{% if setup %}<small>குறைந்தது 8 எழுத்து</small>{% endif %}</div>
{% if setup %}<div class="f"><label>Password மீண்டும்</label><input name="password2" type="password" required autocomplete="new-password"></div>{% endif %}
<button class="btn primary" style="width:100%;justify-content:center;padding:13px">{{ 'உருவாக்கு' if setup else 'Login' }}</button>
</form></div></body></html>"""

TEMPLATES["admin_dashboard.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>வணக்கம்! 👋</h1><a class="btn primary" href="{{ url_for('admin_product_form') }}">+ புது ப்ராடக்ட்</a></div>
<div class="cards">
  <div class="stat"><small>மொத்த விற்பனை</small><b>{{ stats.revenue|inr }}</b></div>
  <div class="stat"><small>மொத்த ஆர்டர்கள்</small><b>{{ stats.orders_total }}</b></div>
  <div class="stat"><small>இன்றைய ஆர்டர்கள்</small><b>{{ stats.today_orders }}</b></div>
  <div class="stat"><small>Pending ஆர்டர்கள்</small><b style="color:#B26A00">{{ stats.pending }}</b></div>
  <div class="stat"><small>படிக்காத மெசேஜ்</small><b>{{ stats.unread }}</b></div>
  <div class="stat"><small>Approve பண்ண வேண்டிய ரிவ்யூ</small><b>{{ stats.reviews_pending }}</b></div>
  <div class="stat"><small>Subscribers</small><b>{{ stats.subscribers }}</b></div>
  <div class="stat"><small>ப்ராடக்ட்ஸ்</small><b>{{ stats.products }}</b></div>
</div>
<div class="grid2">
  <div class="box"><h2>கடைசி 7 நாள் விற்பனை</h2><div class="bars">{% for d in days %}<div><small>{{ d.amount|inr if d.amount else '' }}</small><span style="height:{{ (d.amount * 100 / max_amt)|int }}%"></span>{{ d.label }}</div>{% endfor %}</div></div>
  <div class="box"><h2>⚠️ குறைந்த ஸ்டாக் (≤10)</h2>{% for p in low_stock %}<p style="display:flex;justify-content:space-between;padding:6px 0"><a href="{{ url_for('admin_product_form', pid=p.id) }}">{{ p.name }}</a><b style="color:{{ '#B3261E' if p.stock == 0 else '#B26A00' }}">{{ p.stock }}</b></p>{% else %}<p class="muted">எல்லா ப்ராடக்ட்லயும் போதுமான ஸ்டாக் இருக்கு ✓</p>{% endfor %}</div>
</div>
<div class="box"><h2>புது ஆர்டர்கள்</h2><div class="table-wrap"><table><tr><th>Order</th><th>கஸ்டமர்</th><th class="hide-m">தேதி</th><th>Total</th><th>Status</th></tr>
{% for o in recent %}<tr onclick="location='{{ url_for('admin_order_detail', oid=o.id) }}'" style="cursor:pointer"><td><b>{{ o.order_no }}</b></td><td>{{ o.customer_name }}</td><td class="hide-m">{{ o.created_at|ist }}</td><td>{{ o.total|inr }}</td><td><span class="st {{ o.status }}">{{ o.status }}</span></td></tr>
{% else %}<tr><td colspan="5" class="muted">இன்னும் ஆர்டர் இல்ல. வெப்சைட்ல ஒரு டெஸ்ட் ஆர்டர் போட்டு பாருங்க!</td></tr>{% endfor %}</table></div></div>
<div class="box"><h2>📱 இந்த Admin-ஐ போன்ல ஆப்பா install பண்ண</h2><p class="muted">போன் Chrome-ல இந்த பக்கத்தை திறந்து → மேல ⋮ மெனு → <b>"Add to Home screen" / "Install app"</b> அழுத்துங்க. "OG Admin" ஆப் உங்க போன்ல வரும்.</p></div>
{% endblock %}"""

TEMPLATES["admin_orders.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>ஆர்டர்கள்</h1><a class="btn" href="{{ url_for('admin_orders_export') }}">⬇️ Excel (CSV) டவுன்லோட்</a></div>
<div class="filters"><a href="{{ url_for('admin_orders') }}" class="{{ 'on' if not status }}">All</a>{% for s in statuses %}<a href="{{ url_for('admin_orders', status=s) }}" class="{{ 'on' if status == s }}">{{ s }}</a>{% endfor %}</div>
<form style="margin-bottom:14px;display:flex;gap:8px"><input name="q" value="{{ q }}" placeholder="Order no / பெயர் / போன் தேடுங்க" style="flex:1;padding:10px 14px;border:1px solid var(--line);border-radius:10px"><button class="btn">தேடு</button></form>
<div class="box"><div class="table-wrap"><table><tr><th>Order</th><th>கஸ்டமர்</th><th class="hide-m">போன்</th><th class="hide-m">தேதி</th><th>Total</th><th class="hide-m">Payment</th><th>Status</th></tr>
{% for o in orders %}<tr onclick="location='{{ url_for('admin_order_detail', oid=o.id) }}'" style="cursor:pointer"><td><b>{{ o.order_no }}</b></td><td>{{ o.customer_name }}</td><td class="hide-m">{{ o.phone }}</td><td class="hide-m">{{ o.created_at|ist }}</td><td>{{ o.total|inr }}</td><td class="hide-m">{{ o.payment_method|upper }} <span class="st {{ o.payment_status }}">{{ o.payment_status }}</span></td><td><span class="st {{ o.status }}">{{ o.status }}</span></td></tr>
{% else %}<tr><td colspan="7" class="muted">ஆர்டர் எதுவும் இல்ல.</td></tr>{% endfor %}</table></div></div>
{% endblock %}"""

TEMPLATES["admin_order_detail.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>{{ order.order_no }}</h1><a class="btn" href="{{ url_for('admin_orders') }}">← எல்லா ஆர்டர்</a></div>
<div class="grid2">
  <div>
    <div class="box"><h2>ப்ராடக்ட்ஸ்</h2><table><tr><th>ப்ராடக்ட்</th><th>விலை</th><th>Qty</th><th>Total</th></tr>
      {% for it in order['items'] %}<tr><td>{{ it.product_name }}</td><td>{{ it.unit_price|inr }}</td><td>{{ it.qty }}</td><td>{{ it.line_total|inr }}</td></tr>{% endfor %}
      <tr><td colspan="3">Subtotal</td><td>{{ order.subtotal|inr }}</td></tr>
      {% if order.discount %}<tr><td colspan="3">Discount ({{ order.coupon_code }})</td><td>− {{ order.discount|inr }}</td></tr>{% endif %}
      <tr><td colspan="3">Delivery</td><td>{{ order.shipping|inr }}</td></tr><tr><td colspan="3"><b>Total</b></td><td><b>{{ order.total|inr }}</b></td></tr></table></div>
    <div class="box"><h2>கஸ்டமர் விவரம்</h2>
      <p><b>{{ order.customer_name }}</b></p><p>📞 <a href="tel:{{ order.phone }}">{{ order.phone }}</a> {% if order.email %}· ✉️ {{ order.email }}{% endif %}</p>
      <p style="margin-top:8px">📍 {{ order.address_line }}, {{ order.city }}, {{ order.state }} - {{ order.pincode }}</p>
      {% if order.notes %}<p style="margin-top:8px">📝 {{ order.notes }}</p>{% endif %}
      <p class="muted" style="margin-top:8px">ஆர்டர் நேரம்: {{ order.created_at|ist }}</p>
      <div style="display:flex;gap:8px;margin-top:14px;flex-wrap:wrap"><a class="btn wa" href="{{ cust_wa }}" target="_blank">💬 கஸ்டமருக்கு WhatsApp அனுப்பு</a><a class="btn" href="tel:{{ order.phone }}">📞 Call</a></div></div>
  </div>
  <form class="box" method="post"><h2>ஸ்டேட்டஸ் அப்டேட்</h2><input type="hidden" name="_csrf" value="{{ csrf_token() }}">
    <div class="f"><label>ஆர்டர் ஸ்டேட்டஸ்</label><select name="status">{% for s in statuses %}<option {{ 'selected' if order.status == s }}>{{ s }}</option>{% endfor %}</select><small>Cancel பண்ணா ஸ்டாக் தானா திரும்ப சேரும்.</small></div>
    <div class="f"><label>Payment ஸ்டேட்டஸ் ({{ order.payment_method|upper }})</label><select name="payment_status">{% for s in pay_statuses %}<option {{ 'selected' if order.payment_status == s }}>{{ s }}</option>{% endfor %}</select>
      <small>{% if order.payment_method == 'razorpay' %}Online payment Razorpay verify பண்ணா மட்டும் 'paid' ஆகும்.{% else %}COD பணம் வாங்கினதும் 'paid' போடுங்க.{% endif %}</small>
      {% if order.razorpay_payment_id %}<small>Razorpay Payment ID: {{ order.razorpay_payment_id }}</small>{% endif %}</div>
    <div class="f"><label>கூரியர் / Tracking நம்பர்</label><input name="tracking_info" value="{{ order.tracking_info }}" placeholder="எ.கா: DTDC - 123456789"></div>
    <button class="btn primary" style="width:100%;justify-content:center">சேவ்</button></form>
</div>
{% endblock %}"""

TEMPLATES["admin_products.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>ப்ராடக்ட்ஸ்</h1><a class="btn primary" href="{{ url_for('admin_product_form') }}">+ புது ப்ராடக்ட்</a></div>
<div class="box"><div class="table-wrap"><table><tr><th></th><th>பெயர்</th><th>விலை</th><th class="hide-m">MRP</th><th>ஸ்டாக்</th><th class="hide-m">நிலை</th><th></th></tr>
{% for p in products %}<tr><td><img class="thumb" src="{{ p.image_url }}" alt=""></td><td><b>{{ p.name }}</b><br><small class="muted">{{ p.size }} · {{ p.category.name if p.category else '-' }}</small></td>
<td>{{ p.price|inr }}</td><td class="hide-m">{{ p.mrp|inr }}</td><td><b style="color:{{ '#B3261E' if p.stock == 0 else ('#B26A00' if p.stock <= 10 else 'inherit') }}">{{ p.stock }}</b></td>
<td class="hide-m"><span class="st {{ 'paid' if p.is_active else 'cancelled' }}">{{ 'Live' if p.is_active else 'Hidden' }}</span></td>
<td style="white-space:nowrap"><a class="btn sm" href="{{ url_for('admin_product_form', pid=p.id) }}">✏️ எடிட்</a>
<form method="post" action="{{ url_for('admin_product_delete', pid=p.id) }}" style="display:inline" onsubmit="return confirm('இந்த ப்ராடக்ட்டை நீக்கணுமா?')"><input type="hidden" name="_csrf" value="{{ csrf_token() }}"><button class="btn sm danger">🗑</button></form></td></tr>{% endfor %}
</table></div></div>
{% endblock %}"""

TEMPLATES["admin_product_form.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>{{ 'எடிட்: ' ~ p.name if p.id else 'புது ப்ராடக்ட்' }}</h1><a class="btn" href="{{ url_for('admin_products') }}">← பின்னால்</a></div>
<form method="post" enctype="multipart/form-data"><input type="hidden" name="_csrf" value="{{ csrf_token() }}">
<div class="grid2"><div>
<div class="box"><h2>அடிப்படை விவரம்</h2>
  <div class="f"><label>ப்ராடக்ட் பெயர் *</label><input name="name" value="{{ p.name or '' }}" required></div>
  <div class="row"><div class="f"><label>Size (எ.கா: 50 ml)</label><input name="size" value="{{ p.size or '' }}"></div>
    <div class="f"><label>Category</label><select name="category_id"><option value="">-</option>{% for c in categories %}<option value="{{ c.id }}" {{ 'selected' if p.category_id == c.id }}>{{ c.name }}</option>{% endfor %}</select></div></div>
  <div class="f"><label>Tagline</label><input name="tagline" value="{{ p.tagline or '' }}"></div>
  <div class="f"><label>சின்ன விவரம் (கார்டுல வரும்)</label><input name="short_desc" value="{{ p.short_desc or '' }}" maxlength="300"></div>
  <div class="f"><label>முழு விவரம்</label><textarea name="description">{{ p.description or '' }}</textarea></div>
  <div class="f"><label>Benefits (ஒரு வரிக்கு ஒன்று)</label><textarea name="benefits">{{ p.benefits or '' }}</textarea></div>
  <div class="f"><label>Key Ingredients (ஒரு வரிக்கு ஒன்று)</label><textarea name="key_ingredients">{{ p.key_ingredients or '' }}</textarea></div>
  <div class="f"><label>How to Use</label><textarea name="how_to_use">{{ p.how_to_use or '' }}</textarea></div>
  <div class="f"><label>Full Ingredients</label><textarea name="ingredients">{{ p.ingredients or '' }}</textarea></div></div>
<div class="box"><h2>🔍 SEO (Google-க்கு)</h2>
  <div class="f"><label>URL slug</label><input name="slug" value="{{ p.slug or '' }}"><small>காலியா விட்டா பெயர்ல இருந்து தானா உருவாகும்</small></div>
  <div class="f"><label>Meta title</label><input name="meta_title" value="{{ p.meta_title or '' }}" maxlength="160"></div>
  <div class="f"><label>Meta description</label><textarea name="meta_description" maxlength="300">{{ p.meta_description or '' }}</textarea></div></div>
</div><div>
<div class="box"><h2>💰 விலை & ஸ்டாக்</h2>
  <div class="row"><div class="f"><label>விற்பனை விலை ₹ *</label><input name="price" type="number" min="0" value="{{ p.price or 0 }}" required></div>
    <div class="f"><label>MRP ₹</label><input name="mrp" type="number" min="0" value="{{ p.mrp or 0 }}"></div></div>
  <div class="row"><div class="f"><label>ஸ்டாக்</label><input name="stock" type="number" min="0" value="{{ p.stock or 0 }}"></div>
    <div class="f"><label>வரிசை எண்</label><input name="sort_order" type="number" value="{{ p.sort_order or 0 }}"></div></div>
  <div class="f"><label>Badge (Bestseller / New)</label><input name="badge" value="{{ p.badge or '' }}"></div>
  <label class="check"><input type="checkbox" name="is_active" {{ 'checked' if p.is_active != false }}> வெப்சைட்ல காட்டு (Live)</label>
  <label class="check"><input type="checkbox" name="is_featured" {{ 'checked' if p.is_featured != false }}> முகப்பு பக்கத்துல காட்டு</label></div>
<div class="box"><h2>🖼️ படம்</h2>{% if p.id %}<img src="{{ p.image_url }}" alt="" style="width:100%;border-radius:12px;margin-bottom:12px">{% endif %}
  <div class="f"><input type="file" name="image" accept="image/png,image/jpeg,image/webp"><small>PNG/JPG/WEBP, max 5MB. சதுர/நீள்வாக்கு படம் நல்லா இருக்கும்.</small></div>
  {% if p.image_path %}<label class="check"><input type="checkbox" name="remove_image"> படத்தை நீக்கு</label>{% endif %}</div>
<button class="btn primary" style="width:100%;justify-content:center;padding:14px">💾 சேவ் பண்ணு</button>
</div></div></form>
{% endblock %}"""

TEMPLATES["admin_categories.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>கேட்டகிரி</h1></div>
{% for c in categories + [None] %}
<form class="box" method="post"><input type="hidden" name="_csrf" value="{{ csrf_token() }}"><input type="hidden" name="id" value="{{ c.id if c else '' }}">
<h2>{{ c.name if c else '+ புது கேட்டகிரி' }}</h2>
<div class="row"><div class="f"><label>பெயர்</label><input name="name" value="{{ c.name if c else '' }}"></div><div class="f"><label>Slug</label><input name="slug" value="{{ c.slug if c else '' }}"></div><div class="f"><label>வரிசை</label><input type="number" name="sort_order" value="{{ c.sort_order if c else 0 }}"></div></div>
<div class="f"><label>விவரம்</label><input name="description" value="{{ c.description if c else '' }}"></div>
<label class="check"><input type="checkbox" name="is_active" {{ 'checked' if not c or c.is_active }}> Active</label>
<button class="btn primary" name="action" value="save">சேவ்</button>{% if c %} <button class="btn danger" name="action" value="delete" onclick="return confirm('நீக்கணுமா?')">நீக்கு</button>{% endif %}</form>
{% endfor %}
{% endblock %}"""

TEMPLATES["admin_coupons.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>கூப்பன்கள்</h1></div>
<form class="box" method="post"><h2>+ புது கூப்பன்</h2><input type="hidden" name="_csrf" value="{{ csrf_token() }}">
<div class="row"><div class="f"><label>கோடு</label><input name="code" placeholder="DIWALI20" required></div>
<div class="f"><label>வகை</label><select name="kind"><option value="percent">% சதவீதம்</option><option value="flat">₹ நேரடி தொகை</option></select></div>
<div class="f"><label>மதிப்பு</label><input type="number" name="value" min="1" required></div>
<div class="f"><label>குறைந்தபட்ச ஆர்டர் ₹</label><input type="number" name="min_order" value="0"></div>
<div class="f"><label>Max uses (0 = unlimited)</label><input type="number" name="max_uses" value="0"></div>
<div class="f"><label>கடைசி தேதி</label><input type="date" name="expires_at"></div></div>
<button class="btn primary" name="action" value="add">சேர்</button></form>
<div class="box"><div class="table-wrap"><table><tr><th>கோடு</th><th>Discount</th><th>Min</th><th>பயன்பாடு</th><th>Expiry</th><th>நிலை</th><th></th></tr>
{% for c in coupons %}<tr><td><b>{{ c.code }}</b></td><td>{{ c.value ~ '%' if c.kind == 'percent' else c.value|inr }}</td><td>{{ c.min_order|inr }}</td><td>{{ c.used_count }}{{ '/' ~ c.max_uses if c.max_uses }}</td><td>{{ c.expires_at or '-' }}</td>
<td><span class="st {{ 'paid' if c.is_active else 'cancelled' }}">{{ 'Active' if c.is_active else 'Off' }}</span></td>
<td><form method="post" style="display:inline"><input type="hidden" name="_csrf" value="{{ csrf_token() }}"><input type="hidden" name="id" value="{{ c.id }}"><button class="btn sm" name="action" value="toggle">On/Off</button> <button class="btn sm danger" name="action" value="delete" onclick="return confirm('நீக்கணுமா?')">🗑</button></form></td></tr>{% endfor %}
</table></div></div>
{% endblock %}"""

TEMPLATES["admin_reviews.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>ரிவ்யூக்கள்</h1></div><p class="muted" style="margin-bottom:14px">உண்மையான ரிவ்யூக்களை மட்டும் approve பண்ணுங்க. Approve ஆனது மட்டும் வெப்சைட்ல தெரியும்.</p>
{% for r in reviews %}<div class="box"><div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap"><div><b>{{ r.name }}</b> · {{ '★' * r.rating }} · <span class="muted">{{ r.product.name }} · {{ r.created_at|ist }}</span></div><span class="st {{ 'paid' if r.is_approved else 'pending' }}">{{ 'Approved' if r.is_approved else 'Waiting' }}</span></div>
<p style="margin:10px 0">{{ r.comment }}</p>
<form method="post"><input type="hidden" name="_csrf" value="{{ csrf_token() }}"><input type="hidden" name="id" value="{{ r.id }}">{% if not r.is_approved %}<button class="btn sm primary" name="action" value="approve">✓ Approve</button>{% else %}<button class="btn sm" name="action" value="hide">மறை</button>{% endif %} <button class="btn sm danger" name="action" value="delete">🗑 நீக்கு</button></form></div>
{% else %}<div class="box muted">இன்னும் ரிவ்யூ எதுவும் இல்ல.</div>{% endfor %}
{% endblock %}"""

TEMPLATES["admin_messages.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>மெசேஜ்கள்</h1></div>
{% for m in messages %}<div class="box" style="{{ 'border-left:4px solid #6B2C91' if not m.is_read }}"><b>{{ m.name }}</b> <span class="muted">· {{ m.phone }} {{ m.email }} · {{ m.created_at|ist }}</span><p style="margin:10px 0">{{ m.message }}</p>
<form method="post"><input type="hidden" name="_csrf" value="{{ csrf_token() }}"><input type="hidden" name="id" value="{{ m.id }}">{% if m.phone %}<a class="btn sm wa" href="https://wa.me/91{{ m.phone[-10:] }}" target="_blank">WhatsApp</a> {% endif %}{% if not m.is_read %}<button class="btn sm" name="action" value="read">✓ படிச்சாச்சு</button>{% endif %} <button class="btn sm danger" name="action" value="delete">🗑</button></form></div>
{% else %}<div class="box muted">மெசேஜ் எதுவும் இல்ல.</div>{% endfor %}
<div class="box"><h2>📧 Newsletter Subscribers ({{ subscribers|length }})</h2>{% for s in subscribers %}<p>{{ s.email }} <span class="muted">· {{ s.created_at|ist }}</span></p>{% else %}<p class="muted">இன்னும் யாரும் இல்ல.</p>{% endfor %}</div>
{% endblock %}"""

TEMPLATES["admin_settings.html"] = r"""{% extends "admin_base.html" %}{% block content %}
<div class="top"><h1>Settings</h1></div>
<div class="box"><h2>🔧 சிஸ்டம் நிலை</h2>
<p>டேட்டாபேஸ்: <b>{{ db_kind }}</b> · Online Payment (Razorpay): <span class="st {{ 'paid' if rz else 'pending' }}">{{ 'ஆன்' if rz else 'செட் ஆகல' }}</span> · Webhook: <span class="st {{ 'paid' if rz_webhook else 'pending' }}">{{ 'ஆன்' if rz_webhook else 'செட் ஆகல' }}</span></p>
<p class="muted" style="margin-top:6px">Razorpay keys பாதுகாப்புக்காக <b>.env</b> ஃபைல்ல மட்டும் தான் வைக்கணும் (README பாருங்க).</p></div>
<form method="post" enctype="multipart/form-data"><input type="hidden" name="_csrf" value="{{ csrf_token() }}">
<div class="box"><h2>🖼️ லோகோ & படங்கள்</h2><div class="row">
{% for key, field, label in [('logo_path','logo','முழு லோகோ (Footer)'),('logo_mark_path','logo_mark','சின்ன லோகோ (Header)'),('hero_image_path','hero_image','முகப்பு பெரிய படம்'),('app_icon_path','app_icon','ஆப் ஐகான் (சதுரம், 512×512 PNG)')] %}
<div class="f"><label>{{ label }}</label>{% if S(key) %}<img src="{{ url_for('static', filename=S(key)) }}" alt="" style="height:70px;object-fit:contain;background:#F7F4FA;border-radius:8px;padding:4px">{% endif %}<input type="file" name="{{ field }}" accept="image/*"></div>{% endfor %}
</div></div>
{% for title, fields in form %}<div class="box"><h2>{{ title }}</h2>
{% for key, label, kind in fields %}
{% if kind == 'bool' %}<label class="check"><input type="checkbox" name="{{ key }}" {{ 'checked' if S(key) == '1' }}> {{ label }}</label>
{% elif kind == 'textarea' %}<div class="f"><label>{{ label }}</label><textarea name="{{ key }}" rows="{{ 6 if 'policy' in key or key == 'terms' else 3 }}">{{ S(key) }}</textarea></div>
{% else %}<div class="f"><label>{{ label }}</label><input type="{{ kind }}" name="{{ key }}" value="{{ S(key) }}"></div>{% endif %}
{% endfor %}</div>{% endfor %}
<button class="btn primary" style="width:100%;justify-content:center;padding:14px;position:sticky;bottom:80px">💾 எல்லாத்தையும் சேவ் பண்ணு</button>
</form>
<form class="box" method="post" action="{{ url_for('admin_password') }}" style="margin-top:20px"><h2>🔑 Password மாத்த</h2><input type="hidden" name="_csrf" value="{{ csrf_token() }}">
<div class="row"><div class="f"><label>இப்போதைய password</label><input type="password" name="current" required></div><div class="f"><label>புது password</label><input type="password" name="new" required minlength="8"></div></div><button class="btn primary">மாத்து</button></form>
{% endblock %}"""

app.jinja_loader = DictLoader(TEMPLATES)
app.jinja_env.globals["ICONS"] = ICONS


@app.route("/site.css")
def site_css():
    return Response(SITE_CSS, mimetype="text/css", headers={"Cache-Control": "public, max-age=3600"})


@app.route("/admin.css")
def admin_css():
    return Response(ADMIN_CSS, mimetype="text/css", headers={"Cache-Control": "public, max-age=3600"})


# =============================================================================
# பகுதி 12 — ஆப் ஸ்டார்ட்
# =============================================================================
with app.app_context():
    try:
        seed_database()
    except Exception as e:
        # DB கனெக்ட் ஆகலனா தெளிவான மெசேஜ் காட்டும் (கிராஷ் ஆகாம)
        app.logger.exception("Database setup failed")
        print("\n❌ டேட்டாபேஸ் கனெக்ட் ஆகல!  Database connection failed.")
        print("   .env ஃபைல்ல DATABASE_URL சரியா இருக்கான்னு பாருங்க / PostgreSQL ஓடுதான்னு பாருங்க.")
        print("   விவரம் (detail):", str(e)[:300], "\n")
        raise SystemExit(1)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    print("\n✨ OPEN GLOW COSMETICS ரெடி!")
    print(f"   🛍️  வெப்சைட்:  http://127.0.0.1:{port}")
    print(f"   🔐 Admin:     http://127.0.0.1:{port}/admin")
    print(f"   🗄️  Database:  {'PostgreSQL' if 'postgresql' in app.config['SQLALCHEMY_DATABASE_URI'] else 'SQLite (open_glow.db)'}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
