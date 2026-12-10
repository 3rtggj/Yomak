# تطبيق YOMAK - الاسم بالانجليزي والباقي بالعربي
import streamlit as st
import json, os, hashlib, random, re, hmac, secrets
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

# تحميل المستخدمين من الملف المحلي
def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, encoding="utf-8") as f:
                d = json.load(f)
                return d if isinstance(d, dict) else {}
        except Exception:
            return {}
    return {}

# حفظ المستخدمين محليا
def save_users_local(users):
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

# جلب مستخدم واحد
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

# حفظ مستخدم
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

# تشفير كلمة السر
def hash_pw(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()
    return salt, digest

# التحقق من كلمة السر
def check_pw(password, user):
    try:
        _, digest = hash_pw(password, user["salt"])
        return hmac.compare_digest(digest, user["hash"])
    except Exception:
        return False

# أيام الأسبوع بالعربي
DAYS = {
    "Saturday": "السبت", "Sunday": "الأحد", "Monday": "الاثنين",
    "Tuesday": "الثلاثاء", "Wednesday": "الأربعاء", "Thursday": "الخميس", "Friday": "الجمعة"
}
# الشهور بالعربي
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
GOALS = ["زيادة", "نقصان", "ثبات", "لياقة"]

# ستايل التطبيق الفخم والمتجاوب مع الجوال (RTL)
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap');

* {
    font-family: 'Cairo', sans-serif !important;
}

/* ضبط الاتجاه من اليمين لليسار */
.stApp, .main, [data-testid="stAppViewContainer"] {
    direction: rtl;
    text-align: right;
    background: radial-gradient(circle at top right, #1E1B4B, #0F0F1A 60%, #090910);
    color: #F8FAFC;
}

/* إخفاء عناصر ستريم ليت الزائدة */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}

/* الحاوية الرئيسية متجاوبة */
.block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 3rem !important;
    padding-left: clamp(0.8rem, 3vw, 2.5rem) !important;
    padding-right: clamp(0.8rem, 3vw, 2.5rem) !important;
    max-width: 1100px !important;
}

/* البانر الرئيسي */
.hero {
    background: linear-gradient(135deg, #6D28D9 0%, #DB2777 55%, #F59E0B 100%);
    padding: clamp(20px, 4vw, 36px);
    border-radius: 26px;
    text-align: center;
    color: white;
    box-shadow: 0 12px 35px rgba(219, 39, 119, 0.25);
    margin-bottom: 18px;
    border: 1px solid rgba(255,255,255,0.18);
}
.hero h1 {
    font-size: clamp(2rem, 6vw, 3.2rem) !important;
    font-weight: 900 !important;
    margin: 0 !important;
    letter-spacing: 2px;
    text-shadow: 0 4px 15px rgba(0,0,0,0.25);
}
.hero p {
    font-size: clamp(0.95rem, 2.5vw, 1.2rem) !important;
    margin: 8px 0 12px 0 !important;
    opacity: 0.95;
}
.hero-badge {
    display: inline-block;
    background: rgba(0, 0, 0, 0.25);
    backdrop-filter: blur(8px);
    padding: 6px 16px;
    border-radius: 50px;
    font-size: clamp(0.8rem, 2vw, 0.95rem);
    font-weight: 700;
}

/* شريط الترحيب العلوي */
.top-bar {
    background: rgba(255, 255, 255, 0.06);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 20px;
    padding: 14px 20px;
    margin-bottom: 16px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
}
.brand-logo {
    font-size: clamp(1.3rem, 3.5vw, 1.7rem);
    font-weight: 900;
    background: linear-gradient(90deg, #A78BFA, #F472B6, #FBBF24);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: 1px;
}

/* البطاقات الزجاجية */
.glass {
    background: rgba(255, 255, 255, 0.06);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 22px;
    padding: clamp(14px, 2.5vw, 22px);
    text-align: center;
    margin-bottom: 12px;
    transition: transform 0.2s ease, border-color 0.2s ease;
}
.glass:hover {
    border-color: rgba(167, 139, 250, 0.45);
}

/* شبكة الإحصائيات المتجاوبة */
.stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 12px;
    margin-bottom: 18px;
}
.stat-card {
    background: linear-gradient(145deg, rgba(255,255,255,0.08), rgba(255,255,255,0.03));
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 20px;
    padding: 14px 12px;
    text-align: center;
}
.stat-title {
    font-size: 0.85rem;
    color: #CBD5E1;
    margin-bottom: 4px;
}
.stat-val {
    font-size: clamp(1.15rem, 3vw, 1.45rem);
    font-weight: 900;
    color: #FBBF24;
}

/* بطاقات الوجبات */
.meal {
    background: linear-gradient(135deg, rgba(255,255,255,0.09), rgba(255,255,255,0.04));
    color: #F8FAFC;
    border-radius: 18px;
    padding: 16px 18px;
    margin-bottom: 12px;
    border-right: 5px solid #F59E0B;
    border-top: 1px solid rgba(255,255,255,0.08);
    border-left: 1px solid rgba(255,255,255,0.08);
    border-bottom: 1px solid rgba(255,255,255,0.08);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
}
.meal-cal {
    background: rgba(245, 158, 11, 0.2);
    color: #FCD34D;
    padding: 5px 12px;
    border-radius: 12px;
    font-weight: 800;
    font-size: 0.9rem;
}

/* بطاقات التنبيهات */
.alert-box {
    border-radius: 16px;
    padding: 12px 16px;
    margin-bottom: 10px;
    display: flex;
    align-items: center;
    gap: 12px;
    font-weight: 600;
    font-size: clamp(0.88rem, 2.2vw, 1rem);
}
.alert-warn {
    background: rgba(245, 158, 11, 0.15);
    border: 1px solid rgba(245, 158, 11, 0.4);
    color: #FDE68A;
}
.alert-info {
    background: rgba(59, 130, 246, 0.15);
    border: 1px solid rgba(59, 130, 246, 0.4);
    color: #BFDBFE;
}
.alert-success {
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(16, 185, 129, 0.4);
    color: #A7F3D0;
}

/* بطاقات الإنجازات */
.badge-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 14px;
    margin-top: 12px;
}
.badge-card {
    border-radius: 20px;
    padding: 18px;
    text-align: center;
    transition: all 0.25s ease;
}
.badge-unlocked {
    background: linear-gradient(145deg, rgba(139, 92, 246, 0.25), rgba(236, 72, 153, 0.18));
    border: 1.5px solid #A78BFA;
    box-shadow: 0 8px 20px rgba(139, 92, 246, 0.2);
}
.badge-locked {
    background: rgba(255, 255, 255, 0.03);
    border: 1px dashed rgba(255, 255, 255, 0.18);
    opacity: 0.65;
}
.badge-icon {
    font-size: 2.5rem;
    margin-bottom: 6px;
}
.badge-title {
    font-weight: 800;
    font-size: 1.05rem;
    margin-bottom: 4px;
}
.badge-desc {
    font-size: 0.85rem;
    color: #CBD5E1;
    margin-bottom: 10px;
}

/* الأزرار متجاوبة وتكبر وتصغر حسب الشاشة */
.stButton > button {
    width: 100% !important;
    background: linear-gradient(90deg, #7C3AED, #DB2777) !important;
    color: white !important;
    border: none !important;
    border-radius: 16px !important;
    padding: clamp(10px, 2vw, 14px) clamp(14px, 3vw, 22px) !important;
    font-size: clamp(0.9rem, 2.4vw, 1.05rem) !important;
    font-weight: 800 !important;
    min-height: 48px !important;
    box-shadow: 0 6px 18px rgba(124, 58, 237, 0.28) !important;
    transition: all 0.2s ease !important;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 22px rgba(219, 39, 119, 0.4) !important;
}
.stButton > button:active {
    transform: scale(0.98);
}

/* تنسيق التبويبات للجوال */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background: rgba(255,255,255,0.05);
    padding: 6px;
    border-radius: 18px;
    overflow-x: auto;
    flex-wrap: nowrap;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 14px !important;
    padding: 8px 14px !important;
    font-size: clamp(0.82rem, 2.2vw, 0.98rem) !important;
    font-weight: 700 !important;
    color: #CBD5E1 !important;
    white-space: nowrap !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(90deg, #7C3AED, #DB2777) !important;
    color: white !important;
}

/* تنسيق حقول الإدخال */
.stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] {
    background-color: rgba(255, 255, 255, 0.08) !important;
    color: white !important;
    border-radius: 14px !important;
    border: 1px solid rgba(255, 255, 255, 0.15) !important;
    min-height: 44px !important;
}

/* تحسين العرض على الشاشات الصغيرة جداً (الجوال) */
@media (max-width: 640px) {
    .top-bar {
        flex-direction: column;
        text-align: center;
    }
    .meal {
        flex-direction: column;
        align-items: flex-start;
    }
    .stButton > button {
        font-size: 0.92rem !important;
        padding: 11px 12px !important;
    }
}
</style>
""", unsafe_allow_html=True)

# التمارين حسب اليوم
WORKOUTS = {
    "السبت": [("🦵", "القرفصاء", "3 × 12", "رجلين"), ("💪", "ضغط على الركبتين", "3 × 10", "صدر"), ("⏱️", "بلانك", "3 × 20 ث", "بطن"), ("🍑", "الجسر", "3 × 12", "مؤخرة"), ("🏃", "رفع الركبة", "3 × 20 ث", "لياقة")],
    "الأحد": [("🚶", "اندفاع أمامي", "3 × 10", "رجلين"), ("🐶", "طائر وكلب", "3 × 10", "ظهر"), ("🙌", "تعلق بالبار", "3 × 15 ث", "قبضة"), ("💪", "ضغط كامل", "3 × 8", "صدر"), ("⏱️", "بلانك جانبي", "3 × 15 ث", "بطن")],
    "الاثنين": [("🔥", "قرفصاء قفز", "3 × 10", "حرق"), ("⚡", "بيربي", "3 × 8", "كامل الجسم"), ("🍑", "جسر برجل واحدة", "3 × 10", "مؤخرة"), ("⏱️", "بلانك لمس كتف", "3 × 12", "بطن"), ("🏃", "جري بالمكان", "3 × 30 ث", "لياقة")],
    "الثلاثاء": [("🦵", "قرفصاء", "3 × 12", "رجلين"), ("💪", "ضغط", "3 × 10", "صدر"), ("⏱️", "بلانك", "3 × 25 ث", "بطن"), ("🍑", "جسر", "3 × 15", "مؤخرة"), ("🧘", "تمدد", "5 دقائق", "مرونة")],
    "الأربعاء": [("🚶", "اندفاع خلفي", "3 × 10", "رجلين"), ("🦸", "سوبرمان", "3 × 12", "ظهر"), ("🙌", "تعلق بالبار", "3 × 20 ث", "قبضة"), ("💎", "ضغط ماسي", "3 × 6", "تراي"), ("🏃", "رفع ركبة عالي", "3 × 25 ث", "لياقة")],
    "الخميس": [("🦵", "قرفصاء + قفز", "4 × 10", "حرق"), ("🔥", "بيربي", "4 × 10", "كامل الجسم"), ("⏱️", "بلانك متحرك", "3 × 15", "بطن"), ("🍑", "جسر + ثبات", "3 × 12", "مؤخرة"), ("🏃", "جري بالمكان", "4 × 30 ث", "لياقة")],
    "الجمعة": [("🧘", "تمدد كامل", "10 دقائق", "استرخاء"), ("🧘", "يوغا خفيفة", "10 دقائق", "مرونة"), ("🚶", "مشي خفيف", "15 دقيقة", "استشفاء"), ("😮‍💨", "تنفس عميق", "5 دقائق", "استرخاء")]
}

# الوجبات حسب الهدف
MEALS = {
    "زيادة وزن 💪": [("🌅 فطور", "بيض 3 + خبز + حليب + موز", "550 سعرة"), ("🍌 سناك", "مكسرات + زبادي + عسل", "300 سعرة"), ("🍗 غداء", "رز + دجاج 200غ + سلطة", "750 سعرة"), ("🥣 سناك", "شوفان + حليب + تمر", "350 سعرة"), ("🐟 عشاء", "تونة + خبز + خضار", "500 سعرة")],
    "نقصان وزن 🔥": [("🌅 فطور", "شوفان + حليب قليل الدسم", "300 سعرة"), ("🍎 سناك", "تفاحة + خيار", "100 سعرة"), ("🥗 غداء", "صدر دجاج مشوي + سلطة كبيرة", "450 سعرة"), ("🥛 سناك", "زبادي يوناني", "150 سعرة"), ("🐟 عشاء", "سلطة تونة بدون زيت", "350 سعرة")],
    "ثبات ⚖️": [("🌅 فطور", "بيض 2 + خبز + حليب", "400 سعرة"), ("🍓 سناك", "فاكهة موسمية", "150 سعرة"), ("🍗 غداء", "رز + دجاج + سلطة", "600 سعرة"), ("🥛 سناك", "زبادي", "180 سعرة"), ("🥦 عشاء", "خضار + بروتين", "400 سعرة")],
    "لياقة 🏃": [("🌅 فطور", "بيض + شوفان + موز", "450 سعرة"), ("🥜 سناك", "موز + زبدة فول سوداني", "250 سعرة"), ("🍗 غداء", "رز بني + دجاج + خضار", "650 سعرة"), ("🥤 سناك", "بروتين شيك", "200 سعرة"), ("🐟 عشاء", "سمك + بطاطا + سلطة", "500 سعرة")]
}

# حساب الوزن المثالي
def calc_ideal(h):
    m = h / 100
    return round(m * m * 18.5, 1), round(m * m * 24.9, 1)

# حساب مؤشر الكتلة
def calc_bmi(w, h):
    return round(w / ((h / 100) ** 2), 1)

# حساب السعرات
def calc_cal(w, h, age, goal):
    bmr = 10 * w + 6.25 * h - 5 * age + 5
    if "زيادة" in goal:
        return int(bmr * 1.4 + 300)
    if "نقصان" in goal:
        return int(bmr * 1.4 - 300)
    return int(bmr * 1.4)

# حساب الإنجازات والنقاط
def evaluate_achievements(user, water_today, sleep_today, done_today_count, total_today_workouts):
    workouts_log = user.get("workouts", [])
    weights_log = user.get("weights", [])
    total_workouts_days = len(workouts_log)
    total_exercises = sum(w.get("count", 0) for w in workouts_log)

    badges = [
        {
            "icon": "🚀",
            "title": "البداية القوية",
            "desc": "أنشأت حسابك في YOMAK وبدأت رحلتك",
            "unlocked": True,
            "progress": "1 / 1",
            "points": 50
        },
        {
            "icon": "💧",
            "title": "بطل الترطيب",
            "desc": "شرب 8 أكواب ماء في اليوم",
            "unlocked": water_today >= 8,
            "progress": f"{min(water_today, 8)} / 8",
            "points": 100
        },
        {
            "icon": "🔥",
            "title": "تمرين اليوم كامل",
            "desc": "إتمام جميع تمارين اليوم بنجاح",
            "unlocked": done_today_count >= total_today_workouts and total_today_workouts > 0,
            "progress": f"{done_today_count} / {total_today_workouts}",
            "points": 150
        },
        {
            "icon": "🏋️",
            "title": "أول خطوة رياضية",
            "desc": "حفظ أول جلسة تمارين في سجلك",
            "unlocked": total_workouts_days >= 1,
            "progress": f"{min(total_workouts_days, 1)} / 1",
            "points": 100
        },
        {
            "icon": "⚡",
            "title": "المثابر النشيط",
            "desc": "حفظ 5 جلسات تمارين مختلفة",
            "unlocked": total_workouts_days >= 5,
            "progress": f"{min(total_workouts_days, 5)} / 5",
            "points": 250
        },
        {
            "icon": "😴",
            "title": "نوم الأبطال",
            "desc": "الحصول على 8 ساعات نوم أو أكثر",
            "unlocked": sleep_today >= 8,
            "progress": f"{min(sleep_today, 8)} / 8 ساعات",
            "points": 100
        },
        {
            "icon": "⚖️",
            "title": "متابع التقدم",
            "desc": "تحديث وزنك لمتابعة تطورك",
            "unlocked": len(weights_log) >= 2,
            "progress": f"{min(len(weights_log), 2)} / 2",
            "points": 120
        },
        {
            "icon": "👑",
            "title": "أسطورة YOMAK",
            "desc": "إنجاز 25 تمريناً في المجموع الكلي",
            "unlocked": total_exercises >= 25,
            "progress": f"{min(total_exercises, 25)} / 25",
            "points": 400
        }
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

# تهيئة المتغيرات في الجلسة
for k, v in [("user", None), ("show_reg", False), ("water", 0), ("sleep", 8), ("done", set()), ("loaded_day", None)]:
    if k not in st.session_state:
        st.session_state[k] = v

# ==========================================
# صفحة الدخول والتسجيل
# ==========================================
if st.session_state.user is None:
    st.markdown(f"""
    <div class="hero">
        <h1>YOMAK</h1>
        <p>تطبيقك اليومي للرياضة • الأكل • الصحة • الإنجازات</p>
        <div class="hero-badge">📅 اليوم {DAY_AR} - {DATE_STR}</div>
    </div>
    """, unsafe_allow_html=True)

    t1, t2 = st.columns(2)
    with t1:
        if st.button("🔑 تسجيل الدخول", use_container_width=True):
            st.session_state.show_reg = False
    with t2:
        if st.button("✨ إنشاء حساب جديد", use_container_width=True):
            st.session_state.show_reg = True

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    if not st.session_state.show_reg:
        st.markdown("<div class='glass'><h3>👋 أهلاً بعودتك إلى YOMAK</h3><p style='color:#CBD5E1;font-size:0.9rem;'>سجل دخولك لمتابعة تمارينك وإنجازاتك اليومية</p></div>", unsafe_allow_html=True)
        u = st.text_input("👤 اسم المستخدم")
        p = st.text_input("🔒 كلمة السر", type="password")
        if st.button("دخول الآن 🚀", use_container_width=True):
            found = get_user(u)
            if found and check_pw(p, found):
                st.session_state.user = u.strip().lower()
                st.session_state.loaded_day = None
                st.rerun()
            else:
                st.error("⚠️ اسم المستخدم أو كلمة السر غير صحيحة")
    else:
        st.markdown("<div class='glass'><h3>🌟 انضم إلى عائلة YOMAK</h3><p style='color:#CBD5E1;font-size:0.9rem;'>أدخل بياناتك لنصمم لك خطتك الصحية والرياضية</p></div>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("اسمك 🌟")
            username = st.text_input("اسم مستخدم انجليزي 👤")
            pw = st.text_input("كلمة سر 🔒", type="password")
            age = st.number_input("العمر", 5, 80, 18)
        with c2:
            gender = st.selectbox("الجنس", ["ولد 👦", "بنت 👧"])
            height = st.number_input("الطول (سم) 📏", 100, 220, 165)
            weight = st.number_input("الوزن (كجم) ⚖️", 20, 150, 60)
            goal = st.selectbox("هدفك 🎯", list(MEALS.keys()))

        if st.button("إنشاء حسابي 🎉", use_container_width=True):
            key = username.strip().lower()
            if not username or not pw or not name:
                st.warning("⚠️ الرجاء تعبئة جميع الخانات المطلوبة")
            elif not re.fullmatch(r"[A-Za-z0-9_.]+", key):
                st.error("⚠️ اسم المستخدم يجب أن يكون باللغة الإنجليزية فقط (أحرف وأرقام)")
            elif len(pw) < 4:
                st.error("⚠️ كلمة السر يجب أن تكون 4 أحرف على الأقل")
            elif get_user(key) is not None:
                st.error("⚠️ اسم المستخدم مسجل مسبقاً، اختر اسماً آخر")
            else:
                salt, digest = hash_pw(pw)
                new_user = {
                    "name": name.strip(),
                    "salt": salt,
                    "hash": digest,
                    "age": age,
                    "gender": gender,
                    "height": height,
                    "weight": weight,
                    "goal": goal,
                    "created": TODAY_ISO,
                    "weights": [{"date": TODAY_ISO, "w": weight}],
                    "workouts": [],
                    "daily": {TODAY_ISO: {"water": 0, "sleep": 8, "done": []}}
                }
                put_user(key, new_user)
                st.session_state.user = key
                st.session_state.loaded_day = None
                st.rerun()
    st.stop()

# ==========================================
# جلب بيانات المستخدم الحالي ومزامنتها
# ==========================================
user = get_user(st.session_state.user)
if not user:
    st.session_state.user = None
    st.rerun()

# استرجاع بيانات اليوم المحفوظة (الماء، النوم، التمارين المنجزة)
daily_map = user.setdefault("daily", {})
today_record = daily_map.setdefault(TODAY_ISO, {"water": 0, "sleep": 8, "done": []})

if st.session_state.loaded_day != f"{st.session_state.user}_{TODAY_ISO}":
    st.session_state.water = today_record.get("water", 0)
    st.session_state.sleep = today_record.get("sleep", 8)
    st.session_state.done = set(today_record.get("done", []))
    st.session_state.loaded_day = f"{st.session_state.user}_{TODAY_ISO}"

name, age, height, weight, goal = user["name"], user["age"], user["height"], user["weight"], user["goal"]
ideal_min, ideal_max = calc_ideal(height)
bmi = calc_bmi(weight, height)
cal = calc_cal(weight, height, age, goal)
todays_workouts = WORKOUTS.get(DAY_AR, WORKOUTS["السبت"])

# حساب الإنجازات
badges_list, total_points, user_level = evaluate_achievements(
    user, st.session_state.water, st.session_state.sleep, len(st.session_state.done), len(todays_workouts)
)
unlocked_count = sum(1 for b in badges_list if b["unlocked"])

# ==========================================
# الشريط العلوي وبطاقات الملخص
# ==========================================
st.markdown(f"""
<div class="top-bar">
    <div>
        <span class="brand-logo">✨ YOMAK</span>
        <span style="margin-right:10px; color:#CBD5E1; font-size:0.9rem;">📅 {DAY_AR} - {DATE_STR}</span>
    </div>
    <div style="font-weight:700; font-size:0.95rem;">
        👋 أهلاً <span style="color:#FBBF24;">{name}</span> &nbsp;|&nbsp; 🎯 {goal} &nbsp;|&nbsp; 🏅 {user_level}
    </div>
</div>
""", unsafe_allow_html=True)

# بطاقات الإحصائيات السريعة
st.markdown(f"""
<div class="stats-grid">
    <div class="stat-card">
        <div class="stat-title">🔥 السعرات اليومية</div>
        <div class="stat-val">{cal} سعرة</div>
    </div>
    <div class="stat-card">
        <div class="stat-title">📊 مؤشر الكتلة BMI</div>
        <div class="stat-val">{bmi}</div>
    </div>
    <div class="stat-card">
        <div class="stat-title">⚖️ الوزن المثالي</div>
        <div class="stat-val">{ideal_min} - {ideal_max}</div>
    </div>
    <div class="stat-card">
        <div class="stat-title">🏆 نقاط الإنجاز</div>
        <div class="stat-val">{total_points} نقطة</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# التبويبات الرئيسية (بما فيها التنبيهات والإنجازات)
# ==========================================
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "🏋️ تماريني",
    "🍽️ أكلي",
    "💧 موية ونوم",
    "🏆 إنجازاتي",
    "🔔 التنبيهات",
    "📈 تقدمي",
    "👤 حسابي"
])

# 1. قسم التمارين
with tab1:
    done_cnt = len(st.session_state.done)
    total_cnt = len(todays_workouts)
    st.markdown(f"### 🏋️ تمارين {DAY_AR} ({done_cnt} من {total_cnt})")
    st.progress(done_cnt / total_cnt if total_cnt else 0)

    for i, (emoji, ex, reps, muscle) in enumerate(todays_workouts):
        is_done = i in st.session_state.done
        btn_label = f"{'✅ تم الإنجاز:' if is_done else '⬜ اضغط للإنهاء:'} {emoji} {ex} • ({reps}) • [{muscle}]"
        if st.button(btn_label, key=f"w{i}", use_container_width=True):
            if is_done:
                st.session_state.done.remove(i)
            else:
                st.session_state.done.add(i)
            user["daily"][TODAY_ISO]["done"] = list(st.session_state.done)
            put_user(st.session_state.user, user)
            st.rerun()

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    if st.button("💾 حفظ تمارين اليوم في السجل", use_container_width=True):
        # تحديث أو إضافة سجل اليوم
        existing = [w for w in user.get("workouts", []) if w.get("date") != TODAY_ISO]
        existing.append({"date": TODAY_ISO, "day": DAY_AR, "count": len(st.session_state.done)})
        user["workouts"] = existing
        user["daily"][TODAY_ISO]["done"] = list(st.session_state.done)
        put_user(st.session_state.user, user)
        st.success("تم حفظ إنجازك الرياضي لليوم بنجاح 💪🔥")

# 2. قسم الأكل
with tab2:
    st.markdown(f"### 🍽️ جدول الوجبات المقترح — {goal}")
    st.caption(f"الاحتياج اليومي المقدر لجسمك: حوالي {cal} سعرة حرارية")
    for title, desc, calo in MEALS[goal]:
        st.markdown(f"""
        <div class='meal'>
            <div>
                <div style="font-size:1.05rem; font-weight:800; color:#FBBF24; margin-bottom:4px;">{title}</div>
                <div style="font-size:0.95rem; color:#F1F5F9;">{desc}</div>
            </div>
            <div class='meal-cal'>🔥 {calo}</div>
        </div>
        """, unsafe_allow_html=True)

# 3. قسم الموية والنوم
with tab3:
    st.markdown(f"### 💧 متابعة شرب الماء: {st.session_state.water} / 8 أكواب")
    st.progress(min(st.session_state.water / 8, 1.0))

    c_w1, c_w2 = st.columns(2)
    with c_w1:
        if st.button("➕ شربت كوب ماء 💧", use_container_width=True):
            st.session_state.water = min(12, st.session_state.water + 1)
            user["daily"][TODAY_ISO]["water"] = st.session_state.water
            put_user(st.session_state.user, user)
            st.rerun()
    with c_w2:
        if st.button("➖ إنقاص كوب", use_container_width=True):
            st.session_state.water = max(0, st.session_state.water - 1)
            user["daily"][TODAY_ISO]["water"] = st.session_state.water
            put_user(st.session_state.user, user)
            st.rerun()

    st.markdown("---")
    st.markdown("### 😴 متابعة ساعات النوم")
    sleep_val = st.slider("كم ساعة نمت الليلة الماضية؟", 4, 12, st.session_state.sleep)
    if sleep_val != st.session_state.sleep:
        st.session_state.sleep = sleep_val
        user["daily"][TODAY_ISO]["sleep"] = sleep_val
        put_user(st.session_state.user, user)

    if sleep_val >= 8:
        st.success("نومك ممتاز ومثالي لاستشفاء العضلات 👑")
    elif sleep_val >= 7:
        st.info("نومك جيد، حاول الوصول إلى 8 ساعات لنتائج أفضل ✨")
    else:
        st.warning("نومك قليل! جسمك يحتاج راحة أكثر لتجديد طاقتك ⚠️")

# 4. قسم الإنجازات (الجديد)
with tab4:
    st.markdown(f"### 🏆 لوحة الإنجازات والأوسمة ({unlocked_count} / {len(badges_list)})")
    st.markdown(f"""
    <div class="glass">
        <div style="font-size:1.1rem; color:#CBD5E1;">مستواك الحالي في <b style="color:#A78BFA;">YOMAK</b></div>
        <div style="font-size:1.8rem; font-weight:900; color:#FBBF24; margin:6px 0;">{user_level}</div>
        <div style="font-size:0.95rem;">مجموع النقاط المكتسبة: <b>{total_points} نقطة</b></div>
    </div>
    """, unsafe_allow_html=True)

    cards_html = '<div class="badge-grid">'
    for b in badges_list:
        cls = "badge-unlocked" if b["unlocked"] else "badge-locked"
        status_txt = f"✅ مكتمل (+{b['points']} نقطة)" if b["unlocked"] else f"🔒 التقدم: {b['progress']}"
        cards_html += f"""
        <div class="badge-card {cls}">
            <div class="badge-icon">{b['icon']}</div>
            <div class="badge-title">{b['title']}</div>
            <div class="badge-desc">{b['desc']}</div>
            <div style="font-size:0.85rem; font-weight:800; color:#FBBF24;">{status_txt}</div>
        </div>
        """
    cards_html += "</div>"
    st.markdown(cards_html, unsafe_allow_html=True)

# 5. قسم التنبيهات الذكية (الجديد)
with tab5:
    st.markdown("### 🔔 مركز التنبيهات والتذكيرات الذكية")
    alerts = []

    if st.session_state.water < 8:
        rem_water = 8 - st.session_state.water
        alerts.append(("warn", f"💧 تذكير الماء: باقي لك {rem_water} أكواب للوصول لهدفك اليومي (8 أكواب)."))
    else:
        alerts.append(("success", "💧 رائع! أكملت هدف شرب الماء اليوم بنجاح."))

    if len(st.session_state.done) < len(todays_workouts):
        rem_ex = len(todays_workouts) - len(st.session_state.done)
        alerts.append(("info", f"🏋️ تذكير التمارين: متبقي لك {rem_ex} تمارين لإتمام خطة يوم {DAY_AR}."))
    else:
        alerts.append(("success", f"🔥 وحش! أنجزت جميع تمارين يوم {DAY_AR} بالكامل."))

    if st.session_state.sleep < 7:
        alerts.append(("warn", "😴 تنبيه النوم: ساعات نومك أقل من 7 ساعات، احرص على النوم مبكراً الليلة."))

    if len(user.get("weights", [])) <= 1:
        alerts.append(("info", "⚖️ تذكير التقدم: لا تنسَ تحديث وزنك أسبوعياً في تبويب (تقدمي) لمتابعة تطورك."))

    alerts.append(("info", f"💡 نصيحة اليوم: {random.choice(QUOTES)}"))

    for a_type, a_msg in alerts:
        css_cls = f"alert-{a_type}"
        st.markdown(f"<div class='alert-box {css_cls}'>{a_msg}</div>", unsafe_allow_html=True)

# 6. قسم التقدم
with tab6:
    st.markdown("### 📈 سجل تطور الوزن والتمارين")
    weights = user.get("weights", [])
    if weights:
        df_w = pd.DataFrame(weights)
        df_w["الوزن"] = df_w["w"]
        df_w["التاريخ"] = df_w["date"]
        chart = (
            alt.Chart(df_w)
            .mark_line(point=alt.OverlayMarkDef(color="#FBBF24", size=80), color="#EC4899", strokeWidth=3)
            .encode(
                x=alt.X("التاريخ:N", title="التاريخ"),
                y=alt.Y("الوزن:Q", title="الوزن (كجم)", scale=alt.Scale(zero=False)),
                tooltip=["التاريخ", "الوزن"]
            )
            .properties(height=260)
        )
        st.altair_chart(chart, use_container_width=True)

    new_w = st.number_input("سجل وزنك الحالي (كجم) ⚖️", 20.0, 150.0, float(weight), step=0.5)
    if st.button("تحديث وزني 📝", use_container_width=True):
        user["weight"] = new_w
        user["weights"] = user.get("weights", []) + [{"date": TODAY_ISO, "w": new_w}]
        put_user(st.session_state.user, user)
        st.success("تم تحديث وزنك وحفظه في السجل 🎉")
        st.rerun()

# 7. قسم الحساب
with tab7:
    st.markdown("### 👤 الملف الشخصي والإعدادات")
    st.markdown(f"""
    <div class="glass" style="text-align:right;">
        <p><b>الاسم:</b> {name}</p>
        <p><b>اسم المستخدم:</b> @{st.session_state.user}</p>
        <p><b>العمر:</b> {age} سنة &nbsp;|&nbsp; <b>الطول:</b> {height} سم &nbsp;|&nbsp; <b>الوزن:</b> {weight} كجم</p>
        <p><b>مؤشر كتلة الجسم (BMI):</b> {bmi} &nbsp;|&nbsp; <b>الهدف الحالي:</b> {goal}</p>
        <p><b>حالة قاعدة البيانات:</b> {'🟢 متصل بسحابة Supabase' if use_db() else '🟡 حفظ محلي'}</p>
    </div>
    """, unsafe_allow_html=True)

    new_goal = st.selectbox("تغيير الهدف الرياضي والغذائي 🎯", list(MEALS.keys()), index=list(MEALS.keys()).index(goal))
    if st.button("حفظ الهدف الجديد 🎯", use_container_width=True):
        user["goal"] = new_goal
        put_user(st.session_state.user, user)
        st.success("تم تحديث هدفك بنجاح! ✨")
        st.rerun()

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    if st.button("🚪 تسجيل الخروج", use_container_width=True):
        st.session_state.user = None
        st.session_state.loaded_day = None
        st.rerun()
