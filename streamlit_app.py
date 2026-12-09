# ============================================================
# YOMAK - يومك | النسخة العصرية الحديثة 2026
# Python + Streamlit | تصميم فخم مرتب - بدون ازرار فوق بعض
# ============================================================
import streamlit as st
import json, os, hashlib, random
from datetime import datetime, date

st.set_page_config(page_title="يومك | YOMAK", page_icon="✨", layout="wide", initial_sidebar_state="collapsed")

# ================= FILES =================
USERS_FILE = "users.json"
DATA_FILE = "user_data.json"
def load_json(p, d):
    if os.path.exists(p):
        try:
            with open(p,"r",encoding="utf-8") as f: return json.load(f)
        except: return d
    return d
def save_json(p,d):
    try:
        with open(p,"w",encoding="utf-8") as f: json.dump(d,f,ensure_ascii=False,indent=2)
        return True
    except: return False
def hash_pass(p): return hashlib.sha256(p.encode()).hexdigest()

DAYS = {"Saturday":"السبت","Sunday":"الأحد","Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الأربعاء","Thursday":"الخميس","Friday":"الجمعة"}
MONTHS = {1:"يناير",2:"فبراير",3:"مارس",4:"أبريل",5:"مايو",6:"يونيو",7:"يوليو",8:"أغسطس",9:"سبتمبر",10:"أكتوبر",11:"نوفمبر",12:"ديسمبر"}
now = datetime.now()
DAY_AR = DAYS[now.strftime("%A")]
DATE_STR = f"{now.strftime('%d')} {MONTHS[now.month]} {now.strftime('%Y')}"

QUOTES = ["الاستمرارية تصنع الأبطال 🏆","جسمك يستاهل الأفضل 👑","اليوم تتعب، بكرة تفتخر 💪","لا تقارن نفسك بأحد، قارن نفسك بأمسك 📈","خطوة اليوم = نتيجة بكرة ✨","انت أقوى مما تتخيل 🔥"]

# ================= STYLE MODERN =================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;800;900&display=swap');
* { font-family:'Cairo',sans-serif !important; }
.stApp { background: #0F0F1A; color:white; }
section[data-testid="stSidebar"] { background:#161627; }
h1 { font-size:42px !important; font-weight:900 !important; background:linear-gradient(90deg,#A78BFA,#F472B6,#FBBF24); -webkit-background-clip:text; -webkit-text-fill-color:transparent; text-align:center; }
h2 { font-size:26px !important; font-weight:800 !important; color:white !important; }
h3 { color:#A78BFA !important; }
.hero { background: linear-gradient(135deg,#7C3AED 0%,#DB2777 50%,#F59E0B 100%); padding:28px; border-radius:28px; text-align:center; color:white; box-shadow:0 20px 40px rgba(124,58,237,0.4); margin-bottom:20px; }
.hero h1 { -webkit-text-fill-color:white !important; color:white !important; font-size:38px !important; }
.glass { background: rgba(255,255,255,0.08); backdrop-filter: blur(12px); border:1px solid rgba(255,255,255,0.12); border-radius:22px; padding:20px; text-align:center; margin-bottom:14px; }
.glass-white { background:white; color:#111; border-radius:22px; padding:20px; margin-bottom:14px; box-shadow:0 10px 30px rgba(0,0,0,0.2); }
.stat { background: linear-gradient(135deg,#1E1E32,#2A2A44); border:1px solid rgba(255,255,255,0.1); border-radius:20px; padding:18px; text-align:center; }
.stat b { font-size:26px; color:#FBBF24; display:block; }
.stat span { color:#CBD5E1; font-size:14px; }
.ex-card { background:white; color:#111; border-radius:18px; padding:16px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center; }
.ex-card b { font-size:16px; }
.badge { background:#EEF2FF; color:#7C3AED; padding:4px 10px; border-radius:20px; font-size:12px; font-weight:800; }
.meal { background:white; color:#111; border-radius:18px; padding:16px; margin-bottom:10px; border-right:5px solid #F59E0B; }
.meal-green { border-right-color:#22C55E !important; }
.meal-purple { border-right-color:#8B5CF6 !important; }
.meal-blue { border-right-color:#3B82F6 !important; }
.meal-pink { border-right-color:#EC4899 !important; }
.stButton > button { background: linear-gradient(90deg,#8B5CF6,#EC4899) !important; color:white !important; border:none !important; border-radius:16px !important; padding:12px 18px !important; font-weight:800 !important; box-shadow:0 8px 20px rgba(139,92,246,0.35); }
.stButton > button:hover { transform:translateY(-2px); }
.btn-gold button { background: linear-gradient(90deg,#FBBF24,#F97316) !important; color:black !important; }
.btn-green button { background: linear-gradient(90deg,#22C55E,#16A34A) !important; }
.btn-ghost button { background:#2A2A44 !important; color:white !important; border:1px solid rgba(255,255,255,0.2) !important; box-shadow:none !important; }
input { border-radius:14px !important; }
.stTabs [data-baseweb="tab-list"] { gap:10px; justify-content:center; background:#1A1A2E; padding:8px; border-radius:20px; }
.stTabs [data-baseweb="tab"] { background:transparent; color:#94A3B8; border-radius:14px; padding:10px 22px; font-weight:800; }
.stTabs [aria-selected="true"] { background:linear-gradient(90deg,#8B5CF6,#EC4899) !important; color:white !important; }
.progress-wrap { background:#2A2A44; border-radius:20px; height:16px; overflow:hidden; }
.progress-fill { background:linear-gradient(90deg,#8B5CF6,#EC4899,#FBBF24); height:100%; border-radius:20px; }
.topbar { display:flex; justify-content:space-between; align-items:center; background:#1A1A2E; padding:12px 18px; border-radius:18px; margin-bottom:18px; border:1px solid rgba(255,255,255,0.08); }
</style>
""", unsafe_allow_html=True)

# ================= DATA =================
WORKOUTS = {
 "السبت": [("🦵","القرفصاء","3 × 12","رجلين","مبتدئ"),("💪","ضغط على الركبتين","3 × 10","صدر","مبتدئ"),("⏱️","بلانك","3 × 20 ث","بطن","مبتدئ"),("🍑","الجسر","3 × 12","مؤخرة","مبتدئ"),("🏃","رفع الركبة","3 × 20 ث","لياقة","مبتدئ")],
 "الأحد": [("🚶","اندفاع أمامي","3 × 10 لكل رجل","رجلين","متوسط"),("🐶","طائر وكلب","3 × 10","ظهر","متوسط"),("🙌","تعلق بالبار","3 × 15 ث","قبضة","متوسط"),("💪","ضغط كامل","3 × 8","صدر","متوسط"),("⏱️","بلانك جانبي","3 × 15 ث","بطن","متوسط")],
 "الاثنين": [("🔥","قرفصاء قفز","3 × 10","حرق","متقدم"),("⚡","بيربي","3 × 8","كامل الجسم","متقدم"),("🍑","جسر برجل واحدة","3 × 10","مؤخرة","متقدم"),("⏱️","بلانك لمس كتف","3 × 12","بطن","متقدم"),("🏃","جري بالمكان","3 × 30 ث","لياقة","متقدم")],
 "الثلاثاء": [("🦵","قرفصاء","3 × 12","رجلين","مبتدئ"),("💪","ضغط","3 × 10","صدر","مبتدئ"),("⏱️","بلانك","3 × 25 ث","بطن","مبتدئ"),("🍑","جسر","3 × 15","مؤخرة","مبتدئ"),("🧘","تمدد","5 دقائق","مرونة","مبتدئ")],
 "الأربعاء": [("🚶","اندفاع خلفي","3 × 10","رجلين","متوسط"),("🦸","سوبرمان","3 × 12","ظهر","متوسط"),("🙌","تعلق بالبار","3 × 20 ث","قبضة","متوسط"),("💎","ضغط ماسي","3 × 6","تراي","متوسط"),("🏃","رفع ركبة عالي","3 × 25 ث","لياقة","متوسط")],
 "الخميس": [("🦵","قرفصاء + قفز","4 × 10","حرق","متقدم"),("🔥","بيربي","4 × 10","كامل الجسم","متقدم"),("⏱️","بلانك متحرك","3 × 15","بطن","متقدم"),("🍑","جسر + ثبات","3 × 12","مؤخرة","متقدم"),("🏃","جري بالمكان","4 × 30 ث","لياقة","متقدم")],
 "الجمعة": [("🧘","تمدد كامل","10 دقائق","استرخاء","راحة"),("🧘","يوغا خفيفة","10 دقائق","مرونة","راحة"),("🚶","مشي خفيف","15 دقيقة","استشفاء","راحة"),("😮‍💨","تنفس عميق","5 دقائق","استرخاء","راحة")],
}
MEALS = {
 "زيادة وزن 💪": [("🌅 فطور","بيض 3 + خبز + حليب + موز","550 سعرة","meal"),("🍌 سناك","مكسرات + زبادي + عسل","300 سعرة","meal-green"),("🍗 غداء","رز + دجاج 200غ + سلطة","750 سعرة","meal-purple"),("🥣 سناك","شوفان + حليب + تمر","350 سعرة","meal-blue"),("🐟 عشاء","تونة + خبز + خضار","500 سعرة","meal-pink")],
 "نقصان وزن 🔥": [("🌅 فطور","شوفان + حليب قليل الدسم","300 سعرة","meal"),("🍎 سناك","تفاحة + خيار","100 سعرة","meal-green"),("🥗 غداء","صدر دجاج مشوي + سلطة كبيرة","450 سعرة","meal-purple"),("🥛 سناك","زبادي يوناني","150 سعرة","meal-blue"),("🐟 عشاء","سلطة تونة بدون زيت","350 سعرة","meal-pink")],
 "ثبات ⚖️": [("🌅 فطور","بيض 2 + خبز + حليب","400 سعرة","meal"),("🍓 سناك","فاكهة موسمية","150 سعرة","meal-green"),("🍗 غداء","رز + دجاج + سلطة","600 سعرة","meal-purple"),("🥛 سناك","زبادي","180 سعرة","meal-blue"),("🥦 عشاء","خضار + بروتين","400 سعرة","meal-pink")],
 "لياقة 🏃": [("🌅 فطور","بيض + شوفان + موز","450 سعرة","meal"),("🥜 سناك","موز + زبدة فول سوداني","250 سعرة","meal-green"),("🍗 غداء","رز بني + دجاج + خضار","650 سعرة","meal-purple"),("🥤 سناك","بروتين شيك","200 سعرة","meal-blue"),("🐟 عشاء","سمك + بطاطا + سلطة","500 سعرة","meal-pink")],
}

def calc_ideal(h):
    m=h/100; return round(m*m*18.5,1), round(m*m*24.9,1)
def calc_bmi(w,h): return round(w/((h/100)**2),1)
def calc_cal(w,h,age,goal):
    bmr=10*w+6.25*h-5*age+5
    if "زيادة" in goal: return int(bmr*1.4+300)
    if "نقصان" in goal: return int(bmr*1.4-300)
    return int(bmr*1.4)

# ================= SESSION =================
for k,v in [("user",None),("show_reg",False),("water",0),("done",set()),("step",0)]:
    if k not in st.session_state: st.session_state[k]=v
users = load_json(USERS_FILE,{})
all_data = load_json(DATA_FILE,{})

# ================= LOGIN =================
if st.session_state.user is None:
    col_l, col_r = st.columns([1,1.1])
    with col_l:
        st.markdown(f"""<div class="hero"><div style="font-size:50px;">✨</div><h1>يومك YOMAK</h1><p style="font-size:18px; opacity:0.9;">تطبيقك اليومي للرياضة • الأكل • الصحة</p><div style="background:rgba(255,255,255,0.2); padding:10px; border-radius:16px; margin-top:14px;">📅 اليوم {DAY_AR} - {DATE_STR}</div></div>""", unsafe_allow_html=True)
        st.markdown(f"""<div class="glass"><div style="font-size:20px; font-weight:800;">💡 {random.choice(QUOTES)}</div><div style="color:#94A3B8; margin-top:8px;">+500 شخص يستخدمون يومك كل يوم</div></div>""", unsafe_allow_html=True)
        c1,c2,c3 = st.columns(3)
        with c1: st.markdown("<div class='stat'><b>🏋️</b><span>تمارين يومية</span></div>", unsafe_allow_html=True)
        with c2: st.markdown("<div class='stat'><b>🍽️</b><span>أكل محسوب</span></div>", unsafe_allow_html=True)
        with c3: st.markdown("<div class='stat'><b>📈</b><span>تتبع تقدم</span></div>", unsafe_allow_html=True)
    with col_r:
        st.markdown("<h2>أهلاً فيك 👋</h2>", unsafe_allow_html=True)
        t1,t2 = st.columns(2)
        with t1:
            if st.button("🔑 دخول"): st.session_state.show_reg=False
        with t2:
            if st.button("✨ حساب جديد"): st.session_state.show_reg=True
        if not st.session_state.show_reg:
            st.markdown("<div class='glass-white'><h3 style='text-align:center;'>تسجيل الدخول</h3></div>", unsafe_allow_html=True)
            u = st.text_input("👤 اسم المستخدم")
            p = st.text_input("🔒 كلمة السر", type="password")
            st.markdown("<div class='btn-gold'>", unsafe_allow_html=True)
            if st.button("دخول 🚀", use_container_width=True):
                if u in users and users[u]["pass"]==hash_pass(p):
                    st.session_state.user=u; st.session_state.water=0; st.session_state.done=set(); st.rerun()
                else: st.error("اسم المستخدم أو كلمة السر غلط")
            st.markdown("</div>", unsafe_allow_html=True)
            st.caption("جرب الآن: سوي حساب جديد مجاناً، بياناتك تنحفظ تلقائياً")
        else:
            st.markdown("<div class='glass-white'><h3 style='text-align:center;'>حساب جديد ✨</h3></div>", unsafe_allow_html=True)
            n1,n2 = st.columns(2)
            with n1: name = st.text_input("اسمك 🌟")
            with n2: username = st.text_input("اسم مستخدم انجليزي 👤")
            pw = st.text_input("كلمة سر 🔒", type="password")
            a1,a2 = st.columns(2)
            with a1: age = st.number_input("العمر",5,80,15)
            with a2: gender = st.selectbox("الجنس",["ولد 👦","بنت 👧"])
            h1,h2 = st.columns(2)
            with h1: height = st.number_input("الطول بالسم 📏",100,220,150)
            with h2: weight = st.number_input("الوزن ⚖️",20,150,30)
            goal = st.selectbox("هدفك 🎯", list(MEALS.keys()))
            if st.button("إنشاء حسابي 🎉", use_container_width=True):
                if not username or not pw or not name: st.warning("عبي كل الخانات")
                elif username in users: st.error("اسم المستخدم موجود")
                else:
                    users[username]={"name":name,"pass":hash_pass(pw),"age":age,"gender":gender,"height":height,"weight":weight,"goal":goal,"created":str(date.today()),"weights":[{"date":str(date.today()),"w":weight}]}
                    save_json(USERS_FILE,users); st.session_state.user=username; st.success("تم! أهلاً فيك 👑"); st.rerun()
    st.stop()

# ================= MAIN =================
user = users[st.session_state.user]
name, age, height, weight, goal = user["name"], user["age"], user["height"], user["weight"], user["goal"]
ideal_min, ideal_max = calc_ideal(height); bmi = calc_bmi(weight,height); cal = calc_cal(weight,height,age,goal)
progress = 100 if ideal_min <= weight <= ideal_max else int((min(weight,ideal_max)/max(weight,ideal_min))*100) if weight!=0 else 0
progress = max(5,min(100,progress))
my_data = all_data.get(st.session_state.user, {"workouts":[]})

# Topbar
st.markdown(f"""<div class="topbar"><div><b style="font-size:20px;">✨ يومك</b> <span style="color:#94A3B8;">| {DAY_AR} - {DATE_STR}</span></div><div><b>👋 أهلاً {name}</b> &nbsp; <span style="background:#312E81; padding:6px 12px; border-radius:20px;">🎯 {goal}</span></div></div>""", unsafe_allow_html=True)

# Hero Row - مرتب ب 3 اعمدة مو فوق بعض
h1,h2,h3 = st.columns([1.4,1,1])
with h1:
    st.markdown(f"""<div class="hero" style="text-align:right; margin:0;"><div style="font-size:16px; opacity:0.9;">📅 اليوم {DAY_AR}</div><div style="font-size:28px; font-weight:900; margin:8px 0;">جاهز ليومك يا {name}؟ 🔥</div><div style="opacity:0.9;">{random.choice(QUOTES)}</div></div>""", unsafe_allow_html=True)
with h2:
    st.markdown(f"""<div class="glass" style="margin:0;"><div style="color:#94A3B8;">وزنك الحالي</div><div style="font-size:32px; font-weight:900; color:#FBBF24;">{weight} كجم</div><div style="color:#94A3B8;">المثالي: {ideal_min} - {ideal_max}</div></div>""", unsafe_allow_html=True)
with h3:
    st.markdown(f"""<div class="glass" style="margin:0;"><div style="color:#94A3B8;">سعرات اليوم</div><div style="font-size:32px; font-weight:900;">{cal}</div><div style="color:#94A3B8;">BMI: {bmi} • تقدم {progress}%</div><div class="progress-wrap" style="margin-top:10px;"><div class="progress-fill" style="width:{progress}%"></div></div></div>""", unsafe_allow_html=True)

# Tabs - مرتبة
tab1, tab2, tab3, tab4, tab5 = st.tabs(["🏋️ تماريني","🍽️ أكلي","💧 موية ونوم","📈 تقدمي","👤 حسابي"])

with tab1:
    left, right = st.columns([1.6,1])
    with left:
        st.markdown(f"### 🏋️ تمارين {DAY_AR}")
        todays = WORKOUTS.get(DAY_AR, WORKOUTS["السبت"])
        for i,(emoji,ex,reps,muscle,level) in enumerate(todays):
            done = i in st.session_state.done
            cA,cB,cC = st.columns([0.6,2,1])
            with cA: st.markdown(f"<div style='font-size:28px; text-align:center;'>{emoji}</div>", unsafe_allow_html=True)
            with cB: st.markdown(f"<div style='background:white; color:#111; padding:12px; border-radius:16px;'><b>{'✅ ' if done else ''}{ex}</b><br><span style='color:#666; font-size:13px;'>{reps} • {muscle}</span></div>", unsafe_allow_html=True)
            with cC:
                if st.button("✅ تم" if done else "خلصته", key=f"w{i}"):
                    st.session_state.done.remove(i) if done else st.session_state.done.add(i); st.rerun()
    with right:
        st.markdown(f"""<div class="glass-white"><h3 style="text-align:center;">🎯 إنجاز اليوم</h3><div style="font-size:42px; text-align:center;">{len(st.session_state.done)}/{len(todays)}</div><div style="text-align:center; color:#666;">تمرين مكتمل</div><div class="progress-wrap" style="margin:14px 0;"><div class="progress-fill" style="width:{int(len(st.session_state.done)/len(todays)*100)}%"></div></div></div>""", unsafe_allow_html=True)
        if st.button("💾 حفظ تمارين اليوم", use_container_width=True):
            my_data["workouts"].append({"date":str(date.today()),"day":DAY_AR,"count":len(st.session_state.done)}); all_data[st.session_state.user]=my_data; save_json(DATA_FILE,all_data); st.success("تم الحفظ 💪")
        st.markdown("<div class='glass'><b>💡 نصيحة المدرب</b><br>سخن 3 دقائق قبل التمرين، واشرب موية بين كل جولة</div>", unsafe_allow_html=True)

with tab2:
    st.markdown(f"### 🍽️ أكل اليوم - {goal}")
    m1,m2,m3 = st.columns(3)
    cols = [m1,m2,m3,m1,m2]
    for idx,(title,desc,calo,cls) in enumerate(MEALS[goal]):
        with cols[idx]:
            st.markdown(f"""<div class="meal {cls}"><div style="font-weight:800; font-size:16px;">{title}</div><div style="margin:8px 0; color:#333;">{desc}</div><div style="background:#FEF3C7; display:inline-block; padding:4px 10px; border-radius:20px; font-weight:800; font-size:13px;">🔥 {calo}</div></div>""", unsafe_allow_html=True)
    b1,b2 = st.columns(2)
    with b1:
        if st.button("✅ أكلت وجباتي اليوم", use_container_width=True): st.balloons(); st.success("عافية! 👏")
    with b2:
        if st.button("💡 بديل صحي", use_container_width=True): st.info("بدل المشروبات الغازية بموية + ليمون 🍋")

with tab3:
    w1,w2 = st.columns(2)
    with w1:
        st.markdown(f"""<div class="glass-white"><h3 style="text-align:center;">💧 الموية</h3><div style="font-size:42px; text-align:center;">{st.session_state.water} / 8 💧</div><div style="text-align:center; color:#666;">كوب اليوم</div></div>""", unsafe_allow_html=True)
        a,b = st.columns(2)
        with a:
            if st.button("➕ كوب 💧", use_container_width=True): st.session_state.water=min(12,st.session_state.water+1); st.rerun()
        with b:
            if st.button("➖ نقص", use_container_width=True): st.session_state.water=max(0,st.session_state.water-1); st.rerun()
    with w2:
        st.markdown("<div class='glass-white'><h3 style='text-align:center;'>😴 النوم</h3></div>", unsafe_allow_html=True)
        sleep = st.slider("كم نمت أمس؟",4,12,8)
        if sleep>=8: st.success("نومك ممتاز 👑")
        elif sleep>=7: st.info("نومك جيد، حاول تزيد ساعة")
        else: st.warning("نومك قليل! حاول تنام 8-10 ساعات")
        st.markdown("<div class='glass'><b>🕌 صلواتك</b><br>الفجر • الظهر • العصر • المغرب • العشاء<br>حسب توقيت مكة المكرمة</div>", unsafe_allow_html=True)

with tab4:
    t1,t2 = st.columns(2)
    with t1:
        st.markdown("### 📈 وزنـك عبر الوقت")
        weights = user.get("weights",[])
        if weights: st.line_chart([x["w"] for x in weights])
        else: st.info("لا يوجد بيانات بعد")
    with t2:
        st.markdown("### 🎯 تحديث وزني")
        new_w = st.number_input("وزنك الجديد ⚖️",20,150,weight)
        if st.button("تحديث وزني 📝", use_container_width=True):
            user["weight"]=new_w; user["weights"].append({"date":str(date.today()),"w":new_w}); save_json(USERS_FILE,users); st.success("تم!"); st.rerun()
        st.markdown(f"<div class='glass'>سجل تمارينك: <b>{len(my_data.get('workouts',[]))} يوم</b><br>وزنك الأول: <b>{weights[0]['w'] if weights else weight} كجم</b><br>الفرق: <b>{round(weight-(weights[0]['w'] if weights else weight),1)} كجم</b></div>", unsafe_allow_html=True)

with tab5:
    p1,p2 = st.columns([1,1])
    with p1:
        st.markdown(f"""<div class="glass-white"><div style="font-size:50px; text-align:center;">👤</div><h3 style="text-align:center;">{name}</h3><div style="text-align:center; color:#666;">@{st.session_state.user} • عضو من {user.get('created','-')}</div><hr>العمر: {age} • الطول: {height} سم • الوزن: {weight} كجم<br>الهدف: {goal}<br>BMI: {bmi}</div>""", unsafe_allow_html=True)
    with p2:
        st.markdown("### ⚙️ إعدادات")
        new_goal = st.selectbox("غير هدفك", list(MEALS.keys()), index=list(MEALS.keys()).index(goal))
        if st.button("حفظ هدفي 🎯", use_container_width=True):
            user["goal"]=new_goal; save_json(USERS_FILE,users); st.success("تم!"); st.rerun()
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🚪 تسجيل خروج", use_container_width=True):
            st.session_state.user=None; st.rerun()

st.markdown("<div style='text-align:center; color:#64748B; margin-top:30px;'>✨ YOMAK - يومك | صُنع بحب 💙</div>", unsafe_allow_html=True)
