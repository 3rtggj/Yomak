# YOMAK - يومك - نسخة نهائية مصححة
import streamlit as st
import json, os, hashlib, random, re, hmac, secrets
from datetime import datetime, date

st.set_page_config(page_title="يومك | YOMAK", page_icon="✨", layout="wide")

# ===== Supabase =====
def _secret(name):
    v = os.environ.get(name)
    if v:
        return v
    try:
        return st.secrets[name]
    except:
        return None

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
        except:
            return {}
    return {}

def save_users_local(users):
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except:
        pass

# ===== اهم دالتين - مصححة =====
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
        except Exception as e:
            st.write(f"DEBUG get: {e}")
    return load_users().get(username)

def put_user(username, data):
    username = username.strip().lower()
    # احفظ محلي دايما - عشان لو Supabase خرب ما يضيع الحساب
    users = load_users()
    users[username] = data
    save_users_local(users)
    # حاول Supabase
    if use_db():
        try:
            get_db().table("users").upsert({"username": username, "data": data}).execute()
        except Exception as e:
            st.write(f"DEBUG put: {e}")

def hash_pw(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()
    return salt, digest

def check_pw(password, user):
    try:
        _, digest = hash_pw(password, user["salt"])
        return hmac.compare_digest(digest, user["hash"])
    except:
        return False

# ===== بيانات =====
DAYS = {"Saturday":"السبت","Sunday":"الأحد","Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الأربعاء","Thursday":"الخميس","Friday":"الجمعة"}
MONTHS = {1:"يناير",2:"فبراير",3:"مارس",4:"أبريل",5:"مايو",6:"يونيو",7:"يوليو",8:"أغسطس",9:"سبتمبر",10:"أكتوبر",11:"نوفمبر",12:"ديسمبر"}
now = datetime.now()
DAY_AR = DAYS[now.strftime("%A")]
DATE_STR = f"{now.strftime('%d')} {MONTHS[now.month]} {now.strftime('%Y')}"
QUOTES = ["الاستمرارية تصنع الأبطال 🏆","جسمك يستاهل الأفضل 👑","اليوم تتعب، بكرة تفتخر 💪"]
GOALS = ["زيادة", "نقصان", "ثبات", "لياقة"]
GOAL_LABELS = {"زيادة": "زيادة وزن", "نقصان": "نقصان وزن", "ثبات": "ثبات الوزن", "لياقة": "لياقة وبناء"}

st.markdown("""<style>@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;800;900&display=swap');*{font-family:'Cairo',sans-serif!important}.stApp{background:#0F0F1A;color:white}.hero{background:linear-gradient(135deg,#7C3AED,#DB2777,#F59E0B);padding:28px;border-radius:28px;text-align:center;color:white}.glass{background:rgba(255,255,255,0.08);border:1px solid rgba(255,255,255,0.12);border-radius:22px;padding:20px;text-align:center;margin-bottom:14px}.glass-white{background:white;color:#111;border-radius:22px;padding:20px;margin-bottom:14px}.meal{background:white;color:#111;border-radius:18px;padding:16px;margin-bottom:10px;border-right:5px solid #F59E0B}.stButton>button{background:linear-gradient(90deg,#8B5CF6,#EC4899)!important;color:white!important;border:none!important;border-radius:16px!important;padding:12px 18px!important;font-weight:800!important}.stTabs [data-baseweb="tab-list"]{gap:10px;justify-content:center;background:#1A1A2E;padding:8px;border-radius:20px}.stTabs [aria-selected="true"]{background:linear-gradient(90deg,#8B5CF6,#EC4899)!important;color:white!important}.progress-wrap{background:#2A2A44;border-radius:20px;height:16px;overflow:hidden}.progress-fill{background:linear-gradient(90deg,#8B5CF6,#EC4899,#FBBF24);height:100%}.topbar{display:flex;justify-content:space-between;align-items:center;background:#1A1A2E;padding:12px 18px;border-radius:18px;margin-bottom:18px}.pcard{background:#fff;border-radius:20px;padding:14px;color:#111;margin-bottom:10px}</style>""", unsafe_allow_html=True)

WORKOUTS = {"السبت":[("🦵","القرفصاء","3 × 12","رجلين"),("💪","ضغط على الركبتين","3 × 10","صدر"),("⏱️","بلانك","3 × 20 ث","بطن"),("🍑","الجسر","3 × 12","مؤخرة"),("🏃","رفع الركبة","3 × 20 ث","لياقة")],"الأحد":[("🚶","اندفاع أمامي","3 × 10","رجلين"),("🐶","طائر وكلب","3 × 10","ظهر"),("🙌","تعلق بالبار","3 × 15 ث","قبضة"),("💪","ضغط كامل","3 × 8","صدر"),("⏱️","بلانك جانبي","3 × 15 ث","بطن")],"الاثنين":[("🔥","قرفصاء قفز","3 × 10","حرق"),("⚡","بيربي","3 × 8","كامل الجسم"),("🍑","جسر برجل واحدة","3 × 10","مؤخرة"),("⏱️","بلانك لمس كتف","3 × 12","بطن"),("🏃","جري بالمكان","3 × 30 ث","لياقة")],"الثلاثاء":[("🦵","قرفصاء","3 × 12","رجلين"),("💪","ضغط","3 × 10","صدر"),("⏱️","بلانك","3 × 25 ث","بطن"),("🍑","جسر","3 × 15","مؤخرة"),("🧘","تمدد","5 دقائق","مرونة")],"الأربعاء":[("🚶","اندفاع خلفي","3 × 10","رجلين"),("🦸","سوبرمان","3 × 12","ظهر"),("🙌","تعلق بالبار","3 × 20 ث","قبضة"),("💎","ضغط ماسي","3 × 6","تراي"),("🏃","رفع ركبة عالي","3 × 25 ث","لياقة")],"الخميس":[("🦵","قرفصاء + قفز","4 × 10","حرق"),("🔥","بيربي","4 × 10","كامل الجسم"),("⏱️","بلانك متحرك","3 × 15","بطن"),("🍑","جسر + ثبات","3 × 12","مؤخرة"),("🏃","جري بالمكان","4 × 30 ث","لياقة")],"الجمعة":[("🧘","تمدد كامل","10 دقائق","استرخاء"),("🧘","يوغا خفيفة","10 دقائق","مرونة"),("🚶","مشي خفيف","15 دقيقة","استشفاء"),("😮‍💨","تنفس عميق","5 دقائق","استرخاء")]}
MEALS = {"زيادة وزن 💪":[("🌅 فطور","بيض 3 + خبز + حليب + موز","550 سعرة"),("🍌 سناك","مكسرات + زبادي + عسل","300 سعرة"),("🍗 غداء","رز + دجاج 200غ + سلطة","750 سعرة"),("🥣 سناك","شوفان + حليب + تمر","350 سعرة"),("🐟 عشاء","تونة + خبز + خضار","500 سعرة")],"نقصان وزن 🔥":[("🌅 فطور","شوفان + حليب قليل الدسم","300 سعرة"),("🍎 سناك","تفاحة + خيار","100 سعرة"),("🥗 غداء","صدر دجاج مشوي + سلطة كبيرة","450 سعرة"),("🥛 سناك","زبادي يوناني","150 سعرة"),("🐟 عشاء","سلطة تونة بدون زيت","350 سعرة")],"ثبات ⚖️":[("🌅 فطور","بيض 2 + خبز + حليب","400 سعرة"),("🍓 سناك","فاكهة موسمية","150 سعرة"),("🍗 غداء","رز + دجاج + سلطة","600 سعرة"),("🥛 سناك","زبادي","180 سعرة"),("🥦 عشاء","خضار + بروتين","400 سعرة")],"لياقة 🏃":[("🌅 فطور","بيض + شوفان + موز","450 سعرة"),("🥜 سناك","موز + زبدة فول سوداني","250 سعرة"),("🍗 غداء","رز بني + دجاج + خضار","650 سعرة"),("🥤 سناك","بروتين شيك","200 سعرة"),("🐟 عشاء","سمك + بطاطا + سلطة","500 سعرة")]}

def calc_ideal(h):
    m = h/100
    return round(m*m*18.5,1), round(m*m*24.9,1)
def calc_bmi(w,h):
    return round(w/((h/100)**2),1)
def calc_cal(w,h,age,goal):
    bmr = 10*w+6.25*h-5*age+5
    if "زيادة" in goal:
        return int(bmr*1.4+300)
    if "نقصان" in goal:
        return int(bmr*1.4-300)
    return int(bmr*1.4)

for k,v in [("user",None),("show_reg",False),("water",0),("done",set())]:
    if k not in st.session_state:
        st.session_state[k]=v

# ===== صفحة الدخول =====
if st.session_state.user is None:
    st.markdown(f"""<div class="hero"><div style="font-size:50px;">✨</div><h1>يومك YOMAK</h1><p>تطبيقك اليومي للرياضة • الأكل • الصحة</p><div style="background:rgba(255,255,255,0.2);padding:10px;border-radius:16px;">📅 اليوم {DAY_AR} - {DATE_STR}</div></div>""", unsafe_allow_html=True)
    st.markdown(f"""<div class="glass">💡 {random.choice(QUOTES)}</div>""", unsafe_allow_html=True)
    t1,t2 = st.columns(2)
    with t1:
        if st.button("🔑 دخول"):
            st.session_state.show_reg=False
    with t2:
        if st.button("✨ حساب جديد"):
            st.session_state.show_reg=True
    if not st.session_state.show_reg:
        u = st.text_input("👤 اسم المستخدم")
        p = st.text_input("🔒 كلمة السر", type="password")
        if st.button("دخول 🚀", use_container_width=True):
            found = get_user(u)
            if found and check_pw(p, found):
                st.session_state.user = u.strip().lower()
                st.rerun()
            else:
                st.error("اسم المستخدم او كلمة السر غلط")
    else:
        st.markdown("### ✨ حساب جديد")
        name = st.text_input("اسمك 🌟")
        username = st.text_input("اسم مستخدم انجليزي 👤")
        pw = st.text_input("كلمة سر 🔒", type="password")
        age = st.number_input("العمر", 5, 80, 15)
        gender = st.selectbox("الجنس", ["ولد 👦","بنت 👧"])
        height = st.number_input("الطول 📏", 100, 220, 150)
        weight = st.number_input("الوزن ⚖️", 20, 150, 30)
        goal = st.selectbox("هدفك 🎯", list(MEALS.keys()))
        if st.button("إنشاء حسابي 🎉", use_container_width=True):
            key = username.strip().lower()
            if not username or not pw or not name:
                st.warning("عبي كل الخانات")
            elif not re.fullmatch(r"[A-Za-z0-9_.]+", key):
                st.error("اسم المستخدم يقبل انجليزي وارقام و _ و . بس، بدون مسافات")
            elif len(pw) < 4:
                st.error("كلمة السر لازم 4 أحرف على الأقل")
            elif get_user(key) is not None:
                st.error("اسم المستخدم موجود، اختر واحد ثاني")
            else:
                salt, digest = hash_pw(pw)
                new_user = {"name":name.strip(),"salt":salt,"hash":digest,"age":age,"gender":gender,"height":height,"weight":weight,"goal":goal,"created":str(date.today()),"weights":[{"date":str(date.today()),"w":weight}],"workouts":[],"daily":{}}
                put_user(key, new_user)
                st.success("تم إنشاء حسابك! جاري الدخول...")
                st.session_state.user = key
                st.rerun()
    st.stop()

user = get_user(st.session_state.user)
if not user:
    st.session_state.user = None
    st.rerun()

name, age, height, weight, goal = user["name"], user["age"], user["height"], user["weight"], user["goal"]
ideal_min, ideal_max = calc_ideal(height)
bmi = calc_bmi(weight, height)
cal = calc_cal(weight, height, age, goal)
progress = 100 if ideal_min <= weight <= ideal_max else int((min(weight, ideal_max)/max(weight, ideal_min))*100)
progress = max(5, min(100, progress))

st.markdown(f"""<div class="topbar"><div><b>✨ يومك</b> | {DAY_AR} - {DATE_STR}</div><div><b>👋 أهلاً {name}</b> 🎯 {goal}</div></div>""", unsafe_allow_html=True)
h1,h2,h3 = st.columns([1.4,1,1])
with h1:
    st.markdown(f"""<div class="hero" style="text-align:right;"><div>📅 اليوم {DAY_AR}</div><div style="font-size:28px;font-weight:900;">جاهز ليومك يا {name}؟ 🔥</div><div>{random.choice(QUOTES)}</div></div>""", unsafe_allow_html=True)
with h2:
    st.markdown(f"""<div class="glass"><div>وزنك الحالي</div><div style="font-size:32px;font-weight:900;color:#FBBF24;">{weight} كجم</div><div>المثالي: {ideal_min} - {ideal_max}</div></div>""", unsafe_allow_html=True)
with h3:
    st.markdown(f"""<div class="glass"><div>سعرات اليوم</div><div style="font-size:32px;font-weight:900;">{cal}</div><div>BMI: {bmi} • تقدم {progress}%</div><div class="progress-wrap"><div class="progress-fill" style="width:{progress}%"></div></div></div>""", unsafe_allow_html=True)

tab1,tab2,tab3,tab4,tab5 = st.tabs(["🏋️ تماريني","🍽️ أكلي","💧 موية ونوم","📈 تقدمي","👤 حسابي"])
with tab1:
    left,right = st.columns([1.6,1])
    with left:
        st.markdown(f"### 🏋️ تمارين {DAY_AR}")
        todays = WORKOUTS.get(DAY_AR, WORKOUTS["السبت"])
        for i,(emoji,ex,reps,muscle) in enumerate(todays):
            done = i in st.session_state.done
            cA,cB,cC = st.columns([0.6,2,1])
            with cA:
                st.markdown(f"<div style='font-size:28px;'>{emoji}</div>", unsafe_allow_html=True)
            with cB:
                st.markdown(f"<div style='background:white;color:#111;padding:12px;border-radius:16px;'><b>{'✅ ' if done else ''}{ex}</b><br><span style='color:#666;'>{reps} • {muscle}</span></div>", unsafe_allow_html=True)
            with cC:
                if st.button("✅ تم" if done else "خلصته", key=f"w{i}"):
                    if done:
                        st.session_state.done.remove(i)
                    else:
                        st.session_state.done.add(i)
                    st.rerun()
    with right:
        st.markdown(f"""<div class="glass-white"><h3>🎯 إنجاز اليوم</h3><div style="font-size:42px;">{len(st.session_state.done)}/{len(todays)}</div></div>""", unsafe_allow_html=True)
        if st.button("💾 حفظ تمارين اليوم", use_container_width=True):
            user["workouts"] = user.get("workouts", []) + [{"date":str(date.today()),"day":DAY_AR,"count":len(st.session_state.done)}]
            put_user(st.session_state.user, user)
            st.success("تم الحفظ 💪")
with tab2:
    st.markdown(f"### 🍽️ أكل اليوم - {goal}")
    m1,m2,m3 = st.columns(3)
    cols = [m1,m2,m3,m1,m2]
    for idx,(title,desc,calo) in enumerate(MEALS[goal]):
        with cols[idx]:
            st.markdown(f"""<div class="meal"><b>{title}</b><br>{desc}<br>🔥 {calo}</div>""", unsafe_allow_html=True)
    if st.button("✅ أكلت وجباتي", use_container_width=True):
        st.balloons()
        st.success("عافية! 👏")
with tab3:
    w1,w2 = st.columns(2)
    with w1:
        st.markdown(f"""<div class="glass-white"><h3>💧 الموية</h3><div style="font-size:42px;">{st.session_state.water} / 8 💧</div></div>""", unsafe_allow_html=True)
        a,b = st.columns(2)
        with a:
            if st.button("➕ كوب 💧", use_container_width=True):
                st.session_state.water = min(12, st.session_state.water+1)
                st.rerun()
        with b:
            if st.button("➖ نقص", use_container_width=True):
                st.session_state.water = max(0, st.session_state.water-1)
                st.rerun()
    with w2:
        sleep = st.slider("كم نمت أمس؟", 4, 12, 8)
        if sleep >= 8:
            st.success("نومك ممتاز 👑")
        elif sleep >= 7:
            st.info("نومك جيد")
        else:
            st.warning("نومك قليل!")
with tab4:
    t1,t2 = st.columns(2)
    with t1:
        st.markdown("### 📈 وزنك عبر الوقت")
        weights = user.get("weights", [])
        if weights:
            st.line_chart([x["w"] for x in weights])
    with t2:
        new_w = st.number_input("وزنك الجديد ⚖️", 20, 150, weight)
        if st.button("تحديث وزني 📝", use_container_width=True):
            user["weight"] = new_w
            user["weights"] = user.get("weights", []) + [{"date":str(date.today()),"w":new_w}]
            put_user(st.session_state.user, user)
            st.success("تم!")
            st.rerun()
with tab5:
    p1,p2 = st.columns([1,1])
    with p1:
        st.markdown(f"""<div class="glass-white"><div style="font-size:50px;text-align:center;">👤</div><h3 style="text-align:center;">{name}</h3><div style="text-align:center;">@{st.session_state.user}<br>العمر: {age} • الطول: {height} • الوزن: {weight}<br>الهدف: {goal}<br>BMI: {bmi}</div></div>""", unsafe_allow_html=True)
    with p2:
        new_goal = st.selectbox("غير هدفك", list(MEALS.keys()), index=list(MEALS.keys()).index(goal))
        if st.button("حفظ هدفي 🎯", use_container_width=True):
            user["goal"] = new_goal
            put_user(st.session_state.user, user)
            st.success("تم!")
            st.rerun()
        if st.button("🚪 تسجيل خروج", use_container_width=True):
            st.session_state.user = None
            st.rerun()
st.markdown("<div style='text-align:center;color:#64748B;'>✨ YOMAK - يومك | صُنع بحب 💙</div>", unsafe_allow_html=True)