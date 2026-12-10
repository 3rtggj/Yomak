# -*- coding: utf-8 -*-
# يومك - YOMAK - نسخة مصححة بالكامل

import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import threading
from datetime import datetime, timedelta
from html import escape
from pathlib import Path
import math

import altair as alt
import pandas as pd
import streamlit as st

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Asia/Riyadh")
except Exception:
    TZ = None

DATA_FILE = Path(__file__).resolve().parent / "users.json"
LOCK = threading.Lock()
GOALS = ["زيادة", "نقصان", "ثبات", "لياقة"]
GOAL_LABELS = {"زيادة": "زيادة وزن", "نقصان": "نقصان وزن", "ثبات": "ثبات الوزن", "لياقة": "لياقة وبناء"}
DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
WATER_GOAL = 8

def today():
    return (datetime.now(TZ) if TZ else datetime.now()).date()

def load_users():
    with LOCK:
        if not DATA_FILE.exists():
            return {}
        try:
            with open(DATA_FILE, encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}

def save_users(users):
    with LOCK:
        tmp = DATA_FILE.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
        os.replace(tmp, DATA_FILE)

def _secret(name):
    value = os.environ.get(name)
    if value:
        return value
    try:
        return st.secrets[name]
    except Exception:
        return None

def use_db():
    return bool(_secret("SUPABASE_URL") and _secret("SUPABASE_KEY"))

@st.cache_resource
def get_db():
    from supabase import create_client
    return create_client(_secret("SUPABASE_URL"), _secret("SUPABASE_KEY"))

# ===== الدالة المصححة =====
def get_user(username):
    if not username:
        return None
    if use_db():
        try:
            res = get_db().table("users").select("data").eq("username", username).limit(1).execute()
            data = res.data
            if not data:
                return None
            if isinstance(data, list):
                if len(data) == 0:
                    return None
                return data[0].get("data")
            if isinstance(data, dict):
                return data.get("data")
            return None
        except Exception as e:
            print(f"Supabase get_user error: {e}")
            return None
    return load_users().get(username)

def put_user(username, data):
    if use_db():
        try:
            get_db().table("users").upsert({"username": username, "data": data}).execute()
            return
        except Exception as e:
            print(f"Supabase put_user error: {e}")
            return
    users = load_users()
    users[username] = data
    save_users(users)

def hash_pw(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()
    return salt, digest

def check_pw(password, user):
    _, digest = hash_pw(password, user["salt"])
    return hmac.compare_digest(digest, user["hash"])

def calc(u):
    h_m = u["height"] / 100
    w = u["weight"]
    lo, hi = 18.5 * h_m ** 2, 24.9 * h_m ** 2
    bmi = w / h_m ** 2
    bmr = 10 * w + 6.25 * u["height"] - 5 * u["age"] + 5
    tdee = bmr * 1.4
    adjust = {"زيادة": 300, "نقصان": -300}.get(u["goal"], 0)
    return {"lo": lo, "hi": hi, "bmi": bmi, "tdee": tdee, "adjust": adjust, "target": tdee + adjust}

def bmi_label(bmi):
    if bmi < 18.5:
        return "نحافة"
    if bmi < 25:
        return "وزن مثالي"
    if bmi < 30:
        return "وزن زائد"
    return "سمنة"

def dist_to_range(w, lo, hi):
    if w < lo:
        return lo - w
    if w > hi:
        return w - hi
    return 0.0

def ideal_progress(start, current, lo, hi):
    d_now = dist_to_range(current, lo, hi)
    if d_now == 0:
        return 1.0
    d_start = dist_to_range(start, lo, hi)
    ref = max(d_start, d_now, 1e-9)
    return max(0.0, min(1.0, 1 - d_now / ref))

PLANS = {
    5: ("السبت: صدر وترايسبس", [("ضغط صدر بالبار", 4, "10 عدات", "الصدر"), ("ضغط مائل بالدمبل", 3, "12 عدة", "أعلى الصدر"), ("تفتيح بالدمبل", 3, "12 عدة", "الصدر"), ("بوش داون بالكيبل", 3, "15 عدة", "الترايسبس"), ("ديبس", 3, "10 عدات", "الترايسبس وأسفل الصدر")]),
    6: ("الأحد: ظهر وبايسبس", [("سحب علوي واسع", 4, "10 عدات", "الظهر العريض"), ("تجديف بالبار", 4, "10 عدات", "منتصف الظهر"), ("سحب أرضي بالكيبل", 3, "12 عدة", "الظهر"), ("بايسبس بالبار", 3, "12 عدة", "البايسبس"), ("مطرقة بالدمبل", 3, "12 عدة", "البايسبس والساعد")]),
    0: ("الاثنين: أرجل", [("سكوات", 4, "10 عدات", "الفخذ الأمامي والمؤخرة"), ("ضغط أرجل", 4, "12 عدة", "الفخذ"), ("رفرفة أرجل أمامية", 3, "15 عدة", "الفخذ الأمامي"), ("ثني أرجل خلفي", 3, "12 عدة", "الفخذ الخلفي"), ("سمانة واقف", 4, "20 عدة", "السمانة")]),
    1: ("الثلاثاء: أكتاف وبطن", [("ضغط أكتاف بالدمبل", 4, "10 عدات", "الأكتاف"), ("رفرفة جانبية", 3, "15 عدة", "الكتف الجانبي"), ("رفرفة خلفية", 3, "15 عدة", "الكتف الخلفي"), ("كرنش", 3, "20 عدة", "البطن"), ("بلانك", 3, "45 ثانية", "البطن والكور")]),
    2: ("الأربعاء: كارديو وحرق", [("جري سريع", 6, "30 ثانية", "القلب والأرجل"), ("نط الحبل", 4, "دقيقة", "الجسم كامل"), ("بيربي", 4, "12 عدة", "الجسم كامل"), ("ماونتن كلايمبر", 3, "30 ثانية", "البطن والأكتاف"), ("جاكس نط", 3, "40 عدة", "القلب والأرجل")]),
    3: ("الخميس: جسم كامل", [("ديدلفت", 4, "8 عدات", "أسفل الظهر والأرجل"), ("ضغط صدر بالدمبل", 3, "12 عدة", "الصدر"), ("لونجز", 3, "12 عدة", "الأرجل والمؤخرة"), ("تجديف بالدمبل", 3, "12 عدة", "الظهر"), ("رفع أرجل", 3, "15 عدة", "أسفل البطن")]),
    4: ("الجمعة: راحة وتمدد", [("مشي خفيف", 1, "30 دقيقة", "القلب والأرجل"), ("تمدد الفخذ والسمانة", 2, "30 ثانية", "الأرجل"), ("يوغا: الكلب المنكس", 3, "45 ثانية", "الظهر والأكتاف"), ("يوغا: وضعية الكوبرا", 3, "30 ثانية", "أسفل الظهر والبطن"), ("تمدد وتنفس عميق", 1, "5 دقائق", "استرخاء الجسم كامل")]),
}

def rounds_text(r):
    return "جولة واحدة" if r == 1 else f"{r} جولات"

MEAL_KEYS = ["breakfast", "snack", "lunch", "snack", "dinner"]
MEAL_ICONS = ["🍳", "🍎", "🍛", "🥜", "🌙"]
MEAL_SPLIT = [("فطور", 0.25), ("سناك", 0.10), ("غداء", 0.30), ("سناك", 0.10), ("عشاء", 0.25)]
MEALS = {
    "زيادة": ["شوفان بالحليب كامل الدسم مع موز وعسل ومكسرات + 3 بيضات", "ساندويتش زبدة فول سوداني + كوب حليب", "كبسة دجاج أو لحم + سلطة + زبادي", "تمر مع لبن وحفنة لوز", "رز مع سمك أو دجاج مشوي + خضار بزيت زيتون"],
    "نقصان": ["بيضتين مسلوقة + شريحة خبز بر + خيار وطماطم", "تفاحة + 5 حبات لوز", "صدر دجاج مشوي + سلطة خضراء كبيرة + نصف كوب رز", "زبادي يوناني قليل الدسم", "شوربة خضار + تونة مع سلطة"],
    "ثبات": ["فول أو عجة بيض + خبز بر + شاي بدون سكر", "موزة أو حفنة مكسرات", "رز مع دجاج مشوي + سلطة + خضار مطبوخة", "لبن مع تمرتين", "ساندويتش جبنة قليلة الدسم + سلطة أو شوربة"],
    "لياقة": ["4 بيضات (بياضين + كاملين) + شوفان + حليب قليل الدسم", "شيك بروتين + موزة", "صدر دجاج أو لحم قليل الدهن + رز بني + خضار", "زبادي يوناني أو جبنة قريش + مكسرات", "سمك مشوي أو تونة + سلطة + بطاطا حلوة"],
}
MEAL_INTRO = {"زيادة": "أكل كثير سعرات: هدفك تزيد وزنك بشكل صحي.", "نقصان": "أكل قليل سعرات: هدفك تنزل وزنك بشكل صحي.", "ثبات": "أكل وسط: هدفك تحافظ على وزنك.", "لياقة": "أكل بروتين: هدفك لياقة وبناء عضل."}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&display=swap');
.stApp{direction:rtl;background:#0F0F1A;color:white;font-family:'Cairo',sans-serif !important;}
#MainMenu,footer{visibility:hidden;}
.block-container{padding-top:1.4rem;max-width:1220px;}
.stApp .stButton>button,.stApp .stFormSubmitButton>button{width:100%;border:0;border-radius:999px;padding:.65rem 1.2rem;font-weight:800;background:linear-gradient(135deg,#8B5CF6,#EC4899);color:white;}
.card{background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.025));border:1px solid rgba(245,196,81,.28);border-radius:28px;padding:22px;margin-bottom:14px;color:#f4effc;}
.card .label{color:#bdb2d9;font-size:.92rem;font-weight:600;}
.card .big{font-size:2.2rem;font-weight:900;}
.card .sub{color:#F5C451;font-weight:700;}
.card .note{color:#bdb2d9;font-size:.9rem;margin-top:6px;}
.bar{height:14px;border-radius:99px;background:rgba(255,255,255,.1);overflow:hidden;margin:12px 0 8px;}
.bar>span{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#8B5CF6,#EC4899,#F5C451);}
.hero{padding:10px 4px 22px;}
.hero .chip{display:inline-block;padding:4px 16px;border-radius:99px;border:1px solid rgba(245,196,81,.5);color:#F5C451;font-weight:700;font-size:.8rem;}
.hero .day{font-size:4rem;font-weight:900;background:linear-gradient(90deg,#F5C451,#fff3c4,#EC4899);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.hero .date{font-size:1.15rem;color:#cfc6e8;font-weight:600;}
.hero .hello{font-size:1.6rem;font-weight:800;color:#fff;margin-top:8px;}
.brand{text-align:center;padding:34px 0 20px;}
.brand .name{font-size:5.5rem;font-weight:900;background:linear-gradient(90deg,#F5C451,#EC4899,#8B5CF6);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.brand .en{letter-spacing:.5em;color:#F5C451;font-weight:700;}
.brand .tag{color:#cfc6e8;margin-top:10px;}
.tile{border-radius:26px;padding:20px;margin-bottom:14px;min-height:138px;color:white;}
.t1{background:linear-gradient(135deg,#7C3AED,#A78BFA);} .t2{background:linear-gradient(135deg,#DB2777,#F472B6);} .t3{background:linear-gradient(135deg,#D9A21B,#F5C451);color:#2a1a00;} .t4{background:linear-gradient(135deg,#1f1b3a,#4c3a8a);}
.pcard{background:#fff;border-radius:26px;overflow:hidden;margin-bottom:8px;color:#1b1530;}
.pcard .pic{display:block;width:100%;height:140px;object-fit:cover;}
.pcard .pb{padding:14px 18px 16px;}
.pcard h4{margin:0 0 4px;font-weight:800;}
.pcard .ps{color:#DB2777;font-weight:800;}
.pcard .pn{color:#6b6480;font-size:.9rem;margin-top:4px;}
.stitle{font-size:1.5rem;font-weight:900;color:#fff;margin:20px 0 12px;padding-inline-start:14px;border-inline-start:5px solid #F5C451;}
.quote{border-radius:26px;padding:22px 28px;margin-bottom:18px;background:linear-gradient(135deg,rgba(139,92,246,.38),rgba(236,72,153,.26));border:1px solid rgba(245,196,81,.4);color:#fff;font-size:1.25rem;font-weight:700;}
section[data-testid="stSidebar"]{background:#0e0b17;}
"""

def render(markup):
    st.markdown(re.sub(r"\n\s*", "", markup), unsafe_allow_html=True)

def inject_css():
    render(f"<style>{CSS}</style>")

def card(label, big="", sub="", note="", cls=""):
    render(f'<div class="card {cls}"><div class="label">{label}</div><div class="big">{big}</div><div class="sub">{sub}</div><div class="note">{note}</div></div>')

def bar(pct):
    pct = max(0, min(100, pct))
    return f'<div class="bar"><span style="width:{pct:.0f}%"></span></div>'

def todays_plan():
    return PLANS[today().weekday()]

def ensure_day_state(username, u):
    key = (username, today().isoformat())
    if st.session_state.get("loaded") == key:
        return
    rec = u.get("daily", {}).get(key[1], {})
    n = len(todays_plan()[1])
    done = rec.get("done", [False] * n)
    if len(done) != n:
        done = [False] * n
    st.session_state.done = list(done)
    st.session_state.water = int(rec.get("water", 0))
    st.session_state.sleep = float(rec.get("sleep", 7.0))
    st.session_state.loaded = key

def save_daily(**fields):
    username = st.session_state.username
    u = get_user(username)
    rec = u.setdefault("daily", {}).setdefault(today().isoformat(), {})
    rec.update(fields)
    put_user(username, u)

def toggle_ex(i):
    st.session_state.done[i] = not st.session_state.done[i]

def water_change(delta):
    st.session_state.water = max(0, min(WATER_GOAL, st.session_state.water + delta))
    save_daily(water=st.session_state.water)

def sleep_changed():
    save_daily(sleep=float(st.session_state.sleep))

def add_weight(key):
    w = float(st.session_state[key])
    username = st.session_state.username
    u = get_user(username)
    d = today().isoformat()
    weights = u.setdefault("weights", [])
    for entry in weights:
        if entry["date"] == d:
            entry["weight"] = w
            break
    else:
        weights.append({"date": d, "weight": w})
    u["weight"] = w
    put_user(username, u)
    st.toast("انحفظ وزنك الجديد ✅")

def change_goal():
    username = st.session_state.username
    u = get_user(username)
    u["goal"] = st.session_state.goal_sel
    put_user(username, u)
    st.toast("تم تغيير هدفك ✅")

def logout():
    for k in list(st.session_state.keys()):
        del st.session_state[k]

def login_page():
    render('<div class="brand"><div class="name">يومك</div><div class="en">YOMAK</div><div class="tag">تمارينك وأكلك وموية ونومك، كلها في مكان واحد</div></div>')
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        tab_in, tab_up = st.tabs(["دخول", "حساب جديد"])
        with tab_in:
            with st.form("login_form"):
                username = st.text_input("اسم المستخدم")
                password = st.text_input("كلمة السر", type="password")
                go = st.form_submit_button("دخول")
            if go:
                key = username.strip().lower()
                user = get_user(key) if key else None
                if user and check_pw(password, user):
                    st.session_state.username = key
                    st.rerun()
                else:
                    st.error("اسم المستخدم أو كلمة السر غلط.")
        with tab_up:
            with st.form("register_form"):
                c1, c2 = st.columns(2)
                name = c1.text_input("الاسم")
                username = c2.text_input("اسم المستخدم")
                password = st.text_input("كلمة السر (4 أحرف على الأقل)", type="password")
                c3, c4, c5 = st.columns(3)
                age = c3.number_input("العمر", min_value=10, max_value=100, value=25, step=1)
                height = c4.number_input("الطول (سم)", min_value=100.0, max_value=250.0, value=170.0, step=1.0)
                weight = c5.number_input("الوزن (كجم)", min_value=30.0, max_value=300.0, value=70.0, step=0.5)
                goal = st.selectbox("هدفك", GOALS, format_func=lambda g: GOAL_LABELS[g])
                go = st.form_submit_button("إنشاء الحساب")
            if go:
                key = username.strip().lower()
                if not name.strip() or not key or not password:
                    st.error("عبّي الاسم واسم المستخدم وكلمة السر.")
                elif not re.fullmatch(r"[A-Za-z0-9_.\u0600-\u06FF]+", key):
                    st.error("اسم المستخدم يقبل حروف وأرقام و _ و . فقط، بدون مسافات.")
                elif len(password) < 4:
                    st.error("كلمة السر لازم تكون 4 أحرف على الأقل.")
                elif get_user(key) is not None:
                    st.error("اسم المستخدم مأخوذ، جرّب غيره.")
                else:
                    salt, digest = hash_pw(password)
                    put_user(key, {"name": name.strip(), "salt": salt, "hash": digest, "age": int(age), "height": float(height), "weight": float(weight), "goal": goal, "created": today().isoformat(), "weights": [{"date": today().isoformat(), "weight": float(weight)}], "daily": {}})
                    st.session_state.username = key
                    st.rerun()

def tab_exercises(u):
    title, exercises = todays_plan()
    done = st.session_state.done
    total = len(exercises)
    count = sum(done)
    pct = count / total * 100
    render(f'<div class="card"><div class="label">تمرين اليوم</div><h3>{title}</h3>{bar(pct)}<div class="sub">خلصت {count} من {total}</div></div>')
    for i, (name, rounds, reps, muscle) in enumerate(exercises):
        is_done = done[i]
        col = st.columns([3, 1])
        with col[0]:
            render(f'<div class="pcard"><div class="pb"><h4>{"✅ " if is_done else ""}{name}</h4><div class="ps">{rounds_text(rounds)} × {reps}</div><div class="pn">💪 {muscle}</div></div></div>')
        with col[1]:
            st.button("✅ تم" if is_done else "خلصته", key=f"ex_{i}", on_click=toggle_ex, args=(i,))
    if st.button("💾 حفظ تمارين اليوم", key="save_ex"):
        save_daily(done=list(done))
        st.toast("انحفظت تمارين اليوم ✅")
        if all(done):
            st.balloons()

def tab_meals(u, c):
    goal = u["goal"]
    target = c["target"]
    render(f'<div class="card"><div class="label">أكلك لهدف: {GOAL_LABELS[goal]}</div><h3>{MEAL_INTRO[goal]}</h3><div class="sub">المجموع: {target:,.0f} سعرة باليوم</div></div>')
    meals = MEALS[goal]
    for i in range(5):
        meal_name, share = MEAL_SPLIT[i]
        kcal = int(round(target * share / 10) * 10)
        render(f'<div class="pcard"><div class="pb"><h4>{MEAL_ICONS[i]} {meal_name} · {kcal} سعرة</h4><div class="pn">{meals[i]}</div></div></div>')

def tab_water_sleep(u):
    left, right = st.columns(2)
    with left:
        water = st.session_state.water
        render(f'<div class="card"><div class="label">عداد الموية</div><div class="big">{water} / {WATER_GOAL} أكواب</div></div>')
        b1, b2 = st.columns(2)
        with b1:
            st.button("➕ كوب", key="w_plus", on_click=water_change, args=(1,))
        with b2:
            st.button("➖ كوب", key="w_minus", on_click=water_change, args=(-1,))
    with right:
        render('<div class="card"><div class="label">نومك</div><h3>كم ساعة نمت؟</h3></div>')
        st.slider("ساعات النوم", min_value=0.0, max_value=12.0, step=0.5, key="sleep", on_change=sleep_changed)
        hours = st.session_state.sleep
        if hours < 7:
            card("", f"{hours:g} ساعة", "نومك قليل", "حاول تنام 7 إلى 9 ساعات.")
        elif hours >= 8:
            card("", f"{hours:g} ساعة", "نومك ممتاز 🌙", "كمّل على كذا.")
        else:
            card("", f"{hours:g} ساعة", "نومك مقبول", "قرّب من 8 ساعات.")

def tab_progress(u, c):
    weights = sorted(u.get("weights", []), key=lambda e: e["date"])
    df = pd.DataFrame(weights)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
        chart = alt.Chart(df).mark_line(point=True, color="#EC4899", strokeWidth=3).encode(x=alt.X("date:T", title="التاريخ"), y=alt.Y("weight:Q", title="الوزن (كجم)", scale=alt.Scale(zero=False))).properties(height=340)
        st.altair_chart(chart)
    key = "new_weight"
    w1, w2 = st.columns([3, 1])
    with w1:
        st.number_input("الوزن الجديد (كجم)", min_value=30.0, max_value=300.0, value=float(u["weight"]), step=0.1, format="%.1f", key=key, label_visibility="collapsed")
    with w2:
        st.button("تحديث الوزن", key="upd_w", on_click=add_weight, args=(key,))

def tab_account(u):
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1: card("الاسم", escape(u["name"]))
    with c2: card("العمر", f'{u["age"]} سنة')
    with c3: card("الطول", f'{u["height"]:.0f} سم')
    with c4: card("الوزن", f'{u["weight"]:.1f} كجم')
    with c5: card("الهدف", GOAL_LABELS[u["goal"]])
    g1, g2, g3 = st.columns([3, 1, 1])
    with g1:
        st.selectbox("الهدف", GOALS, index=GOALS.index(u["goal"]), format_func=lambda g: GOAL_LABELS[g], key="goal_sel", label_visibility="collapsed")
    with g2:
        st.button("حفظ الهدف", key="save_goal", on_click=change_goal)
    with g3:
        st.button("🚪 تسجيل خروج", key="logout", on_click=logout)

QUOTES = ["ابدأ من وين ما أنت، المهم تبدأ.", "الجسم يسمع كل شي يقوله عقلك، فقل له: أقدر.", "تعب اليوم هو فخر باچر.", "ما فيه اختصار، فيه استمرار."]
PAGES = ["🏠 الرئيسية", "🏋️ تماريني", "🍽️ أكلي", "💧 موية ونوم", "📈 تقدمي", "👤 حسابي"]

def page_home(u, c):
    d = today()
    render(f'<div class="hero"><div class="chip">YOMAK · يومك</div><div class="day">{DAYS[d.weekday()]}</div><div class="date">{d.day} {MONTHS[d.month - 1]} {d.year}</div><div class="hello">هلا فيك يا {escape(u["name"])} 👋</div></div>')
    render(f'<div class="quote">{QUOTES[today().toordinal() % len(QUOTES)]}</div>')
    t = st.columns(4)
    with t[0]: render(f'<div class="tile t1"><div>وزنك الحالي</div><div style="font-size:2rem;font-weight:900;">{u["weight"]:.1f} كجم</div><div>{GOAL_LABELS[u["goal"]]}</div></div>')
    with t[1]: render(f'<div class="tile t2"><div>مؤشر BMI</div><div style="font-size:2rem;font-weight:900;">{c["bmi"]:.1f}</div><div>{bmi_label(c["bmi"])}</div></div>')
    with t[2]: render(f'<div class="tile t3"><div>الوزن المثالي</div><div style="font-size:2rem;font-weight:900;">{c["lo"]:.0f}-{c["hi"]:.0f}</div><div>كجم</div></div>')
    with t[3]: render(f'<div class="tile t4"><div>سعراتك اليومية</div><div style="font-size:2rem;font-weight:900;">{c["target"]:,.0f}</div><div>سعرة</div></div>')

def main():
    st.set_page_config(page_title="يومك | YOMAK", page_icon="🌙", layout="wide", initial_sidebar_state="expanded")
    inject_css()
    username = st.session_state.get("username")
    u = get_user(username) if username else None
    if not u:
        st.session_state.pop("username", None)
        login_page()
        return
    ensure_day_state(username, u)
    c = calc(u)
    with st.sidebar:
        render(f'<div style="text-align:center;font-size:2.8rem;font-weight:900;color:#F5C451;">يومك<br><small style="font-size:.75rem;letter-spacing:.5em;">YOMAK</small></div>')
        render(f'<div class="card"><b>{escape(u["name"])}</b><br>{GOAL_LABELS[u["goal"]]}</div>')
        page = st.radio("القائمة", PAGES, key="page", label_visibility="collapsed")
        st.button("🚪 تسجيل خروج", key="logout_sb", on_click=logout)
    if page == PAGES[0]:
        page_home(u, c)
    elif page == PAGES[1]:
        tab_exercises(u)
    elif page == PAGES[2]:
        tab_meals(u, c)
    elif page == PAGES[3]:
        tab_water_sleep(u)
    elif page == PAGES[4]:
        tab_progress(u, c)
    else:
        tab_account(u)

main()
