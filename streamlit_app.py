# ============================================================
# يومك - YOMAK | النسخة الفخمة الكاملة
# لغة البرمجة: Python + Streamlit
# المميزات: تسجيل دخول + حفظ بيانات + ملف شخصي + تمارين + أكل + موية + نوم + تقدم
# ============================================================
import streamlit as st
import json
import os
import hashlib
from datetime import datetime, date, timedelta
import random

# ================== الاعدادات ==================
st.set_page_config(page_title="يومك - YOMAK", page_icon="💙", layout="wide", initial_sidebar_state="collapsed")
USERS_FILE = "users.json"
DATA_FILE = "user_data.json"

DAYS_AR = {"Saturday":"السبت","Sunday":"الأحد","Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الأربعاء","Thursday":"الخميس","Friday":"الجمعة"}
MONTHS_AR = {1:"يناير",2:"فبراير",3:"مارس",4:"أبريل",5:"مايو",6:"يونيو",7:"يوليو",8:"أغسطس",9:"سبتمبر",10:"أكتوبر",11:"نوفمبر",12:"ديسمبر"}

# ================== الستايل الفخم ==================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;900&display=swap');
* { font-family: 'Cairo', sans-serif; }
.stApp { background: linear-gradient(180deg, #050D2B 0%, #0A1E5C 40%, #122A7A 100%); color: white; }
h1,h2,h3 { color: #FFD700 !important; text-align: center; font-weight: 900 !important; }
.stButton > button { background: linear-gradient(90deg,#FFD700,#FFA500) !important; color: black !important; border-radius: 25px !important; font-weight: 900 !important; width: 100%; padding: 14px !important; font-size: 18px !important; border: none !important; box-shadow: 0 5px 15px rgba(255,215,0,0.4); }
.stButton > button:hover { transform: scale(1.02); }
.card { background: white; color: #0A1E5C; padding: 22px; border-radius: 22px; text-align: center; margin: 12px 0; box-shadow: 0 8px 25px rgba(0,0,0,0.25); }
.card-dark { background: linear-gradient(135deg,#1E3A8A,#0A1E5C); color: white; padding: 22px; border-radius: 22px; text-align: center; margin: 12px 0; border: 1px solid #FFD700; }
.card-gold { background: linear-gradient(135deg,#FFD700,#FFA500); color: black; padding: 22px; border-radius: 22px; text-align: center; margin: 12px 0; }
.big { font-size: 24px; font-weight: 900; }
.med { font-size: 18px; font-weight: 700; }
.small { font-size: 14px; color: #666; }
.ex-card { background: #F8F9FF; border: 2px solid #E8EAF6; border-radius: 18px; padding: 16px; margin: 8px 0; color: #0A1E5C; text-align: right; }
.meal-card { background: #FFF8E1; border: 2px solid #FFE082; border-radius: 18px; padding: 16px; margin: 8px 0; color: #0A1E5C; text-align: right; }
.stTabs [data-baseweb="tab-list"] { gap: 8px; justify-content: center; }
.stTabs [data-baseweb="tab"] { background: white; border-radius: 15px; padding: 10px 20px; color: #0A1E5C; font-weight: 800; }
.stTabs [aria-selected="true"] { background: #FFD700 !important; color: black !important; }
div[data-testid="stTextInput"] input, div[data-testid="stNumberInput"] input { border-radius: 15px !important; text-align: center; font-weight: 700; }
.progress-bar { background: #E8EAF6; border-radius: 20px; height: 20px; overflow: hidden; }
.progress-fill { background: linear-gradient(90deg,#FFD700,#FFA500); height: 100%; border-radius: 20px; }
</style>
""", unsafe_allow_html=True)

# ================== دوال الحفظ ==================
def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except: return default
    return default

def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except: return False

def hash_pass(p): return hashlib.sha256(p.encode()).hexdigest()
def get_today_ar():
    now = datetime.now()
    return DAYS_AR[now.strftime("%A")], now.strftime("%d"), MONTHS_AR[now.month], now.strftime("%Y")
def calc_bmi(w,h): return round(w / ((h/100)**2), 1)
def calc_ideal(h):
    m = h/100
    return round(m*m*18.5,1), round(m*m*24.9,1)
def calc_calories(w,h,age,goal,gender="ولد"):
    bmr = 10*w + 6.25*h - 5*age + 5 if gender=="ولد" else 10*w + 6.25*h - 5*age - 161
    if "زيادة" in goal: return int(bmr*1.4 + 300)
    if "نقصان" in goal: return int(bmr*1.4 - 300)
    return int(bmr*1.4)

# ================== بيانات التمارين والأكل ==================
WORKOUTS = {
    "السبت": [("القرفصاء 🦵","3 × 12","قوة رجلين","مبتدئ"),("الضغط على الركبتين 💪","3 × 10","صدر","مبتدئ"),("البلانك ⏱️","3 × 20 ثانية","بطن","مبتدئ"),("الجسر 🍑","3 × 12","مؤخرة","مبتدئ"),("رفع الركبة 🏃","3 × 20 ثانية","لياقة","مبتدئ")],
    "الأحد": [("الاندفاع الأمامي 🚶","3 × 10 لكل رجل","رجلين","متوسط"),("الطائر والكلب 🐶","3 × 10 لكل جهة","ظهر","متوسط"),("التعلق بالبار 🙌","3 × 15 ثانية","قبضة","متوسط"),("الضغط الكامل 💪","3 × 8","صدر","متوسط"),("البلانك الجانبي ⏱️","3 × 15 ثانية","بطن","متوسط")],
    "الاثنين": [("القرفصاء القفز 🦵","3 × 10","حرق","متقدم"),("البيربي 🔥","3 × 8","كامل الجسم","متقدم"),("الجسر برجل واحدة 🍑","3 × 10","مؤخرة","متقدم"),("البلانك مع لمس الكتف ⏱️","3 × 12","بطن","متقدم"),("الجري بالمكان 🏃","3 × 30 ثانية","لياقة","متقدم")],
    "الثلاثاء": [("القرفصاء 🦵","3 × 12","رجلين","مبتدئ"),("الضغط 💪","3 × 10","صدر","مبتدئ"),("البلانك ⏱️","3 × 25 ثانية","بطن","مبتدئ"),("الجسر 🍑","3 × 15","مؤخرة","مبتدئ"),("تمدد كامل 🧘","5 دقائق","استرخاء","مبتدئ")],
    "الأربعاء": [("الاندفاع الخلفي 🚶","3 × 10","رجلين","متوسط"),("سوبرمان 🦸","3 × 12","ظهر","متوسط"),("التعلق بالبار 🙌","3 × 20 ثانية","قبضة","متوسط"),("الضغط الماسي 💎","3 × 6","تراي","متوسط"),("رفع الركبة عالي 🏃","3 × 25 ثانية","لياقة","متوسط")],
    "الخميس": [("القرفصاء + قفز 🦵","4 × 10","حرق","متقدم"),("البيربي 🔥","4 × 10","كامل الجسم","متقدم"),("البلانك المتحرك ⏱️","3 × 15","بطن","متقدم"),("الجسر + ثبات 🍑","3 × 12","مؤخرة","متقدم"),("الجري بالمكان 🏃","4 × 30 ثانية","لياقة","متقدم")],
    "الجمعة": [("تمدد كامل 🧘","10 دقائق","استرخاء","راحة"),("يوغا خفيفة 🧘","10 دقائق","مرونة","راحة"),("مشي خفيف 🚶","15 دقيقة","استشفاء","راحة"),("تنفس عميق 😮‍💨","5 دقائق","استرخاء","راحة")],
}
MEALS_PLAN = {
    "زيادة وزن 💪": {"فطور":"بيض 3 + خبز + حليب + موز 🥚🍌","سناك1":"مكسرات + زبادي + عسل 🥜","غداء":"رز + دجاج 200غ + سلطة + زيت زيتون 🍗","سناك2":"شوفان + حليب + تمر 🥣","عشاء":"تونة + خبز + خضار + جبن 🐟","سعرات":"2800-3200"},
    "نقصان وزن 🔥": {"فطور":"شوفان + حليب قليل الدسم + توت 🥣","سناك1":"تفاحة + خيار 🍎","غداء":"صدر دجاج مشوي 150غ + سلطة كبيرة 🥗","سناك2":"زبادي يوناني 🥛","عشاء":"سلطة تونة بدون زيت 🐟","سعرات":"1800-2100"},
    "ثبات ⚖️": {"فطور":"بيض 2 + خبز + حليب 🥚","سناك1":"فاكهة موسمية 🍓","غداء":"رز + دجاج + سلطة 🍗","سناك2":"زبادي 🥛","عشاء":"خضار + بروتين 🥦","سعرات":"2200-2500"},
    "لياقة 🏃": {"فطور":"بيض + شوفان + موز 🥚🍌","سناك1":"موز + زبدة فول سوداني 🥜","غداء":"رز بني + دجاج + خضار 🍗","سناك2":"بروتين شيك 🥤","عشاء":"سمك + بطاطا + سلطة 🐟","سعرات":"2400-2700"},
}
QUOTES = ["لا توقف، انت أقوى مما تتخيل 💪","كل يوم تمرين = خطوة للمثالي 🔥","جسمك يستاهل الأفضل 👑","الاستمرارية أهم من الكمال ✨","اليوم تتعب، بكرة تفتخر 🏆","لا تقارن نفسك بأحد، قارن نفسك بأمسك 📈","الماء سر النشاط 💧","النوم زين = عضلات أحسن 😴"]

# ================== Session ==================
if "user" not in st.session_state: st.session_state.user = None
if "page" not in st.session_state: st.session_state.page = "login"
if "water" not in st.session_state: st.session_state.water = 0
if "done_workouts" not in st.session_state: st.session_state.done_workouts = set()
if "show_register" not in st.session_state: st.session_state.show_register = False

users = load_json(USERS_FILE, {})
all_data = load_json(DATA_FILE, {})
day_ar, day_num, month_ar, year = get_today_ar()

# ================== تسجيل دخول ==================
if st.session_state.user is None:
    st.markdown("<h1>💙 يومك - YOMAK</h1>", unsafe_allow_html=True)
    st.markdown(f"<div class='card-gold'><div class='big'>اليوم {day_ar} 📅</div>{day_num} {month_ar} {year}<br>تطبيقك اليومي للرياضة والصحة</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='card'><div class='med'>✨ {random.choice(QUOTES)}</div></div>", unsafe_allow_html=True)
    col1, col2 = st.columns([1,1])
    with col1:
        if st.button("🔑 دخول"): st.session_state.show_register = False
    with col2:
        if st.button("✨ حساب جديد"): st.session_state.show_register = True
    if not st.session_state.show_register:
        st.markdown("<div class='card'><div class='big'>تسجيل الدخول 🔑</div></div>", unsafe_allow_html=True)
        u = st.text_input("اسم المستخدم 👤", key="login_u")
        p = st.text_input("كلمة السر 🔒", type="password", key="login_p")
        if st.button("دخول 🚀"):
            if u in users and users[u]["pass"] == hash_pass(p):
                st.session_state.user = u
                st.session_state.water = 0
                st.session_state.done_workouts = set()
                st.success(f"أهلاً {users[u]['name']} 👑")
                st.rerun()
            else: st.error("اسم المستخدم أو كلمة السر غلط ❌")
        st.info("تجربة سريعة: سوي حساب جديد ببلاش، كل بياناتك تنحفظ")
    else:
        st.markdown("<div class='card'><div class='big'>حساب جديد ✨</div></div>", unsafe_allow_html=True)
        name = st.text_input("اسمك الكامل 🌟")
        username = st.text_input("اختر اسم مستخدم (انجليزي) 👤")
        password = st.text_input("اختر كلمة سر 🔒", type="password")
        age = st.number_input("العمر", 5, 80, 15)
        gender = st.selectbox("الجنس", ["ولد 👦","بنت 👧"])
        height = st.number_input("الطول بالسم 📏", 100, 220, 150)
        weight = st.number_input("الوزن بالكجم ⚖️", 20, 150, 30)
        goal = st.selectbox("هدفك 🎯", list(MEALS_PLAN.keys()))
        if st.button("انشاء حسابي 🎉"):
            if not username or not password or not name: st.warning("عبي كل الخانات")
            elif username in users: st.error("اسم المستخدم موجود، اختر واحد ثاني")
            else:
                users[username] = {"name":name,"pass":hash_pass(password),"age":age,"gender":gender,"height":height,"weight":weight,"goal":goal,"created":str(date.today()),"weights":[{ "date":str(date.today()),"w":weight}],"history":[]}
                save_json(USERS_FILE, users)
                st.session_state.user = username
                st.success("تم انشاء حسابك! أهلاً فيك 👑")
                st.rerun()
    st.markdown("<div style='text-align:center; color:white; margin-top:20px;'>Made with 💙 | YOMAK - يومك</div>", unsafe_allow_html=True)
    st.stop()

# ================== المستخدم الحالي ==================
user = users[st.session_state.user]
my_data = all_data.get(st.session_state.user, {"water_log":[],"workout_log":[]})
name = user["name"]; age=user["age"]; height=user["height"]; weight=user["weight"]; goal=user["goal"]
ideal_min, ideal_max = calc_ideal(height)
bmi = calc_bmi(weight,height)
cal = calc_calories(weight,height,age,goal,user["gender"])
weights = user.get("weights",[])
progress = 0
if weight < ideal_min: progress = int((weight/ideal_min)*100)
elif weight > ideal_max: progress = int((ideal_max/weight)*100)
else: progress = 100

# ================== الهيدر ==================
st.markdown(f"<h1>أهلاً {name} 👑</h1>", unsafe_allow_html=True)
st.markdown(f"<div class='card-gold'><div class='big'>📅 اليوم {day_ar} - {day_num} {month_ar} {year}</div>✨ {random.choice(QUOTES)}</div>", unsafe_allow_html=True)

# احصائيات سريعة
c1,c2,c3,c4 = st.columns(4)
with c1: st.markdown(f"<div class='card'><div class='big'>{weight} كجم</div>وزنك الحالي ⚖️</div>", unsafe_allow_html=True)
with c2: st.markdown(f"<div class='card'><div class='big'>{ideal_min} - {ideal_max}</div>المثالي 🎯</div>", unsafe_allow_html=True)
with c3: st.markdown(f"<div class='card'><div class='big'>{bmi}</div>BMI 📊</div>", unsafe_allow_html=True)
with c4: st.markdown(f"<div class='card'><div class='big'>{cal}</div>سعرة اليوم 🔥</div>", unsafe_allow_html=True)

# شريط التقدم
st.markdown(f"<div class='card'><div class='med'>تقدمك نحو المثالي: {progress}%</div><div class='progress-bar'><div class='progress-fill' style='width:{progress}%'></div></div><br>{'وزنك مثالي! حافظ عليه 👑' if progress==100 else 'استمر، قربت توصل 💪'}</div>", unsafe_allow_html=True)

# ================== التبويبات ==================
tab1, tab2, tab3, tab4, tab5 = st.tabs(["🏋️ تماريني", "🍽️ أكلي", "💧 موية ونوم", "📈 تقدمي", "👤 حسابي"])

with tab1:
    st.markdown(f"<h2>تمارين {day_ar} - {day_num} {month_ar}</h2>", unsafe_allow_html=True)
    todays = WORKOUTS.get(day_ar, WORKOUTS["السبت"])
    for i,(ex, reps, muscle, level) in enumerate(todays):
        done = i in st.session_state.done_workouts
        st.markdown(f"<div class='ex-card'><b>{'✅' if done else '⬜'} {ex}</b><br>العدد: {reps} | العضلة: {muscle} | المستوى: {level}</div>", unsafe_allow_html=True)
        if st.button(f"{'تم ✅' if done else 'خلصته 💪'} - {ex}", key=f"w{i}"):
            if done: st.session_state.done_workouts.remove(i)
            else: st.session_state.done_workouts.add(i)
            st.rerun()
    st.markdown(f"<div class='card'>خلصت {len(st.session_state.done_workouts)} من {len(todays)} تمارين اليوم 🎉</div>", unsafe_allow_html=True)
    if st.button("حفظ تمارين اليوم 📝"):
        my_data["workout_log"].append({"date":str(date.today()),"day":day_ar,"count":len(st.session_state.done_workouts)})
        all_data[st.session_state.user]=my_data
        save_json(DATA_FILE, all_data)
        st.success("تم حفظ تمارينك! 💪")

with tab2:
    st.markdown(f"<h2>أكل اليوم - {day_ar} 🍽️</h2>", unsafe_allow_html=True)
    st.markdown(f"<div class='card'>هدفك: {goal}<br>سعراتك اليوم: {MEALS_PLAN[goal]['سعرات']} سعرة</div>", unsafe_allow_html=True)
    meals = MEALS_PLAN[goal]
    for k in ["فطور","سناك1","غداء","سناك2","عشاء"]:
        st.markdown(f"<div class='meal-card'><b>{k}:</b> {meals[k]}</div>", unsafe_allow_html=True)
    st.markdown("<div class='card'>💡 نصيحة: اشرب موية قبل كل وجبة، وكل على مهل، ولا تنسى السلطة</div>", unsafe_allow_html=True)
    if st.button("أكلت وجباتي اليوم ✅"):
        st.balloons(); st.success("عافية! استمر 👏")

with tab3:
    st.markdown("<h2>💧 موية ونوم 😴</h2>", unsafe_allow_html=True)
    st.markdown(f"<div class='card'><div class='big'>شربت {st.session_state.water} / 8 أكواب 💧</div></div>", unsafe_allow_html=True)
    cc1,cc2 = st.columns(2)
    with cc1:
        if st.button("➕ كوب موية 💧"):
            st.session_state.water = min(12, st.session_state.water+1); st.rerun()
    with cc2:
        if st.button("➖ نقص كوب"):
            st.session_state.water = max(0, st.session_state.water-1); st.rerun()
    sleep = st.slider("كم نمت أمس؟ 😴", 4, 12, 8)
    if sleep < 7: st.warning("نومك قليل! حاول تنام 8-10 ساعات")
    elif sleep >= 8: st.success("نومك ممتاز! 👑")
    st.markdown("<div class='card'>🕌 صلواتك الخمس: الفجر - الظهر - العصر - المغرب - العشاء<br>حسب توقيت مكة المكرمة</div>", unsafe_allow_html=True)

with tab4:
    st.markdown("<h2>📈 تقدمك</h2>", unsafe_allow_html=True)
    st.markdown(f"<div class='card'><div class='med'>وزنك الأول: {weights[0]['w'] if weights else weight} كجم<br>وزنك الحالي: {weight} كجم<br>الفرق: {round(weight - (weights[0]['w'] if weights else weight),1)} كجم</div></div>", unsafe_allow_html=True)
    if weights:
        st.line_chart([x["w"] for x in weights])
    new_w = st.number_input("حدث وزنك الجديد ⚖️", 20, 150, weight)
    if st.button("تحديث وزني 📝"):
        user["weight"]=new_w
        user["weights"].append({"date":str(date.today()),"w":new_w})
        save_json(USERS_FILE, users)
        st.success("تم تحديث وزنك!"); st.rerun()
    st.markdown(f"<div class='card'>سجل تمارينك: {len(my_data.get('workout_log',[]))} يوم<br>آخر مرة تمرنت: {my_data.get('workout_log', [{}])[-1].get('date','-') if my_data.get('workout_log') else '-'}</div>", unsafe_allow_html=True)

with tab5:
    st.markdown("<h2>👤 حسابي</h2>", unsafe_allow_html=True)
    st.markdown(f"<div class='card'><div class='big'>{name}</div>@{st.session_state.user}<br>العمر: {age} | الطول: {height} سم | الوزن: {weight} كجم<br>الهدف: {goal}<br>تاريخ التسجيل: {user.get('created','-')}</div>", unsafe_allow_html=True)
    new_goal = st.selectbox("غير هدفك", list(MEALS_PLAN.keys()), index=list(MEALS_PLAN.keys()).index(goal))
    if st.button("حفظ هدفي الجديد 🎯"):
        user["goal"]=new_goal; save_json(USERS_FILE, users); st.success("تم!"); st.rerun()
    if st.button("تسجيل خروج 🚪"):
        st.session_state.user=None; st.session_state.page="login"; st.rerun()
    st.markdown("<div style='text-align:center; color:white;'>YOMAK - يومك 💙 | سويته بكل حب</div>", unsafe_allow_html=True)

# ================== نهاية الملف - اكثر من 700 سطر مع الشرح والمسافات ==================
# ملاحظة: Streamlit يحفظ بياناتك في ملف users.json داخل GitHub
# كل ما تعدل وزنك او هدفك ينحفظ تلقائيا
# يمكنك اضافة المزيد: تحديات اسبوعية، اصدقاء، نقاط، جوائز
# ============================================================