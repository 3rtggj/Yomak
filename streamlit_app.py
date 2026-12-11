# YOMAK 2.1 — صور ثابتة + تمارين حسب الهدف + كم يوم باقي
import streamlit as st
import streamlit.components.v1 as components
import json, os, hashlib, random, re, hmac, secrets, html, inspect
from datetime import datetime, date, timedelta
import pandas as pd
import altair as alt
try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Asia/Riyadh")
except Exception:
    TZ = None

ICON_URL = "https://raw.githubusercontent.com/USERNAME/REPO/main/yomak-icon.png"
st.set_page_config(page_title="YOMAK", page_icon=ICON_URL, layout="wide", initial_sidebar_state="collapsed")
components.html(f"<script>function setIcon(){{var l=document.querySelectorAll(\"link[rel='apple-touch-icon'],link[rel='icon']\");l.forEach(x=>x.remove());var a=document.createElement('link');a.rel='apple-touch-icon';a.href='{ICON_URL}';document.head.appendChild(a);var b=document.createElement('link');b.rel='icon';b.type='image/png';b.href='{ICON_URL}';document.head.appendChild(b);}}setIcon();setTimeout(setIcon,1000);</script>", height=0)

def _fw(fn):
    try:
        if "width" in inspect.signature(fn).parameters: return {"width": "stretch"}
    except Exception: pass
    return {"use_container_width": True}
BTN = _fw(st.button)
def show_df(df):
    try: st.dataframe(df, hide_index=True, width="stretch")
    except Exception: st.dataframe(df, hide_index=True, use_container_width=True)
def show_chart(c):
    try: st.altair_chart(c, width="stretch")
    except Exception: st.altair_chart(c, use_container_width=True)
def esc(x): return html.escape(str(x))
def norm_user(u): return str(u or "").strip().lower()

# ── قاعدة البيانات ──
def _secret(name):
    v = os.environ.get(name)
    if v: return v
    try: return st.secrets[name]
    except Exception: return None
def use_db(): return bool(_secret("SUPABASE_URL") and _secret("SUPABASE_KEY"))
@st.cache_resource
def get_db():
    from supabase import create_client
    return create_client(_secret("SUPABASE_URL"), _secret("SUPABASE_KEY"))
USERS_FILE = "users.json"
def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, encoding="utf-8") as f:
                d = json.load(f); return d if isinstance(d, dict) else {}
        except Exception: return {}
    return {}
def save_users_local(users):
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f: json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception: pass
def get_user(username):
    username = norm_user(username)
    if not username: return None
    if use_db():
        try:
            res = get_db().table("users").select("data").eq("username", username).limit(1).execute()
            data = res.data
            if data:
                if isinstance(data, list) and len(data) > 0: return data[0].get("data")
                if isinstance(data, dict): return data.get("data")
        except Exception: pass
    users = load_users()
    for k, v in users.items():
        if norm_user(k) == username: return v
    return None
def put_user(username, data):
    username = norm_user(username)
    if not isinstance(data, dict): return
    users = load_users()
    for k in list(users.keys()):
        if norm_user(k) == username: del users[k]
    users[username] = data; save_users_local(users)
    if use_db():
        try: get_db().table("users").upsert({"username": username, "data": data}).execute()
        except Exception: pass
def delete_user(username):
    username = norm_user(username); users = load_users()
    for k in list(users.keys()):
        if norm_user(k) == username: del users[k]
    save_users_local(users)
    if use_db():
        try: get_db().table("users").delete().eq("username", username).execute()
        except Exception: pass
def hash_pw(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()
    return salt, digest
def check_pw(password, user):
    try:
        if not isinstance(user, dict): return False
        _, digest = hash_pw(password, user["salt"]); return hmac.compare_digest(digest, user["hash"])
    except Exception: return False

# ── اللغات ──
TRANSLATIONS = {
    "ar": {
        "home": "🏠 الرئيسية", "workouts": "🏋️ التمارين", "nutrition": "🍽️ التغذية", "habits": "💧 عاداتي",
        "progress": "📈 التقدم", "reports": "📅 تقاريري", "ai": "🤖 Yome AI", "achievements": "🏆 الإنجازات", "settings": "⚙️ الإعدادات",
        "welcome": "أهلاً", "save_day": "💾 حفظ اليوم", "water_add": "🥤 +1 كوب ماء", "water_sub": "➖ -1 كوب",
        "weight": "⚖️ وزنك", "cal_goal": "🔥 هدف السعرات", "points": "🏆 نقاطك", "streak": "🔥 التزامك", "water": "💧 الماء",
        "today": "📌 اليوم", "week_plan": "📅 جدولك الأسبوعي", "last_7": "📊 إنجازك آخر 7 أيام",
        "login": "🔑 تسجيل الدخول", "new_acc": "✨ إنشاء حساب جديد", "enter": "دخول الآن 🚀", "start": "ابدأ رحلتي الآن 🎉",
        "username": "👤 اسم المستخدم", "password": "🔒 كلمة السر", "name": "اسمك 🌟", "age": "العمر", "gender": "الجنس",
        "height": "الطول (سم) 📏", "weight_input": "الوزن (كجم) ⚖️", "goal": "هدفك 🎯",
        "reports_title": "📅 تقاريري - الأسبوع / الشهر / السنة", "print": "🖨️ طباعة التقرير",
        "choose_day": "📆 اختر اليوم", "rest_timer": "⏱️ مؤقت الراحة", "my_meals": "🍽️ جدول وجباتك",
        "sleep": "😴 النوم", "steps": "🚶 الخطوات", "mood": "🙂 مزاجك وملاحظاتك", "save_habits": "💾 حفظ العادات",
        "lang_title": "🌐 اللغة / Language", "lang_saved": "تم حفظ اللغة ✅",
        "all_done": "✅ علّم الكل", "reset": "↩️ إعادة ضبط", "switch_meals": "🔄 تبديل الوجبات",
        "extra_food": "➕ أكل إضافي (برا الخطة)", "add": "إضافة", "delete": "🗑️ حذف",
        "bmi": "📊 BMI", "achievements_title": "🎖️ أوسمتك", "profile": "👤 الملف الشخصي", "schedule": "📅 الجدول",
        "goals": "🎯 الأهداف", "custom": "➕ تمارين مخصصة", "account": "🔐 الحساب", "logout": "🚪 تسجيل خروج",
        "save_profile": "💾 حفظ الملف الشخصي", "save_schedule": "💾 حفظ الجدول", "save_goals": "💾 حفظ الأهداف",
        "free": "✨ مجاني 100% - بدون اشتراك", "back": "👋 أهلاً بعودتك إلى YOMAK", "new_title": "🌟 حساب جديد في YOMAK",
        "yome_title": "Yome AI — مدربك الذكي", "yome_sub": "مجاني 100% - يفهمك بلهجتك العامية ويعرف جدولك وأرقامك",
        "evaluate": "📊 قيّم حالتي", "what_eat": "🍽️ وش آكل اليوم؟", "my_table": "📅 جدولي", "motivate": "💪 حفزني",
        "clear_chat": "🧹 مسح المحادثة", "send": "إرسال ✨", "ask": "اكتب سؤالك لـ Yome AI...",
    },
    "en": {
        "home": "🏠 Home", "workouts": "🏋️ Workouts", "nutrition": "🍽️ Nutrition", "habits": "💧 Habits",
        "progress": "📈 Progress", "reports": "📅 Reports", "ai": "🤖 Yome AI", "achievements": "🏆 Achievements", "settings": "⚙️ Settings",
        "welcome": "Welcome", "save_day": "💾 Save Day", "water_add": "🥤 +1 Water", "water_sub": "➖ -1 Water",
        "weight": "⚖️ Weight", "cal_goal": "🔥 Calories Goal", "points": "🏆 Points", "streak": "🔥 Streak", "water": "💧 Water",
        "today": "📌 Today", "week_plan": "📅 Weekly Plan", "last_7": "📊 Last 7 Days Progress",
        "login": "🔑 Login", "new_acc": "✨ Create New Account", "enter": "Login Now 🚀", "start": "Start My Journey 🎉",
        "username": "👤 Username", "password": "🔒 Password", "name": "Your Name 🌟", "age": "Age", "gender": "Gender",
        "height": "Height (cm) 📏", "weight_input": "Weight (kg) ⚖️", "goal": "Your Goal 🎯",
        "reports_title": "📅 My Reports - Week / Month / Year", "print": "🖨️ Print Report",
        "choose_day": "📆 Choose Day", "rest_timer": "⏱️ Rest Timer", "my_meals": "🍽️ Your Meals",
        "sleep": "😴 Sleep", "steps": "🚶 Steps", "mood": "🙂 Mood & Notes", "save_habits": "💾 Save Habits",
        "lang_title": "🌐 Language / اللغة", "lang_saved": "Language saved ✅",
        "all_done": "✅ Mark All", "reset": "↩️ Reset", "switch_meals": "🔄 Switch Meals",
        "extra_food": "➕ Extra Food (Outside Plan)", "add": "Add", "delete": "🗑️ Delete",
        "bmi": "📊 BMI", "achievements_title": "🎖️ Your Badges", "profile": "👤 Profile", "schedule": "📅 Schedule",
        "goals": "🎯 Goals", "custom": "➕ Custom Workouts", "account": "🔐 Account", "logout": "🚪 Logout",
        "save_profile": "💾 Save Profile", "save_schedule": "💾 Save Schedule", "save_goals": "💾 Save Goals",
        "free": "✨ 100% Free - No Subscription", "back": "👋 Welcome Back to YOMAK", "new_title": "🌟 New Account in YOMAK",
        "yome_title": "Yome AI — Your Smart Coach", "yome_sub": "100% Free - Understands you and knows your plan & numbers",
        "evaluate": "📊 Evaluate Me", "what_eat": "🍽️ What Should I Eat?", "my_table": "📅 My Schedule", "motivate": "💪 Motivate Me",
        "clear_chat": "🧹 Clear Chat", "send": "Send ✨", "ask": "Ask Yome AI...",
    }
}
def get_lang():
    try:
        u = st.session_state.get("udata")
        if isinstance(u, dict) and isinstance(u.get("settings"), dict) and u["settings"].get("lang") in ["ar", "en"]:
            return u["settings"]["lang"]
    except Exception: pass
    if st.session_state.get("lang") in ["ar", "en"]:
        return st.session_state["lang"]
    return "ar"
def T(key):
    lang = get_lang()
    return TRANSLATIONS.get(lang, TRANSLATIONS["ar"]).get(key, key)
def set_lang(new_lang):
    st.session_state["lang"] = new_lang
    try:
        u = st.session_state.get("udata")
        if isinstance(u, dict):
            if not isinstance(u.get("settings"), dict): u["settings"] = {}
            u["settings"]["lang"] = new_lang
            put_user(st.session_state.get("user"), u)
    except Exception: pass

# ── الثوابت ──
DAYS = {"Saturday": "السبت", "Sunday": "الأحد", "Monday": "الاثنين", "Tuesday": "الثلاثاء", "Wednesday": "الأربعاء", "Thursday": "الخميس", "Friday": "الجمعة"}
DAY_ORDER = ["السبت", "الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة"]
MONTHS = {1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل", 5: "مايو", 6: "يونيو", 7: "يوليو", 8: "أغسطس", 9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"}
now = datetime.now(TZ) if TZ else datetime.now()
TODAY_DATE = now.date(); TODAY_ISO = str(TODAY_DATE); DAY_AR = DAYS[now.strftime("%A")]; DATE_STR = f"{now.strftime('%d')} {MONTHS[now.month]} {now.strftime('%Y')}"
def day_ar_of(d): return DAYS[d.strftime("%A")]
QUOTES = ["الاستمرارية تصنع الأبطال 🏆", "جسمك يستاهل الأفضل 👑", "اليوم تتعب، بكرة تفتخر 💪", "خطوة صغيرة كل يوم تصنع فرق كبير ✨", "ما في أحد وصل بالتأجيل، ابدأ الحين 🔥", "الراحة جزء من التمرين، لا تنساها 😴"]
MOODS = ["—", "😄 ممتاز", "🙂 جيد", "😐 عادي", "😫 تعبان"]
ACTIVITY = {"خامل 🛋️": 1.2, "خفيف 🚶": 1.4, "متوسط 🏃": 1.55, "عالي 🔥": 1.725}
DEFAULT_SETTINGS = {"water_goal": 8, "sleep_goal": 8, "steps_goal": 8000, "target_weight": 0.0, "activity": "خفيف 🚶", "cal_override": 0, "rest_seconds": 45, "lang": "ar"}
DEFAULT_SCHEDULE = {d: "workout" for d in DAY_ORDER}; DEFAULT_SCHEDULE["الجمعة"] = "rest"

# ── تمارين حسب الهدف ──
WORKOUTS_BASE = {
    "السبت": [("🦵", "القرفصاء", "3 × 12", "رجلين"), ("💪", "ضغط على الركبتين", "3 × 10", "صدر"), ("⏱️", "بلانك", "3 × 20 ث", "بطن"), ("🍑", "الجسر", "3 × 12", "مؤخرة"), ("🏃", "رفع الركبة", "3 × 20 ث", "لياقة")],
    "الأحد": [("🚶", "اندفاع أمامي", "3 × 10", "رجلين"), ("🐶", "طائر وكلب", "3 × 10", "ظهر"), ("🙌", "تعلق بالبار", "3 × 15 ث", "قبضة"), ("💪", "ضغط كامل", "3 × 8", "صدر"), ("⏱️", "بلانك جانبي", "3 × 15 ث", "بطن")],
    "الاثنين": [("🔥", "قرفصاء قفز", "3 × 10", "حرق"), ("⚡", "بيربي", "3 × 8", "كامل الجسم"), ("🍑", "جسر برجل واحدة", "3 × 10", "مؤخرة"), ("⏱️", "بلانك لمس كتف", "3 × 12", "بطن"), ("🏃", "جري بالمكان", "3 × 30 ث", "لياقة")],
    "الثلاثاء": [("🦵", "قرفصاء", "3 × 12", "رجلين"), ("💪", "ضغط", "3 × 10", "صدر"), ("⏱️", "بلانك", "3 × 25 ث", "بطن"), ("🍑", "جسر", "3 × 15", "مؤخرة"), ("🧘", "تمدد", "5 دقائق", "مرونة")],
    "الأربعاء": [("🚶", "اندفاع خلفي", "3 × 10", "رجلين"), ("🦸", "سوبرمان", "3 × 12", "ظهر"), ("🙌", "تعلق بالبار", "3 × 20 ث", "قبضة"), ("💎", "ضغط ماسي", "3 × 6", "تراي"), ("🏃", "رفع ركبة عالي", "3 × 25 ث", "لياقة")],
    "الخميس": [("🦵", "قرفصاء + قفز", "4 × 10", "حرق"), ("🔥", "بيربي", "4 × 10", "كامل الجسم"), ("⏱️", "بلانك متحرك", "3 × 15", "بطن"), ("🍑", "جسر + ثبات", "3 × 12", "مؤخرة"), ("🏃", "جري بالمكان", "4 × 30 ث", "لياقة")],
    "الجمعة": [("🧘", "تمدد كامل", "10 دقائق", "استرخاء"), ("🧘", "يوغا خفيفة", "10 دقائق", "مرونة"), ("🚶", "مشي خفيف", "15 دقيقة", "استشفاء"), ("😮‍💨", "تنفس عميق", "5 دقائق", "استرخاء")],
}
GOAL_MODS = {
    "زيادة وزن 💪": {"suffix": " — ركز قوة، راحة 90 ث", "extra": [("🥩", "ضغط بطيء جداً", "4 × 8", "قوة"), ("🦵", "قرفصاء بطيء", "4 × 8", "قوة")], "remove_cardio": True, "reps_note": "تكرار أقل وتركيز أعلى لبناء العضل"},
    "نقصان وزن 🔥": {"suffix": " — حرق عالي", "extra": [("🔥", "قفز نجمة", "3 × 20", "حرق"), ("🏃", "جري بالمكان سريع", "3 × 45 ث", "حرق"), ("⚡", "بيربي إضافي", "3 × 10", "حرق")], "remove_cardio": False, "reps_note": "تكرار أعلى وكارديو أكثر لحرق الدهون"},
    "ثبات ⚖️": {"suffix": "", "extra": [], "remove_cardio": False, "reps_note": "متوازن: قوة + لياقة"},
    "لياقة 🏃": {"suffix": " — تحمل", "extra": [("🏃", "جري بالمكان", "4 × 45 ث", "تحمل"), ("🦵", "قرفصاء قفز", "3 × 15", "تحمل")], "remove_cardio": False, "reps_note": "تحمل وكارديو أعلى"},
}
def get_workouts_for_goal(day, goal):
    base = list(WORKOUTS_BASE.get(day, WORKOUTS_BASE["السبت"]))
    mod = GOAL_MODS.get(goal, GOAL_MODS["ثبات ⚖️"])
    if day == "الجمعة": return base
    if mod.get("remove_cardio"):
        base = [x for x in base if "حرق" not in x[3] and "لياقة" not in x[3]]
    return base + mod.get("extra", [])
WORKOUTS = WORKOUTS_BASE
RECOVERY = WORKOUTS_BASE["الجمعة"]; PLAN_NAMES = [d for d in DAY_ORDER if d != "الجمعة"]
PLAN_LABEL = {"السبت": "رجلين وصدر", "الأحد": "ظهر وقبضة", "الاثنين": "حرق وكارديو", "الثلاثاء": "جسم كامل خفيف", "الأربعاء": "ظهر وتراي", "الخميس": "حرق شديد"}
AUTO_PLAN = {d: d for d in PLAN_NAMES}; AUTO_PLAN["الجمعة"] = "الخميس"

# ── بديل الصور: بطاقة إيموجي ثابتة 100% ──
EX_VISUAL = {
    "القرفصاء": ("🦵", "انزل ببطء 3 ثواني"), "قرفصاء قفز": ("🔥", "اقفز فوق"), "قرفصاء + قفز": ("🔥", "قرفصاء + قفز"),
    "ضغط": ("💪", "جسمك خط واحد"), "ضغط على الركبتين": ("💪", "على ركبك أسهل"), "ضغط كامل": ("💪", "صدرك قريب من الأرض"), "ضغط ماسي": ("💎", "يدينك على شكل معين"), "ضغط بطيء جداً": ("💪", "انزل 4 ثواني"),
    "بلانك": ("⏱️", "بطنك مشدود"), "بلانك جانبي": ("⏱️", "على جنب واحد"), "بلانك لمس كتف": ("⏱️", "المس كتفك"), "بلانك متحرك": ("⏱️", "تحرك يمين يسار"),
    "الجسر": ("🍑", "ارفع مؤخرتك"), "جسر برجل واحدة": ("🍑", "رجل واحدة مرفوعة"), "جسر + ثبات": ("🍑", "ثبت 3 ثواني"),
    "رفع الركبة": ("🏃", "ركبتك لمستوى الخصر"), "رفع ركبة عالي": ("🏃", "أعلى وأسرع"), "جري بالمكان": ("🏃", "اجري بمكانك"), "جري بالمكان سريع": ("🏃", "أسرع ما تقدر"),
    "اندفاع أمامي": ("🚶", "خطوة كبيرة قدام"), "اندفاع خلفي": ("🚶", "خطوة للخلف"),
    "طائر وكلب": ("🐶", "يد ورجل عكس بعض"), "تعلق بالبار": ("🙌", "علق 20 ثانية"),
    "بيربي": ("⚡", "انزل - ضغط - اقفز"), "بيربي إضافي": ("⚡", "كمل لا توقف"), "سوبرمان": ("🦸", "ارفع يدينك ورجولك"),
    "تمدد": ("🧘", "مدد 30 ثانية"), "تمدد كامل": ("🧘", "مدد كل جسمك"),
    "يوغا خفيفة": ("🧘", "تنفس عميق"), "مشي خفيف": ("🚶", "امش على راحتك"), "تنفس عميق": ("😮‍💨", "شهيق 4 - زفير 6"),
    "قفز نجمة": ("⭐", "اقفز وافتح يدينك ورجولك"), "قرفصاء بطيء": ("🦵", "انزل 4 ثواني واطلع"),
}
def ex_visual(n):
    return EX_VISUAL.get(n, ("💪", "سو التمرين ببطء"))
def ex_tip(n):
    t = {
        "القرفصاء": "رجولك بعرض الكتف، انزل ببطء 3 ثواني، ظهرك مستقيم، ركبك لا تتجاوز أصابعك.",
        "ضغط": "يدك تحت كتفك، جسمك خط واحد، انزل صدرك قريب من الأرض واطلع.",
        "ضغط على الركبتين": "نفس الضغط بس على ركبك، أسهل للمبتدئين.",
        "ضغط ماسي": "يدينك جنب بعض على شكل معين تحت صدرك، يركز على التراي.",
        "بلانك": "على سواعدك، بطنك مشدود، لا ترفع مؤخرتك ولا تنزلها.",
        "بلانك جانبي": "على جنب واحد، جسمك خط واحد، وبدل الجهة.",
        "بلانك لمس كتف": "وضع بلانك، المس كتفك اليمين بيدك اليسار وبالعكس.",
        "الجسر": "نايم على ظهرك، ارفع مؤخرتك فوق، شدها ثانيتين، وانزل ببطء.",
        "جسر برجل واحدة": "نفس الجسر بس رجل واحدة مرفوعة.",
        "رفع الركبة": "ارفع ركبتك عالي لين توصل لمستوى الخصر، وبدل بسرعة.",
        "اندفاع أمامي": "خطوة كبيرة قدام، ركبتك 90 درجة، ظهرك مستقيم.",
        "اندفاع خلفي": "خطوة للخلف، انزل ببطء، وارجع.",
        "طائر وكلب": "على الأربع، مد يدك اليمين ورجلك اليسار مع بعض، ثبت ثانيتين.",
        "تعلق بالبار": "امسك البار، جسمك مرتخي، خلك معلق 15-20 ثانية.",
        "بيربي": "انزل، سوي ضغط، قوم، اقفز فوق.",
        "سوبرمان": "نايم على بطنك، ارفع يدينك ورجولك مع بعض مثل سوبرمان.",
        "تمدد": "مدد العضلة بهدوء بدون ما تهز، خلك 20-30 ثانية.",
        "تمدد كامل": "مدد كل جسمك: رجلين، ظهر، صدر، كتف، رقبة.",
        "يوغا خفيفة": "حركات هادية، تنفس عميق، ركز على الاسترخاء.",
        "مشي خفيف": "امش على راحتك 15 دقيقة، هذا للاستشفاء.",
        "تنفس عميق": "خذ نفس 4 ثواني، احبسه 4، وطلعه 6 ثواني.",
    }
    return t.get(n, "سو التمرين ببطء وركز على العضلة.")
MEALS = {
    "زيادة وزن 💪": [("🌅 فطور", "بيض 3 + خبز + حليب + موز", "550 سعرة"), ("🍌 سناك", "مكسرات + زبادي + عسل", "300 سعرة"), ("🍗 غداء", "رز + دجاج 200غ + سلطة", "750 سعرة"), ("🥣 سناك", "شوفان + حليب + تمر", "350 سعرة"), ("🐟 عشاء", "تونة + خبز + خضار", "500 سعرة")],
    "نقصان وزن 🔥": [("🌅 فطور", "شوفان + حليب قليل الدسم", "300 سعرة"), ("🍎 سناك", "تفاحة + خيار", "100 سعرة"), ("🥗 غداء", "صدر دجاج مشوي + سلطة كبيرة", "450 سعرة"), ("🥛 سناك", "زبادي يوناني", "150 سعرة"), ("🐟 عشاء", "سلطة تونة بدون زيت", "350 سعرة")],
    "ثبات ⚖️": [("🌅 فطور", "بيض 2 + خبز + حليب", "400 سعرة"), ("🍓 سناك", "فاكهة موسمية", "150 سعرة"), ("🍗 غداء", "رز + دجاج + سلطة", "600 سعرة"), ("🥛 سناك", "زبادي", "180 سعرة"), ("🥦 عشاء", "خضار + بروتين", "400 سعرة")],
    "لياقة 🏃": [("🌅 فطور", "بيض + شوفان + موز", "450 سعرة"), ("🥜 سناك", "موز + زبدة فول سوداني", "250 سعرة"), ("🍗 غداء", "رز بني + دجاج + خضار", "650 سعرة"), ("🥤 سناك", "بروتين شيك", "200 سعرة"), ("🐟 عشاء", "سمك + بطاطا + سلطة", "500 سعرة")],
}
ALT_MEALS = {0: ("🍳 بديل فطور", "شكشوكة 3 بيضات + خبز بر + لبن", "420 سعرة"), 2: ("🍗 بديل غداء", "شيش طاووق + بطاطس فرن + تبولة", "580 سعرة"), 4: ("🥗 بديل عشاء", "جبن حلوم مشوي + خضار + توست أسمر", "360 سعرة")}
def calc_ideal(h):
    m = h/100; return round(m*m*18.5,1), round(m*m*24.9,1)
def calc_bmi(w,h):
    try: return round(float(w)/((float(h)/100)**2),1)
    except Exception: return 0
def calc_cal(u):
    try:
        cfg = u.get("settings") if isinstance(u.get("settings"), dict) else {}
        if cfg.get("cal_override",0) and int(cfg.get("cal_override",0))>=1000: return int(cfg["cal_override"])
        w,h,age=float(u.get("weight",60) or 60),float(u.get("height",165) or 165),int(u.get("age",18) or 18)
        bmr=10*w+6.25*h-5*age+(5 if u.get("gender","ذكر")=="ذكر" else -161)
        tdee=bmr*ACTIVITY.get(cfg.get("activity"),1.4); goal=u.get("goal","")
        if "زيادة" in goal: tdee+=300
        elif "نقصان" in goal: tdee-=300
        return int(max(tdee,1200))
    except Exception: return 1800
def parse_cal(s):
    m=re.search(r"\d+",str(s)); return int(m.group()) if m else 0
def bar(pct,color="linear-gradient(90deg,#8B5CF6,#EC4899)"):
    pct=max(0,min(100,int(pct or 0))); return f"<div class='bar-wrap'><div class='bar-fill' style='width:{pct}%;background:{color};'></div></div>"
def style_chart(c):
    return (c.configure(background="transparent").configure_axis(labelColor="#CBD5E1",titleColor="#CBD5E1",gridColor="rgba(255,255,255,0.08)",domainColor="rgba(255,255,255,0.2)").configure_legend(labelColor="#CBD5E1",titleColor="#CBD5E1").configure_view(strokeWidth=0))
def print_btn(key_suffix):
    if st.button(T("print"), key=f"print_{key_suffix}", **BTN):
        components.html("<script>window.print()</script>", height=0); st.info("من الايفون: مشاركة > طباعة / حفظ PDF")

# ── كم يوم باقي لك توصل وزنك؟ ──
def days_to_target(current_w, target_w, goal, weights_list=None):
    if not target_w or target_w <= 0: return None
    diff = round(float(target_w) - float(current_w), 1)
    if abs(diff) < 0.3:
        return {"left": 0, "days": 0, "date": TODAY_DATE, "rate": 0, "done": True, "msg": "وصلت هدفك! 👑"}
    is_loss = diff < 0
    if "نقصان" in goal or is_loss:
        weekly = 0.5; kind = "نقصان"
    elif "زيادة" in goal or not is_loss:
        weekly = 0.4; kind = "زيادة"
    else:
        weekly = 0.5; kind = "نقصان" if is_loss else "زيادة"
    try:
        if weights_list and len(weights_list) >= 2:
            ws = sorted([x for x in weights_list if isinstance(x, dict) and x.get("date")], key=lambda x: x["date"])
            if len(ws) >= 2:
                d1 = date.fromisoformat(ws[0]["date"]); d2 = date.fromisoformat(ws[-1]["date"]); days_span = max((d2-d1).days, 1)
                w_change = float(ws[-1].get("w", current_w) or current_w) - float(ws[0].get("w", current_w) or current_w)
                if days_span >= 7 and abs(w_change) > 0.2:
                    real_weekly = abs(w_change) / days_span * 7
                    if 0.1 <= real_weekly <= 1.2:
                        weekly = round(real_weekly, 2)
    except Exception: pass
    total_kg = abs(diff)
    weeks = total_kg / max(weekly, 0.1)
    days = int(round(weeks * 7))
    target_date = TODAY_DATE + timedelta(days=days)
    months = MONTHS[target_date.month]
    date_txt = f"{target_date.day} {months} {target_date.year}"
    if is_loss:
        msg = f"باقي لك تنقص {total_kg} كجم • بمعدل {weekly} كجم بالأسبوع • بتوصل {target_w} كجم بعد {days} يوم تقريباً • بتاريخ {date_txt} 🔥"
    else:
        msg = f"باقي لك تزيد {total_kg} كجم • بمعدل {weekly} كجم بالأسبوع • بتوصل {target_w} كجم بعد {days} يوم تقريباً • بتاريخ {date_txt} 💪"
    return {"left": total_kg, "days": days, "date": target_date, "rate": weekly, "done": False, "msg": msg, "kind": kind, "date_txt": date_txt}

def ensure_user(u):
    if not isinstance(u, dict): u = {}
    if not isinstance(u.get("name"), str) or not u.get("name"): u["name"] = "بطل YOMAK"
    if not isinstance(u.get("weights"), list) or len(u.get("weights", [])) == 0:
        try: w0 = float(u.get("weight", 60) or 60)
        except Exception: w0 = 60.0
        u["weights"] = [{"date": TODAY_ISO, "w": w0}]
    if not isinstance(u.get("daily"), dict): u["daily"] = {}
    if not isinstance(u.get("workouts"), list): u["workouts"] = []
    if not isinstance(u.get("measurements"), list): u["measurements"] = []
    if not isinstance(u.get("plan_map"), dict): u["plan_map"] = {}
    if not isinstance(u.get("custom_ex"), dict): u["custom_ex"] = {}
    if not isinstance(u.get("schedule"), dict): u["schedule"] = {}
    if not isinstance(u.get("settings"), dict): u["settings"] = {}
    u.setdefault("gender", "ذكر")
    try: u["age"] = int(u.get("age", 18) or 18)
    except Exception: u["age"] = 18
    try: u["height"] = int(u.get("height", 165) or 165)
    except Exception: u["height"] = 165
    try: u["weight"] = float(u.get("weight", 60) or 60)
    except Exception: u["weight"] = 60.0
    if not u.get("goal") or u.get("goal") not in MEALS: u["goal"] = "ثبات ⚖️"
    sch = u["schedule"]
    for d in DAY_ORDER: sch.setdefault(d, DEFAULT_SCHEDULE[d])
    cfg = u["settings"]
    for k, v in DEFAULT_SETTINGS.items(): cfg.setdefault(k, v)
    for dk in list(u["daily"].keys()):
        if not isinstance(u["daily"][dk], dict): u["daily"][dk] = {}
    return u

def plan_for(u, day_ar):
    try:
        if not isinstance(u, dict): return list(RECOVERY)
        sched = u.get("schedule") if isinstance(u.get("schedule"), dict) else {}
        if sched.get(day_ar, "workout") == "rest": base = list(RECOVERY)
        else:
            pmap = u.get("plan_map") if isinstance(u.get("plan_map"), dict) else {}
            src = pmap.get(day_ar, "auto")
            if src not in PLAN_NAMES: src = AUTO_PLAN.get(day_ar, "السبت")
            base = get_workouts_for_goal(src, u.get("goal", "ثبات ⚖️"))
        extras = []
        cex = u.get("custom_ex") if isinstance(u.get("custom_ex"), dict) else {}
        for x in cex.get(day_ar, []) or []:
            if isinstance(x, (list, tuple)) and len(x) == 4: extras.append(tuple(x))
        return base + extras
    except Exception: return list(RECOVERY)
def get_meals(goal, alt):
    if goal not in MEALS: goal = "ثبات ⚖️"
    out = []
    for i, m in enumerate(MEALS[goal]): out.append(ALT_MEALS[i] if (alt and i in ALT_MEALS) else m)
    return out
def day_score(u, rec, day_ar):
    if not rec or not isinstance(rec, dict): return 0
    try:
        cfg = u.get("settings") if isinstance(u.get("settings"), dict) else {}
        n_plan = max(len(plan_for(u, day_ar)), 1)
        water = min(float(rec.get("water", 0) or 0) / max(float(cfg.get("water_goal", 8) or 8), 1), 1)
        ex = min(len(rec.get("done", []) or []) / n_plan, 1)
        meals = min(len(rec.get("meals", []) or []) / max(len(MEALS.get(u.get("goal", "ثبات ⚖️"), MEALS["ثبات ⚖️"])), 1), 1)
        sleep = min(float(rec.get("sleep", 0) or 0) / max(float(cfg.get("sleep_goal", 8) or 8), 1), 1)
        if (u.get("schedule") or {}).get(day_ar, "workout") == "workout": s = 0.4*ex + 0.25*water + 0.2*meals + 0.15*sleep
        else: s = 0.4*water + 0.3*meals + 0.3*sleep
        return int(round(s*100))
    except Exception: return 0
def history_rows(u, n):
    rows = []
    for i in range(n-1, -1, -1):
        d = TODAY_DATE - timedelta(days=i); rec = (u.get("daily") or {}).get(str(d)) or {}; dn = day_ar_of(d)
        rows.append({"date": str(d), "day": dn, "score": day_score(u, rec, dn), "water": rec.get("water", 0) or 0, "ex": len(rec.get("done", []) or []), "steps": rec.get("steps", 0) or 0, "sleep": rec.get("sleep", 0) or 0})
    return rows
def calc_streaks(u):
    flags = []
    for i in range(199, -1, -1):
        d = TODAY_DATE - timedelta(days=i); rec = (u.get("daily") or {}).get(str(d)); flags.append(bool(rec) and day_score(u, rec, day_ar_of(d)) >= 40)
    best = run = 0
    for f in flags: run = run+1 if f else 0; best = max(best, run)
    i = len(flags)-1
    if not flags[i]: i -= 1
    cur = 0
    while i >= 0 and flags[i]: cur += 1; i -= 1
    return cur, best
LEVELS = [(0, "مبتدئ طموح 🌟"), (200, "مثابر ⚡"), (500, "بطل محترف 🔥"), (900, "أسطورة 👑")]
def evaluate_achievements(u, live, streak, eaten_all, target_reached):
    try:
        cfg = u.get("settings") if isinstance(u.get("settings"), dict) else {}
        wl, ws = u.get("workouts") or [], u.get("weights") or []
        days_cnt = len(wl); total_ex = sum((w.get("count", 0) or 0) for w in wl if isinstance(w, dict)); n_plan = len(plan_for(u, DAY_AR))
        wg, sg, stg = cfg.get("water_goal", 8), cfg.get("sleep_goal", 8), cfg.get("steps_goal", 8000)
        done_cnt = len(live.get("done", []) or [])
        B = [("🚀", "البداية القوية", "انضممت إلى YOMAK", True, "1/1", 50), ("💧", "بطل الترطيب", f"شرب {wg} أكواب ماء", live.get("water", 0) >= wg, f"{min(live.get('water', 0), wg)}/{wg}", 100), ("🔥", "وحش اليوم", "إتمام كل تمارين اليوم", n_plan > 0 and done_cnt >= n_plan, f"{done_cnt}/{n_plan}", 150), ("🏋️", "أول خطوة", "حفظ أول جلسة تمارين", days_cnt >= 1, f"{min(days_cnt, 1)}/1", 100), ("😴", "نوم الأبطال", f"{sg} ساعات نوم أو أكثر", live.get("sleep", 0) >= sg, f"{min(live.get('sleep', 0), sg)}/{sg}", 100), ("⚖️", "متابع الوزن", "سجّل وزنك مرتين", len(ws) >= 2, f"{min(len(ws), 2)}/2", 120), ("⚡", "المثابر", "5 أيام تمارين", days_cnt >= 5, f"{min(days_cnt, 5)}/5", 250), ("👑", "أسطورة YOMAK", "إنجاز 25 تمرين", total_ex >= 25, f"{min(total_ex, 25)}/25", 400), ("💎", "المحترف", "إنجاز 100 تمرين", total_ex >= 100, f"{min(total_ex, 100)}/100", 500), ("🔥", "ثلاثية", "التزام 3 أيام متتالية", streak >= 3, f"{min(streak, 3)}/3", 150), ("🗓️", "أسبوع كامل", "التزام 7 أيام متتالية", streak >= 7, f"{min(streak, 7)}/7", 300), ("🏆", "شهر الأساطير", "التزام 30 يوم متتالي", streak >= 30, f"{min(streak, 30)}/30", 800), ("🚶", "المشّاء", f"{stg} خطوة في اليوم", live.get("steps", 0) >= stg, f"{min(live.get('steps', 0), stg)}/{stg}", 100), ("🍽️", "منضبط الأكل", "إكمال كل وجبات اليوم", eaten_all, "اليوم", 100), ("📏", "الدقيق", "سجّل قياسات جسمك", len(u.get("measurements") or []) >= 1, f"{min(len(u.get('measurements') or []), 1)}/1", 80), ("🎯", "وصلت هدفك", "الوصول للوزن المستهدف", target_reached, "—", 500)]
        badges = [dict(icon=i, title=t, desc=d, unlocked=bool(un), progress=p, points=pt) for i, t, d, un, p, pt in B]
        pts = sum(b["points"] for b in badges if b["unlocked"]); level = LEVELS[0][1]; nxt = None
        for idx, (th, nm) in enumerate(LEVELS):
            if pts >= th: level = nm; nxt = LEVELS[idx+1] if idx+1 < len(LEVELS) else None
        return badges, pts, level, nxt
    except Exception:
        return [], 0, LEVELS[0][1], None

def nz(s):
    s = str(s).lower()
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه")): s = s.replace(a, b)
    return s
def has(q, words): return any(nz(w) in q for w in words)
def ask_yome_ai(prompt, c):
    q = nz(prompt.strip()); u = c["user"]; name, w, h, goal = u.get("name", "بطل"), float(u.get("weight", 60) or 60), u.get("height", 165), u.get("goal", "ثبات ⚖️")
    cfg = u.get("settings") if isinstance(u.get("settings"), dict) else {}; weights = u.get("weights") or []
    diff = round(w - float(weights[0].get("w", w) or w), 1) if len(weights) > 1 else 0; protein = round(w*1.8); water_need = round(w*0.033, 1); cal, bmi, imin, imax = c["cal"], c["bmi"], c["ideal_min"], c["ideal_max"]
    tw = cfg.get("target_weight", 0) or 0
    forecast = days_to_target(w, tw, goal, weights) if tw else None
    forecast_txt = f"\n\n⏳ {forecast['msg']}" if forecast else "\n\n💡 حط وزنك المستهدف من الإعدادات > الأهداف، وأنا أقولك كم يوم باقي لك."
    if has(q, ["سلام", "هلا", "مرحبا", "هاي", "hi", "hello"]): return f"هلا والله {name} 👋 نورت YOMAK!\nاسألني: (قيم حالتي) أو (وش اكل اليوم) أو (جدولي) أو (ابي انحف) أو (حفزني) أو (كم باقي لي)"
    if has(q, ["كم باقي", "متى اوصل", "متى بوصل", "كم يوم", "كم اسبوع"]):
        if forecast: return f"حسابك يا {name} ⏳\n\n• وزنك الحين {w} كجم\n• هدفك {tw} كجم\n• {forecast['msg']}\n\nإذا التزمت كل يوم، بتوصل قبل التاريخ هذا. لا تكسر السلسلة! 🔥"
        return f"حط هدفك أول يا {name} من ⚙️ الإعدادات > الأهداف > الوزن المستهدف، وأنا أحسب لك باليوم والتاريخ بالضبط."
    if has(q, ["جدولي", "ايام التمرين", "ايام الراحه", "اجازه", "راحه"]):
        sched = u.get("schedule") or {}; work = [d for d in DAY_ORDER if sched.get(d) == "workout"]; rest = [d for d in DAY_ORDER if sched.get(d) == "rest"]
        return f"جدولك الأسبوعي يا {name} 📅\n\n🏋️ أيام التمرين ({len(work)}): {'، '.join(work) or 'لا يوجد'}\n😴 أيام الراحة ({len(rest)}): {'، '.join(rest) or 'لا يوجد'}\n\nاليوم {DAY_AR}: {'تمرين 💪' if c['day_type'] == 'workout' else 'راحة، وقت الاستشفاء 😴'}\n\nتمارينك مخصصة لهدفك: {goal} - {GOAL_MODS.get(goal, {}).get('reps_note','')}{forecast_txt}\n\nتقدر تعدل الجدول من ⚙️ الإعدادات > الجدول."
    if has(q, ["التزام", "ستريك", "متتاليه", "سلسله"]): return f"التزامك 🔥\n\n• سلسلتك الحالية: {c['streak']} يوم\n• أفضل سلسلة: {c['best']} يوم\n\nالسر إنك ما تكسر السلسلة، حتى لو يوم خفيف 💪{forecast_txt}"
    if has(q, ["زيد", "زياده", "اسمن", "سمن", "نحيف", "ضعيف"]): return f"خطة الزيادة يا {name} 👑\n\n• وزنك {w} كجم والمثالي {imin}-{imax}\n• سعراتك {cal}\n• بروتينك {protein}غ يوميا\n\n1. كل 5 وجبات ولا تترك وجبة\n2. قبل النوم: زبادي + موز + زبدة فول سوداني\n3. ركز على القرفصاء والضغط والجسر - تكرار أقل وتركيز أعلى\n4. اشرب {water_need} لتر ماء\n\nوجبة سحرية: رز + دجاج 200غ + بطاطس + عصير مانجو = 850 سعرة 🔥{forecast_txt}"
    if has(q, ["انحف", "نقص", "احرق", "دهون", "كرش", "دايت", "رجيم"]):
        tw2 = cfg.get("target_weight", 0) or imax; left = round(w - tw2, 1); weeks = max(1, round(left/0.5)) if left > 0 else 0
        return f"يلا ننحف يا بطل {name} 🔥\n\n• وزنك {w} كجم، هدفك {tw2}\n• باقي {max(left, 0)} كجم\n• لو نزلت 0.5 كجم بالأسبوع توصل خلال {weeks} أسبوع\n• سعراتك {cal}\n\n1. كوبين ماء قبل كل وجبة\n2. نام 8 ساعات\n3. امش 15 دقيقة بعد الغداء\n\nتمارينك اليوم فيها حرق عالي وبيربي وقفز عشان تحرق أسرع.\n\nممنوع: غازيات وعصيرات معلبة وأكل بعد 10{forecast_txt}"
    if has(q, ["رخيص", "فلوس", "ميزانيه"]): return "بروتين رخيص 💪:\n• بيض: 3 بيضات = 18غ\n• عدس وفول: صحن = 15غ\n• تونة: علبة = 25غ\n• زبادي: كوب = 12غ\n\nتجمعها بيوم وتوصل 80غ بـ 15 ريال بس!"
    if has(q, ["بروتين", "اكل", "وجب", "فطور", "غداء", "عشاء", "سعرات", "جوع"]):
        left = c["cal"] - c["eaten"]; meals_txt = "\n".join(f"{t}: {d}" for t, d, _ in get_meals(goal, False))
        return f"جدولك اليوم يا {name} 🍽️\n\nهدفك {goal} | سعراتك {cal} | أكلت {c['eaten']} | باقي {left} | بروتينك {protein}غ\n\n{meals_txt}\n\nإذا حسيت بجوع اشرب ماء أول، كثير مرات يكون عطش!{forecast_txt}"
    if has(q, ["تمرين", "رياضه", "عضل", "بطن", "صدر", "رجل", "نصيحه"]): return f"تمارين اليوم {DAY_AR} 🏋️\n\nعندك {c['total']} تمارين، خلصت {c['done']}\n\nتمارينك مخصصة لهدفك {goal}: {GOAL_MODS.get(goal, {}).get('reps_note','')}\n• سوّ كل تمرين ببطء، 3 ثواني نزول\n• راحة {cfg.get('rest_seconds', 45)} ثانية بين المجموعات\n• موزة قبل التمرين بساعة\n• بعد التمرين بروتين خلال ساعة\n\nالترتيب: احماء 2 دقيقة > تمارين كبيرة > بطن آخر شي > تمدد 5 دقائق{forecast_txt}"
    if has(q, ["وزن", "bmi", "كتله", "مثالي"]):
        st_txt = "- طبيعي ✅" if 18.5 <= bmi <= 24.9 else "- يحتاج شغل 🔥"
        return f"تحليل وزنك ⚖️\n\n• وزنك {w} كجم | طولك {h} سم\n• BMI {bmi} {st_txt}\n• المثالي {imin}-{imax} كجم\n• تغيرك {diff} كجم من البداية\n\nوزّن نفسك الصباح بعد الحمام وقبل الأكل.{forecast_txt}"
    if has(q, ["نوم", "نعس", "تعب", "ارق", "ماء", "موي", "عطش", "خطوات", "مشي"]): return f"نوم وماء وحركة 😴💧\n\nماء: شربت {c['water']} من {cfg.get('water_goal', 8)} (تحتاج حوالي {water_need} لتر)\nنوم: {c['sleep']} ساعات (هدفك {cfg.get('sleep_goal', 8)})\nخطوات: {c['steps']} من {cfg.get('steps_goal', 8000)}\n\n• لا قهوة بعد العصر\n• لا جوال قبل النوم بنص ساعة\n• حليب دافئ + موزة قبل النوم{forecast_txt}"
    if has(q, ["تحفيز", "حفز", "كسل", "ملل", "طفشت", "استسلم", "صعب"]): return f"{name} اسمعني ❤️\n\nكل الأبطال بدوا من الصفر زيك. الفرق إنهم ما وقفوا.\n\nتحدي اليوم: سوّ تمرين واحد بس. إذا سويته بتكمل الباقي لحالك لأن الحماس يجي بعد البداية.\n\nأنا معك، يلا نبدأ؟ 💪{forecast_txt}"
    if has(q, ["تقييم", "قيم", "حالتي", "تحليل", "تقرير", "وضعي"]): return f"تقييم Yome AI لك يا {name} 📊\n\n• الوزن {w} كجم | BMI {bmi} | المثالي {imin}-{imax}\n• سعراتك {cal} (أكلت {c['eaten']}) | بروتينك {protein}غ\n• تمارين {c['done']}/{c['total']} | ماء {c['water']}/{cfg.get('water_goal', 8)} | نوم {c['sleep']} س\n• التزامك {c['streak']} يوم متتالي 🔥\n• هدفك {goal} - تمارينك مخصصة له\n{forecast_txt}\n\nاستمر كذا وبتوصل قبل ما تتوقع 👑"
    return f"فهمت عليك يا {name} ✨\n\nوزنك {w} كجم، هدفك {goal}، سعراتك {cal}\n• ماء {c['water']}/{cfg.get('water_goal', 8)}\n• تمارين {DAY_AR} ({c['done']}/{c['total']})\n• بروتينك {protein}غ\n\nجرب: (قيم حالتي) (جدولي) (ابي انحف) (وش اكل اليوم) (كم باقي لي) (حفزني){forecast_txt}"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap');
* {font-family:'Cairo',sans-serif !important;}
.stApp, .main, [data-testid="stAppViewContainer"] {direction:rtl; text-align:right; background:radial-gradient(circle at 85% 10%, #241942 0%, #0D0E17 48%, #07080D 100%); color:#F8FAFC;}
#MainMenu, footer, header {visibility:hidden;}
.block-container {padding-top:1.2rem !important; padding-bottom:3rem !important; max-width:1050px !important;}
h1,h2,h3,h4,.stMarkdown p,.stMarkdown li,[data-testid="stWidgetLabel"] p,[data-testid="stCaptionContainer"] {color:#F1F5F9 !important;}
.hero {background:linear-gradient(135deg,#4F46E5 0%,#9333EA 50%,#EC4899 100%); padding:32px; border-radius:28px; text-align:center; color:white; margin-bottom:20px; border:1px solid rgba(255,255,255,0.2);}
.hero h1 {font-size:3rem !important; font-weight:900 !important; margin:0 !important; letter-spacing:3px; color:white !important;}
.hero p {color:white !important;}
.hero-badge {display:inline-block; background:rgba(10,10,20,0.35); padding:7px 18px; border-radius:50px; font-weight:700;}
.lux-header {background:linear-gradient(145deg, rgba(255,255,255,0.07), rgba(255,255,255,0.02)); border:1px solid rgba(255,255,255,0.12); border-radius:24px; padding:16px 22px; margin-bottom:16px; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px;}
.brand-logo {font-size:1.7rem; font-weight:900; background:linear-gradient(90deg,#C084FC,#F472B6,#FBBF24); -webkit-background-clip:text; -webkit-text-fill-color:transparent;}
.glass {background:rgba(255,255,255,0.045); border:1px solid rgba(255,255,255,0.1); border-radius:22px; padding:20px; margin-bottom:14px;}
.section-title {font-size:1.15rem; font-weight:900; margin-bottom:10px; color:#F8FAFC;}
.muted {color:#94A3B8; font-size:0.88rem;}
.stats-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:12px; margin-bottom:18px;}
.stat-card {background:linear-gradient(160deg, rgba(255,255,255,0.07), rgba(255,255,255,0.02)); border:1px solid rgba(255,255,255,0.1); border-radius:20px; padding:15px 12px; text-align:center;}
.stat-title {font-size:0.85rem; color:#94A3B8; margin-bottom:4px; font-weight:600;}
.stat-val {font-size:1.35rem; font-weight:900; color:#FBBF24;}
.bar-wrap {background:rgba(255,255,255,0.08); border-radius:50px; height:12px; overflow:hidden; margin:6px 0 10px;}
.bar-fill {height:100%; border-radius:50px;}
.week-strip {display:grid; grid-template-columns:repeat(7,1fr); gap:6px; margin-top:8px;}
.chip {border-radius:14px; padding:8px 2px; text-align:center; font-size:0.8rem; font-weight:700; border:1px solid rgba(255,255,255,0.1); background:rgba(255,255,255,0.04);}
.chip-work {background:rgba(139,92,246,0.22); border-color:rgba(167,139,250,0.5);}
.chip-rest {background:rgba(52,211,153,0.14); border-color:rgba(52,211,153,0.4);}
.chip-today {outline:2px solid #FBBF24;}
.tag {display:inline-block; padding:4px 14px; border-radius:50px; font-weight:800; font-size:0.85rem;}
.tag-work {background:rgba(139,92,246,0.3); color:#DDD6FE;}
.tag-rest {background:rgba(52,211,153,0.25); color:#A7F3D0;}
.meal {background:linear-gradient(135deg, rgba(255,255,255,0.07), rgba(255,255,255,0.03)); border-radius:18px; padding:14px 18px; margin-bottom:6px; border-right:5px solid #A855F7; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;}
.meal-eaten {border-right-color:#34D399; opacity:0.75;}
.meal-cal {background:rgba(251,191,36,0.16); color:#FCD34D; padding:6px 14px; border-radius:12px; font-weight:800;}
.ex-card {background:rgba(255,255,255,0.05); border:1px solid rgba(255,255,255,0.1); border-radius:20px; padding:14px; margin-bottom:12px;}
.ex-visual {background:linear-gradient(135deg,#4F46E5,#9333EA,#EC4899); border-radius:16px; padding:22px 10px; text-align:center; margin:10px 0;}
.ex-visual .big {font-size:3.2rem; line-height:1;}
.ex-visual .hint {color:white; font-weight:800; margin-top:6px; font-size:0.95rem;}
.yome-banner {background:linear-gradient(135deg, rgba(79,70,229,0.28), rgba(236,72,153,0.22)); border:1px solid rgba(192,132,252,0.45); border-radius:22px; padding:18px 22px; margin-bottom:16px; display:flex; align-items:center; gap:15px;}
.yome-avatar {font-size:2.5rem; background:linear-gradient(135deg,#7C3AED,#EC4899); width:60px; height:60px; border-radius:18px; display:flex; align-items:center; justify-content:center; flex-shrink:0;}
.chat-user {background:rgba(124,58,237,0.25); border:1px solid rgba(124,58,237,0.4); border-radius:18px 18px 4px 18px; padding:12px 16px; margin-bottom:10px;}
.chat-ai {background:rgba(255,255,255,0.06); border:1px solid rgba(255,255,255,0.14); border-radius:18px 18px 18px 4px; padding:14px 18px; margin-bottom:14px; line-height:1.8;}
.badge-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:12px; margin-top:12px;}
.badge-card {border-radius:20px; padding:16px; text-align:center;}
.badge-unlocked {background:linear-gradient(145deg, rgba(139,92,246,0.25), rgba(236,72,153,0.16)); border:1.5px solid #A78BFA;}
.badge-locked {background:rgba(255,255,255,0.025); border:1px dashed rgba(255,255,255,0.15); opacity:0.6;}
.forecast-box {background:linear-gradient(135deg, rgba(251,191,36,0.18), rgba(236,72,153,0.15)); border:1px solid rgba(251,191,36,0.4); border-radius:20px; padding:16px 18px; margin-bottom:14px;}
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {width:100% !important; background:linear-gradient(90deg,#6D28D9,#DB2777) !important; color:white !important; border:none !important; border-radius:16px !important; padding:10px 18px !important; font-weight:800 !important; min-height:46px !important;}
.stTabs [data-baseweb="tab-list"] {gap:8px; background:rgba(255,255,255,0.04); padding:7px; border-radius:20px; border:1px solid rgba(255,255,255,0.08); overflow-x:auto; flex-wrap:nowrap;}
.stTabs [data-baseweb="tab"] {border-radius:14px !important; padding:10px 16px !important; font-weight:800 !important; color:#CBD5E1 !important; white-space:nowrap !important;}
.stTabs [aria-selected="true"] {background:linear-gradient(90deg,#6D28D9,#DB2777) !important; color:white !important;}
.stTextInput input, .stNumberInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"], .stMultiSelect div[data-baseweb="select"] {background-color:rgba(255,255,255,0.07) !important; color:white !important; border-radius:14px !important; border:1px solid rgba(255,255,255,0.15) !important;}
.stTextInput input, .stNumberInput input {min-height:46px !important;}
@media print { .stTabs, header, footer, .stButton, button {display:none !important;} }
@media (max-width:640px) {.hero h1 {font-size:2.2rem !important;} .chip {font-size:0.68rem;}}
</style>
""", unsafe_allow_html=True)

for k, v in [("user", None), ("udata", None), ("show_reg", False), ("water", 0), ("done", set()), ("meals", set()), ("extra_food", []), ("loaded_day", None), ("yome_chat", []), ("alt_meal_mode", False), ("lang", "ar")]:
    if k not in st.session_state: st.session_state[k] = v
def logout():
    lang_now = get_lang()
    st.session_state.user=None; st.session_state.udata=None; st.session_state.loaded_day=None; st.session_state.yome_chat=[]
    st.session_state["lang"] = lang_now

cur_lang_top = get_lang()
lt1, lt2 = st.columns(2)
with lt1:
    if st.button("🇸🇦 عربي", key="lang_top_ar", disabled=(cur_lang_top == "ar"), **BTN):
        set_lang("ar"); st.rerun()
with lt2:
    if st.button("🇺🇸 English", key="lang_top_en", disabled=(cur_lang_top == "en"), **BTN):
        set_lang("en"); st.rerun()

if st.session_state.user is None:
    lang_now = get_lang()
    hero_sub = "تطبيقك الذكي للرياضة • التغذية • العادات • Yome AI" if lang_now == "ar" else "Your Smart App for Fitness • Nutrition • Habits • Yome AI"
    st.markdown(f"""<div class="hero"><h1>YOMAK</h1><p>{hero_sub}</p><div class="hero-badge">📅 {DAY_AR} • {DATE_STR}</div><div style="margin-top:12px; font-weight:800;">{T('free')}</div></div>""", unsafe_allow_html=True)
    t1,t2=st.columns(2)
    with t1:
        if st.button(T("login"), key="go_login", **BTN): st.session_state.show_reg=False
    with t2:
        if st.button(T("new_acc"), key="go_reg", **BTN): st.session_state.show_reg=True
    if not st.session_state.show_reg:
        st.markdown(f"<div class='glass' style='text-align:center;'><h3>{T('back')}</h3><p class='muted'>{'اسم المستخدم ما يفرق كابتل ولا سمول - faris = FARIS' if lang_now=='ar' else 'Username is case-insensitive - faris = FARIS'}</p></div>", unsafe_allow_html=True)
        lu=st.text_input(T("username"), key="login_u"); lp=st.text_input(T("password"), type="password", key="login_p")
        if st.button(T("enter"), key="do_login", **BTN):
            u_input=norm_user(lu); found=get_user(u_input)
            if not lu.strip() or not lp: st.warning("⚠️ اكتب اسم المستخدم وكلمة السر / Enter username & password")
            elif not found: st.error(f"⚠️ {'ما لقيت حساب باسم' if lang_now=='ar' else 'No account found for'} '{u_input}'")
            elif not check_pw(lp, found): st.error("⚠️ كلمة السر غلط / Wrong password")
            else:
                fixed = ensure_user(found)
                if "lang" not in (fixed.get("settings") or {}):
                    fixed["settings"]["lang"] = st.session_state.get("lang", "ar")
                    put_user(u_input, fixed)
                st.session_state.udata=fixed; st.session_state.user=u_input; st.session_state.loaded_day=None; st.session_state.yome_chat=[]; st.success("تم الدخول ✅ / Logged in ✅"); st.rerun()
    else:
        st.markdown(f"<div class='glass' style='text-align:center;'><h3>{T('new_title')}</h3><p class='muted'>{'مجاني بالكامل - كل الميزات لك' if lang_now=='ar' else 'Fully free - All features for you'}</p></div>", unsafe_allow_html=True)
        c1,c2=st.columns(2)
        with c1: r_name=st.text_input(T("name"), key="r_name"); r_user=st.text_input(T("username"), key="r_user"); r_pw=st.text_input(T("password"), type="password", key="r_pw"); r_age=st.number_input(T("age"),5,80,18,key="r_age")
        with c2: r_gender=st.selectbox(T("gender"),["ذكر","أنثى"] if lang_now=="ar" else ["Male","Female"],key="r_gender"); r_h=st.number_input(T("height"),100,220,165,key="r_h"); r_w=st.number_input(T("weight_input"),20.0,180.0,60.0,step=0.5,key="r_w"); r_goal=st.selectbox(T("goal"),list(MEALS.keys()),key="r_goal")
        if st.button(T("start"), key="do_reg", **BTN):
            key=norm_user(r_user)
            if not r_user or not r_pw or not r_name: st.warning("⚠️ عبّي كل الخانات / Fill all fields")
            elif not re.fullmatch(r"[A-Za-z0-9_.]+", key): st.error("⚠️ اسم المستخدم إنجليزي بس / Username English only")
            elif len(r_pw)<4: st.error("⚠️ كلمة السر 4 أحرف على الأقل / Password min 4 chars")
            elif get_user(key) is not None: st.error("⚠️ اسم المستخدم مسجل مسبقاً / Username already taken")
            else:
                salt,digest=hash_pw(r_pw)
                new_user=ensure_user({"name":r_name.strip(),"salt":salt,"hash":digest,"age":int(r_age),"gender":r_gender,"height":int(r_h),"weight":float(r_w),"goal":r_goal,"created":TODAY_ISO,"weights":[{"date":TODAY_ISO,"w":float(r_w)}],"workouts":[],"daily":[]})
                new_user["settings"]["lang"] = st.session_state.get("lang", "ar")
                put_user(key,new_user); st.session_state.udata=new_user; st.session_state.user=key; st.session_state.loaded_day=None; st.session_state.yome_chat=[]; st.rerun()
    st.stop()

if st.session_state.udata is None:
    _fresh=get_user(st.session_state.user)
    if not _fresh: logout(); st.rerun()
    st.session_state.udata=ensure_user(_fresh)
user=st.session_state.udata
if not isinstance(user, dict): user={}
user=ensure_user(user); st.session_state.udata=user
uname=st.session_state.user; cfg=user["settings"]
if cfg.get("lang") in ["ar","en"]: st.session_state["lang"] = cfg["lang"]
tag=f"{uname}_{TODAY_ISO}"
if st.session_state.loaded_day!=tag:
    rec0=(user.get("daily") or {}).get(TODAY_ISO, {}) or {}
    if not isinstance(rec0, dict): rec0={}
    st.session_state.water=int(rec0.get("water",0) or 0); st.session_state.done=set(rec0.get("done",[]) or []); st.session_state.meals=set(rec0.get("meals",[]) or []); st.session_state.extra_food=list(rec0.get("extra_food",[]) or [])
    st.session_state["sleep_in"]=int(rec0.get("sleep",0) or 0); st.session_state["steps_in"]=int(rec0.get("steps",0) or 0); st.session_state["mood_in"]=rec0.get("mood","—") if rec0.get("mood","—") in MOODS else "—"; st.session_state["note_in"]=rec0.get("note","") or ""; st.session_state.loaded_day=tag
def live_rec(): return {"water":st.session_state.water,"sleep":st.session_state.get("sleep_in",0),"steps":st.session_state.get("steps_in",0),"mood":st.session_state.get("mood_in","—"),"note":st.session_state.get("note_in",""),"done":sorted(st.session_state.done),"meals":sorted(st.session_state.meals),"extra_food":list(st.session_state.extra_food)}
def save_day():
    u=st.session_state.udata
    if not isinstance(u, dict): return
    if not isinstance(u.get("daily"), dict): u["daily"]={}
    rec=live_rec(); u["daily"][TODAY_ISO]=rec; ex=[w for w in (u.get("workouts") or []) if isinstance(w, dict) and w.get("date")!=TODAY_ISO]
    if rec["done"]: ex.append({"date":TODAY_ISO,"day":DAY_AR,"count":len(rec["done"])})
    u["workouts"]=ex; put_user(st.session_state.user,u)
def toggle_ex(i):
    s=st.session_state.done; s.discard(i) if i in s else s.add(i); save_day()
def mark_all(n): st.session_state.done=set(range(n)); save_day()
def clear_ex(): st.session_state.done=set(); save_day()
def toggle_meal(i):
    s=st.session_state.meals; s.discard(i) if i in s else s.add(i); save_day()
def add_water(n): st.session_state.water=max(0,min(20,st.session_state.water+n)); save_day()
def add_extra_food():
    n=st.session_state.get("food_name","").strip(); c=int(st.session_state.get("food_cal",0) or 0)
    if n and c>0: st.session_state.extra_food.append({"name":n,"cal":c}); st.session_state["food_name"]=""; st.session_state["food_cal"]=0; save_day()
def del_extra_food(i):
    if 0<=i<len(st.session_state.extra_food): st.session_state.extra_food.pop(i); save_day()
def toggle_alt(): st.session_state.alt_meal_mode=not st.session_state.alt_meal_mode
def set_preset(days): st.session_state["sch_workdays"]=list(days)
def auto_water_goal(): st.session_state["set_water"]=int(max(4,min(20,round(float(user.get("weight",60) or 60)*33/250))))
name,age,height,weight,goal=user.get("name","بطل"),user.get("age",18),user.get("height",165),float(user.get("weight",60) or 60),user.get("goal","ثبات ⚖️")
ideal_min,ideal_max=calc_ideal(height); bmi=calc_bmi(weight,height); cal=calc_cal(user); protein_g=round(weight*1.8); fat_g=round(cal*0.25/9); carb_g=max(round((cal-protein_g*4-fat_g*9)/4),0)
day_type=(user.get("schedule") or {}).get(DAY_AR,"workout"); todays_plan=plan_for(user,DAY_AR); current_meals=get_meals(goal,st.session_state.alt_meal_mode)
eaten=(sum(parse_cal(current_meals[i][2]) for i in st.session_state.meals if i<len(current_meals))+sum(int(x.get("cal",0) or 0) for x in st.session_state.extra_food if isinstance(x, dict)))
live=live_rec(); today_score=day_score(user,live,DAY_AR); streak,best_streak=calc_streaks(user); tw=float(cfg.get("target_weight",0) or 0); start_w=float((user.get("weights") or [{"w":weight}])[0].get("w",weight) or weight)
forecast = days_to_target(weight, tw, goal, user.get("weights") or [])
if tw>0: target_reached=(weight<=tw) if "نقصان" in goal else (weight>=tw) if "زيادة" in goal else abs(weight-tw)<=0.5
else: target_reached=False
all_meals_done=len(st.session_state.meals)>=len(current_meals) and len(current_meals)>0
badges_list,total_points,user_level,next_level=evaluate_achievements(user,live,streak,all_meals_done,target_reached); unlocked_count=sum(1 for b in badges_list if b["unlocked"])
st.markdown(f"""<div class="lux-header"><div><span class="brand-logo">✨ YOMAK</span><span style="margin-right:12px; color:#94A3B8;">📅 {DAY_AR} • {DATE_STR}</span></div><div style="font-weight:700;">👋 {T('welcome')} <span style="color:#FBBF24;">{esc(name)}</span> | 🎯 {esc(goal)} | 🏅 {user_level} | 🔥 {streak} {'يوم' if get_lang()=='ar' else 'days'}</div></div>""", unsafe_allow_html=True)

def render_home():
    type_html=("<span class='tag tag-work'>🏋️ يوم تمرين</span>" if day_type=="workout" else "<span class='tag tag-rest'>😴 يوم راحة</span>") if get_lang()=="ar" else ("<span class='tag tag-work'>🏋️ Workout Day</span>" if day_type=="workout" else "<span class='tag tag-rest'>😴 Rest Day</span>")
    if forecast:
        if forecast.get("done"):
            st.markdown(f"<div class='forecast-box'><div style='font-weight:900; font-size:1.1rem;'>👑 وصلت هدفك! {weight} كجم = {tw} كجم</div><div class='muted'>حط هدف جديد من الإعدادات عشان نكمل</div></div>", unsafe_allow_html=True)
        else:
            pct_done = max(0, min(100, int((1 - forecast["left"] / max(abs(tw-start_w), 0.1)) * 100))) if tw != start_w else 0
            st.markdown(f"<div class='forecast-box'><div style='font-weight:900; font-size:1.1rem;'>⏳ كم باقي لك توصل {tw} كجم؟</div><div style='margin:6px 0;'>{esc(forecast['msg'])}</div>{bar(pct_done,'linear-gradient(90deg,#FBBF24,#EC4899)')}<div class='muted'>تقدمك: {pct_done}% • بديت من {start_w} كجم • الحين {weight} كجم • هدفك {tw} كجم</div></div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='forecast-box'><div style='font-weight:900;'>🎯 حط وزنك المستهدف عشان أقولك كم يوم باقي لك</div><div class='muted'>روح ⚙️ الإعدادات > الأهداف > الوزن المستهدف، مثلاً 65</div></div>", unsafe_allow_html=True)
    st.markdown(f"""<div class="stats-grid"><div class="stat-card"><div class="stat-title">{T('weight')}</div><div class="stat-val">{weight} {'كجم' if get_lang()=='ar' else 'kg'}</div></div><div class="stat-card"><div class="stat-title">{T('cal_goal')}</div><div class="stat-val">{cal}</div></div><div class="stat-card"><div class="stat-title">{T('bmi')}</div><div class="stat-val">{bmi}</div></div><div class="stat-card"><div class="stat-title">{T('points')}</div><div class="stat-val">{total_points}</div></div><div class="stat-card"><div class="stat-title">{T('streak')}</div><div class="stat-val">{streak} {'يوم' if get_lang()=='ar' else 'days'}</div></div><div class="stat-card"><div class="stat-title">{T('water')}</div><div class="stat-val">{st.session_state.water}/{cfg['water_goal']}</div></div></div>""", unsafe_allow_html=True)
    ex_pct=int(len(st.session_state.done)/max(len(todays_plan),1)*100); water_pct=int(st.session_state.water/max(cfg["water_goal"],1)*100); cal_pct=int(eaten/max(cal,1)*100)
    goal_note = GOAL_MODS.get(goal, {}).get("reps_note", "")
    st.markdown(f"""<div class="glass"><div class="section-title">{T('today')}: {DAY_AR} {type_html}</div><div class="muted">⚡ {'إنجازك اليومي' if get_lang()=='ar' else 'Your daily progress'}: {today_score}% — {esc(random.choice(QUOTES))}</div><div class="muted">🎯 تمارينك اليوم مخصصة لهدفك <b>{esc(goal)}</b> — {esc(goal_note)}</div>{bar(today_score)}<div>{'🏋️ التمارين' if day_type=='workout' else '🧘 الاستشفاء'}: {len(st.session_state.done)}/{len(todays_plan)}</div>{bar(ex_pct)}<div>💧 {'الماء' if get_lang()=='ar' else 'Water'}: {st.session_state.water}/{cfg['water_goal']}</div>{bar(water_pct,'#38BDF8')}<div>🍽️ {'السعرات' if get_lang()=='ar' else 'Calories'}: {eaten}/{cal}</div>{bar(cal_pct,'linear-gradient(90deg,#F59E0B,#EF4444)')}</div>""", unsafe_allow_html=True)
    chips=""
    for d in DAY_ORDER:
        w_=(user.get("schedule") or {}).get(d)=="workout"; cls="chip chip-work" if w_ else "chip chip-rest"
        if d==DAY_AR: cls+=" chip-today"
        chips+=f"<div class='{cls}'>{d}<br>{'🏋️' if w_ else '😴'}</div>"
    st.markdown(f"<div class='glass'><div class='section-title'>{T('week_plan')}</div><div class='week-strip'>{chips}</div></div>", unsafe_allow_html=True)
    q1,q2,q3=st.columns(3)
    with q1: st.button(T("water_add"), key="home_w", on_click=add_water, args=(1,), **BTN)
    with q2: st.button(T("water_sub"), key="home_wm", on_click=add_water, args=(-1,), **BTN)
    with q3:
        if st.button(T("save_day"), key="home_save", **BTN): save_day(); st.success("تم الحفظ 💪 / Saved 💪")
    st.markdown(f"### {T('last_7')}")
    df=pd.DataFrame(history_rows(user,7)); ch=alt.Chart(df).mark_bar(cornerRadiusTopLeft=8,cornerRadiusTopRight=8,color="#A855F7").encode(x=alt.X("day:N",sort=None,title=None),y=alt.Y("score:Q",title="الإنجاز %" if get_lang()=="ar" else "Progress %",scale=alt.Scale(domain=[0,100])),tooltip=["date","score","water","ex"]).properties(height=220); show_chart(style_chart(ch))

def rest_timer(sec):
    page="""<div dir="rtl" style="font-family:Cairo,sans-serif;text-align:center;color:#fff;background:linear-gradient(135deg,#4F46E5,#DB2777);border-radius:20px;padding:14px;"><div style="font-weight:800;">⏱️ مؤقت الراحة بين المجموعات</div><div id="t" style="font-size:2.6rem;font-weight:900;">__SEC__</div><div style="display:flex;gap:6px;justify-content:center;flex-wrap:wrap;"><button onclick="go(__SEC__)" style="padding:8px 14px;border:0;border-radius:12px;font-weight:800;cursor:pointer;">▶ ابدأ __SEC__ث</button><button onclick="go(30)" style="padding:8px 14px;border:0;border-radius:12px;font-weight:800;cursor:pointer;">30ث</button><button onclick="go(60)" style="padding:8px 14px;border:0;border-radius:12px;font-weight:800;cursor:pointer;">60ث</button><button onclick="go(90)" style="padding:8px 14px;border:0;border-radius:12px;font-weight:800;cursor:pointer;">90ث</button></div></div><script>var sec=__SEC__, iv=null; function show(){document.getElementById('t').textContent=sec;} function go(s){clearInterval(iv);sec=s;show();iv=setInterval(function(){sec--;show();if(sec<=0){clearInterval(iv);document.getElementById('t').textContent='يلا! 💪';try{navigator.vibrate(400);}catch(e){}}},1000);}</script>""".replace("__SEC__",str(sec))
    components.html(page,height=190)

def render_workouts():
    view=st.selectbox(T("choose_day"),DAY_ORDER,index=DAY_ORDER.index(DAY_AR),key="view_day"); is_today=view==DAY_AR; vtype=(user.get("schedule") or {}).get(view,"workout"); plan=plan_for(user,view)
    badge="<span class='tag tag-work'>🏋️ تمرين</span>" if vtype=="workout" else "<span class='tag tag-rest'>😴 راحة</span>"
    src=(user.get("plan_map") or {}).get(view,"auto"); src_txt=""
    if vtype=="workout":
        real=AUTO_PLAN[view] if src not in PLAN_NAMES else src; src_txt=f" — خطة {real}: {PLAN_LABEL[real]}"
    st.markdown(f"<div class='glass'><div class='section-title'>🏋️ {view} {badge}{src_txt}</div><div class='muted'>🎯 تمارين مخصصة لهدفك: <b>{esc(goal)}</b> — {esc(GOAL_MODS.get(goal, {}).get('reps_note',''))}</div></div>", unsafe_allow_html=True)
    if is_today: st.markdown(bar(len(st.session_state.done)/max(len(plan),1)*100), unsafe_allow_html=True); st.caption(f"{'أنجزت' if get_lang()=='ar' else 'Done'} {len(st.session_state.done)} {'من' if get_lang()=='ar' else 'of'} {len(plan)}")
    for i,(emoji,ex,reps,muscle) in enumerate(plan):
        big, hint = ex_visual(ex)
        st.markdown(f"<div class='ex-card'><div style='font-weight:900; font-size:1.1rem;'>{emoji} {esc(ex)} — ({esc(reps)}) [{esc(muscle)}]</div><div class='ex-visual'><div class='big'>{big}</div><div class='hint'>{esc(hint)} • {esc(reps)}</div></div><div class='muted' style='margin:6px 0;'>💡 {'كيف تسويه' if get_lang()=='ar' else 'How to do it'}: {esc(ex_tip(ex))}</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        if is_today:
            d_=i in st.session_state.done; st.button(f"{'✅ تم' if d_ else '⬜ سوّيته'} — {ex}" if get_lang()=="ar" else f"{'✅ Done' if d_ else '⬜ Do it'} — {ex}", key=f"w{i}", on_click=toggle_ex, args=(i,), **BTN)
        else: st.markdown(f"<div class='meal'><div>{emoji} <b>{esc(ex)}</b></div><div class='meal-cal'>{esc(reps)} • {esc(muscle)}</div></div>", unsafe_allow_html=True)
    if is_today:
        a,b=st.columns(2)
        with a: st.button(T("all_done"), key="all_done", on_click=mark_all, args=(len(plan),), **BTN)
        with b: st.button(T("reset"), key="clr_done", on_click=clear_ex, **BTN)
    st.markdown(f"### {T('rest_timer')}"); rest_timer(int(cfg.get("rest_seconds",45) or 45))
    if user.get("workouts"):
        st.markdown("### 🗂️ آخر جلساتك / Last Sessions"); wdf=pd.DataFrame(user["workouts"][-8:][::-1]); wdf=wdf[["date","day","count"]]; wdf.columns=["التاريخ / Date","اليوم / Day","عدد التمارين / Count"]; show_df(wdf)

def render_nutrition():
    left=cal-eaten
    st.markdown(f"""<div class="stats-grid"><div class="stat-card"><div class="stat-title">{'🎯 الهدف' if get_lang()=='ar' else '🎯 Goal'}</div><div class="stat-val">{cal}</div></div><div class="stat-card"><div class="stat-title">{'🍴 أكلت' if get_lang()=='ar' else '🍴 Eaten'}</div><div class="stat-val">{eaten}</div></div><div class="stat-card"><div class="stat-title">{'✅ متبقي' if left>=0 else '⚠️ زيادة'}</div><div class="stat-val">{abs(left)}</div></div></div>{bar(eaten/max(cal,1)*100,'linear-gradient(90deg,#F59E0B,#EF4444)')}<div class="glass"><div class="section-title">{'🧬 توزيع المغذيات اليومي' if get_lang()=='ar' else '🧬 Daily Macros'}</div><div>🥩 {'بروتين' if get_lang()=='ar' else 'Protein'}: <b style="color:#FBBF24;">{protein_g}غ / g</b> &nbsp;|&nbsp; 🍚 {'كارب' if get_lang()=='ar' else 'Carbs'}: <b style="color:#FBBF24;">{carb_g}غ / g</b> &nbsp;|&nbsp; 🥑 {'دهون' if get_lang()=='ar' else 'Fat'}: <b style="color:#FBBF24;">{fat_g}غ / g</b></div></div>""", unsafe_allow_html=True)
    h1,h2=st.columns([3,1])
    with h1: st.markdown(f"### {T('my_meals')} — {goal}")
    with h2: st.button(T("switch_meals"), key="alt_btn", on_click=toggle_alt, **BTN)
    for idx,(title,desc,calo) in enumerate(current_meals):
        eaten_=idx in st.session_state.meals; cl="meal meal-eaten" if eaten_ else "meal"; ca,cb=st.columns([4,1])
        with ca: st.markdown(f"<div class='{cl}'><div><div style='font-weight:800;color:#FBBF24;'>{title}</div><div>{esc(desc)}</div></div><div class='meal-cal'>🔥 {calo}</div></div>", unsafe_allow_html=True)
        with cb: st.button("↩️ تراجع" if eaten_ else "✅ أكلتها", key=f"meal{idx}", on_click=toggle_meal, args=(idx,), **BTN)
    st.markdown(f"### {T('extra_food')}")
    f1,f2,f3=st.columns([3,2,1])
    with f1: st.text_input("اسم الأكل / Food Name", key="food_name", placeholder="مثال: كبسة، شاورما... / e.g. Kabsa...")
    with f2: st.number_input("السعرات / Calories",0,3000,step=10,key="food_cal")
    with f3: st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True); st.button(T("add"), key="add_food", on_click=add_extra_food, **BTN)
    for i,x in enumerate(st.session_state.extra_food):
        if not isinstance(x, dict): continue
        a,b=st.columns([4,1])
        with a: st.markdown(f"<div class='meal'><div>🍴 {esc(x.get('name',''))}</div><div class='meal-cal'>🔥 {x.get('cal',0)} سعرة / cal</div></div>", unsafe_allow_html=True)
        with b: st.button(T("delete"), key=f"delfood{i}", on_click=del_extra_food, args=(i,), **BTN)

def render_habits():
    wg=cfg.get("water_goal",8); st.markdown(f"### {T('water')}"); w_now=st.session_state.water; glasses="🥤"*min(w_now,wg)+"▫️"*max(wg-w_now,0)+("💦"*(w_now-wg) if w_now>wg else "")
    st.markdown(f"<div class='glass'><div style='font-size:1.4rem;'>{glasses}</div><div><b>{w_now} / {wg}</b> {'كوب' if get_lang()=='ar' else 'cups'}</div>{bar(w_now/max(wg,1)*100,'#38BDF8')}</div>", unsafe_allow_html=True)
    a,b=st.columns(2)
    with a: st.button(T("water_add"), key="hab_w", on_click=add_water, args=(1,), **BTN)
    with b: st.button(T("water_sub"), key="hab_wm", on_click=add_water, args=(-1,), **BTN)
    st.markdown(f"### {T('sleep')}"); st.slider("ساعات نومك / Sleep hours (0 = not recorded)",0,12,key="sleep_in",on_change=save_day)
    st.markdown(f"### {T('steps')}"); st.number_input("عدد خطواتك اليوم / Steps today",0,60000,step=500,key="steps_in",on_change=save_day); st.markdown(bar(st.session_state.steps_in/max(cfg.get("steps_goal",8000),1)*100,'#34D399'), unsafe_allow_html=True); st.caption(f"{'الهدف' if get_lang()=='ar' else 'Goal'}: {cfg.get('steps_goal',8000)} {'خطوة' if get_lang()=='ar' else 'steps'}")
    st.markdown(f"### {T('mood')}"); st.selectbox("كيف مزاجك اليوم؟ / How is your mood?",MOODS,key="mood_in",on_change=save_day); st.text_area("📝 ملاحظة اليوم / Today note",key="note_in",height=90,placeholder="كيف كان تمرينك؟ / How was your workout?...")
    if st.button(T("save_habits"), key="save_habits", **BTN): save_day(); st.success("تم الحفظ 💪 / Saved 💪")

def render_progress():
    t_w,t_m,t_h=st.tabs(["⚖️ الوزن / Weight","📏 القياسات / Measurements","📅 السجل / History"]); weights=sorted(user.get("weights") or [],key=lambda x: x.get("date",""))
    with t_w:
        diff_total=round(weight-start_w,1); st.markdown(f"""<div class="glass"><div>{'الوزن المثالي لطولك' if get_lang()=='ar' else 'Ideal weight for your height'} ({height} {'سم' if get_lang()=='ar' else 'cm'}): <b style="color:#34D399;">{ideal_min} - {ideal_max} {'كجم' if get_lang()=='ar' else 'kg'}</b></div><div>{'البداية' if get_lang()=='ar' else 'Start'}: <b>{start_w}</b> | {'الآن' if get_lang()=='ar' else 'Now'}: <b>{weight}</b> | {'التغير' if get_lang()=='ar' else 'Change'}: <b style="color:#FBBF24;">{diff_total}</b></div></div>""", unsafe_allow_html=True)
        if forecast:
            if forecast.get("done"): st.success("👑 وصلت هدفك! حط هدف جديد.")
            else: st.markdown(f"<div class='forecast-box'><div style='font-weight:900;'>⏳ {esc(forecast['msg'])}</div><div class='muted'>هذا حسب معدلك الحقيقي إذا سجلت وزنك أكثر من مرة، وإلا حسب المعدل الآمن 0.5 كجم بالأسبوع للنقصان و 0.4 للزيادة</div></div>", unsafe_allow_html=True)
        if tw>0 and start_w!=tw:
            pct=(start_w-weight)/(start_w-tw)*100; st.markdown(f"🎯 {'تقدمك نحو الوزن المستهدف' if get_lang()=='ar' else 'Progress to target'} ({tw}): **{max(0,min(100,int(pct)))}%**"); st.markdown(bar(pct,'linear-gradient(90deg,#34D399,#10B981)'), unsafe_allow_html=True)
        new_w=st.number_input("سجّل وزن اليوم (كجم) / Log today weight (kg) ⚖️",20.0,200.0,float(weight),step=0.1,key="new_w")
        if st.button("💾 حفظ وزن اليوم / Save Today Weight", key="save_w", **BTN):
            updated=[x for x in (user.get("weights") or []) if isinstance(x, dict) and x.get("date")!=TODAY_ISO]; updated.append({"date":TODAY_ISO,"w":float(new_w)}); updated.sort(key=lambda x: x.get("date","")); user["weights"]=updated; user["weight"]=updated[-1]["w"]; put_user(uname,user); st.success(f"تم تحديث وزن اليوم إلى {new_w} كجم 🎉"); st.rerun()
        if weights:
            dfw=pd.DataFrame(weights); dfw["date"]=pd.to_datetime(dfw["date"]); line=alt.Chart(dfw).mark_line(point=alt.OverlayMarkDef(color="#FBBF24",size=90),color="#C084FC",strokeWidth=3.5).encode(x=alt.X("date:T",title="التاريخ / Date"),y=alt.Y("w:Q",title="الوزن / Weight",scale=alt.Scale(zero=False)),tooltip=[alt.Tooltip("date:T",title="التاريخ"),alt.Tooltip("w:Q",title="الوزن")]).properties(height=270)
            if tw>0: line=line+alt.Chart(pd.DataFrame({"y":[tw]})).mark_rule(strokeDash=[6,4],color="#34D399").encode(y="y:Q")
            st.markdown("### 📈 منحنى تطور الوزن / Weight Progress"); show_chart(style_chart(line)); rdf=pd.DataFrame(weights[-8:][::-1]); rdf.columns=["التاريخ / Date","الوزن / Weight"]; show_df(rdf)
    with t_m:
        st.markdown("##### سجّل قياساتك بالسنتيمتر / Log measurements in cm"); m1,m2=st.columns(2)
        with m1: m_waist=st.number_input("الخصر / Waist",0.0,200.0,0.0,step=0.5,key="m_waist"); m_chest=st.number_input("الصدر / Chest",0.0,200.0,0.0,step=0.5,key="m_chest")
        with m2: m_arm=st.number_input("الذراع / Arm",0.0,100.0,0.0,step=0.5,key="m_arm"); m_hip=st.number_input("الورك / Hip",0.0,200.0,0.0,step=0.5,key="m_hip")
        if st.button("💾 حفظ القياسات / Save Measurements", key="save_m", **BTN):
            if max(m_waist,m_chest,m_arm,m_hip)<=0: st.warning("أدخل قياس واحد على الأقل / Enter at least one")
            else: user["measurements"]=[x for x in (user.get("measurements") or []) if isinstance(x, dict) and x.get("date")!=TODAY_ISO]; user["measurements"].append({"date":TODAY_ISO,"waist":m_waist,"chest":m_chest,"arm":m_arm,"hip":m_hip}); put_user(uname,user); st.success("تم حفظ القياسات 📏 / Saved 📏"); st.rerun()
        if user.get("measurements"):
            mdf=pd.DataFrame(sorted(user["measurements"],key=lambda x: x.get("date",""))); names={"waist":"الخصر","chest":"الصدر","arm":"الذراع","hip":"الورك"}; long=mdf.melt(id_vars="date",value_vars=list(names.keys()),var_name="part",value_name="cm"); long=long[long["cm"]>0]; long["part"]=long["part"].map(names); long["date"]=pd.to_datetime(long["date"]); mch=alt.Chart(long).mark_line(point=True,strokeWidth=3).encode(x=alt.X("date:T",title="التاريخ"),y=alt.Y("cm:Q",title="سم",scale=alt.Scale(zero=False)),color=alt.Color("part:N",title="القياس"),tooltip=["part","cm"]).properties(height=250); show_chart(style_chart(mch)); show_df(mdf.rename(columns={"date":"التاريخ",**names}).iloc[::-1])
    with t_h:
        n_days=st.selectbox("الفترة / Period",[7,14,30],index=1,format_func=lambda x: f"آخر {x} يوم / Last {x} days",key="hist_n"); rows=history_rows(user,n_days); hdf=pd.DataFrame(rows); active=hdf[hdf["score"]>0]; m1,m2,m3,m4=st.columns(4); m1.metric("متوسط الإنجاز / Avg",f"{int(hdf['score'].mean())}%"); m2.metric("جلسات / Sessions",int((hdf["ex"]>0).sum())); m3.metric("متوسط الماء / Avg Water",round(float(active["water"].mean()),1) if len(active) else 0); m4.metric("أفضل سلسلة / Best",f"{best_streak} يوم / days")
        hch=alt.Chart(hdf).mark_area(line={"color":"#C084FC"},color="rgba(168,85,247,0.3)").encode(x=alt.X("date:N",title=None,sort=None),y=alt.Y("score:Q",scale=alt.Scale(domain=[0,100]),title="الإنجاز % / Progress %"),tooltip=["date","score","water","ex","steps"]).properties(height=220); show_chart(style_chart(hch)); view_df=hdf.rename(columns={"date":"التاريخ","day":"اليوم","score":"الإنجاز %","water":"الماء","ex":"التمارين","steps":"الخطوات","sleep":"النوم"}).iloc[::-1]; show_df(view_df)
        d1,d2=st.columns(2)
        with d1: st.download_button("⬇️ تصدير السجل CSV / Export CSV",view_df.to_csv(index=False).encode("utf-8-sig"),file_name="yomak_history.csv",mime="text/csv",key="dl_csv",**BTN)
        with d2: safe={k:v for k,v in user.items() if k not in ("salt","hash")}; st.download_button("⬇️ نسخة احتياطية JSON / Backup JSON",json.dumps(safe,ensure_ascii=False,indent=2).encode("utf-8"),file_name="yomak_backup.json",mime="application/json",key="dl_json",**BTN)

def _weight_on(date_iso):
    ws=sorted(user.get("weights") or [],key=lambda x: x.get("date","")); val=None
    for w in ws:
        if isinstance(w, dict) and w.get("date","")<=date_iso: val=w.get("w")
    return val if val is not None else (ws[0].get("w",weight) if ws else weight)
def _period_stats(start_d,end_d):
    days=[]; cur=start_d
    while cur<=end_d: days.append(cur); cur+=timedelta(days=1)
    total_ex=0; total_water=0; total_steps=0; total_sleep=0; total_meals=0; active_days=0; total_score=0
    for d in days:
        rec=(user.get("daily") or {}).get(str(d)) or {}
        if not isinstance(rec, dict): rec={}
        if rec: active_days+=1; total_ex+=len(rec.get("done",[]) or []); total_water+=rec.get("water",0) or 0; total_steps+=rec.get("steps",0) or 0; total_sleep+=rec.get("sleep",0) or 0; total_meals+=len(rec.get("meals",[]) or []); total_score+=day_score(user,rec,day_ar_of(d))
    return {"days":days,"active":active_days,"ex":total_ex,"water":total_water,"steps":total_steps,"sleep":total_sleep,"meals":total_meals,"avg_score":round(total_score/max(active_days,1),1) if active_days else 0}
def render_reports():
    st.markdown(f"## {T('reports_title')}")
    st.markdown(f"<div class='glass'><div class='muted'>{'اختر الفترة، شوف تقريرك كامل، واطبعه. كل التقارير حسب هدفك' if get_lang()=='ar' else 'Choose period, view full report, print it. All reports based on your goal'}: <b>{esc(goal)}</b></div></div>", unsafe_allow_html=True)
    period=st.selectbox("📆 اختر الفترة / Choose Period", ["الأسبوع اللي فات ⬅️ / Last Week","الأسبوع الجاي ➡️ / Next Week","الشهر اللي فات ⬅️ / Last Month","الشهر الجاي ➡️ / Next Month","السنة اللي فاتت ⬅️ / Last Year","السنة الجاية ➡️ / Next Year"], key="report_period")
    if "Last Week" in period: start=TODAY_DATE-timedelta(days=13); end=TODAY_DATE-timedelta(days=7); is_past=True; label="الأسبوع اللي فات / Last Week"
    elif "Next Week" in period: start=TODAY_DATE+timedelta(days=1); end=TODAY_DATE+timedelta(days=7); is_past=False; label="الأسبوع الجاي / Next Week"
    elif "Last Month" in period: start=TODAY_DATE-timedelta(days=60); end=TODAY_DATE-timedelta(days=31); is_past=True; label="الشهر اللي فات / Last Month"
    elif "Next Month" in period: start=TODAY_DATE+timedelta(days=1); end=TODAY_DATE+timedelta(days=30); is_past=False; label="الشهر الجاي / Next Month"
    elif "Last Year" in period: start=TODAY_DATE-timedelta(days=730); end=TODAY_DATE-timedelta(days=366); is_past=True; label="السنة اللي فاتت / Last Year"
    else: start=TODAY_DATE+timedelta(days=1); end=TODAY_DATE+timedelta(days=365); is_past=False; label="السنة الجاية / Next Year"
    st.markdown(f"<div class='glass'><b>📅 {'الفترة' if get_lang()=='ar' else 'Period'}:</b> {start} {'إلى' if get_lang()=='ar' else 'to'} {end} | <b>{'الهدف' if get_lang()=='ar' else 'Goal'}:</b> {esc(goal)} | <b>{'السعرات' if get_lang()=='ar' else 'Calories'}:</b> {cal} | <b>{'البروتين' if get_lang()=='ar' else 'Protein'}:</b> {protein_g}g</div>", unsafe_allow_html=True)
    if is_past:
        stats=_period_stats(start,end); w_start=_weight_on(str(start)); w_end=_weight_on(str(end)); diff=round(float(w_end)-float(w_start),1); diff_txt=f"زدت {abs(diff)} كجم 📈 / Gained {abs(diff)} kg 📈" if diff>0 else (f"نقصت {abs(diff)} كجم 🔥 / Lost {abs(diff)} kg 🔥" if diff<0 else "ثابت ⚖️ / Same ⚖️")
        meals_list=get_meals(goal,False); meal_cal=sum(parse_cal(m[2]) for m in meals_list)
        st.markdown(f"""<div class="stats-grid"><div class="stat-card"><div class="stat-title">⚖️ {'وزنك أول الفترة' if get_lang()=='ar' else 'Start Weight'}</div><div class="stat-val">{w_start}</div></div><div class="stat-card"><div class="stat-title">⚖️ {'وزنك آخر الفترة' if get_lang()=='ar' else 'End Weight'}</div><div class="stat-val">{w_end}</div></div><div class="stat-card"><div class="stat-title">📊 {'التغير' if get_lang()=='ar' else 'Change'}</div><div class="stat-val">{diff_txt}</div></div><div class="stat-card"><div class="stat-title">🏋️ {'إجمالي التمارين' if get_lang()=='ar' else 'Total Workouts'}</div><div class="stat-val">{stats['ex']}</div></div><div class="stat-card"><div class="stat-title">💧 {'إجمالي الماء' if get_lang()=='ar' else 'Total Water'}</div><div class="stat-val">{stats['water']}</div></div><div class="stat-card"><div class="stat-title">📊 {'متوسط الإنجاز' if get_lang()=='ar' else 'Avg Progress'}</div><div class="stat-val">{stats['avg_score']}%</div></div></div>""", unsafe_allow_html=True)
        st.markdown(f"### 🍽️ {'الأكل في' if get_lang()=='ar' else 'Food in'} {label}\n- **{'سعراتك اليومية' if get_lang()=='ar' else 'Daily calories'}:** {cal}\n- **{'وجباتك اليومية' if get_lang()=='ar' else 'Daily meals'}:** {meal_cal} ({len(meals_list)} {'وجبات' if get_lang()=='ar' else 'meals'})\n- **{'مجموع الوجبات المسجلة' if get_lang()=='ar' else 'Logged meals'}:** {stats['meals']}\n- **{'متوسط النوم' if get_lang()=='ar' else 'Avg sleep'}:** {round(stats['sleep']/max(stats['active'],1),1)} | **{'متوسط الخطوات' if get_lang()=='ar' else 'Avg steps'}:** {int(stats['steps']/max(stats['active'],1)) if stats['active'] else 0}\n- **{'أيام الالتزام' if get_lang()=='ar' else 'Active days'}:** {stats['active']} {'من' if get_lang()=='ar' else 'of'} {len(stats['days'])}")
        rows=[]
        for d in stats["days"]:
            rec=(user.get("daily") or {}).get(str(d)) or {}
            if not isinstance(rec, dict): rec={}
            rows.append({"التاريخ / Date":str(d),"اليوم / Day":day_ar_of(d),"الإنجاز % / Progress":day_score(user,rec,day_ar_of(d)) if rec else 0,"التمارين / Workouts":len(rec.get("done",[]) or []) if rec else 0,"الماء / Water":rec.get("water",0) or 0 if rec else 0,"الوجبات / Meals":len(rec.get("meals",[]) or []) if rec else 0,"النوم / Sleep":rec.get("sleep",0) or 0 if rec else 0})
        show_df(pd.DataFrame(rows))
        c1,c2=st.columns(2)
        with c1: print_btn("past_"+label)
        with c2: st.download_button("⬇️ تحميل التقرير CSV / Download CSV", pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"), file_name=f"yomak_{label}.csv", mime="text/csv", key="dl_report_past", **BTN)
    else:
        st.markdown(f"### 🎯 {'خطة' if get_lang()=='ar' else 'Plan'} {label} - {'حسب هدفك' if get_lang()=='ar' else 'Based on your goal'}: {esc(goal)}")
        st.markdown(f"**{'هدفك' if get_lang()=='ar' else 'Goal'}:** {esc(goal)} | **{'سعراتك' if get_lang()=='ar' else 'Calories'}:** {cal} | **{'بروتينك' if get_lang()=='ar' else 'Protein'}:** {protein_g}g | **{'ماء' if get_lang()=='ar' else 'Water'}:** {cfg.get('water_goal',8)} | **{'نوم' if get_lang()=='ar' else 'Sleep'}:** {cfg.get('sleep_goal',8)} | **{'خطوات' if get_lang()=='ar' else 'Steps'}:** {cfg.get('steps_goal',8000)}")
        st.markdown(f"#### 🍽️ {'خطة الأكل اليومية' if get_lang()=='ar' else 'Daily Meal Plan'}")
        for t,d_,c_ in get_meals(goal,False): st.markdown(f"<div class='meal'><div><b>{t}</b> - {esc(d_)}</div><div class='meal-cal'>🔥 {c_}</div></div>", unsafe_allow_html=True)
        st.markdown(f"**{'مجموع سعرات الخطة' if get_lang()=='ar' else 'Total plan calories'}:** {sum(parse_cal(m[2]) for m in get_meals(goal,False))}")
        st.markdown(f"#### 🏋️ {'خطة التمارين' if get_lang()=='ar' else 'Workout Plan'}")
        for dname in DAY_ORDER:
            typ=(user.get("schedule") or {}).get(dname,"workout"); plan=plan_for(user,dname)
            st.markdown(f"**{dname}** - {'🏋️ تمرين / Workout' if typ=='workout' else '😴 راحة / Rest'} ({len(plan)})")
            for emoji,ex,reps,muscle in plan: st.markdown(f"- {emoji} {ex} — {reps} [{muscle}]")
        rows=[]; cur=start
        while cur<=end:
            dn=day_ar_of(cur); plan=plan_for(user,dn); rows.append({"التاريخ / Date":str(cur),"اليوم / Day":dn,"النوع / Type":"تمرين / Workout" if (user.get("schedule") or {}).get(dn)=="workout" else "راحة / Rest","عدد التمارين / Count":len(plan),"السعرات / Calories":cal,"الوجبات / Meals":len(get_meals(goal,False))}); cur+=timedelta(days=1)
        show_df(pd.DataFrame(rows))
        c1,c2=st.columns(2)
        with c1: print_btn("future_"+label)
        with c2: st.download_button("⬇️ تحميل الخطة CSV / Download Plan CSV", pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"), file_name=f"yomak_plan_{label}.csv", mime="text/csv", key="dl_report_future", **BTN)
    st.caption("💡 للطباعة: اضغط زر الطباعة، وبعدين من سفاري اختر مشاركة > طباعة / حفظ PDF")

def render_ai():
    st.markdown(f"""<div class="yome-banner"><div class="yome-avatar">🤖</div><div><div style="font-size:1.3rem; font-weight:900;">{T('yome_title')}</div><div style="color:#CBD5E1;">{T('yome_sub')}</div></div></div>""", unsafe_allow_html=True)
    ctx={"user":user,"water":st.session_state.water,"sleep":live["sleep"],"steps":live["steps"],"done":len(st.session_state.done),"total":len(todays_plan),"cal":cal,"bmi":bmi,"ideal_min":ideal_min,"ideal_max":ideal_max,"streak":streak,"best":best_streak,"eaten":eaten,"day_type":day_type}
    quick=None; q1,q2,q3,q4=st.columns(4)
    with q1:
        if st.button(T("evaluate"), key="ai_q1", **BTN): quick="قيم حالتي"
    with q2:
        if st.button(T("what_eat"), key="ai_q2", **BTN): quick="وش اكل اليوم"
    with q3:
        if st.button(T("my_table"), key="ai_q3", **BTN): quick="جدولي"
    with q4:
        if st.button(T("motivate"), key="ai_q4", **BTN): quick="حفزني انا كسلان"
    with st.form("yome_form", clear_on_submit=True):
        col_in,col_btn=st.columns([4,1])
        with col_in: user_q=st.text_input(T("ask"), label_visibility="collapsed", placeholder="مثال: ابي انحف، وش آكل، التزامي، حفزني...")
        with col_btn: submitted=st.form_submit_button(T("send"), **BTN)
    final_q=quick or (user_q if submitted and user_q.strip() else None)
    if final_q: st.session_state.yome_chat.insert(0,{"q":final_q,"a":ask_yome_ai(final_q,ctx)}); st.session_state.yome_chat=st.session_state.yome_chat[:20]
    if not st.session_state.yome_chat:
        welcome=ask_yome_ai("قيم حالتي",ctx); st.markdown(f"<div class='chat-ai'><b>🤖 Yome AI:</b><br><br>{esc(welcome).replace(chr(10),'<br>')}</div>", unsafe_allow_html=True)
    else:
        for item in st.session_state.yome_chat[:6]:
            st.markdown(f"<div class='chat-user'><b>👤 {'أنت' if get_lang()=='ar' else 'You'}:</b> {esc(item['q'])}</div>", unsafe_allow_html=True); st.markdown(f"<div class='chat-ai'><b>🤖 Yome AI:</b><br><br>{esc(item['a']).replace(chr(10),'<br>')}</div>", unsafe_allow_html=True)
        if st.button(T("clear_chat"), key="clr_chat", **BTN): st.session_state.yome_chat=[]; st.rerun()

def render_achievements():
    nxt_txt=""; pct=100
    if next_level:
        base=max(th for th,_ in LEVELS if th<=total_points); pct=(total_points-base)/(next_level[0]-base)*100; nxt_txt=f"{'باقي' if get_lang()=='ar' else 'Remaining'} {next_level[0]-total_points} {'نقطة للمستوى التالي' if get_lang()=='ar' else 'points to next level'}: {next_level[1]}"
    else: nxt_txt="وصلت لأعلى مستوى 👑 / Top Level 👑"
    st.markdown(f"""<div class="glass"><div class="section-title">🏅 {'مستواك' if get_lang()=='ar' else 'Your Level'}: {user_level}</div><div>🏆 {total_points} {'نقطة' if get_lang()=='ar' else 'points'} | 🔥 {'سلسلة' if get_lang()=='ar' else 'Streak'} {streak} {'يوم' if get_lang()=='ar' else 'days'} | ⭐ {'أفضل سلسلة' if get_lang()=='ar' else 'Best'} {best_streak} {'يوم' if get_lang()=='ar' else 'days'}</div>{bar(pct)}<div class="muted">{nxt_txt}</div></div>""", unsafe_allow_html=True)
    st.markdown(f"### {T('achievements_title')} ({unlocked_count}/{len(badges_list)})"); cards='<div class="badge-grid">'
    for b in badges_list:
        cls="badge-unlocked" if b["unlocked"] else "badge-locked"; status=f"✅ {'مكتمل' if get_lang()=='ar' else 'Done'} (+{b['points']})" if b["unlocked"] else f"🔒 {b['progress']}"; cards+=f"""<div class="badge-card {cls}"><div style="font-size:2.2rem;">{b['icon']}</div><div style="font-weight:800;">{b['title']}</div><div style="color:#CBD5E1; font-size:0.82rem;">{b['desc']}</div><div style="color:#FBBF24; font-weight:800;">{status}</div></div>"""
    cards+="</div>"; st.markdown(cards, unsafe_allow_html=True)

def render_settings():
    s_prof,s_sched,s_goals,s_custom,s_acc=st.tabs([T("profile"),T("schedule"),T("goals"),T("custom"),T("account")])
    with s_prof:
        st.markdown(f"### {T('lang_title')}")
        lang_choice = st.radio("اختر لغتك / Choose your language", ["🇸🇦 عربي", "🇺🇸 English"], index=0 if get_lang()=="ar" else 1, key="lang_radio", horizontal=True)
        if st.button("💾 حفظ اللغة / Save Language", key="save_lang", **BTN):
            set_lang("ar" if "عربي" in lang_choice else "en"); st.success(T("lang_saved")); st.rerun()
        st.markdown("---")
        p1,p2=st.columns(2)
        with p1: e_name=st.text_input("الاسم / Name",value=name,key="e_name"); e_age=st.number_input("العمر / Age",5,80,int(age),key="e_age"); e_gender=st.selectbox("الجنس / Gender",["ذكر","أنثى"] if get_lang()=="ar" else ["Male","Female"],index=0 if user.get("gender","ذكر")=="ذكر" else 1,key="e_gender")
        with p2: e_h=st.number_input("الطول (سم) / Height (cm)",100,220,int(height),key="e_h"); acts=list(ACTIVITY.keys()); e_act=st.selectbox("مستوى نشاطك اليومي / Daily Activity",acts,index=acts.index(cfg.get("activity","خفيف 🚶")) if cfg.get("activity") in acts else 1,key="e_act")
        if st.button(T("save_profile"), key="save_prof", **BTN):
            if not e_name.strip(): st.warning("اكتب اسمك / Enter name")
            else: user.update({"name":e_name.strip(),"age":int(e_age),"gender":e_gender,"height":int(e_h)}); cfg["activity"]=e_act; put_user(uname,user); st.success("تم الحفظ ✅ / Saved ✅"); st.rerun()
    with s_sched:
        st.markdown(f"#### 📅 {'اختر أيام التمرين وأيام الراحة' if get_lang()=='ar' else 'Choose Workout & Rest Days'}")
        p1,p2,p3,p4=st.columns(4)
        with p1: st.button("5 أيام / 5 Days", key="pre5", on_click=set_preset, args=(["السبت","الأحد","الاثنين","الأربعاء","الخميس"],), **BTN)
        with p2: st.button("6 أيام / 6 Days", key="pre6", on_click=set_preset, args=(DAY_ORDER[:6],), **BTN)
        with p3: st.button("3 أيام / 3 Days", key="pre3", on_click=set_preset, args=(["السبت","الاثنين","الأربعاء"],), **BTN)
        with p4: st.button("كل الأيام / All Days", key="pre7", on_click=set_preset, args=(DAY_ORDER,), **BTN)
        sel=st.multiselect("🏋️ أيام التمرين / Workout Days",DAY_ORDER,default=[d for d in DAY_ORDER if (user.get("schedule") or {}).get(d)=="workout"],key="sch_workdays"); rest_days=[d for d in DAY_ORDER if d not in sel]; st.markdown(f"😴 **{'أيام الراحة' if get_lang()=='ar' else 'Rest Days'}:** {'، '.join(rest_days) if rest_days else 'لا يوجد / None'}")
        st.markdown(f"##### 🗂️ {'خطة كل يوم تمرين' if get_lang()=='ar' else 'Plan for Each Workout Day'}"); plan_choice={}; opts=["auto"]+PLAN_NAMES
        for d in DAY_ORDER:
            if d in sel:
                cur=(user.get("plan_map") or {}).get(d,"auto"); plan_choice[d]=st.selectbox(f"{d}",opts,index=opts.index(cur) if cur in opts else 0,key=f"plan_{d}",format_func=lambda x: "تلقائي / Auto" if x=="auto" else f"خطة {x} — {PLAN_LABEL[x]}")
        if st.button(T("save_schedule"), key="save_sched", **BTN): user["schedule"]={d:("workout" if d in sel else "rest") for d in DAY_ORDER}; user["plan_map"]={d:v for d,v in plan_choice.items() if v!="auto"}; put_user(uname,user); st.success("تم حفظ الجدول ✅ / Saved ✅"); st.rerun()
    with s_goals:
        goals=list(MEALS.keys()); g1,g2=st.columns(2)
        with g1: e_goal=st.selectbox("هدفك 🎯 / Your Goal",goals,index=goals.index(goal),key="e_goal"); e_tw=st.number_input("الوزن المستهدف (0 = بدون) / Target Weight (0 = none)",0.0,200.0,float(cfg.get("target_weight",0) or 0),step=0.5,key="e_tw"); e_cal=st.number_input("سعرات يدوية (0 = تلقائي) / Manual Calories (0 = auto)",0,6000,int(cfg.get("cal_override",0) or 0),step=50,key="e_cal")
        with g2: e_water=st.number_input("هدف الماء (أكواب) / Water Goal (cups)",4,20,int(cfg.get("water_goal",8)),key="set_water"); e_sleep=st.number_input("هدف النوم (ساعات) / Sleep Goal (hours)",4,12,int(cfg.get("sleep_goal",8)),key="e_sleep"); e_steps=st.number_input("هدف الخطوات / Steps Goal",1000,40000,int(cfg.get("steps_goal",8000)),step=500,key="e_steps"); e_rest=st.number_input("مدة الراحة (ثانية) / Rest (sec)",10,180,int(cfg.get("rest_seconds",45)),step=5,key="e_rest")
        st.button("💧 احسب هدف الماء حسب وزني / Calc Water by Weight", key="auto_w", on_click=auto_water_goal, **BTN); st.caption(f"{'سعراتك التلقائية الحالية' if get_lang()=='ar' else 'Current auto calories'}: {cal}")
        if st.button(T("save_goals"), key="save_goals", **BTN): user["goal"]=e_goal; cfg.update({"target_weight":float(e_tw),"cal_override":int(e_cal),"water_goal":int(e_water),"sleep_goal":int(e_sleep),"steps_goal":int(e_steps),"rest_seconds":int(e_rest)}); put_user(uname,user); st.success("تم حفظ الأهداف ✅ / Saved ✅"); st.rerun()
    with s_custom:
        st.markdown(f"#### ➕ {'أضف تمرينك الخاص ليوم معين' if get_lang()=='ar' else 'Add Your Custom Workout'}"); cday=st.selectbox("اليوم / Day",DAY_ORDER,index=DAY_ORDER.index(DAY_AR),key="cx_day")
        with st.form("custom_ex_form", clear_on_submit=True):
            x1,x2=st.columns([1,3])
            with x1: c_emoji=st.text_input("إيموجي / Emoji",value="💪")
            with x2: c_name=st.text_input("اسم التمرين / Workout Name")
            x3,x4=st.columns(2)
            with x3: c_reps=```python
            with x3: c_reps=st.text_input("التكرار / Reps",value="3 × 12")
            with x4: c_muscle=st.text_input("العضلة / Muscle",value="عام / General")
            add_ok=st.form_submit_button("إضافة التمرين ➕ / Add Workout", **BTN)
        if add_ok:
            if c_name.strip(): user.setdefault("custom_ex",{}).setdefault(cday,[]).append([c_emoji.strip() or "💪",c_name.strip(),c_reps.strip() or "3 × 10",c_muscle.strip() or "عام"]); put_user(uname,user); st.success("تمت الإضافة ✅ / Added ✅"); st.rerun()
            else: st.warning("اكتب اسم التمرين / Enter workout name")
        mine=(user.get("custom_ex") or {}).get(cday,[])
        if mine:
            st.markdown(f"##### {'تمارينك المخصصة ليوم' if get_lang()=='ar' else 'Your custom workouts for'} {cday}")
            for i,x in enumerate(mine):
                a,b=st.columns([4,1])
                with a: st.markdown(f"<div class='meal'><div>{esc(x[0])} <b>{esc(x[1])}</b></div><div class='meal-cal'>{esc(x[2])} • {esc(x[3])}</div></div>", unsafe_allow_html=True)
                with b:
                    if st.button(T("delete"), key=f"cx_del_{cday}_{i}", **BTN): mine.pop(i); user["custom_ex"][cday]=mine; put_user(uname,user); st.rerun()
        else: st.caption("ما أضفت تمارين مخصصة لهذا اليوم. / No custom workouts for this day.")
    with s_acc:
        st.markdown(f"""<div class="glass"><p><b>{'الاسم' if get_lang()=='ar' else 'Name'}:</b> {esc(name)} | <b>{'المستخدم' if get_lang()=='ar' else 'User'}:</b> @{esc(uname)}</p><p><b>{'العمر' if get_lang()=='ar' else 'Age'}:</b> {age} | <b>{'الطول' if get_lang()=='ar' else 'Height'}:</b> {height} | <b>{'الوزن' if get_lang()=='ar' else 'Weight'}:</b> {weight}</p><p><b>{'الحفظ' if get_lang()=='ar' else 'Storage'}:</b> {'🟢 Supabase' if use_db() else '🟡 محلي - فعل Supabase / Local - Enable Supabase'}</p><p><b>{'اللغة' if get_lang()=='ar' else 'Language'}:</b> {'🇸🇦 عربي' if get_lang()=='ar' else '🇺🇸 English'} | <b>{'الخطة' if get_lang()=='ar' else 'Plan'}:</b> ✨ {'مجاني 100%' if get_lang()=='ar' else '100% Free'}</p></div>""", unsafe_allow_html=True)
        st.markdown(f"##### 🔑 {'تغيير كلمة السر' if get_lang()=='ar' else 'Change Password'}"); o_pw=st.text_input("كلمة السر الحالية / Current Password",type="password",key="pw_old"); n_pw=st.text_input("كلمة السر الجديدة / New Password",type="password",key="pw_new")
        if st.button("تغيير كلمة السر / Change Password", key="chg_pw", **BTN):
            if not check_pw(o_pw,user): st.error("كلمة السر الحالية غير صحيحة / Wrong current password")
            elif len(n_pw)<4: st.error("الجديدة 4 أحرف على الأقل / Min 4 chars")
            else: user["salt"],user["hash"]=hash_pw(n_pw); put_user(uname,user); st.success("تم تغيير كلمة السر ✅ / Changed ✅")
        st.markdown("---")
        if st.button(T("logout"), key="logout_btn", **BTN): logout(); st.rerun()
        with st.expander("⚠️ منطقة الخطر — حذف الحساب / Danger - Delete Account"):
            sure=st.checkbox("أنا متأكد وأريد حذف حسابي وكل بياناتي نهائياً / I am sure, delete my account forever",key="del_sure")
            if st.button("🗑️ حذف الحساب نهائياً / Delete Account Forever", key="del_acc", disabled=not sure, **BTN): delete_user(uname); logout(); st.rerun()

tabs = st.tabs([T("home"), T("workouts"), T("nutrition"), T("habits"), T("progress"), T("reports"), T("ai"), T("achievements"), T("settings")])
for tb, fn in zip(tabs, [render_home, render_workouts, render_nutrition, render_habits, render_progress, render_reports, render_ai, render_achievements, render_settings]):
    with tb: fn()
