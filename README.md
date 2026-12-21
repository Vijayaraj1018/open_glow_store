# OPEN GLOW COSMETICS — வெப்சைட் கைடு 🌸

**Renew • Hydrate • Radiate**

ஒரே `app.py` ஃபைல்ல முழு இ-காமர்ஸ் வெப்சைட்டும் உங்க Admin ஆப்பும் இருக்கு.

---

## 📁 ஃபோல்டர்ல என்ன இருக்கு

```
open_glow_store/
├── app.py              ← முழு கோடு (வெப்சைட் + Admin + Payment + SEO)
├── requirements.txt    ← தேவையான Python packages
├── .env.example        ← ரகசிய settings மாதிரி (copy பண்ணி .env ஆக்கணும்)
├── README.md           ← இந்த கைடு
└── static/
    ├── images/         ← லோகோ, ப்ராடக்ட் படங்கள் (PRD-ல இருந்து எடுத்தது)
    └── uploads/        ← Admin-ல அப்லோட் பண்ற படங்கள் இங்க சேவ் ஆகும்
```

ரன் பண்ணும்போது தானா உருவாகிற ஃபைல்கள்: `open_glow.db` (SQLite யூஸ் பண்ணா), `errors.log`, `.secret_key`.

---

## ▶️ ஸ்டெப் 1 — முதல் முறை ரன் பண்றது (5 நிமிஷம்)

1. **Python 3.10 அல்லது அதுக்கு மேல** இன்ஸ்டால் ஆகியிருக்கணும் (python.org). Windows-ல இன்ஸ்டால் பண்ணும்போது **"Add Python to PATH"** டிக் பண்ணுங்க.
2. zip-ஐ extract பண்ணுங்க → VS Code-ல **File → Open Folder** → `open_glow_store` ஃபோல்டரை திறங்க.
3. VS Code-ல **Terminal → New Terminal** திறந்து இதை டைப் பண்ணுங்க:
   ```
   pip install -r requirements.txt
   python app.py
   ```
4. Browser-ல திறங்க:
   - 🛍️ கஸ்டமர் வெப்சைட்: **http://127.0.0.1:5000**
   - 🔐 உங்க Admin: **http://127.0.0.1:5000/admin**
5. முதல் முறை `/admin` திறக்கும்போது **username + password உருவாக்க** சொல்லும். அதை நினைவுல வச்சுக்குங்க.

> நிறுத்த: Terminal-ல **Ctrl + C**. மீண்டும் ஓட்ட: `python app.py`

---

## 🗄️ ஸ்டெப் 2 — PostgreSQL டேட்டாபேஸ் இணைக்கிறது

> PostgreSQL **முழுக்க இலவசம்**. உங்க கம்ப்யூட்டர்ல ஓட்டும்போது எந்த கட்டணமும் இல்ல.
> இந்த ஸ்டெப் செய்யலனாலும் வெப்சைட் SQLite வச்சு ஓடும். டெமோவுக்கு அதுவே போதும்.

**2.1 — டேட்டாபேஸ் உருவாக்குங்க**
- **pgAdmin** திறங்க (PostgreSQL கூட வரும்) → இடது பக்கம் **Servers → PostgreSQL → Databases** மேல right-click → **Create → Database**
- பெயர்: `open_glow` → **Save**

(அல்லது SQL Shell (psql)-ல: `CREATE DATABASE open_glow;`)

**2.2 — .env ஃபைல் உருவாக்குங்க**
- `.env.example` ஃபைலை copy பண்ணி, பெயரை **`.env`** னு மாத்துங்க (அதே ஃபோல்டர்ல).
- இந்த வரில `#` எடுத்துட்டு, PostgreSQL இன்ஸ்டால் பண்ணும்போது கொடுத்த password-ஐ போடுங்க:
  ```
  DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/open_glow
  ```
  (password-ல `@ # / :` மாதிரி symbol இருந்தா முதல்ல ஒரு simple password-ஆ மாத்திக்கோங்க.)

**2.3 — ரன் பண்ணுங்க**
```
python app.py
```
Terminal-ல `🗄️ Database: PostgreSQL` னு வரும். **டேபிள்கள் எல்லாம் கோடே தானா உருவாக்கும்.** நீங்க SQL எதுவும் எழுத வேண்டாம்.

**2.4 — செக் பண்ணுங்க**
- Browser-ல **http://127.0.0.1:5000/health** திறங்க → `"database": "connected", "db_type": "PostgreSQL"` வரணும்.
- pgAdmin-ல **open_glow → Schemas → public → Tables** பாருங்க. 10 டேபிள்கள் இருக்கும்.

### எந்த டேபிள்ல என்ன சேவ் ஆகும்

| டேபிள் | என்ன இருக்கும் |
|---|---|
| `products` | ப்ராடக்ட் பெயர், விலை, MRP, ஸ்டாக், படம், விவரம், SEO |
| `categories` | Serums, Cleansers, Sun Care… |
| `orders` | ஒவ்வொரு ஆர்டரும்: கஸ்டமர் பெயர், போன், அட்ரஸ், total, payment, status |
| `order_items` | ஒரு ஆர்டர்ல எந்த ப்ராடக்ட், எத்தனை, அப்போ இருந்த விலை |
| `coupons` | WELCOME10 மாதிரி டிஸ்கவுண்ட் கோடுகள் |
| `reviews` | கஸ்டமர் ரிவ்யூ (approve பண்ணதுக்கு அப்புறம் தான் தெரியும்) |
| `contact_messages` | Contact form மெசேஜ்கள் |
| `subscribers` | Newsletter ஈமெயில்கள் (மார்க்கெட்டிங்க்கு) |
| `settings` | போன், அட்ரஸ், டெலிவரி சார்ஜ், பாலிசி… (Admin → Settings) |
| `admin_users` | உங்க Admin லாகின் (password hash ஆக மட்டும் சேவ் ஆகும்) |

**Backup எடுக்க (வாரம் ஒருமுறை):** pgAdmin → `open_glow` மேல right-click → **Backup…** → ஃபைல் பெயர் கொடுத்து Save.

---

## ✏️ ஸ்டெப் 3 — எல்லாத்தையும் Admin-லயே மாத்துறது (கோடு தொட வேண்டாம்)

| என்ன மாத்தணும் | எங்க |
|---|---|
| போன், WhatsApp, ஈமெயில், அட்ரஸ், Instagram | Admin → ⚙️ Settings |
| டெலிவரி சார்ஜ், ஃப்ரீ டெலிவரி limit, COD on/off | Admin → ⚙️ Settings |
| லோகோ, முகப்பு படம், ஆப் ஐகான் | Admin → ⚙️ Settings → லோகோ & படங்கள் |
| விலை, MRP, ஸ்டாக், படம், விவரம் | Admin → 🧴 Products → ✏️ எடிட் |
| புது ப்ராடக்ட் (4வது, 5வது…) | Admin → 🧴 Products → + புது ப்ராடக்ட் (ஷாப்ல தானா வரும்) |
| ஆர்டர் status, கூரியர் tracking | Admin → 📦 Orders → ஆர்டரை க்ளிக் பண்ணுங்க |
| கூப்பன் | Admin → 🏷️ Coupons |
| Return / Privacy / Shipping பாலிசி | Admin → ⚙️ Settings → பாலிசிகள் |

**Admin-ஐ போன்ல ஆப்பா வச்சுக்க:** போன் Chrome-ல `/admin` திறந்து → ⋮ மெனு → **Add to Home screen / Install app**. "OG Admin" ஆப் வரும். (வெப்சைட் லைவ் ஆனதுக்கு அப்புறம் தான் போன்ல இது வேலை செய்யும்.)

---

## 💳 ஸ்டெப் 4 — Payment (இப்போ டெமோ, அப்புறம் உண்மையான பணம்)

**இப்போ வேலை செய்யுறது (எந்த setup-ம் தேவையில்ல):**
- ✅ **Cash on Delivery** — கஸ்டமர் டெலிவரி அப்போ பணம் கொடுப்பாங்க.
- ✅ **WhatsApp ஆர்டர்** — ஆர்டர் விவரம் உங்க WhatsApp-க்கு வரும்.

**Online payment (UPI / Card) — Razorpay Test Mode-ல டெமோ பார்க்க:**
1. **razorpay.com**-ல Sign up பண்ணுங்க. Test mode-க்கு KYC தேவையில்ல.
2. Dashboard-ல மேல **Test Mode** ஆன்-ல இருக்கணும் → **Settings → API Keys → Generate Test Key**.
3. `.env` ஃபைல்ல போடுங்க:
   ```
   RAZORPAY_KEY_ID=rzp_test_xxxxxxxx
   RAZORPAY_KEY_SECRET=xxxxxxxx
   ```
4. `python app.py` மீண்டும் ஓட்டுங்க → Checkout-ல **"Pay Online"** ஆப்ஷன் வரும்.
5. Test mode-ல உண்மையான பணம் போகாது. Razorpay காட்டுற test UPI / test card வச்சு டெமோ பண்ணலாம்.

**உண்மையான பணம் வாங்க (லைவ் போகும்போது):** Razorpay-ல KYC (PAN, bank account, business விவரம்) முடிச்சு **Live keys** (`rzp_live_…`) வாங்கி `.env`-ல மாத்துங்க. Razorpay ஒவ்வொரு பேமெண்ட்லயும் ஒரு சின்ன சதவீதம் கட்டணம் எடுக்கும் (தற்போதைய ரேட் Razorpay pricing பக்கத்துல பாருங்க). Setup கட்டணம் கிடையாது.

**Webhook (லைவ் ஆனதும்):** Razorpay Dashboard → Settings → Webhooks → URL: `https://உங்க-டொமைன்/webhooks/razorpay`, Secret: ஏதாவது ஒரு strong வார்த்தை, Events: `payment.captured`, `payment.failed`, `order.paid`. அதே secret-ஐ `.env`-ல `RAZORPAY_WEBHOOK_SECRET`-ஆ போடுங்க.

> 🔒 பாதுகாப்பு: Razorpay signature verify ஆனா மட்டும் தான் ஆர்டர் "paid" ஆகும். போலி success-ஐ ஏமாத்த முடியாது.

---

## 🌐 ஸ்டெப் 5 — இன்டர்நெட்ல லைவ் பண்றது (என் சஜஷன்)

| தேவை | ஆரம்பத்துல | பின்னாடி |
|---|---|---|
| டேட்டாபேஸ் | **Neon** அல்லது **Supabase** — free plan இருக்கு | ஆர்டர் அதிகமானதும் paid plan |
| வெப்சைட் hosting | **Render** / **Railway** — Python Flask சப்போர்ட் பண்ணும் | paid plan (sleep ஆகாம இருக்க) |
| டொமைன் (openglow.in மாதிரி) | வருஷத்துக்கு ஒரு சின்ன கட்டணம் (GoDaddy / Hostinger / Namecheap) | — |

லைவ் பண்ணும்போது: hosting-ல **Environment Variables**-ல `DATABASE_URL`, `RAZORPAY_*`, `SECRET_KEY`, `FLASK_DEBUG=0`, `FLASK_ENV=production` போடுங்க. Start command: `gunicorn app:app` (`pip install gunicorn`).
Admin → Settings → **site_url**-ல உங்க டொமைன் போடுங்க (SEO-க்கு முக்கியம்).

---

## 🔍 ஸ்டெப் 6 — Google-ல முதல் ரேங்க் வர (SEO)

கோடுல ஏற்கனவே இருக்கு: ஒவ்வொரு பக்கத்துக்கும் தனி title/description, நல்ல URL (`/product/niacinamide-serum`), `sitemap.xml`, `robots.txt`, Google Product Schema (விலை, ஸ்டாக், ரேட்டிங் Google-ல தெரியும்), Open Graph (WhatsApp/Instagram share-ல படம் வரும்), lazy loading, மொபைல் ஃப்ரெண்ட்லி.

லைவ் ஆனதும் **நீங்க செய்ய வேண்டியது:**
1. **Google Search Console** → உங்க டொமைன் add பண்ணுங்க → **Sitemaps** → `sitemap.xml` submit பண்ணுங்க.
2. **Google Business Profile** உருவாக்குங்க (Sivakasi அட்ரஸ்ஸோட) → "skincare near me" தேடலில் வரும்.
3. Admin → Products-ல ஒவ்வொரு ப்ராடக்ட்டுக்கும் **Meta title / description** எழுதுங்க (எ.கா: "Niacinamide Serum for Oily Skin | Open Glow").
4. Instagram bio-ல வெப்சைட் லிங்க் போடுங்க. ஒவ்வொரு போஸ்ட்லயும் ப்ராடக்ட் லிங்க் share பண்ணுங்க.
5. உண்மையான கஸ்டமர்கள் கிட்ட ரிவ்யூ கேளுங்க. Approve பண்ண ரிவ்யூக்கள் Google-ல ⭐ ஆக தெரியும்.
6. Google Analytics வேணும்னா Admin → Settings-ல `G-XXXX` ID போடுங்க. கஸ்டமர் Accept பண்ணா மட்டும் load ஆகும்.

---

## 🧲 கஸ்டமர்களை பிடிக்க வெப்சைட்ல இருக்கிற வசதிகள்

மேல அறிவிப்பு பட்டை (ஆஃபர்) • Floating WhatsApp பட்டன் • WELCOME10 கூப்பன் (Newsletter) • "₹X இன்னும் சேர்த்தா FREE delivery" progress bar • % OFF badge, Bestseller/New tags • "Only X left!" • Buy Now (நேரா checkout) • WhatsApp-ல ஆர்டர் • 3-Step Routine (மூணு ப்ராடக்ட்டையும் ஒன்னா வாங்க வைக்கும்) • "You may also like" • ஆர்டர் Tracking பக்கம் • Cash on Delivery.

---

## 🛠️ எரர் வந்தா என்ன பண்றது

முதல்ல **`errors.log`** ஃபைலை VS Code-ல திறந்து **கடைசி வரிகளை** பாருங்க. எந்த வரில என்ன தப்பு னு இருக்கும்.

| பிரச்சனை | தீர்வு |
|---|---|
| `pip` is not recognized | Python-ஐ "Add to PATH" டிக் பண்ணி மீண்டும் இன்ஸ்டால் பண்ணுங்க, அல்லது `python -m pip install -r requirements.txt` |
| `ModuleNotFoundError: flask` | `pip install -r requirements.txt` மீண்டும் ஓட்டுங்க |
| `❌ டேட்டாபேஸ் கனெக்ட் ஆகல` | `.env`-ல password சரியா? PostgreSQL service ஓடுதா? `open_glow` database உருவாக்கினீங்களா? |
| `password authentication failed` | `.env`-ல PostgreSQL password தப்பு |
| `database "open_glow" does not exist` | ஸ்டெப் 2.1 பண்ணுங்க |
| `Address already in use` / port 5000 busy | இன்னொரு Terminal-ல ஏற்கனவே ஓடுது → Ctrl+C. அல்லது `.env`-ல `PORT=5001` |
| Admin password மறந்துட்டீங்க | `admin_users` டேபிள்ல உங்க row-ஐ நீக்குங்க (pgAdmin) → `/admin` திறந்தா மீண்டும் setup வரும் |
| "Session expired" மெசேஜ் | பக்கத்தை refresh பண்ணி மீண்டும் முயற்சி செய்யுங்க |
| Pay Online ஆப்ஷன் வரல | `.env`-ல Razorpay keys போட்டு app-ஐ restart பண்ணுங்க |
| எல்லாம் சரியா இருக்கான்னு பார்க்க | **/health** பக்கம் திறங்க |

---

## ✅ லைவ் போறதுக்கு முன்னாடி செக்லிஸ்ட்

- [ ] ப்ராடக்ட் விவரம், ingredients, claims (SPF 30 PA+++ போன்றவை) — PRD-ல இருந்த **சாம்பிள்** எடுத்திருக்கேன். உண்மையான பேக்கேஜிங்கோட சரிபார்த்து Admin-ல மாத்துங்க.
- [ ] Serum விலை (₹349 / MRP ₹399) நான் வச்ச சாம்பிள் — சரியான விலை போடுங்க.
- [ ] Face Wash size: நீங்க சொன்ன மாதிரி **30 g** வச்சிருக்கேன் (PRD பேக்கேஜிங்ல 100 ml இருந்தது) — சரியான்னு பாருங்க.
- [ ] Return Policy — "No returns" வச்சிருக்கேன். டெலிவரில உடைஞ்ச / தப்பான ப்ராடக்ட் வந்தா என்ன பண்றதுன்னு ஒரு வரி சேர்க்கிறது கஸ்டமர் நம்பிக்கைக்கு நல்லது.
- [ ] Instagram-ல `@openglowcosmetics` பெயர்ல அக்கவுண்ட் உருவாக்குங்க (வேற பெயர்னா Admin → Settings-ல மாத்துங்க).
- [ ] Admin-ல ஒரு டெஸ்ட் ஆர்டர் போட்டு, cancel பண்ணி பாருங்க.
- [ ] Razorpay Live keys + Webhook செட் பண்ணுங்க.
- [ ] Database backup எடுங்க.
