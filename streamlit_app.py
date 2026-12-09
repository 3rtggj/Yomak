# -*- coding: utf-8 -*-
"""
يومك - YOMAK
تطبيق يومي للتمارين والأكل والموية والنوم.
التشغيل:  streamlit run app.py
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import threading
from datetime import datetime
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

try:
    from zoneinfo import ZoneInfo

    TZ = ZoneInfo("Asia/Riyadh")
except Exception:  # لو المكتبة ما لقت المنطقة الزمنية نستخدم وقت الجهاز
    TZ = None

# ----------------------------------------------------------------------------
# إعدادات عامة
# ----------------------------------------------------------------------------
DATA_FILE = Path(__file__).resolve().parent / "users.json"
LOCK = threading.Lock()

GOALS = ["زيادة", "نقصان", "ثبات", "لياقة"]
GOAL_LABELS = {
    "زيادة": "زيادة وزن",
    "نقصان": "نقصان وزن",
    "ثبات": "ثبات الوزن",
    "لياقة": "لياقة وبناء",
}

DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
MONTHS = [
    "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
]

WATER_GOAL = 8


def today():
    return (datetime.now(TZ) if TZ else datetime.now()).date()


# ----------------------------------------------------------------------------
# حفظ البيانات في users.json
# ----------------------------------------------------------------------------
def load_users():
    with LOCK:
        if not DATA_FILE.exists():
            return {}
        try:
            with open(DATA_FILE, encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            # الملف تالف: نحفظ نسخة منه قبل لا نكتب فوقه
            shutil.copy(DATA_FILE, DATA_FILE.with_suffix(".json.bak"))
            return {}
        except OSError:
            return {}


def save_users(users):
    with LOCK:
        tmp = DATA_FILE.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
        os.replace(tmp, DATA_FILE)  # كتابة آمنة: ما يضيع الملف لو انقطع الكتابة


def hash_pw(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000
    ).hex()
    return salt, digest


def check_pw(password, user):
    _, digest = hash_pw(password, user["salt"])
    return hmac.compare_digest(digest, user["hash"])


# ----------------------------------------------------------------------------
# الحسابات
# ----------------------------------------------------------------------------
def calc(u):
    h_m = u["height"] / 100
    w = u["weight"]
    lo, hi = 18.5 * h_m ** 2, 24.9 * h_m ** 2
    bmi = w / h_m ** 2
    bmr = 10 * w + 6.25 * u["height"] - 5 * u["age"] + 5
    tdee = bmr * 1.4
    adjust = {"زيادة": 300, "نقصان": -300}.get(u["goal"], 0)
    return {"lo": lo, "hi": hi, "bmi": bmi, "tdee": tdee, "adjust": adjust,
            "target": tdee + adjust}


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
:root{--purple:#8B5CF6;--pink:#EC4899;--gold:#F5C451;--ink:#1b1530;--soft:#6b6480;}
.stApp{direction:rtl;background:radial-gradient(1100px 520px at 90% -10%,rgba(139,92,246,.24),transparent 60%),radial-gradient(900px 480px at 0% 0%,rgba(236,72,153,.15),transparent 55%),#07060d;}
#MainMenu,footer,header{visibility:hidden;}
.block-container{padding-top:1.6rem;max-width:1200px;}
.stApp,.stApp p,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp button,.stApp input,.stApp textarea,.stApp li,.stMarkdown,.stMarkdown *{font-family:'Cairo',sans-serif !important;}
.stApp label p{color:#d9d4ea;font-weight:600;}
.stApp input,.stApp [data-baseweb="select"]>div{border-radius:12px !important;}
div[data-testid="stSlider"]{direction:ltr;}
div[data-testid="stSlider"] label{direction:rtl;}
.stApp .stButton>button,.stApp .stFormSubmitButton>button{width:100%;border:0;border-radius:14px;padding:.6rem 1rem;font-weight:700;background:linear-gradient(135deg,#8B5CF6,#EC4899);}
.stApp .stButton>button p,.stApp .stFormSubmitButton>button p{color:#fff !important;font-weight:700;}
.stApp .stButton>button:hover,.stApp .stFormSubmitButton>button:hover{filter:brightness(1.12);color:#fff;}
.stTabs [data-baseweb="tab-list"]{gap:8px;background:rgba(255,255,255,.05);padding:6px;border-radius:18px;}
.stTabs button[data-baseweb="tab"]{border-radius:13px;padding:8px 20px;height:auto;color:#d9d4ea;}
.stTabs button[data-baseweb="tab"] p{color:inherit !important;font-weight:700;}
.stTabs button[data-baseweb="tab"][aria-selected="true"]{background:linear-gradient(135deg,#8B5CF6,#EC4899);color:#fff;}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{display:none;}
.card{position:relative;overflow:hidden;background:#fff;border-radius:22px;padding:22px 20px 16px;margin-bottom:12px;box-shadow:0 12px 32px rgba(0,0,0,.4);}
.card::before{content:"";position:absolute;inset:0 0 auto 0;height:6px;background:linear-gradient(90deg,#8B5CF6,#EC4899,#F5C451);}
.card,.card *{color:var(--ink);}
.card .label{color:var(--soft);font-size:.92rem;font-weight:600;}
.card .big{font-size:2.1rem;font-weight:900;line-height:1.2;color:#6D28D9;}
.card .sub{color:#DB2777;font-weight:700;margin-top:2px;}
.card h3,.card h4{margin:2px 0 6px;font-weight:800;}
.card .note{color:var(--soft);font-size:.88rem;margin-top:6px;}
.card.done{outline:3px solid #F5C451;}
.card.good::before{background:linear-gradient(90deg,#10B981,#F5C451);}
.card.warn::before{background:linear-gradient(90deg,#EF4444,#EC4899);}
.bar{height:16px;border-radius:99px;background:#ece8f6;overflow:hidden;margin:10px 0 6px;}
.bar>span{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#8B5CF6,#EC4899,#F5C451);}
.hero{padding:6px 4px 18px;}
.hero .day{font-size:3rem;font-weight:900;line-height:1.1;color:#F5C451;}
.hero .date{font-size:1.1rem;color:#cfc8e6;font-weight:600;}
.hero .hello{font-size:1.5rem;font-weight:700;color:#fff;margin-top:6px;}
.brand{text-align:center;padding:30px 0 18px;}
.brand .name{font-size:4rem;font-weight:900;color:#F5C451;line-height:1;}
.brand .en{letter-spacing:.35em;color:#EC4899;font-weight:700;}
.brand .tag{color:#cfc8e6;margin-top:10px;}
.cups{font-size:1.7rem;letter-spacing:2px;margin:8px 0;}
.cups span{display:inline-block;}
div[data-testid="stArrowVegaLiteChart"],div[data-testid="stVegaLiteChart"]{border-radius:22px;overflow:hidden;}
"""


def render(markup):
    """يعرض HTML بعد حذف الأسطر الفاضية (عشان ماركداون ما يخرب الكود)."""
    st.markdown(re.sub(r"\n\s*", "", markup), unsafe_allow_html=True)


def inject_css():
    render(f"<style>{CSS}</style>")


def card(label, big="", sub="", note="", cls=""):
    parts = [f'<div class="card {cls}">']
    if label:
        parts.append(f'<div class="label">{label}</div>')
    if big:
        parts.append(f'<div class="big">{big}</div>')
    if sub:
        parts.append(f'<div class="sub">{sub}</div>')
    if note:
        parts.append(f'<div class="note">{note}</div>')
    parts.append("</div>")
    render("".join(parts))


def bar(pct):
    pct = max(0, min(100, pct))
    return f'<div class="bar"><span style="width:{pct:.0f}%"></span></div>'


# ----------------------------------------------------------------------------
# حالة اليوم + الدوال المساعدة
# ----------------------------------------------------------------------------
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
    users = load_users()
    u = users[st.session_state.username]
    rec = u.setdefault("daily", {}).setdefault(today().isoformat(), {})
    rec.update(fields)
    save_users(users)


def toggle_ex(i):
    st.session_state.done[i] = not st.session_state.done[i]


def water_change(delta):
    st.session_state.water = max(0, min(WATER_GOAL, st.session_state.water + delta))
    save_daily(water=st.session_state.water)


def sleep_changed():
    save_daily(sleep=float(st.session_state.sleep))


def add_weight(key):
    w = float(st.session_state[key])
    users = load_users()
    u = users[st.session_state.username]
    d = today().isoformat()
    weights = u.setdefault("weights", [])
    for entry in weights:
        if entry["date"] == d:
            entry["weight"] = w
            break
    else:
        weights.append({"date": d, "weight": w})
    u["weight"] = w
    save_users(users)
    st.toast("انحفظ وزنك الجديد ✅")


def change_goal():
    users = load_users()
    users[st.session_state.username]["goal"] = st.session_state.goal_sel
    save_users(users)
    st.toast("تم تغيير هدفك ✅")


def logout():
    for k in list(st.session_state.keys()):
        del st.session_state[k]


# ----------------------------------------------------------------------------
# صفحة الدخول والتسجيل
# ----------------------------------------------------------------------------
def login_page(users):
    render(
        '<div class="brand"><div class="name">يومك</div><div class="en">YOMAK</div>'
        '<div class="tag">تمارينك وأكلك وموية ونومك، كلها في مكان واحد</div></div>'
    )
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
                user = users.get(key)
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
                elif key in users:
                    st.error("اسم المستخدم مأخوذ، جرّب غيره.")
                else:
                    salt, digest = hash_pw(password)
                    users[key] = {
                        "name": name.strip(),
                        "salt": salt,
                        "hash": digest,
                        "age": int(age),
                        "height": float(height),
                        "weight": float(weight),
                        "goal": goal,
                        "created": today().isoformat(),
                        "weights": [{"date": today().isoformat(), "weight": float(weight)}],
                        "daily": {},
                    }
                    save_users(users)
                    st.session_state.username = key
                    st.rerun()


# ----------------------------------------------------------------------------
# الصفحة الرئيسية
# ----------------------------------------------------------------------------
def home_header(u, c):
    d = today()
    render(
        f'<div class="hero"><div class="day">{DAYS[d.weekday()]}</div>'
        f'<div class="date">{d.day} {MONTHS[d.month - 1]} {d.year}</div>'
        f'<div class="hello">هلا فيك يا {escape(u["name"])} 👋</div></div>'
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        card("وزنك الحالي", f'{u["weight"]:.1f} كجم', GOAL_LABELS[u["goal"]])
    with c2:
        card("مؤشر كتلة الجسم BMI", f'{c["bmi"]:.1f}', bmi_label(c["bmi"]))
    with c3:
        card("الوزن المثالي", f'{c["lo"]:.0f} - {c["hi"]:.0f}', "كجم")
    with c4:
        adj = c["adjust"]
        note = f'{adj:+d} سعرة حسب هدفك' if adj else "بدون زيادة أو نقصان"
        card("سعراتك اليومية", f'{c["target"]:,.0f}', "سعرة", note)

    weights = u.get("weights") or [{"weight": u["weight"]}]
    pct = ideal_progress(weights[0]["weight"], u["weight"], c["lo"], c["hi"]) * 100
    gap = dist_to_range(u["weight"], c["lo"], c["hi"])
    if gap == 0:
        msg = "🎉 وزنك داخل المدى المثالي"
    elif u["weight"] < c["lo"]:
        msg = f"باقي {gap:.1f} كجم وتوصل للمدى المثالي (زيادة)"
    else:
        msg = f"باقي {gap:.1f} كجم وتوصل للمدى المثالي (نقصان)"
    render(
        f'<div class="card"><div class="label">قربك من الوزن المثالي</div>'
        f'<div class="big">{pct:.0f}%</div>{bar(pct)}<div class="sub">{msg}</div></div>'
    )


# ----------------------------------------------------------------------------
# الأقسام الخمسة
# ----------------------------------------------------------------------------
def tab_exercises(u):
    title, exercises = todays_plan()
    done = st.session_state.done
    total = len(exercises)
    count = sum(done)
    pct = count / total * 100

    render(
        f'<div class="card"><div class="label">تمرين اليوم</div><h3>{title}</h3>{bar(pct)}'
        f'<div class="sub">خلصت {count} من {total}</div></div>'
    )

    for start in range(0, total, 3):
        cols = st.columns(3)
        for j, col in enumerate(cols):
            i = start + j
            if i >= total:
                break
            name, rounds, reps, muscle = exercises[i]
            is_done = done[i]
            cls = "done" if is_done else ""
            mark = "✅ " if is_done else ""
            with col:
                render(
                    f'<div class="card {cls}"><div class="label">العضلة: {muscle}</div>'
                    f'<h4>{mark}{name}</h4>'
                    f'<div class="sub">{rounds_text(rounds)} × {reps}</div></div>'
                )
                st.button(
                    "✅ تم" if is_done else "خلصته",
                    key=f"ex_{i}",
                    on_click=toggle_ex,
                    args=(i,),
                )

    saved = u.get("daily", {}).get(today().isoformat(), {}).get("done")
    s1, s2 = st.columns([1, 2])
    with s1:
        if st.button("💾 حفظ تمارين اليوم", key="save_ex"):
            save_daily(done=list(done))
            st.toast("انحفظت تمارين اليوم ✅")
            saved = list(done)
    with s2:
        if saved != list(done):
            st.caption("فيه تغييرات ما انحفظت لسه")
        else:
            st.caption("تمارين اليوم محفوظة")


def tab_meals(u, c):
    goal = u["goal"]
    target = c["target"]
    extra = ""
    if goal == "لياقة":
        extra = f' هدفك من البروتين تقريباً {u["weight"] * 2:.0f} جم باليوم.'
    render(
        f'<div class="card"><div class="label">أكلك لهدف: {GOAL_LABELS[goal]}</div>'
        f'<h3>{MEAL_INTRO[goal]}</h3>'
        f'<div class="sub">المجموع: {target:,.0f} سعرة باليوم</div>'
        f'<div class="note">الكميات تقريبية، عدّل الحصة عشان تقرب من سعرات كل وجبة.{extra}</div></div>'
    )
    meals = MEALS[goal]
    for start in range(0, 5, 3):
        cols = st.columns(3)
        for j, col in enumerate(cols):
            i = start + j
            if i >= 5:
                break
            meal_name, share = MEAL_SPLIT[i]
            kcal = int(round(target * share / 10) * 10)
            with col:
                card(meal_name, f"{kcal} سعرة", "", meals[i])


def tab_water_sleep():
    left, right = st.columns(2)

    with left:
        water = st.session_state.water
        cups = "".join(
            f'<span style="opacity:{1 if k < water else .18}">🥛</span>'
            for k in range(WATER_GOAL)
        )
        cls = "good" if water >= WATER_GOAL else ""
        sub = "🎉 كملت هدف الموية" if water >= WATER_GOAL else "اشرب موية، جسمك يحتاجها"
        render(
            f'<div class="card {cls}"><div class="label">عداد الموية</div>'
            f'<div class="big">{water} / {WATER_GOAL} أكواب</div>'
            f'<div class="cups">{cups}</div><div class="sub">{sub}</div></div>'
        )
        b1, b2 = st.columns(2)
        with b1:
            st.button("➕ كوب", key="w_plus", on_click=water_change, args=(1,))
        with b2:
            st.button("➖ كوب", key="w_minus", on_click=water_change, args=(-1,))

    with right:
        render('<div class="card"><div class="label">نومك</div><h3>كم ساعة نمت؟</h3></div>')
        st.slider(
            "ساعات النوم", min_value=0.0, max_value=12.0, step=0.5,
            key="sleep", on_change=sleep_changed,
        )
        hours = st.session_state.sleep
        if hours < 7:
            card("", f"{hours:g} ساعة", "نومك قليل", "حاول تنام 7 إلى 9 ساعات.", "warn")
        elif hours >= 8:
            card("", f"{hours:g} ساعة", "نومك ممتاز 🌙", "كمّل على كذا.", "good")
        else:
            card("", f"{hours:g} ساعة", "نومك مقبول", "قرّب من 8 ساعات عشان يكون ممتاز.")


def tab_progress(u, c):
    weights = sorted(u.get("weights", []), key=lambda e: e["date"])
    df = pd.DataFrame(weights)
    df["date"] = pd.to_datetime(df["date"])

    first, last = weights[0]["weight"], weights[-1]["weight"]
    diff = last - first
    c1, c2, c3 = st.columns(3)
    with c1:
        card("أول وزن", f"{first:.1f} كجم")
    with c2:
        card("وزنك الحالي", f"{last:.1f} كجم")
    with c3:
        card("التغيّر", f"{diff:+.1f} كجم", f"من أول يوم سجّلت فيه")

    band = pd.DataFrame({"y": [c["lo"], c["hi"]]})
    y_axis = alt.Y("weight:Q", title="الوزن (كجم)", scale=alt.Scale(zero=False))
    line = (
        alt.Chart(df)
        .mark_line(point=True, color="#8B5CF6", strokeWidth=3)
        .encode(
            x=alt.X("date:T", title="التاريخ", axis=alt.Axis(format="%d/%m")),
            y=y_axis,
            tooltip=[
                alt.Tooltip("date:T", title="التاريخ", format="%Y-%m-%d"),
                alt.Tooltip("weight:Q", title="الوزن", format=".1f"),
            ],
        )
    )
    rules = (
        alt.Chart(band)
        .mark_rule(color="#F5C451", strokeDash=[6, 4], strokeWidth=2)
        .encode(y=alt.Y("y:Q", scale=alt.Scale(zero=False)))
    )
    chart = alt.layer(rules, line).properties(height=340, padding=16).configure(background="#ffffff")
    st.altair_chart(chart, theme=None)
    st.caption("الخط الذهبي المتقطع يمثل حدود الوزن المثالي لطولك.")

    render('<div class="card"><div class="label">وزن جديد</div><h4>سجّل وزنك اليوم</h4></div>')
    key = "new_weight"
    w1, w2 = st.columns([3, 1])
    with w1:
        st.number_input(
            "الوزن الجديد (كجم)", min_value=30.0, max_value=300.0,
            value=float(u["weight"]), step=0.1, format="%.1f",
            key=key, label_visibility="collapsed",
        )
    with w2:
        st.button("تحديث الوزن", key="upd_w", on_click=add_weight, args=(key,))


def tab_account(u):
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        card("الاسم", escape(u["name"]))
    with c2:
        card("العمر", f'{u["age"]} سنة')
    with c3:
        card("الطول", f'{u["height"]:.0f} سم')
    with c4:
        card("الوزن", f'{u["weight"]:.1f} كجم')
    with c5:
        card("الهدف", GOAL_LABELS[u["goal"]])

    render('<div class="card"><div class="label">إعدادات</div><h4>غيّر هدفك</h4></div>')
    g1, g2, g3 = st.columns([3, 1, 1])
    with g1:
        st.selectbox(
            "الهدف", GOALS, index=GOALS.index(u["goal"]),
            format_func=lambda g: GOAL_LABELS[g],
            key="goal_sel", label_visibility="collapsed",
        )
    with g2:
        st.button("حفظ الهدف", key="save_goal", on_click=change_goal)
    with g3:
        st.button("🚪 تسجيل خروج", key="logout", on_click=logout)


# ----------------------------------------------------------------------------
# التشغيل
# ----------------------------------------------------------------------------
def main():
    st.set_page_config(page_title="يومك | YOMAK", page_icon="🌙", layout="wide")
    inject_css()

    users = load_users()
    username = st.session_state.get("username")
    if not username or username not in users:
        st.session_state.pop("username", None)
        login_page(users)
        return

    u = users[username]
    ensure_day_state(username, u)
    c = calc(u)

    home_header(u, c)

    t1, t2, t3, t4, t5 = st.tabs(["🏋️ تماريني", "🍽️ أكلي", "💧 موية ونوم", "📈 تقدمي", "👤 حسابي"])
    with t1:
        tab_exercises(u)
    with t2:
        tab_meals(u, c)
    with t3:
        tab_water_sleep()
    with t4:
        tab_progress(u, c)
    with t5:
        tab_account(u)


main()
