# تطبيق YOMAK - الاسم بالانجليزي والباقي بالعربي
import streamlit as st
import json, os, hashlib, random, re, hmac, secrets, time
from datetime import datetime, date
import pandas as pd
import altair as alt

# إعداد الصفحة
st.set_page_config(page_title="YOMAK", page_icon="✨", layout="wide", initial_sidebar_state="collapsed")

# دالة جلب السر من البيئة أو من أسرار ستريم ليت
def _secret(name):
    v = os.environ.get(name)
    if v:
        return v
    try:
        return st.secrets[name]
    except Exception:
        return None

# هل قاعدة البيانات شغالة؟
def use_db():
    return bool(_secret("SUPABASE_URL") and _secret("SUPABASE_KEY"))

# الاتصال بسوبر بيس
@st.cache_resource
def get_db():
    from supabase import create_client
    return create_client(_secret("SUPABASE_URL"), _secret("SUPABASE_KEY"))

USERS_FILE = "users.json"

def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, encoding="utf-8") as f:
                d = json.load(f)
                return d if isinstance(d, dict) else {}
        except Exception:
            return {}
    return {}

def save_users_local(users):
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def get_user(username):
    if not username:
        return None
    username = username.strip().lower()
    if use_db():
        try:
            res = get_db().table("users").select("data").eq("username", username).limit(1).execute()
            data = res.data
            if data:
                if isinstance(data, list) and len(data) > 0:
                    return data[0].get("data")
                if isinstance(data, dict):
                    return data.get("data")
        except Exception:
            pass
    return load_users().get(username)

def put_user(username, data):
    username = username.strip().lower()
    users = load_users()
    users[username] = data
    save_users_local(users)
    if use_db():
        try:
            get_db().table("users").upsert({"username": username, "data": data}).execute()
        except Exception:
            pass

def hash_pw(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()
    return salt, digest

def check_pw(password, user):
    try:
        _, digest = hash_pw(password, user["salt"])
        return hmac.compare_digest(digest, user["hash"])
    except Exception:
        return False

# أيام الأسبوع والشهور بالعربي
DAYS = {
    "Saturday": "السبت", "Sunday": "الأحد", "Monday": "الاثنين",
    "Tuesday": "الثلاثاء", "Wednesday": "الأربعاء", "Thursday": "الخميس", "Friday": "الجمعة"
}
MONTHS = {
    1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو",
    7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"
}
now = datetime.now()
DAY_AR = DAYS[now.strftime("%A")]
DATE_STR = f"{now.strftime('%d')} {MONTHS[now.month]} {now.strftime('%Y')}"
TODAY_ISO = str(date.today())

QUOTES = [
    "الاستمرارية تصنع الأبطال 🏆",
    "جسمك يستاهل الأفضل 👑",
    "اليوم تتعب، بكرة تفتخر 💪",
    "خطوة صغيرة كل يوم تصنع فرقاً كبيراً ✨"
]

# ==========================================
# التصميم الفخم والبسيط (Luxury Minimal RTL)
# ==========================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap');

* {
    font-family: 'Cairo', sans-serif !important;
}

.stApp, .main, [data-testid="stAppViewContainer"] {
    direction: rtl;
    text-align: right;
    background: radial-gradient(circle at 85% 10%, #241942 0%, #0D0E17 48%, #07080D 100%);
    color: #F8FAFC;
}

#MainMenu, footer, header {visibility: hidden;}

.block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 3rem !important;
    padding-left: clamp(0.9rem, 3vw, 2.5rem) !important;
    padding-right: clamp(0.9rem, 3vw, 2.5rem) !important;
    max-width: 1050px !important;
}

/* البانر الرئيسي الفخم */
.hero {
    background: linear-gradient(135deg, #4F46E5 0%, #9333EA 50%, #EC4899 100%);
    padding: clamp(24px, 4vw, 40px);
    border-radius: 28px;
    text-align: center;
    color: white;
    box-shadow: 0 18px 45px rgba(147, 51, 234, 0.28);
    margin-bottom: 20px;
    border: 1px solid rgba(255,255,255,0.2);
}
.hero h1 {
    font-size: clamp(2.2rem, 6vw, 3.5rem) !important;
    font-weight: 900 !important;
    margin: 0 !important;
    letter-spacing: 3px;
}
.hero p {
    font-size: clamp(1rem, 2.5vw, 1.2rem) !important;
    margin: 8px 0 14px 0 !important;
    opacity: 0.95;
}
.hero-badge {
    display: inline-block;
    background: rgba(10, 10, 20, 0.35);
    backdrop-filter: blur(10px);
    padding: 7px 18px;
    border-radius: 50px;
    font-size: 0.9rem;
    font-weight: 700;
    border: 1px solid rgba(255,255,255,0.15);
}

/* الشريط العلوي الفخم */
.lux-header {
    background: linear-gradient(145deg, rgba(255,255,255,0.07), rgba(255,255,255,0.02));
    backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 24px;
    padding: 16px 22px;
    margin-bottom: 16px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.25);
}
.brand-logo {
    font-size: clamp(1.45rem, 3.5vw, 1.85rem);
    font-weight: 900;
    background: linear-gradient(90deg, #C084FC, #F472B6, #FBBF24);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: 1.5px;
}

/* البطاقات الزجاجية */
.glass {
    background: rgba(255, 255, 255, 0.045);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 22px;
    padding: clamp(16px, 2.5vw, 24px);
    margin-bottom: 14px;
    transition: all 0.25s ease;
}
.glass:hover {
    border-color: rgba(192, 132, 252, 0.4);
}

/* بطاقات الإحصائيات السريعة */
.stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 12px;
    margin-bottom: 18px;
}
.stat-card {
    background: linear-gradient(160deg, rgba(255,255,255,0.07), rgba(255,255,255,0.02));
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 20px;
    padding: 15px 12px;
    text-align: center;
}
.stat-title {
    font-size: 0.85rem;
    color: #94A3B8;
    margin-bottom: 4px;
    font-weight: 600;
}
.stat-val {
    font-size: clamp(1.2rem, 3vw, 1.5rem);
    font-weight: 900;
    color: #FBBF24;
}

/* بطاقات الوجبات */
.meal {
    background: linear-gradient(135deg, rgba(255,255,255,0.07), rgba(255,255,255,0.03));
    color: #F8FAFC;
    border-radius: 18px;
    padding: 16px 20px;
    margin-bottom: 12px;
    border-right: 5px solid #A855F7;
    border-top: 1px solid rgba(255,255,255,0.08);
    border-left: 1px solid rgba(255,255,255,0.08);
    border-bottom: 1px solid rgba(255,255,255,0.08);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
}
.meal-cal {
    background: rgba(251, 191, 36, 0.16);
    color: #FCD34D;
    padding: 6px 14px;
    border-radius: 12px;
    font-weight: 800;
    font-size: 0.9rem;
    border: 1px solid rgba(251, 191, 36, 0.3);
}

/* واجهة Yome AI */
.yome-banner {
    background: linear-gradient(135deg, rgba(79, 70, 229, 0.28), rgba(236, 72, 153, 0.22));
    border: 1px solid rgba(192, 132, 252, 0.45);
    border-radius: 22px;
    padding: 18px 22px;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 15px;
}
.yome-avatar {
    font-size: 2.5rem;
    background: linear-gradient(135deg, #7C3AED, #EC4899);
    width: 60px;
    height: 60px;
    border-radius: 18px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 8px 20px rgba(124, 58, 237, 0.4);
    flex-shrink: 0;
}
.chat-user {
    background: rgba(124, 58, 237, 0.25);
    border: 1px solid rgba(124, 58, 237, 0.4);
    border-radius: 18px 18px 4px 18px;
    padding: 12px 16px;
    margin-bottom: 10px;
    color: #F8FAFC;
}
.chat-ai {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 18px 18px 18px 4px;
    padding: 14px 18px;
    margin-bottom: 14px;
    color: #F1F5F9;
    line-height: 1.7;
}

/* بطاقات الإنجازات */
.badge-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 12px;
    margin-top: 12px;
}
.badge-card {
    border-radius: 20px;
    padding: 16px;
    text-align: center;
}
.badge-unlocked {
    background: linear-gradient(145deg, rgba(139, 92, 246, 0.25), rgba(236, 72, 153, 0.16));
    border: 1.5px solid #A78BFA;
}
.badge-locked {
    background: rgba(255, 255, 255, 0.025);
    border: 1px dashed rgba(255, 255, 255, 0.15);
    opacity: 0.6;
}

/* الأزرار */
.stButton > button {
    width: 100% !important;
    background: linear-gradient(90deg, #6D28D9, #DB2777) !important;
    color: white !important;
    border: none !important;
    border-radius: 16px !important;
    padding: 12px 18px !important;
    font-size: 0.98rem !important;
    font-weight: 800 !important;
    min-height: 48px !important;
    box-shadow: 0 6px 20px rgba(109, 40, 217, 0.25) !important;
    transition: all 0.2s ease !important;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 25px rgba(219, 39, 119, 0.38) !important;
}

/* التبويبات */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: rgba(255,255,255,0.04);
    padding: 7px;
    border-radius: 20px;
    border: 1px solid rgba(255,255,255,0.08);
    overflow-x: auto;
    flex-wrap: nowrap;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 14px !important;
    padding: 10px 16px !important;
    font-size: 0.95rem !important;
    font-weight: 800 !important;
    color: #CBD5E1 !important;
    white-space: nowrap !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(90deg, #6D28D9, #DB2777) !important;
    color: white !important;
    box-shadow: 0 4px 15px rgba(109, 40, 217, 0.35);
}

/* حقول الإدخال */
.stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] {
    background-color: rgba(255, 255, 255, 0.07) !important;
    color: white !important;
    border-radius: 14px !important;
    border: 1px solid rgba(255, 255, 255, 0.15) !important;
    min-height: 46px !important;
}

@media (max-width: 640px) {
    .lux-header { flex-direction: column; text-align: center; }
    .meal { flex-direction: column; align-items: flex-start; }
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# البيانات والجداول
# ==========================================
WORKOUTS = {
    "السبت": [("🦵", "القرفصاء (Squats)", "3 × 12", "رجلين"), ("💪", "ضغط على الركبتين", "3 × 10", "صدر"), ("⏱️", "بلانك (Plank)", "3 × 20 ث", "بطن"), ("🍑", "الجسر (Glute Bridge)", "3 × 12", "مؤخرة"), ("🏃", "رفع الركبة", "3 × 20 ث", "لياقة")],
    "الأحد": [("🚶", "اندفاع أمامي (Lunges)", "3 × 10", "رجلين"), ("🐶", "طائر وكلب", "3 × 10", "ظهر"), ("🙌", "تعلق بالبار", "3 × 15 ث", "قبضة"), ("💪", "ضغط كامل", "3 × 8", "صدر"), ("⏱️", "بلانك جانبي", "3 × 15 ث", "بطن")],
    "الاثنين": [("🔥", "قرفصاء قفز", "3 × 10", "حرق"), ("⚡", "بيربي (Burpees)", "3 × 8", "كامل الجسم"), ("🍑", "جسر برجل واحدة", "3 × 10", "مؤخرة"), ("⏱️", "بلانك لمس كتف", "3 × 12", "بطن"), ("🏃", "جري بالمكان", "3 × 30 ث", "لياقة")],
    "الثلاثاء": [("🦵", "قرفصاء", "3 × 12", "رجلين"), ("💪", "ضغط", "3 × 10", "صدر"), ("⏱️", "بلانك", "3 × 25 ث", "بطن"), ("🍑", "جسر", "3 × 15", "مؤخرة"), ("🧘", "تمدد", "5 دقائق", "مرونة")],
    "الأربعاء": [("🚶", "اندفاع خلفي", "3 × 10", "رجلين"), ("🦸", "سوبرمان", "3 × 12", "ظهر"), ("🙌", "تعلق بالبار", "3 × 20 ث", "قبضة"), ("💎", "ضغط ماسي", "3 × 6", "تراي"), ("🏃", "رفع ركبة عالي", "3 × 25 ث", "لياقة")],
    "الخميس": [("🦵", "قرفصاء + قفز", "4 × 10", "حرق"), ("🔥", "بيربي", "4 × 10", "كامل الجسم"), ("⏱️", "بلانك متحرك", "3 × 15", "بطن"), ("🍑", "جسر + ثبات", "3 × 12", "مؤخرة"), ("🏃", "جري بالمكان", "4 × 30 ث", "لياقة")],
    "الجمعة": [("🧘", "تمدد كامل", "10 دقائق", "استرخاء"), ("🧘", "يوغا خفيفة", "10 دقائق", "مرونة"), ("🚶", "مشي خفيف", "15 دقيقة", "استشفاء"), ("😮‍💨", "تنفس عميق", "5 دقائق", "استرخاء")]
}

MEALS = {
    "زيادة وزن 💪": [
        ("🌅 فطور", "بيض 3 + خبز + حليب + موز", "550 سعرة"),
        ("🍌 سناك", "مكسرات + زبادي + عسل", "300 سعرة"),
        ("🍗 غداء", "رز + دجاج 200غ + سلطة", "750 سعرة"),
        ("🥣 سناك", "شوفان + حليب + تمر", "350 سعرة"),
        ("🐟 عشاء", "تونة + خبز + خضار", "500 سعرة")
    ],
    "نقصان وزن 🔥": [
        ("🌅 فطور", "شوفان + حليب قليل الدسم", "300 سعرة"),
        ("🍎 سناك", "تفاحة + خيار", "100 سعرة"),
        ("🥗 غداء", "صدر دجاج مشوي + سلطة كبيرة", "450 سعرة"),
        ("🥛 سناك", "زبادي يوناني", "150 سعرة"),
        ("🐟 عشاء", "سلطة تونة بدون زيت", "350 سعرة")
    ],
    "ثبات ⚖️": [
        ("🌅 فطور", "بيض 2 + خبز + حليب", "400 سعرة"),
        ("🍓 سناك", "فاكهة موسمية", "150 سعرة"),
        ("🍗 غداء", "رز + دجاج + سلطة", "600 سعرة"),
        ("🥛 سناك", "زبادي", "180 سعرة"),
        ("🥦 عشاء", "خضار + بروتين", "400 سعرة")
    ],
    "لياقة 🏃": [
        ("🌅 فطور", "بيض + شوفان + موز", "450 سعرة"),
        ("🥜 سناك", "موز + زبدة فول سوداني", "250 سعرة"),
        ("🍗 غداء", "رز بني + دجاج + خضار", "650 سعرة"),
        ("🥤 سناك", "بروتين شيك أو حليب بالموز", "200 سعرة"),
        ("🐟 عشاء", "سمك + بطاطا + سلطة", "500 سعرة")
    ]
}

ALT_MEALS = [
    ("🍳 بديل فطور", "شكشوكة بـ 3 بيضات + خبز بر + كوب لبن", "420 سعرة"),
    ("🍗 بديل غداء", "شيش طاووق مشوي + بطاطس مشوية بالفرن + تبولة", "580 سعرة"),
    ("🥗 بديل عشاء", "جبن قريش أو حلوم مشوي + طماطم وخيار + توست أسمر", "360 سعرة")
]

def calc_ideal(h):
    m = h / 100
    return round(m * m * 18.5, 1), round(m * m * 24.9, 1)

def calc_bmi(w, h):
    return round(w / ((h / 100) ** 2), 1)

def calc_cal(w, h, age, goal):
    bmr = 10 * w + 6.25 * h - 5 * age + 5
    if "زيادة" in goal:
        return int(bmr * 1.4 + 300)
    if "نقصان" in goal:
        return int(bmr * 1.4 - 300)
    return int(bmr * 1.4)

# ==========================================
# محرك Yome AI الذكي (مجاني ومخصص لبياناتك)
# ==========================================
def ask_yome_ai(prompt, user, water, sleep, done_cnt, total_cnt, cal, bmi, ideal_min, ideal_max):
    q = prompt.strip()
    name = user["name"]
    w = user["weight"]
    h = user["height"]
    goal = user["goal"]
    weights = user.get("weights", [])
    diff_w = round(w - weights[0]["w"], 1) if len(weights) > 1 else 0

    if any(k in q for k in ["تقييم", "حالتي", "تحليل", "وضع", "تقرير"]):
        water_txt = "ممتاز ومكتمل 💧" if water >= 8 else f"تحتاج {8 - water} أكواب إضافية اليوم"
        sleep_txt = "مثالي للاستشفاء 😴" if sleep >= 8 else "حاول زيادة ساعات نومك لـ 8 ساعات"
        ex_txt = f"أنجزت {done_cnt} من {total_cnt} تمارين اليوم"
        return (
            f"أهلاً **{name}**! إليك تقييم **Yome AI** السريع لحالتك اليوم:\n\n"
            f"• **الوزن والكتلة:** وزنك الحالي **{w} كجم** ومؤشر كتلتك **{bmi}** (الوزن المثالي لطولك بين **{ideal_min}** و **{ideal_max} كجم**).\n"
            f"• **السعرات المستهدفة:** بناءً على هدفك (**{goal}**)، جسمك يحتاج حوالي **{cal} سعرة حرارية** يومياً.\n"
            f"• **النشاط اليومي:** {ex_txt}، والترطيب {water_txt}، والنوم {sleep_txt}.\n\n"
            f"💡 **نصيحة Yome:** استمر في تسجيل وزنك يومياً في تبويب (تقدمي) لمراقبة استجابة جسمك بدقة!"
        )

    if any(k in q for k in ["اكل", "وجب", "سعرات", "جوع", "فطور", "غداء", "عشاء", "بروتين"]):
        protein_g = round(w * 1.6)
        return (
            f"بما أن هدفك هو **{goal}** ووزنك **{w} كجم**، ينصحك **Yome AI** بالتالي:\n\n"
            f"• **السعرات اليومية:** **{cal} سعرة حرارية**.\n"
            f"• **البروتين اليومي:** استهدف حوالي **{protein_g} جرام بروتين** يومياً (من البيض، الدجاج، التونة، الزبادي اليوناني).\n"
            f"• **أفضل وجبة سريعة:** 3 بيضات مسلوقة أو مقلية بزيت خفيف + شريحتين توست بر + موزة أو كوب حليب.\n"
            f"• يمكنك أيضاً استخدام زر **تبديل الوجبات** في قسم الأكل للتنويع!"
        )

    if any(k in q for k in ["تمرين", "رياضة", "عضل", "حرق", "بطن", "جدول"]):
        return (
            f"خطة **Yome AI** لتمارينك اليوم (**{DAY_AR}**):\n\n"
            f"• لديك **{total_cnt} تمارين** مصممة لرفع لياقتك وحرق الدهون، أنجزت منها **{done_cnt}** حتى الآن.\n"
            f"• **سر النتيجة السريعة:** ركّز على الأداء البطيء والصحيح أهم من السرعة، وخذ راحة 30-45 ثانية بين كل جولة باستخدام المؤقت في قسم التمارين.\n"
            f"• لا تنسَ شرب كوب ماء قبل وبعد التمرين مباشرة!"
        )

    if any(k in q for k in ["وزن", "نحف", "سمن", "زيادة", "نقصان"]):
        trend = f"تغير وزنك بمقدار **{diff_w:+} كجم** منذ بدايتك." if len(weights) > 1 else "هذه هي قراءة وزنك الأساسية، سجل وزنك يومياً لمقارنة التطور."
        return (
            f"تحليل الوزن من **Yome AI**:\n\n"
            f"• وزنك الحالي: **{w} كجم** | النطاق المثالي لطولك ({h} سم): **{ideal_min} - {ideal_max} كجم**.\n"
            f"• {trend}\n"
            f"• **قاعدة ذهبية:** قِس وزنك في الصباح الباكر بعد الاستيقاظ وقبل الأكل للحصول على أدق قراءة يومية ثابتة."
        )

    return (
        f"أهلاً **{name}**! أنا **Yome AI** مساعدك الشخصي في **YOMAK** ✨\n\n"
        f"بناءً على بياناتك الحالية (الوزن **{w} كجم**، الهدف **{goal}**، السعرات **{cal}**):\n"
        f"• حافظ على شرب **8 أكواب ماء** (شربت {water} حتى الآن).\n"
        f"• أكمل تمارين **{DAY_AR}** ({done_cnt}/{total_cnt}) لرفع معدل الحرق واللياقة.\n"
        f"• اسألني عن: **تقييم حالتي**، **نصيحة أكل وبروتين**، **نصيحة تمارين**، أو **تحليل وزني**!"
    )

def evaluate_achievements(user, water_today, sleep_today, done_today_count, total_today_workouts):
    workouts_log = user.get("workouts", [])
    weights_log = user.get("weights", [])
    total_workouts_days = len(workouts_log)
    total_exercises = sum(w.get("count", 0) for w in workouts_log)

    badges = [
        {"icon": "🚀", "title": "البداية القوية", "desc": "انضممت إلى YOMAK", "unlocked": True, "progress": "1/1", "points": 50},
        {"icon": "💧", "title": "بطل الترطيب", "desc": "شرب 8 أكواب ماء", "unlocked": water_today >= 8, "progress": f"{min(water_today, 8)}/8", "points": 100},
        {"icon": "🔥", "title": "وحش اليوم", "desc": "إتمام جميع تمارين اليوم", "unlocked": done_today_count >= total_today_workouts and total_today_workouts > 0, "progress": f"{done_today_count}/{total_today_workouts}", "points": 150},
        {"icon": "🏋️", "title": "أول خطوة", "desc": "حفظ أول جلسة تمارين", "unlocked": total_workouts_days >= 1, "progress": f"{min(total_workouts_days, 1)}/1", "points": 100},
        {"icon": "😴", "title": "نوم الأبطال", "desc": "8 ساعات نوم أو أكثر", "unlocked": sleep_today >= 8, "progress": f"{min(sleep_today, 8)}/8", "points": 100},
        {"icon": "⚖️", "title": "متابع الوزن", "desc": "تحديث وزنك لمتابعة التقدم", "unlocked": len(weights_log) >= 2, "progress": f"{min(len(weights_log), 2)}/2", "points": 120},
        {"icon": "⚡", "title": "المثابر", "desc": "حفظ 5 أيام تمارين", "unlocked": total_workouts_days >= 5, "progress": f"{min(total_workouts_days, 5)}/5", "points": 250},
        {"icon": "👑", "title": "أسطورة YOMAK", "desc": "إنجاز 25 تمريناً كلياً", "unlocked": total_exercises >= 25, "progress": f"{min(total_exercises, 25)}/25", "points": 400}
    ]
    total_points = sum(b["points"] for b in badges if b["unlocked"])
    if total_points >= 800:
        level = "أسطورة 👑"
    elif total_points >= 450:
        level = "بطل محترف 🔥"
    elif total_points >= 200:
        level = "مثابر ⚡"
    else:
        level = "مبتدئ طموح 🌟"
    return badges, total_points, level

# تهيئة متغيرات الجلسة
defaults = [
    ("user", None), ("show_reg", False), ("water", 0), ("sleep", 8),
    ("done", set()), ("loaded_day", None), ("yome_chat", []), ("alt_meal_mode", False)
]
for k, v in defaults:
    if k not in st.session_state:
        st.session_state[k] = v

# ==========================================
# صفحة الدخول والتسجيل
# ==========================================
if st.session_state.user is None:
    st.markdown(f"""
    <div class="hero">
        <h1>YOMAK</h1>
        <p>تطبيقك الذكي للرياضة • التغذية • الوزن • Yome AI</p>
        <div class="hero-badge">📅 {DAY_AR} • {DATE_STR}</div>
    </div>
    """, unsafe_allow_html=True)

    t1, t2 = st.columns(2)
    with t1:
        if st.button("🔑 تسجيل الدخول", use_container_width=True):
            st.session_state.show_reg = False
    with t2:
        if st.button("✨ إنشاء حساب جديد", use_container_width=True):
            st.session_state.show_reg = True

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    if not st.session_state.show_reg:
        st.markdown("<div class='glass' style='text-align:center;'><h3>👋 أهلاً بعودتك إلى YOMAK</h3><p style='color:#94A3B8;font-size:0.92rem;'>سجل دخولك لمتابعة رحلتك مع مساعدك الذكي Yome AI</p></div>", unsafe_allow_html=True)
        u = st.text_input("👤 اسم المستخدم")
        p = st.text_input("🔒 كلمة السر", type="password")
        if st.button("دخول الآن 🚀", use_container_width=True):
            found = get_user(u)
            if found and check_pw(p, found):
                st.session_state.user = u.strip().lower()
                st.session_state.loaded_day = None
                st.session_state.yome_chat = []
                st.rerun()
            else:
                st.error("⚠️ اسم المستخدم أو كلمة السر غير صحيحة")
    else:
        st.markdown("<div class='glass' style='text-align:center;'><h3>🌟 حساب جديد في YOMAK</h3><p style='color:#94A3B8;font-size:0.92rem;'>جميع الميزات و Yome AI مجانية بالكامل</p></div>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("اسمك 🌟")
            username = st.text_input("اسم مستخدم انجليزي 👤")
            pw = st.text_input("كلمة سر 🔒", type="password")
            age = st.number_input("العمر", 5, 80, 18)
        with c2:
            gender = st.selectbox("الجنس", ["ولد 👦", "بنت 👧"])
            height = st.number_input("الطول (سم) 📏", 100, 220, 165)
            weight = st.number_input("الوزن (كجم) ⚖️", 20.0, 180.0, 60.0, step=0.5)
            goal = st.selectbox("هدفك 🎯", list(MEALS.keys()))

        if st.button("ابدأ رحلتي الآن 🎉", use_container_width=True):
            key = username.strip().lower()
            if not username or not pw or not name:
                st.warning("⚠️ الرجاء تعبئة جميع الخانات المطلوبة")
            elif not re.fullmatch(r"[A-Za-z0-9_.]+", key):
                st.error("⚠️ اسم المستخدم يجب أن يكون باللغة الإنجليزية فقط")
            elif len(pw) < 4:
                st.error("⚠️ كلمة السر يجب أن تكون 4 أحرف على الأقل")
            elif get_user(key) is not None:
                st.error("⚠️ اسم المستخدم مسجل مسبقاً")
            else:
                salt, digest = hash_pw(pw)
                new_user = {
                    "name": name.strip(),
                    "salt": salt,
                    "hash": digest,
                    "age": age,
                    "gender": gender,
                    "height": height,
                    "weight": float(weight),
                    "goal": goal,
                    "created": TODAY_ISO,
                    "weights": [{"date": TODAY_ISO, "w": float(weight)}],
                    "workouts": [],
                    "daily": {TODAY_ISO: {"water": 0, "sleep": 8, "done": []}}
                }
                put_user(key, new_user)
                st.session_state.user = key
                st.session_state.loaded_day = None
                st.session_state.yome_chat = []
                st.rerun()
    st.stop()

# ==========================================
# جلب بيانات المستخدم ومزامنتها
# ==========================================
user = get_user(st.session_state.user)
if not user:
    st.session_state.user = None
    st.rerun()

daily_map = user.setdefault("daily", {})
today_record = daily_map.setdefault(TODAY_ISO, {"water": 0, "sleep": 8, "done": []})

if st.session_state.loaded_day != f"{st.session_state.user}_{TODAY_ISO}":
    st.session_state.water = today_record.get("water", 0)
    st.session_state.sleep = today_record.get("sleep", 8)
    st.session_state.done = set(today_record.get("done", []))
    st.session_state.loaded_day = f"{st.session_state.user}_{TODAY_ISO}"

name, age, height, weight, goal = user["name"], user["age"], user["height"], float(user["weight"]), user["goal"]
ideal_min, ideal_max = calc_ideal(height)
bmi = calc_bmi(weight, height)
cal = calc_cal(weight, height, age, goal)
todays_workouts = WORKOUTS.get(DAY_AR, WORKOUTS["السبت"])

badges_list, total_points, user_level = evaluate_achievements(
    user, st.session_state.water, st.session_state.sleep, len(st.session_state.done), len(todays_workouts)
)
unlocked_count = sum(1 for b in badges_list if b["unlocked"])

# ==========================================
# الهيدر الفخم وبطاقات الملخص
# ==========================================
st.markdown(f"""
<div class="lux-header">
    <div>
        <span class="brand-logo">✨ YOMAK</span>
        <span style="margin-right:12px; color:#94A3B8; font-size:0.9rem;">📅 {DAY_AR} • {DATE_STR}</span>
    </div>
    <div style="font-weight:700; font-size:0.95rem;">
        👋 أهلاً <span style="color:#FBBF24;">{name}</span> &nbsp;|&nbsp; 🎯 {goal} &nbsp;|&nbsp; 🏅 {user_level}
    </div>
</div>
""", unsafe_allow_html=True)

# بطاقات الإحصائيات الرئيسية
st.markdown(f"""
<div class="stats-grid">
    <div class="stat-card">
        <div class="stat-title">⚖️ وزنك اليوم</div>
        <div class="stat-val">{weight} كجم</div>
    </div>
    <div class="stat-card">
        <div class="stat-title">🔥 السعرات اليومية</div>
        <div class="stat-val">{cal} سعرة</div>
    </div>
    <div class="stat-card">
        <div class="stat-title">📊 مؤشر الكتلة BMI</div>
        <div class="stat-val">{bmi}</div>
    </div>
    <div class="stat-card">
        <div class="stat-title">🏆 نقاطك</div>
        <div class="stat-val">{total_points} نقطة</div>
    </div>
</div>
""", unsafe_allow_html=True)

# شريط الإنجاز اليومي الموحد (بسيط وواضح)
daily_score = int(((min(st.session_state.water, 8) / 8) * 0.4 + (len(st.session_state.done) / max(len(todays_workouts), 1)) * 0.6) * 100)
st.caption(f"⚡ إنجازك اليومي الشامل: {daily_score}%  |  💬 {random.choice(QUOTES)}")
st.progress(daily_score / 100)

# ==========================================
# التبويبات الـ 5 المبسطة والفخمة (بما فيها Yome AI)
# ==========================================
tab_ai, tab_today, tab_meals, tab_progress, tab_profile = st.tabs([
    "🤖 Yome AI",
    "🔥 يومي (تمارين وموية)",
    "🍽️ أكلي",
    "⚖️ الوزن والتقدم",
    "🏆 إنجازاتي وحسابي"
])

# ------------------------------------------
# 1. قسم Yome AI (المساعد الذكي المجاني)
# ------------------------------------------
with tab_ai:
    st.markdown("""
    <div class="yome-banner">
        <div class="yome-avatar">🤖</div>
        <div>
            <div style="font-size:1.3rem; font-weight:900; color:#F8FAFC;">Yome AI — مدربك وخبيرك الذكي</div>
            <div style="font-size:0.92rem; color:#CBD5E1;">متاح مجاناً 100% • يحلل وزنك، سعراتك، وتمارينك ويعطيك خطتك فوراً</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # أزرار أوامر سريعة بضغطة زر
    st.markdown("**⚡ اسأل Yome AI بضغطة زر:**")
    q1, q2, q3, q4 = st.columns(4)
    quick_prompt = None
    with q1:
        if st.button("📊 قيّم حالتي اليوم", use_container_width=True):
            quick_prompt = "قيم حالتي اليوم"
    with q2:
        if st.button("🍽️ كم أحتاج بروتين؟", use_container_width=True):
            quick_prompt = "كم أحتاج بروتين وأكل اليوم؟"
    with q3:
        if st.button("🏋️ نصيحة لتماريني", use_container_width=True):
            quick_prompt = "أعطني نصيحة لتمارين اليوم"
    with q4:
        if st.button("⚖️ تحليل وزني", use_container_width=True):
            quick_prompt = "حلل وزني وتقدمي"

    # مربع كتابة سؤال حر
    with st.form("yome_form", clear_on_submit=True):
        col_in, col_btn = st.columns([4, 1])
        with col_in:
            user_q = st.text_input("اكتب سؤالك لـ Yome AI هنا...", label_visibility="collapsed", placeholder="مثال: كيف أزيد وزني بسرعة؟ أو وش آكل بعد التمرين؟")
        with col_btn:
            submitted = st.form_submit_button("إرسال ✨", use_container_width=True)

    final_q = quick_prompt or (user_q if submitted and user_q.strip() else None)
    if final_q:
        reply = ask_yome_ai(
            final_q, user, st.session_state.water, st.session_state.sleep,
            len(st.session_state.done), len(todays_workouts), cal, bmi, ideal_min, ideal_max
        )
        st.session_state.yome_chat.insert(0, {"q": final_q, "a": reply})

    if not st.session_state.yome_chat:
        # ترحيب تلقائي ذكي من Yome AI
        welcome_msg = ask_yome_ai("تقييم", user, st.session_state.water, st.session_state.sleep, len(st.session_state.done), len(todays_workouts), cal, bmi, ideal_min, ideal_max)
        st.markdown(f"<div class='chat-ai'><b>🤖 Yome AI:</b><br><br>{welcome_msg}</div>", unsafe_allow_html=True)
    else:
        for item in st.session_state.yome_chat[:6]:
            st.markdown(f"<div class='chat-user'><b>👤 أنت:</b> {item['q']}</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='chat-ai'><b>🤖 Yome AI:</b><br><br>{item['a']}</div>", unsafe_allow_html=True)

# ------------------------------------------
# 2. قسم يومي (التمارين + الماء + النوم في مكان واحد سهل)
# ------------------------------------------
with tab_today:
    col_ex, col_wellness = st.columns([1.4, 1])

    with col_ex:
        done_cnt = len(st.session_state.done)
        total_cnt = len(todays_workouts)
        st.markdown(f"### 🏋️ تمارين {DAY_AR} ({done_cnt}/{total_cnt})")

        for i, (emoji, ex, reps, muscle) in enumerate(todays_workouts):
            is_done = i in st.session_state.done
            btn_label = f"{'✅' if is_done else '⬜'} {emoji} {ex} — ({reps}) [{muscle}]"
            if st.button(btn_label, key=f"w{i}", use_container_width=True):
                if is_done:
                    st.session_state.done.remove(i)
                else:
                    st.session_state.done.add(i)
                user["daily"][TODAY_ISO]["done"] = list(st.session_state.done)
                put_user(st.session_state.user, user)
                st.rerun()

        c_save, c_timer = st.columns(2)
        with c_save:
            if st.button("💾 حفظ إنجاز التمارين", use_container_width=True):
                existing = [w for w in user.get("workouts", []) if w.get("date") != TODAY_ISO]
                existing.append({"date": TODAY_ISO, "day": DAY_AR, "count": len(st.session_state.done)})
                user["workouts"] = existing
                user["daily"][TODAY_ISO]["done"] = list(st.session_state.done)
                put_user(st.session_state.user, user)
                st.success("تم الحفظ بنجاح 💪")
        with c_timer:
            if st.button("⏱️ مؤقت راحة (30 ث)", use_container_width=True):
                ph = st.empty()
                for sec in range(30, 0, -1):
                    ph.info(f"⏳ استرح الآن... متبقي {sec} ثانية")
                    time.sleep(1)
                ph.success("🔥 انتهت الراحة! ابدأ الجولة التالية")

    with col_wellness:
        st.markdown("### 💧 الماء والنوم")
        st.markdown(f"""
        <div class="glass" style="text-align:center;">
            <div style="font-size:1rem; color:#CBD5E1;">شرب الماء اليوم</div>
            <div style="font-size:2.2rem; font-weight:900; color:#38BDF8; margin:4px 0;">{st.session_state.water} / 8 🥤</div>
        </div>
        """, unsafe_allow_html=True)

        cw1, cw2 = st.columns(2)
        with cw1:
            if st.button("➕ كوب ماء", use_container_width=True):
                st.session_state.water = min(12, st.session_state.water + 1)
                user["daily"][TODAY_ISO]["water"] = st.session_state.water
                put_user(st.session_state.user, user)
                st.rerun()
        with cw2:
            if st.button("➖ إنقاص", use_container_width=True):
                st.session_state.water = max(0, st.session_state.water - 1)
                user["daily"][TODAY_ISO]["water"] = st.session_state.water
                put_user(st.session_state.user, user)
                st.rerun()

        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        sleep_val = st.slider("😴 ساعات النوم الليلة الماضية", 4, 12, st.session_state.sleep)
        if sleep_val != st.session_state.sleep:
            st.session_state.sleep = sleep_val
            user["daily"][TODAY_ISO]["sleep"] = sleep_val
            put_user(st.session_state.user, user)

# ------------------------------------------
# 3. قسم الأكل (مع ميزة تبديل الوجبات)
# ------------------------------------------
with tab_meals:
    head_m1, head_m2 = st.columns([3, 1])
    with head_m1:
        st.markdown(f"### 🍽️ جدول وجباتك — {goal} ({cal} سعرة)")
    with head_m2:
        if st.button("🔄 تبديل مقترحات الوجبات", use_container_width=True):
            st.session_state.alt_meal_mode = not st.session_state.alt_meal_mode

    meals_to_show = MEALS[goal]
    for idx, (title, desc, calo) in enumerate(meals_to_show):
        if st.session_state.alt_meal_mode and idx in [0, 2, 4]:
            alt_idx = {0: 0, 2: 1, 4: 2}[idx]
            title, desc, calo = ALT_MEALS[alt_idx]
        st.markdown(f"""
        <div class='meal'>
            <div>
                <div style="font-size:1.08rem; font-weight:800; color:#FBBF24; margin-bottom:3px;">{title}</div>
                <div style="font-size:0.96rem; color:#F1F5F9;">{desc}</div>
            </div>
            <div class='meal-cal'>🔥 {calo}</div>
        </div>
        """, unsafe_allow_html=True)

# ------------------------------------------
# 4. قسم الوزن اليومي والتقدم (محدث ليدعم التعديل اليومي الذكي)
# ------------------------------------------
with tab_progress:
    st.markdown("### ⚖️ تحديث الوزن اليومي ومتابعة التطور")

    weights = user.get("weights", [])
    start_w = weights[0]["w"] if weights else weight
    diff_total = round(weight - start_w, 1)
    diff_sign = "+" if diff_total > 0 else ""

    c_wcard1, c_wcard2 = st.columns([1.2, 1])
    with c_wcard1:
        st.markdown(f"""
        <div class="glass">
            <div style="font-size:0.95rem; color:#94A3B8;">الوزن المثالي لطولك ({height} سم): <b style="color:#34D399;">{ideal_min} - {ideal_max} كجم</b></div>
            <div style="font-size:1.1rem; margin-top:6px;">التغير الكلي منذ البداية: <b style="color:#FBBF24;">{diff_sign}{diff_total} كجم</b></div>
        </div>
        """, unsafe_allow_html=True)

        new_w = st.number_input("سجل أو عدّل وزن اليوم (كجم) ⚖️", 20.0, 200.0, float(weight), step=0.1)
        if st.button("💾 حفظ وزن اليوم", use_container_width=True):
            user["weight"] = float(new_w)
            # تحديث سجل اليوم إذا كان موجوداً أو إضافة سجل جديد لليوم
            updated_weights = [item for item in weights if item.get("date") != TODAY_ISO]
            updated_weights.append({"date": TODAY_ISO, "w": float(new_w)})
            user["weights"] = updated_weights
            put_user(st.session_state.user, user)
            st.success(f"تم تحديث وزن اليوم ({DATE_STR}) إلى {new_w} كجم بنجاح! 🎉")
            st.rerun()

    with c_wcard2:
        st.markdown("**📋 آخر قراءات الوزن اليومية:**")
        if weights:
            recent_df = pd.DataFrame(weights[-5:][::-1])
            recent_df.columns = ["التاريخ", "الوزن (كجم)"]
            st.dataframe(recent_df, use_container_width=True, hide_index=True)

    if len(weights) >= 1:
        st.markdown("### 📈 منحنى تطور الوزن")
        df_w = pd.DataFrame(weights)
        df_w["الوزن"] = df_w["w"]
        df_w["التاريخ"] = df_w["date"]
        chart = (
            alt.Chart(df_w)
            .mark_line(point=alt.OverlayMarkDef(color="#FBBF24", size=90), color="#C084FC", strokeWidth=3.5)
            .encode(
                x=alt.X("التاريخ:N", title="التاريخ"),
                y=alt.Y("الوزن:Q", title="الوزن (كجم)", scale=alt.Scale(zero=False)),
                tooltip=["التاريخ", "الوزن"]
            )
            .properties(height=270)
        )
        st.altair_chart(chart, use_container_width=True)

# ------------------------------------------
# 5. قسم الإنجازات والحساب
# ------------------------------------------
with tab_profile:
    st.markdown(f"### 🏆 أوسمتك وإنجازاتك ({unlocked_count}/{len(badges_list)}) — المستوى: {user_level}")
    cards_html = '<div class="badge-grid">'
    for b in badges_list:
        cls = "badge-unlocked" if b["unlocked"] else "badge-locked"
        status_txt = f"✅ مكتمل (+{b['points']})" if b["unlocked"] else f"🔒 {b['progress']}"
        cards_html += f"""
        <div class="badge-card {cls}">
            <div style="font-size:2.2rem;">{b['icon']}</div>
            <div style="font-weight:800; font-size:1rem; margin:4px 0;">{b['title']}</div>
            <div style="font-size:0.82rem; color:#CBD5E1; margin-bottom:8px;">{b['desc']}</div>
            <div style="font-size:0.85rem; font-weight:800; color:#FBBF24;">{status_txt}</div>
        </div>
        """
    cards_html += "</div>"
    st.markdown(cards_html, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### ⚙️ إعدادات الحساب")
    st.markdown(f"""
    <div class="glass">
        <p><b>الاسم:</b> {name} &nbsp;|&nbsp; <b>المستخدم:</b> @{st.session_state.user}</p>
        <p><b>العمر:</b> {age} سنة &nbsp;|&nbsp; <b>الطول:</b> {height} سم &nbsp;|&nbsp; <b>الوزن:</b> {weight} كجم</p>
        <p><b>الحفظ السحابي:</b> {'🟢 متصل بـ Supabase' if use_db() else '🟡 حفظ محلي على الجهاز'}</p>
    </div>
    """, unsafe_allow_html=True)

    c_g1, c_g2 = st.columns([2, 1])
    with c_g1:
        new_goal = st.selectbox("تغيير هدفك 🎯", list(MEALS.keys()), index=list(MEALS.keys()).index(goal))
    with c_g2:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.button("حفظ الهدف ✨", use_container_width=True):
            user["goal"] = new_goal
            put_user(st.session_state.user, user)
            st.success("تم تحديث هدفك!")
            st.rerun()

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    if st.button("🚪 تسجيل الخروج", use_container_width=True):
        st.session_state.user = None
        st.session_state.loaded_day = None
        st.rerun()
