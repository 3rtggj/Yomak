if w > hi:
        return w - hi
    return 0.0


def ideal_progress(start, current, lo, hi):
    """نسبة القرب من الوزن المثالي (0 إلى 1) من أول وزن سجله لين الوزن الحالي."""
    d_now = dist_to_range(current, lo, hi)
    if d_now == 0:
        return 1.0
    d_start = dist_to_range(start, lo, hi)
    ref = max(d_start, d_now, 1e-9)
    return max(0.0, min(1.0, 1 - d_now / ref))


# ----------------------------------------------------------------------------
# التمارين: (الاسم، الجولات، العدات، العضلة)
# ----------------------------------------------------------------------------
PLANS = {
    5: ("السبت: صدر وترايسبس", [
        ("ضغط صدر بالبار", 4, "10 عدات", "الصدر"),
        ("ضغط مائل بالدمبل", 3, "12 عدة", "أعلى الصدر"),
        ("تفتيح بالدمبل", 3, "12 عدة", "الصدر"),
        ("بوش داون بالكيبل", 3, "15 عدة", "الترايسبس"),
        ("ديبس", 3, "10 عدات", "الترايسبس وأسفل الصدر"),
    ]),
    6: ("الأحد: ظهر وبايسبس", [
        ("سحب علوي واسع", 4, "10 عدات", "الظهر العريض"),
        ("تجديف بالبار", 4, "10 عدات", "منتصف الظهر"),
        ("سحب أرضي بالكيبل", 3, "12 عدة", "الظهر"),
        ("بايسبس بالبار", 3, "12 عدة", "البايسبس"),
        ("مطرقة بالدمبل", 3, "12 عدة", "البايسبس والساعد"),
    ]),
    0: ("الاثنين: أرجل", [
        ("سكوات", 4, "10 عدات", "الفخذ الأمامي والمؤخرة"),
        ("ضغط أرجل", 4, "12 عدة", "الفخذ"),
        ("رفرفة أرجل أمامية", 3, "15 عدة", "الفخذ الأمامي"),
        ("ثني أرجل خلفي", 3, "12 عدة", "الفخذ الخلفي"),
        ("سمانة واقف", 4, "20 عدة", "السمانة"),
    ]),
    1: ("الثلاثاء: أكتاف وبطن", [
        ("ضغط أكتاف بالدمبل", 4, "10 عدات", "الأكتاف"),
        ("رفرفة جانبية", 3, "15 عدة", "الكتف الجانبي"),
        ("رفرفة خلفية", 3, "15 عدة", "الكتف الخلفي"),
        ("كرنش", 3, "20 عدة", "البطن"),
        ("بلانك", 3, "45 ثانية", "البطن والكور"),
    ]),
    2: ("الأربعاء: كارديو وحرق", [
        ("جري سريع", 6, "30 ثانية", "القلب والأرجل"),
        ("نط الحبل", 4, "دقيقة", "الجسم كامل"),
        ("بيربي", 4, "12 عدة", "الجسم كامل"),
        ("ماونتن كلايمبر", 3, "30 ثانية", "البطن والأكتاف"),
        ("جاكس نط", 3, "40 عدة", "القلب والأرجل"),
    ]),
    3: ("الخميس: جسم كامل", [
        ("ديدلفت", 4, "8 عدات", "أسفل الظهر والأرجل"),
        ("ضغط صدر بالدمبل", 3, "12 عدة", "الصدر"),
        ("لونجز", 3, "12 عدة", "الأرجل والمؤخرة"),
        ("تجديف بالدمبل", 3, "12 عدة", "الظهر"),
        ("رفع أرجل", 3, "15 عدة", "أسفل البطن"),
    ]),
    4: ("الجمعة: راحة وتمدد", [
        ("مشي خفيف", 1, "30 دقيقة", "القلب والأرجل"),
        ("تمدد الفخذ والسمانة", 2, "30 ثانية", "الأرجل"),
        ("يوغا: الكلب المنكس", 3, "45 ثانية", "الظهر والأكتاف"),
        ("يوغا: وضعية الكوبرا", 3, "30 ثانية", "أسفل الظهر والبطن"),
        ("تمدد وتنفس عميق", 1, "5 دقائق", "استرخاء الجسم كامل"),
    ]),
}


def rounds_text(r):
    return "جولة واحدة" if r == 1 else f"{r} جولات"


# ----------------------------------------------------------------------------
# الأكل
# ----------------------------------------------------------------------------
MEAL_KEYS = ["breakfast", "snack", "lunch", "snack", "dinner"]
MEAL_ICONS = ["🍳", "🍎", "🍛", "🥜", "🌙"]
MEAL_SPLIT = [("فطور", 0.25), ("سناك", 0.10), ("غداء", 0.30), ("سناك", 0.10), ("عشاء", 0.25)]

MEALS = {
    "زيادة": [
        "شوفان بالحليب كامل الدسم مع موز وعسل ومكسرات + 3 بيضات",
        "ساندويتش زبدة فول سوداني + كوب حليب",
        "كبسة دجاج أو لحم + سلطة + زبادي",
        "تمر مع لبن وحفنة لوز",
        "رز مع سمك أو دجاج مشوي + خضار بزيت زيتون",
    ],
    "نقصان": [
        "بيضتين مسلوقة + شريحة خبز بر + خيار وطماطم",
        "تفاحة + 5 حبات لوز",
        "صدر دجاج مشوي + سلطة خضراء كبيرة + نصف كوب رز",
        "زبادي يوناني قليل الدسم",
        "شوربة خضار + تونة مع سلطة",
    ],
    "ثبات": [
        "فول أو عجة بيض + خبز بر + شاي بدون سكر",
        "موزة أو حفنة مكسرات",
        "رز مع دجاج مشوي + سلطة + خضار مطبوخة",
        "لبن مع تمرتين",
        "ساندويتش جبنة قليلة الدسم + سلطة أو شوربة",
    ],
    "لياقة": [
        "4 بيضات (بياضين + كاملين) + شوفان + حليب قليل الدسم",
        "شيك بروتين + موزة",
        "صدر دجاج أو لحم قليل الدهن + رز بني + خضار",
        "زبادي يوناني أو جبنة قريش + مكسرات",
        "سمك مشوي أو تونة + سلطة + بطاطا حلوة",
    ],
}

MEAL_INTRO = {
    "زيادة": "أكل كثير سعرات: هدفك تزيد وزنك بشكل صحي.",
    "نقصان": "أكل قليل سعرات: هدفك تنزل وزنك بشكل صحي.",
    "ثبات": "أكل وسط: هدفك تحافظ على وزنك.",
    "لياقة": "أكل بروتين: هدفك لياقة وبناء عضل.",
}


# ----------------------------------------------------------------------------
# الشكل (CSS)
# ----------------------------------------------------------------------------
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&display=swap');
:root{--gold:#F5C451;--pink:#EC4899;--purple:#8B5CF6;--glass:rgba(255,255,255,.055);}
.stApp{direction:rtl;background:radial-gradient(900px 520px at 100% -5%,rgba(139,92,246,.38),transparent 60%),radial-gradient(800px 480px at -5% 8%,rgba(236,72,153,.24),transparent 55%),radial-gradient(800px 420px at 50% 115%,rgba(245,196,81,.14),transparent 60%),#050409;}
#MainMenu,footer,header{visibility:hidden;}
.block-container{padding-top:1.4rem;max-width:1220px;}
.stApp,.stApp p,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp button,.stApp input,.stApp textarea,.stApp li,.stMarkdown,.stMarkdown *{font-family:'Cairo',sans-serif !important;}
.stApp label p{color:#e4dcf7;font-weight:600;}
.stApp input,.stApp [data-baseweb="select"]>div{border-radius:16px !important;background:rgba(255,255,255,.06) !important;border:1px solid rgba(245,196,81,.25) !important;}
div[data-testid="stSlider"]{direction:ltr;}
div[data-testid="stSlider"] label{direction:rtl;}
.stApp .stButton>button,.stApp .stFormSubmitButton>button{width:100%;border:0;border-radius:999px;padding:.65rem 1.2rem;font-weight:800;background:linear-gradient(135deg,#8B5CF6,#EC4899);box-shadow:0 8px 24px rgba(236,72,153,.35),inset 0 1px 0 rgba(255,255,255,.35);transition:transform .15s,box-shadow .15s;}
.stApp .stButton>button p,.stApp .stFormSubmitButton>button p{color:#fff !important;font-weight:800;}
.stApp .stButton>button:hover,.stApp .stFormSubmitButton>button:hover{transform:translateY(-2px);box-shadow:0 12px 30px rgba(245,196,81,.35),inset 0 1px 0 rgba(255,255,255,.45);color:#fff;}
.stTabs [data-baseweb="tab-list"]{gap:8px;background:var(--glass);border:1px solid rgba(245,196,81,.22);padding:7px;border-radius:999px;backdrop-filter:blur(14px);}
.stTabs button[data-baseweb="tab"]{border-radius:999px;padding:9px 22px;height:auto;color:#d9d0ee;}
.stTabs button[data-baseweb="tab"] p{color:inherit !important;font-weight:800;}
.stTabs button[data-baseweb="tab"][aria-selected="true"]{background:linear-gradient(135deg,#F5C451,#EC4899);color:#1a1030;box-shadow:0 6px 20px rgba(245,196,81,.35);}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{display:none;}
.card{position:relative;overflow:hidden;background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.025));border:1px solid rgba(245,196,81,.28);border-radius:28px;padding:22px 22px 18px;margin-bottom:14px;backdrop-filter:blur(16px);box-shadow:0 18px 44px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,255,255,.12);}
.card::before{content:"";position:absolute;inset:0 12% auto 12%;height:1px;background:linear-gradient(90deg,transparent,#F5C451,transparent);}
.card,.card *{color:#f4effc;}
.card .label{color:#bdb2d9;font-size:.92rem;font-weight:600;}
.card .big{font-size:2.2rem;font-weight:900;line-height:1.25;background:linear-gradient(90deg,#F5C451,#EC4899);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:transparent;}
.card .sub{color:#F5C451;font-weight:700;margin-top:2px;}
.card h3,.card h4{margin:2px 0 6px;font-weight:800;}
.card .note{color:#bdb2d9;font-size:.9rem;margin-top:6px;line-height:1.7;}
.card.done{border-color:#F5C451;box-shadow:0 0 0 1px #F5C451,0 0 34px rgba(245,196,81,.35),0 18px 44px rgba(0,0,0,.55);background:linear-gradient(160deg,rgba(245,196,81,.18),rgba(236,72,153,.08));}
.card.good{border-color:rgba(16,185,129,.6);}
.card.warn{border-color:rgba(239,68,68,.6);}
.bar{height:14px;border-radius:99px;background:rgba(255,255,255,.1);overflow:hidden;margin:12px 0 8px;}
.bar>span{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#8B5CF6,#EC4899,#F5C451);box-shadow:0 0 16px rgba(236,72,153,.7);}
.hero{padding:10px 4px 22px;}
.hero .chip{display:inline-block;padding:4px 16px;border-radius:99px;border:1px solid rgba(245,196,81,.5);color:#F5C451;font-weight:700;letter-spacing:.3em;font-size:.8rem;margin-bottom:8px;}
.hero .day{font-size:4rem;font-weight:900;line-height:1.05;background:linear-gradient(90deg,#F5C451,#fff3c4,#EC4899);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:transparent;}
.hero .date{font-size:1.15rem;color:#cfc6e8;font-weight:600;}
.hero .hello{font-size:1.6rem;font-weight:800;color:#fff;margin-top:8px;}
.brand{text-align:center;padding:34px 0 20px;}
.brand .name{font-size:5.5rem;font-weight:900;line-height:1;background:linear-gradient(90deg,#F5C451,#EC4899,#8B5CF6);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:transparent;filter:drop-shadow(0 0 24px rgba(236,72,153,.5));}
.brand .en{letter-spacing:.5em;color:#F5C451;font-weight:700;}
.brand .tag{color:#cfc6e8;margin-top:10px;}
.feature{display:flex;align-items:center;gap:30px;flex-wrap:wrap;}
.ring{--p:0;position:relative;width:170px;height:170px;flex:none;border-radius:50%;display:grid;place-items:center;background:conic-gradient(from 0deg,#8B5CF6,#EC4899 calc(var(--p)*.6%),#F5C451 calc(var(--p)*1%),rgba(255,255,255,.1) 0);filter:drop-shadow(0 0 20px rgba(236,72,153,.45));}
.ring::before{content:"";position:absolute;inset:14px;border-radius:50%;background:#0b0816;}
.ring span{position:relative;font-size:2.4rem;font-weight:900;color:#F5C451;}
.cups{font-size:1.8rem;letter-spacing:2px;margin:8px 0;}
.cups span{display:inline-block;}
div[data-testid="stArrowVegaLiteChart"],div[data-testid="stVegaLiteChart"]{border-radius:28px;overflow:hidden;border:1px solid rgba(245,196,81,.28);}
"""

CSS += """
.stApp{background:radial-gradient(900px 500px at 100% 0%,rgba(139,92,246,.22),transparent 60%),#08070d;}
section[data-testid="stSidebar"]{background:#0e0b17;border-inline-end:1px solid rgba(245,196,81,.25);}
.sb-brand{font-size:2.8rem;font-weight:900;text-align:center;line-height:1.1;background:linear-gradient(90deg,#F5C451,#EC4899);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;}
.sb-brand small{display:block;font-size:.75rem;letter-spacing:.5em;-webkit-text-fill-color:#F5C451;}
.sb-user{display:flex;gap:12px;align-items:center;background:rgba(255,255,255,.06);border-radius:20px;padding:12px;margin:16px 0;color:#fff;}
.sb-user span{color:#F5C451;font-size:.85rem;}
.av{width:46px;height:46px;flex:none;border-radius:50%;display:grid;place-items:center;font-weight:900;font-size:1.3rem;background:linear-gradient(135deg,#8B5CF6,#EC4899);color:#fff;}
section[data-testid="stSidebar"] div[role="radiogroup"]{gap:6px;}
section[data-testid="stSidebar"] div[role="radiogroup"] label{width:100%;padding:12px 16px;border-radius:16px;cursor:pointer;}
section[data-testid="stSidebar"] div[role="radiogroup"] label>div:first-child{display:none;}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:rgba(255,255,255,.07);}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){background:linear-gradient(135deg,#8B5CF6,#EC4899);box-shadow:0 8px 22px rgba(236,72,153,.35);}
section[data-testid="stSidebar"] div[role="radiogroup"] label p{font-size:1.05rem;font-weight:700;color:#fff !important;}
.banner{position:relative;overflow:hidden;min-height:250px;border-radius:32px;background-size:cover;background-position:center;display:flex;align-items:center;padding:20px 38px;margin-bottom:22px;border:1px solid rgba(245,196,81,.35);box-shadow:0 24px 60px rgba(139,92,246,.35);}
.banner::after{content:"";position:absolute;inset:0;background:linear-gradient(270deg,rgba(5,4,9,.75),transparent 75%);}
.banner .hero{position:relative;z-index:1;}
.tile{position:relative;overflow:hidden;border-radius:26px;padding:20px;margin-bottom:14px;min-height:138px;box-shadow:0 14px 34px rgba(0,0,0,.45);}
