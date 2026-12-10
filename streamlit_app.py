# تطبيق YOMAK - مجاني 100% بدون اشتراك
import streamlit as st
import json, os, hashlib, random, re, hmac, secrets, time
from datetime import datetime, date
import pandas as pd
import altair as alt

st.set_page_config(page_title="YOMAK", page_icon="✨", layout="wide", initial_sidebar_state="collapsed")

def _secret(name):
    v = os.environ.get(name)
    if v: return v
    try: return st.secrets[name]
    except Exception: return None

def use_db():
    return bool(_secret("SUPABASE_URL") and _secret("SUPABASE_KEY"))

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
        except Exception: return {}
    return {}
def save_users_local(users):
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception: pass
def get_user(username):
    if not username: return None
    username = username.strip().lower()
    if use_db():
        try:
            res = get_db().table("users").select("data").eq("username", username).limit(1).execute()
            data = res.data
            if data:
                if isinstance(data, list) and len(data) > 0: return data[0].get("data")
                if isinstance(data, dict): return data.get("data")
        except Exception: pass
    return load_users().get(username)
def put_user(username, data):
    username = username.strip().lower()
    users = load_users(); users[username] = data; save_users_local(users)
    if use_db():
        try: get_db().table("users").upsert({"username": username, "data": data}).execute()
        except Exception: pass
def hash_pw(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()
    return salt, digest
def check_pw(password, user):
    try:
        _, digest = hash_pw(password, user["salt"])
        return hmac.compare_digest(digest, user["hash"])
    except Exception: return False

DAYS = {"Saturday":"السبت","Sunday":"الأحد","Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الأربعاء","Thursday":"الخميس","Friday":"الجمعة"}
MONTHS = {1:"يناير",2:"فبراير",3:"مارس",4:"أبريل",5:"مايو",6:"يونيو",7:"يوليو",8:"أغسطس",9:"سبتمبر",10:"أكتوبر",11:"نوفمبر",12:"ديسمبر"}
now = datetime.now(); DAY_AR = DAYS[now.strftime("%A")]; DATE_STR = f"{now.strftime('%d')} {MONTHS[now.month]} {now.strftime('%Y')}"; TODAY_ISO = str(date.today())
QUOTES = ["الاستمرارية تصنع الأبطال 🏆","جسمك يستاهل الأفضل 👑","اليوم تتعب، بكرة تفتخر 💪","خطوة صغيرة كل يوم تصنع فرق كبير ✨"]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap');
* {font-family:'Cairo',sans-serif !important;}
.stApp, .main, [data-testid="stAppViewContainer"] {direction:rtl; text-align:right; background:radial-gradient(circle at 85% 10%, #241942 0%, #0D0E17 48%, #07080D 100%); color:#F8FAFC;}
#MainMenu, footer, header {visibility:hidden;}
.block-container {padding-top:1.2rem !important; padding-bottom:3rem !important; max-width:1050px !important;}
.hero {background:linear-gradient(135deg,#4F46E5 0%,#9333EA 50%,#EC4899 100%); padding:32px; border-radius:28px; text-align:center; color:white; margin-bottom:20px; border:1px solid rgba(255,255,255,0.2);}
.hero h1 {font-size:3rem !important; font-weight:900 !important; margin:0 !important; letter-spacing:3px;}
.hero-badge {display:inline-block; background:rgba(10,10,20,0.35); padding:7px 18px; border-radius:50px; font-weight:700;}
.lux-header {background:linear-gradient(145deg, rgba(255,255,255,0.07), rgba(255,255,255,0.02)); border:1px solid rgba(255,255,255,0.12); border-radius:24px; padding:16px 22px; margin-bottom:16px; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px;}
.brand-logo {font-size:1.7rem; font-weight:900; background:linear-gradient(90deg,#C084FC,#F472B6,#FBBF24); -webkit-background-clip:text; -webkit-text-fill-color:transparent;}
.glass {background:rgba(255,255,255,0.045); border:1px solid rgba(255,255,255,0.1); border-radius:22px; padding:20px; margin-bottom:14px;}
.stats-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin-bottom:18px;}
.stat-card {background:linear-gradient(160deg, rgba(255,255,255,0.07), rgba(255,255,255,0.02)); border:1px solid rgba(255,255,255,0.1); border-radius:20px; padding:15px 12px; text-align:center;}
.stat-title {font-size:0.85rem; color:#94A3B8; margin-bottom:4px; font-weight:600;}
.stat-val {font-size:1.4rem; font-weight:900; color:#FBBF24;}
.meal {background:linear-gradient(135deg, rgba(255,255,255,0.07), rgba(255,255,255,0.03)); border-radius:18px; padding:16px 20px; margin-bottom:12px; border-right:5px solid #A855F7; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;}
.meal-cal {background:rgba(251,191,36,0.16); color:#FCD34D; padding:6px 14px; border-radius:12px; font-weight:800;}
.yome-banner {background:linear-gradient(135deg, rgba(79,70,229,0.28), rgba(236,72,153,0.22)); border:1px solid rgba(192,132,252,0.45); border-radius:22px; padding:18px 22px; margin-bottom:16px; display:flex; align-items:center; gap:15px;}
.yome-avatar {font-size:2.5rem; background:linear-gradient(135deg,#7C3AED,#EC4899); width:60px; height:60px; border-radius:18px; display:flex; align-items:center; justify-content:center; flex-shrink:0;}
.chat-user {background:rgba(124,58,237,0.25); border:1px solid rgba(124,58,237,0.4); border-radius:18px 18px 4px 18px; padding:12px 16px; margin-bottom:10px;}
.chat-ai {background:rgba(255,255,255,0.06); border:1px solid rgba(255,255,255,0.14); border-radius:18px 18px 18px 4px; padding:14px 18px; margin-bottom:14px; line-height:1.8;}
.badge-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; margin-top:12px;}
.badge-card {border-radius:20px; padding:16px; text-align:center;}
.badge-unlocked {background:linear-gradient(145deg, rgba(139,92,246,0.25), rgba(236,72,153,0.16)); border:1.5px solid #A78BFA;}
.badge-locked {background:rgba(255,255,255,0.025); border:1px dashed rgba(255,255,255,0.15); opacity:0.6;}
.stButton > button {width:100% !important; background:linear-gradient(90deg,#6D28D9,#DB2777) !important; color:white !important; border:none !important; border-radius:16px !important; padding:12px 18px !important; font-weight:800 !important; min-height:48px !important;}
.stTabs [data-baseweb="tab-list"] {gap:8px; background:rgba(255,255,255,0.04); padding:7px; border-radius:20px; border:1px solid rgba(255,255,255,0.08); overflow-x:auto; flex-wrap:nowrap;}
.stTabs [data-baseweb="tab"] {border-radius:14px !important; padding:10px 16px !important; font-weight:800 !important; color:#CBD5E1 !important; white-space:nowrap !important;}
.stTabs [aria-selected="true"] {background:linear-gradient(90deg,#6D28D9,#DB2777) !important; color:white !important;}
.stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] {background-color:rgba(255,255,255,0.07) !important; color:white !important; border-radius:14px !important; border:1px solid rgba(255,255,255,0.15) !important; min-height:46px !important;}
</style>
""", unsafe_allow_html=True)

WORKOUTS = {
    "السبت":[("🦵","القرفصاء","3 × 12","رجلين"),("💪","ضغط على الركبتين","3 × 10","صدر"),("⏱️","بلانك","3 × 20 ث","بطن"),("🍑","الجسر","3 × 12","مؤخرة"),("🏃","رفع الركبة","3 × 20 ث","لياقة")],
    "الأحد":[("🚶","اندفاع أمامي","3 × 10","رجلين"),("🐶","طائر وكلب","3 × 10","ظهر"),("🙌","تعلق بالبار","3 × 15 ث","قبضة"),("💪","ضغط كامل","3 × 8","صدر"),("⏱️","بلانك جانبي","3 × 15 ث","بطن")],
    "الاثنين":[("🔥","قرفصاء قفز","3 × 10","حرق"),("⚡","بيربي","3 × 8","كامل الجسم"),("🍑","جسر برجل واحدة","3 × 10","مؤخرة"),("⏱️","بلانك لمس كتف","3 × 12","بطن"),("🏃","جري بالمكان","3 × 30 ث","لياقة")],
    "الثلاثاء":[("🦵","قرفصاء","3 × 12","رجلين"),("💪","ضغط","3 × 10","صدر"),("⏱️","بلانك","3 × 25 ث","بطن"),("🍑","جسر","3 × 15","مؤخرة"),("🧘","تمدد","5 دقائق","مرونة")],
    "الأربعاء":[("🚶","اندفاع خلفي","3 × 10","رجلين"),("🦸","سوبرمان","3 × 12","ظهر"),("🙌","تعلق بالبار","3 × 20 ث","قبضة"),("💎","ضغط ماسي","3 × 6","تراي"),("🏃","رفع ركبة عالي","3 × 25 ث","لياقة")],
    "الخميس":[("🦵","قرفصاء + قفز","4 × 10","حرق"),("🔥","بيربي","4 × 10","كامل الجسم"),("⏱️","بلانك متحرك","3 × 15","بطن"),("🍑","جسر + ثبات","3 × 12","مؤخرة"),("🏃","جري بالمكان","4 × 30 ث","لياقة")],
    "الجمعة":[("🧘","تمدد كامل","10 دقائق","استرخاء"),("🧘","يوغا خفيفة","10 دقائق","مرونة"),("🚶","مشي خفيف","15 دقيقة","استشفاء"),("😮‍💨","تنفس عميق","5 دقائق","استرخاء")]
}
MEALS = {
    "زيادة وزن 💪":[("🌅 فطور","بيض 3 + خبز + حليب + موز","550 سعرة"),("🍌 سناك","مكسرات + زبادي + عسل","300 سعرة"),("🍗 غداء","رز + دجاج 200غ + سلطة","750 سعرة"),("🥣 سناك","شوفان + حليب + تمر","350 سعرة"),("🐟 عشاء","تونة + خبز + خضار","500 سعرة")],
    "نقصان وزن 🔥":[("🌅 فطور","شوفان + حليب قليل الدسم","300 سعرة"),("🍎 سناك","تفاحة + خيار","100 سعرة"),("🥗 غداء","صدر دجاج مشوي + سلطة كبيرة","450 سعرة"),("🥛 سناك","زبادي يوناني","150 سعرة"),("🐟 عشاء","سلطة تونة بدون زيت","350 سعرة")],
    "ثبات ⚖️":[("🌅 فطور","بيض 2 + خبز + حليب","400 سعرة"),("🍓 سناك","فاكهة موسمية","150 سعرة"),("🍗 غداء","رز + دجاج + سلطة","600 سعرة"),("🥛 سناك","زبادي","180 سعرة"),("🥦 عشاء","خضار + بروتين","400 سعرة")],
    "لياقة 🏃":[("🌅 فطور","بيض + شوفان + موز","450 سعرة"),("🥜 سناك","موز + زبدة فول سوداني","250 سعرة"),("🍗 غداء","رز بني + دجاج + خضار","650 سعرة"),("🥤 سناك","بروتين شيك","200 سعرة"),("🐟 عشاء","سمك + بطاطا + سلطة","500 سعرة")]
}
ALT_MEALS = [("🍳 بديل فطور","شكشوكة 3 بيضات + خبز بر + لبن","420 سعرة"),("🍗 بديل غداء","شيش طاووق + بطاطس فرن + تبولة","580 سعرة"),("🥗 بديل عشاء","جبن حلوم مشوي + خضار + توست أسمر","360 سعرة")]

def calc_ideal(h):
    m=h/100; return round(m*m*18.5,1), round(m*m*24.9,1)
def calc_bmi(w,h): return round(w/((h/100)**2),1)
def calc_cal(w,h,age,goal):
    bmr=10*w+6.25*h-5*age+5
    if "زيادة" in goal: return int(bmr*1.4+300)
    if "نقصان" in goal: return int(bmr*1.4-300)
    return int(bmr*1.4)

def ask_yome_ai(prompt, user, water, sleep, done_cnt, total_cnt, cal, bmi, ideal_min, ideal_max):
    q = prompt.strip().lower()
    name = user["name"]; w=float(user["weight"]); h=user["height"]; goal=user["goal"]
    weights=user.get("weights",[])
    diff = round(w - weights[0]["w"],1) if len(weights)>1 else 0
    protein = round(w*1.8); water_need = round(w*0.033)
    if any(k in q for k in ["سلام","هلا","اهلا","مرحبا","هاي","hi","hello"]):
        return f"هلا والله {name} 👋 نورت YOMAK! اسألني: (قيم حالتي) او (وش اكل اليوم) او (ابي انحف) او (حفزني)"
    if any(k in q for k in ["زيد","زيادة","اسمن","سمن","نحيف","ضعيف"]):
        return f"خطة الزيادة يا {name} 👑\n\n• وزنك {w} كجم والمثالي {ideal_min}-{ideal_max}\n• سعراتك {cal} + 300\n• بروتينك {protein}غ يوميا\n\n1. كل 5 وجبات لا تترك وجبة\n2. قبل النوم: زبادي + موز + زبدة فول سوداني\n3. ركز على القرفصاء والضغط والجسر\n4. اشرب {water_need} لتر موية\n\nوجبة سحرية: رز + دجاج 200غ + بطاطس + عصير مانجو = 850 سعرة 🔥"
    if any(k in q for k in ["انحف","نقص","احرق","دهون","كرش","دايت","رجيم"]):
        weeks = abs(round((w-ideal_max)/0.5)) if w>ideal_max else 4
        return f"يلا ننحف يا بطل {name} 🔥\n\n• وزنك {w} كجم، المثالي يبدأ من {ideal_min}\n• تحتاج تنزل {round(w-ideal_max,1) if w>ideal_max else 0} كجم\n• لو نزلت 0.5 بالاسبوع توصل خلال {weeks} اسبوع\n• سعراتك {cal}\n\n1. كوبين موية قبل كل وجبة\n2. نام 8 ساعات\n3. امش 15 دقيقة بعد الغداء\n\nممنوع: غازيات وعصيرات معلبة واكل بعد 10"
    if any(k in q for k in ["بروتين","اكل","وجب","فطور","غداء","عشاء","سعرات","جوع"]):
        return f"جدولك اليوم يا {name} 🍽️\n\nهدفك {goal} | سعراتك {cal} | بروتينك {protein}غ | موية {water_need} لتر\n\n🌅 فطور: بيض 3 + شوفان + موز\n🍌 سناك: زبادي يوناني + مكسرات\n🍗 غداء: رز + دجاج 200غ + سلطة\n🥤 سناك: حليب + موز\n🐟 عشاء: تونة + خضار\n\nاذا حسيت بجوع اشرب موية اول، 70% من الجوع عطش!"
    if any(k in q for k in ["رخيص","فلوس","ميزانية"]):
        return "بروتين رخيص 💪:\n• بيض: 3 بيضات = 18غ\n• عدس وفول: صحن = 15غ\n• تونة: علبة = 25غ\n• زبادي: كوب = 12غ\n\nتجمعها بيوم توصل 80غ بـ 15 ريال بس!"
    if any(k in q for k in ["تمرين","رياضة","عضل","حرق","بطن","صدر","رجل","جدول"]):
        return f"تمارين اليوم {DAY_AR} 🏋️\n\nعندك {total_cnt} تمارين، خلصت {done_cnt}\n\n• سوي كل تمرين ببطء 3 ثواني نزول\n• راحة 30 ثانية بس\n• كل موزة قبل التمرين بساعة\n• بعد التمرين بروتين خلال ساعة\n\nالترتيب: احماء 2 دقيقة > تمارين كبيرة > بطن اخر شي > تمدد 5 دقائق"
    if any(k in q for k in ["وزن","bmi","كتلة","مثالي"]):
        return f"تحليل وزنك ⚖️\n\n• وزنك {w} كجم | طولك {h} سم\n• BMI {bmi} {'- طبيعي ✅' if 18.5<=bmi<=24.9 else '- يحتاج شغل 🔥'}\n• المثالي {ideal_min}-{ideal_max} كجم\n• تغيرك {diff} كجم من البداية\n\nاوزن نفسك الصباح بعد الحمام وقبل الاكل."
    if any(k in q for k in ["نوم","نعس","تعب","ارق","موية","ماء","عطش"]):
        return f"نوم وموية 😴💧\n\nموية: شربت {water} من 8. تحتاج {water_need} لتر\nنوم: نمت {sleep} ساعات. المثالي 7-9\n\n• لا قهوة بعد العصر\n• لا جوال قبل النوم بنص ساعة\n• حليب دافئ + موزة قبل النوم"
    if any(k in q for k in ["تحفيز","كسل","ملل","طفشت","استسلم","صعب"]):
        return f"{name} اسمعني ❤️\n\nكل الابطال بدوا من الصفر زيك. الفرق انهم ما وقفوا.\n\nتحدي اليوم: سوي تمرين واحد بس. اذا سويته بتكمل الباقي لحالك لان الحماس يجي بعد البداية.\n\nانا معك يلا نبدأ؟ 💪"
    if any(k in q for k in ["تقييم","حالتي","تحليل","تقرير","وضعي"]):
        return f"تقييم Yome AI لك يا {name} 📊\n\n• الوزن {w} كجم | BMI {bmi} | المثالي {ideal_min}-{ideal_max}\n• سعراتك {cal} | بروتينك {protein}غ\n• تمارين {done_cnt}/{total_cnt} | موية {water}/8 | نوم {sleep} س\n• هدفك {goal}\n\nاستمر كذا وبتوصل قبل ما تتوقع 👑"
    return f"فهمت عليك يا {name} ✨\n\nوزنك {w} كجم، هدفك {goal}، سعراتك {cal}\n• موية {water_need} لتر - شربت {water}\n• تمارين {DAY_AR} ({done_cnt}/{total_cnt})\n• بروتينك {protein}غ\n\nجرب: (قيم حالتي) (ابي انحف) (وش اكل اليوم) (حفزني)"

def evaluate_achievements(user, water_today, sleep_today, done_today_count, total_today_workouts):
    workouts_log=user.get("workouts",[]); weights_log=user.get("weights",[])
    total_days=len(workouts_log); total_ex=sum(w.get("count",0) for w in workouts_log)
    badges=[
        {"icon":"🚀","title":"البداية القوية","desc":"انضممت إلى YOMAK","unlocked":True,"progress":"1/1","points":50},
        {"icon":"💧","title":"بطل الترطيب","desc":"شرب 8 أكواب ماء","unlocked":water_today>=8,"progress":f"{min(water_today,8)}/8","points":100},
        {"icon":"🔥","title":"وحش اليوم","desc":"إتمام جميع تمارين اليوم","unlocked":done_today_count>=total_today_workouts and total_today_workouts>0,"progress":f"{done_today_count}/{total_today_workouts}","points":150},
        {"icon":"🏋️","title":"أول خطوة","desc":"حفظ أول جلسة تمارين","unlocked":total_days>=1,"progress":f"{min(total_days,1)}/1","points":100},
        {"icon":"😴","title":"نوم الأبطال","desc":"8 ساعات نوم أو أكثر","unlocked":sleep_today>=8,"progress":f"{min(sleep_today,8)}/8","points":100},
        {"icon":"⚖️","title":"متابع الوزن","desc":"تحديث وزنك","unlocked":len(weights_log)>=2,"progress":f"{min(len(weights_log),2)}/2","points":120},
        {"icon":"⚡","title":"المثابر","desc":"حفظ 5 أيام تمارين","unlocked":total_days>=5,"progress":f"{min(total_days,5)}/5","points":250},
        {"icon":"👑","title":"أسطورة YOMAK","desc":"إنجاز 25 تمرين","unlocked":total_ex>=25,"progress":f"{min(total_ex,25)}/25","points":400},
    ]
    total_points=sum(b["points"] for b in badges if b["unlocked"])
    level="أسطورة 👑" if total_points>=800 else "بطل محترف 🔥" if total_points>=450 else "مثابر ⚡" if total_points>=200 else "مبتدئ طموح 🌟"
    return badges, total_points, level

defaults=[("user",None),("show_reg",False),("water",0),("sleep",8),("done",set()),("loaded_day",None),("yome_chat",[]),("alt_meal_mode",False)]
for k,v in defaults:
    if k not in st.session_state: st.session_state[k]=v

if st.session_state.user is None:
    st.markdown(f"""<div class="hero"><h1>YOMAK</h1><p>تطبيقك الذكي للرياضة • التغذية • الوزن • Yome AI</p><div class="hero-badge">📅 {DAY_AR} • {DATE_STR}</div><div style="margin-top:12px; font-weight:800;">✨ مجاني 100% - بدون اشتراك</div></div>""", unsafe_allow_html=True)
    t1,t2=st.columns(2)
    with t1:
        if st.button("🔑 تسجيل الدخول", use_container_width=True): st.session_state.show_reg=False
    with t2:
        if st.button("✨ إنشاء حساب جديد", use_container_width=True): st.session_state.show_reg=True
    if not st.session_state.show_reg:
        st.markdown("<div class='glass' style='text-align:center;'><h3>👋 أهلاً بعودتك إلى YOMAK</h3></div>", unsafe_allow_html=True)
        u=st.text_input("👤 اسم المستخدم"); p=st.text_input("🔒 كلمة السر", type="password")
        if st.button("دخول الآن 🚀", use_container_width=True):
            found=get_user(u)
            if found and check_pw(p, found):
                st.session_state.user=u.strip().lower(); st.session_state.loaded_day=None; st.session_state.yome_chat=[]; st.rerun()
            else: st.error("⚠️ اسم المستخدم أو كلمة السر غير صحيحة")
    else:
        st.markdown("<div class='glass' style='text-align:center;'><h3>🌟 حساب جديد في YOMAK</h3><p style='color:#94A3B8;'>مجاني بالكامل - كل الميزات لك</p></div>", unsafe_allow_html=True)
        c1,c2=st.columns(2)
        with c1:
            name=st.text_input("اسمك 🌟"); username=st.text_input("اسم مستخدم انجليزي 👤"); pw=st.text_input("كلمة سر 🔒", type="password"); age=st.number_input("العمر",5,80,18)
        with c2:
            gender=st.selectbox("الجنس",["ذكر 👦","انثى 👧"]); height=st.number_input("الطول (سم) 📏",100,220,165); weight=st.number_input("الوزن (كجم) ⚖️",20.0,180.0,60.0,step=0.5); goal=st.selectbox("هدفك 🎯",list(MEALS.keys()))
        if st.button("ابدأ رحلتي الآن 🎉", use_container_width=True):
            key=username.strip().lower()
            if not username or not pw or not name: st.warning("⚠️ عبي كل الخانات")
            elif not re.fullmatch(r"[A-Za-z0-9_.]+", key): st.error("⚠️ اسم المستخدم انجليزي بس")
            elif len(pw)<4: st.error("⚠️ كلمة السر 4 أحرف على الأقل")
            elif get_user(key) is not None: st.error("⚠️ اسم المستخدم مسجل مسبقا")
            else:
                salt,digest=hash_pw(pw)
                new_user={"name":name.strip(),"salt":salt,"hash":digest,"age":age,"gender":gender,"height":height,"weight":float(weight),"goal":goal,"created":TODAY_ISO,"weights":[{"date":TODAY_ISO,"w":float(weight)}],"workouts":[],"daily":{TODAY_ISO:{"water":0,"sleep":8,"done":[]}}}
                put_user(key,new_user); st.session_state.user=key; st.session_state.loaded_day=None; st.session_state.yome_chat=[]; st.rerun()
    st.stop()

user=get_user(st.session_state.user)
if not user: st.session_state.user=None; st.rerun()
daily_map=user.setdefault("daily",{}); today_record=daily_map.setdefault(TODAY_ISO,{"water":0,"sleep":8,"done":[]})
if st.session_state.loaded_day != f"{st.session_state.user}_{TODAY_ISO}":
    st.session_state.water=today_record.get("water",0); st.session_state.sleep=today_record.get("sleep",8); st.session_state.done=set(today_record.get("done",[])); st.session_state.loaded_day=f"{st.session_state.user}_{TODAY_ISO}"
name,age,height,weight,goal=user["name"],user["age"],user["height"],float(user["weight"]),user["goal"]
ideal_min,ideal_max=calc_ideal(height); bmi=calc_bmi(weight,height); cal=calc_cal(weight,height,age,goal)
todays_workouts=WORKOUTS.get(DAY_AR,WORKOUTS["السبت"])
badges_list,total_points,user_level=evaluate_achievements(user,st.session_state.water,st.session_state.sleep,len(st.session_state.done),len(todays_workouts))
unlocked_count=sum(1 for b in badges_list if b["unlocked"])
st.markdown(f"""<div class="lux-header"><div><span class="brand-logo">✨ YOMAK</span><span style="margin-right:12px; color:#94A3B8;">📅 {DAY_AR} • {DATE_STR}</span></div><div style="font-weight:700;">👋 أهلاً <span style="color:#FBBF24;">{name}</span> | 🎯 {goal} | 🏅 {user_level} | ✨ مجاني</div></div>""", unsafe_allow_html=True)
st.markdown(f"""<div class="stats-grid"><div class="stat-card"><div class="stat-title">⚖️ وزنك اليوم</div><div class="stat-val">{weight} كجم</div></div><div class="stat-card"><div class="stat-title">🔥 السعرات</div><div class="stat-val">{cal} سعرة</div></div><div class="stat-card"><div class="stat-title">📊 BMI</div><div class="stat-val">{bmi}</div></div><div class="stat-card"><div class="stat-title">🏆 نقاطك</div><div class="stat-val">{total_points} نقطة</div></div></div>""", unsafe_allow_html=True)
daily_score=int(((min(st.session_state.water,8)/8)*0.4 + (len(st.session_state.done)/max(len(todays_workouts),1))*0.6)*100)
st.caption(f"⚡ إنجازك اليومي: {daily_score}% | 💬 {random.choice(QUOTES)}"); st.progress(daily_score/100)
tab_ai, tab_today, tab_meals, tab_progress, tab_profile = st.tabs(["🤖 Yome AI","🔥 يومي","🍽️ أكلي","⚖️ الوزن والتقدم","🏆 إنجازاتي وحسابي"])
with tab_ai:
    st.markdown("""<div class="yome-banner"><div class="yome-avatar">🤖</div><div><div style="font-size:1.3rem; font-weight:900;">Yome AI — مدربك الذكي</div><div style="color:#CBD5E1;">مجاني 100% - يفهمك بلهجتك العامية</div></div></div>""", unsafe_allow_html=True)
    q1,q2,q3,q4=st.columns(4); quick=None
    with q1:
        if st.button("📊 قيّم حالتي", use_container_width=True): quick="قيم حالتي"
    with q2:
        if st.button("🍽️ وش اكل اليوم؟", use_container_width=True): quick="وش اكل اليوم"
    with q3:
        if st.button("🏋️ نصيحة تمارين", use_container_width=True): quick="نصيحة تمارين"
    with q4:
        if st.button("💪 حفزني", use_container_width=True): quick="حفزني انا كسلان"
    with st.form("yome_form", clear_on_submit=True):
        col_in,col_btn=st.columns([4,1])
        with col_in: user_q=st.text_input("اكتب سؤالك لـ Yome AI...", label_visibility="collapsed", placeholder="مثال: ابي انحف، وش اكل، انا كسلان حفزني...")
        with col_btn: submitted=st.form_submit_button("إرسال ✨", use_container_width=True)
    final_q=quick or (user_q if submitted and user_q.strip() else None)
    if final_q:
        reply=ask_yome_ai(final_q,user,st.session_state.water,st.session_state.sleep,len(st.session_state.done),len(todays_workouts),cal,bmi,ideal_min,ideal_max)
        st.session_state.yome_chat.insert(0,{"q":final_q,"a":reply})
    if not st.session_state.yome_chat:
        welcome=ask_yome_ai("تقييم",user,st.session_state.water,st.session_state.sleep,len(st.session_state.done),len(todays_workouts),cal,bmi,ideal_min,ideal_max)
        st.markdown(f"<div class='chat-ai'><b>🤖 Yome AI:</b><br><br>{welcome}</div>", unsafe_allow_html=True)
    else:
        for item in st.session_state.yome_chat[:6]:
            st.markdown(f"<div class='chat-user'><b>👤 أنت:</b> {item['q']}</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='chat-ai'><b>🤖 Yome AI:</b><br><br>{item['a']}</div>", unsafe_allow_html=True)
with tab_today:
    col_ex,col_well=st.columns([1.4,1])
    with col_ex:
        st.markdown(f"### 🏋️ تمارين {DAY_AR} ({len(st.session_state.done)}/{len(todays_workouts)})")
        for i,(emoji,ex,reps,muscle) in enumerate(todays_workouts):
            is_done=i in st.session_state.done
            if st.button(f"{'✅' if is_done else '⬜'} {emoji} {ex} — ({reps}) [{muscle}]", key=f"w{i}", use_container_width=True):
                if is_done: st.session_state.done.remove(i)
                else: st.session_state.done.add(i)
                user["daily"][TODAY_ISO]["done"]=list(st.session_state.done); put_user(st.session_state.user,user); st.rerun()
        if st.button("💾 حفظ إنجاز التمارين", use_container_width=True):
            existing=[w for w in user.get("workouts",[]) if w.get("date")!=TODAY_ISO]; existing.append({"date":TODAY_ISO,"day":DAY_AR,"count":len(st.session_state.done)}); user["workouts"]=existing; user["daily"][TODAY_ISO]["done"]=list(st.session_state.done); put_user(st.session_state.user,user); st.success("تم الحفظ 💪")
        if st.button("⏱️ مؤقت راحة (30 ث)", use_container_width=True):
            ph=st.empty()
            for sec in range(30,0,-1): ph.info(f"⏳ استرح... باقي {sec} ثانية"); time.sleep(1)
            ph.success("🔥 انتهت الراحة! ابدأ")
    with col_well:
        st.markdown("### 💧 الماء والنوم")
        st.markdown(f"""<div class="glass" style="text-align:center;"><div style="color:#CBD5E1;">شرب الماء اليوم</div><div style="font-size:2.2rem; font-weight:900; color:#38BDF8;">{st.session_state.water} / 8 🥤</div></div>""", unsafe_allow_html=True)
        cw1,cw2=st.columns(2)
        with cw1:
            if st.button("➕ كوب ماء", use_container_width=True): st.session_state.water=min(12,st.session_state.water+1); user["daily"][TODAY_ISO]["water"]=st.session_state.water; put_user(st.session_state.user,user); st.rerun()
        with cw2:
            if st.button("➖ إنقاص", use_container_width=True): st.session_state.water=max(0,st.session_state.water-1); user["daily"][TODAY_ISO]["water"]=st.session_state.water; put_user(st.session_state.user,user); st.rerun()
        sleep_val=st.slider("😴 ساعات النوم",4,12,st.session_state.sleep)
        if sleep_val!=st.session_state.sleep: st.session_state.sleep=sleep_val; user["daily"][TODAY_ISO]["sleep"]=sleep_val; put_user(st.session_state.user,user)
with tab_meals:
    head_m1,head_m2=st.columns([3,1])
    with head_m1: st.markdown(f"### 🍽️ جدول وجباتك — {goal} ({cal} سعرة)")
    with head_m2:
        if st.button("🔄 تبديل الوجبات", use_container_width=True): st.session_state.alt_meal_mode=not st.session_state.alt_meal_mode
    for idx,(title,desc,calo) in enumerate(MEALS[goal]):
        if st.session_state.alt_meal_mode and idx in [0,2,4]:
            title,desc,calo=ALT_MEALS[{0:0,2:1,4:2}[idx]]
        st.markdown(f"""<div class='meal'><div><div style="font-weight:800; color:#FBBF24;">{title}</div><div>{desc}</div></div><div class='meal-cal'>🔥 {calo}</div></div>""", unsafe_allow_html=True)
with tab_progress:
    st.markdown("### ⚖️ تحديث الوزن اليومي")
    weights=user.get("weights",[]); start_w=weights[0]["w"] if weights else weight; diff_total=round(weight-start_w,1)
    st.markdown(f"""<div class="glass"><div>الوزن المثالي لطولك ({height} سم): <b style="color:#34D399;">{ideal_min} - {ideal_max} كجم</b></div><div>التغير الكلي: <b style="color:#FBBF24;">{diff_total} كجم</b></div></div>""", unsafe_allow_html=True)
    new_w=st.number_input("سجل وزن اليوم (كجم) ⚖️",20.0,200.0,float(weight),step=0.1)
    if st.button("💾 حفظ وزن اليوم", use_container_width=True):
        user["weight"]=float(new_w); updated=[x for x in weights if x.get("date")!=TODAY_ISO]; updated.append({"date":TODAY_ISO,"w":float(new_w)}); user["weights"]=updated; put_user(st.session_state.user,user); st.success(f"تم تحديث وزن اليوم إلى {new_w} كجم 🎉"); st.rerun()
    if weights:
        st.markdown("**📋 آخر قراءات الوزن:**")
        recent_df=pd.DataFrame(weights[-5:][::-1]); recent_df.columns=["التاريخ","الوزن (كجم)"]; st.dataframe(recent_df,use_container_width=True,hide_index=True)
    if len(weights)>=1:
        st.markdown("### 📈 منحنى تطور الوزن")
        df_w=pd.DataFrame(weights); df_w["الوزن"]=df_w["w"]; df_w["التاريخ"]=df_w["date"]
        chart=alt.Chart(df_w).mark_line(point=alt.OverlayMarkDef(color="#FBBF24",size=90),color="#C084FC",strokeWidth=3.5).encode(x=alt.X("التاريخ:N",title="التاريخ"),y=alt.Y("الوزن:Q",title="الوزن (كجم)",scale=alt.Scale(zero=False)),tooltip=["التاريخ","الوزن"]).properties(height=270)
        st.altair_chart(chart,use_container_width=True)
with tab_profile:
    st.markdown(f"### 🏆 أوسمتك ({unlocked_count}/{len(badges_list)}) — المستوى: {user_level}")
    cards_html='<div class="badge-grid">'
    for b in badges_list:
        cls="badge-unlocked" if b["unlocked"] else "badge-locked"; status_txt=f"✅ مكتمل (+{b['points']})" if b["unlocked"] else f"🔒 {b['progress']}"
        cards_html+=f"""<div class="badge-card {cls}"><div style="font-size:2.2rem;">{b['icon']}</div><div style="font-weight:800;">{b['title']}</div><div style="color:#CBD5E1; font-size:0.82rem;">{b['desc']}</div><div style="color:#FBBF24; font-weight:800;">{status_txt}</div></div>"""
    cards_html+="</div>"; st.markdown(cards_html, unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("### ⚙️ إعدادات الحساب")
    st.markdown(f"""<div class="glass"><p><b>الاسم:</b> {name} | <b>المستخدم:</b> @{st.session_state.user}</p><p><b>العمر:</b> {age} | <b>الطول:</b> {height} سم | <b>الوزن:</b> {weight} كجم</p><p><b>الحفظ:</b> {'🟢 Supabase' if use_db() else '🟡 محلي'}</p><p><b>الخطة:</b> ✨ مجاني 100% - كل الميزات مفتوحة</p></div>""", unsafe_allow_html=True)
    c_g1,c_g2=st.columns([2,1])
    with c_g1: new_goal=st.selectbox("تغيير هدفك 🎯",list(MEALS.keys()),index=list(MEALS.keys()).index(goal))
    with c_g2:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.button("حفظ الهدف ✨", use_container_width=True): user["goal"]=new_goal; put_user(st.session_state.user,user); st.success("تم!"); st.rerun()
    if st.button("🚪 تسجيل خروج", use_container_width=True): st.session_state.user=None; st.session_state.loaded_day=None; st.rerun()
