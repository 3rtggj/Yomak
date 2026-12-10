# -*- coding: utf-8 -*-
"""
يومك - YOMAK
تطبيق يومي للتمارين والأكل والموية والنوم.
التشغيل محلياً:  streamlit run app.py

التخزين:
- لو فيه مفاتيح Supabase في الأسرار (secrets) → يحفظ في قاعدة بيانات دائمة (للنشر).
- لو ما فيه → يحفظ في users.json (للتجربة على جهازك فقط).
"""

import base64
import hashlib
import math
from functools import lru_cache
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
# حفظ البيانات: Supabase (دائم) أو users.json (محلي)
# ----------------------------------------------------------------------------
def load_users():
    """الوضع المحلي فقط: يقرأ كل المستخدمين من users.json."""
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
    """الوضع المحلي فقط: يكتب كل المستخدمين في users.json."""
    with LOCK:
        tmp = DATA_FILE.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
        os.replace(tmp, DATA_FILE)  # كتابة آمنة: ما يضيع الملف لو انقطع الكتابة


def _secret(name):
    """يقرأ المفتاح من متغيرات البيئة (Render وغيره) أو من أسرار Streamlit."""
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


def get_user(username):
    """يرجع بيانات مستخدم واحد (أو None لو ما موجود)."""
    if use_db():
        res = (
            get_db().table("users").select("data")
            .eq("username", username).limit(1).execute()
        )
        return res.data[0]["data"] if res.data else None
    return load_users().get(username)


def put_user(username, data):
    """يحفظ بيانات مستخدم واحد (ينشئه أو يحدّثه)."""
    if use_db():
        get_db().table("users").upsert({"username": username, "data": data}).execute()
        return
    users = load_users()
    users[username] = data
    save_users(users)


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
.tile,.tile *{color:#fff;}
.tile .ico{position:absolute;left:14px;top:6px;font-size:3.2rem;opacity:.28;}
.tile .tl{font-weight:600;opacity:.92;}
.tile .tv{font-size:2rem;font-weight:900;line-height:1.35;}
.tile .ts{font-weight:700;font-size:.95rem;opacity:.95;}
.t1{background:linear-gradient(135deg,#7C3AED,#A78BFA);}
.t2{background:linear-gradient(135deg,#DB2777,#F472B6);}
.t3{background:linear-gradient(135deg,#D9A21B,#F5C451);}
.t3,.t3 *{color:#2a1a00;}
.t4{background:linear-gradient(135deg,#1f1b3a,#4c3a8a);}
.pcard{position:relative;background:#fff;border-radius:26px;overflow:hidden;margin-bottom:8px;box-shadow:0 16px 40px rgba(0,0,0,.5);}
.pcard,.pcard *{color:#1b1530;}
.pcard .pic{display:block;width:100%;height:140px;object-fit:cover;}
.pcard .pb{padding:14px 18px 16px;}
.pcard h4{margin:0 0 4px;font-weight:800;font-size:1.1rem;}
.pcard .ps{color:#DB2777;font-weight:800;}
.pcard .pn{color:#6b6480;font-size:.9rem;margin-top:4px;line-height:1.7;}
.pcard.done{box-shadow:0 0 0 3px #F5C451,0 0 36px rgba(245,196,81,.45);}
.pcard .tick{position:absolute;top:10px;left:10px;z-index:2;font-size:1.5rem;background:#fff;border-radius:50%;width:42px;height:42px;display:grid;place-items:center;box-shadow:0 4px 14px rgba(0,0,0,.35);}
.stitle{font-size:1.5rem;font-weight:900;color:#fff;margin:20px 0 12px;padding-inline-start:14px;border-inline-start:5px solid #F5C451;}
"""

CSS += """
.stApp::before{content:"";position:fixed;width:460px;height:460px;border-radius:50%;background:radial-gradient(circle,rgba(236,72,153,.2),transparent 70%);top:50%;left:-140px;pointer-events:none;}
.stApp::after{content:"";position:fixed;width:280px;height:280px;border:1px solid rgba(245,196,81,.18);border-radius:48px;transform:rotate(45deg);right:5%;bottom:6%;pointer-events:none;}
.stitle::after{content:"◆";color:#F5C451;margin-inline-start:12px;font-size:.7rem;}
.tile::after{content:"";position:absolute;width:130px;height:130px;border-radius:50%;background:rgba(255,255,255,.1);right:-34px;bottom:-48px;}
.banner::before{content:"";position:absolute;width:300px;height:300px;border:2px solid rgba(245,196,81,.5);border-radius:50%;left:-70px;top:-90px;z-index:1;}
.pcard,.tile{transition:transform .2s;}
.pcard:hover,.tile:hover{transform:translateY(-4px);}
.quote{position:relative;border-radius:26px;padding:22px 28px;margin-bottom:18px;background:linear-gradient(135deg,rgba(139,92,246,.38),rgba(236,72,153,.26));border:1px solid rgba(245,196,81,.4);color:#fff;font-size:1.25rem;font-weight:700;line-height:1.8;}
.quote::before{content:"❝";position:absolute;top:-8px;inset-inline-end:20px;font-size:3.4rem;color:#F5C451;opacity:.75;}
.ring.sm{width:108px;height:108px;}
.ring.sm::before{inset:10px;}
.ring.sm span{font-size:1.25rem;}
.mini{display:flex;align-items:center;gap:16px;}
.scale{position:relative;direction:ltr;height:16px;border-radius:99px;margin:38px 0 8px;background:linear-gradient(90deg,#38BDF8 0 14%,#34D399 14% 40%,#F5C451 40% 60%,#EC4899 60% 100%);}
.scale i{position:absolute;top:-30px;transform:translateX(-50%);font-style:normal;font-size:1.5rem;}
.scale-l{display:flex;justify-content:space-between;direction:ltr;color:#bdb2d9;font-size:.82rem;}
.badges{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:14px;margin-bottom:14px;}
.bd{border-radius:22px;padding:16px 10px;text-align:center;color:#fff;background:linear-gradient(160deg,rgba(245,196,81,.22),rgba(236,72,153,.1));border:1px solid rgba(245,196,81,.55);box-shadow:0 0 26px rgba(245,196,81,.16);}
.bd .e{font-size:2.4rem;}
.bd b{display:block;margin-top:4px;}
.bd.lock{opacity:.35;filter:grayscale(1);box-shadow:none;border-color:rgba(255,255,255,.2);}
.lvl{color:#fff;margin:0 0 16px;font-weight:700;}
.lvl small{color:#F5C451;}
"""


CSS += r"""

/* =========================================================
   YOMAK Responsive + Sidebar visibility fixes
   Desktop / Tablet / Mobile
   ========================================================= */

/* لا نخفي الهيدر بالكامل حتى يبقى زر فتح القائمة الجانبية ظاهراً */
#MainMenu, footer { visibility: hidden !important; }
header {
    visibility: visible !important;
    display: block !important;
    background: transparent !important;
}
header [data-testid="stToolbar"] {
    visibility: visible !important;
}
button[data-testid="stSidebarCollapsedControl"],
button[data-testid="stSidebarExpandButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarExpandButton"] {
    visibility: visible !important;
    display: flex !important;
    opacity: 1 !important;
    z-index: 1000000 !important;
    color: #F5C451 !important;
}

/* القائمة الجانبية */
section[data-testid="stSidebar"] {
    display: block !important;
    visibility: visible !important;
    opacity: 1 !important;
    background: #0e0b17 !important;
    direction: rtl !important;
    min-width: 270px !important;
    width: 270px !important;
    max-width: 88vw !important;
    border-inline-end: 1px solid rgba(245,196,81,.30) !important;
    z-index: 999999 !important;
}
section[data-testid="stSidebar"] > div {
    width: 100% !important;
}
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding: 18px 14px 28px !important;
    overflow-y: auto !important;
}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
    min-width: 0 !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] {
    display: flex !important;
    flex-direction: column !important;
    width: 100% !important;
    gap: 7px !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] label {
    display: flex !important;
    align-items: center !important;
    width: 100% !important;
    min-height: 46px !important;
    box-sizing: border-box !important;
    padding: 10px 13px !important;
    margin: 0 !important;
    border-radius: 14px !important;
    direction: rtl !important;
}
section[data-testid="stSidebar"] div[role="radiogroup"] label p {
    white-space: normal !important;
    overflow-wrap: anywhere !important;
    line-height: 1.5 !important;
}
section[data-testid="stSidebar"] button {
    width: 100% !important;
    min-height: 44px !important;
}

/* محتوى الصفحة لا يتجاوز عرض الشاشة */
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
    max-width: 100% !important;
    min-width: 0 !important;
}
.block-container {
    width: 100% !important;
    max-width: 1220px !important;
    box-sizing: border-box !important;
    padding-left: clamp(12px, 2.5vw, 30px) !important;
    padding-right: clamp(12px, 2.5vw, 30px) !important;
}
img, svg, video, canvas {
    max-width: 100% !important;
}
.card, .tile, .pcard, .banner, .quote {
    min-width: 0 !important;
    overflow-wrap: anywhere !important;
}
.stMarkdown, .stMarkdown p, .stMarkdown div {
    overflow-wrap: anywhere;
}

/* تابلت */
@media (min-width: 601px) and (max-width: 900px) {
    .block-container {
        padding-left: 16px !important;
        padding-right: 16px !important;
    }
    div[data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: 12px !important;
    }
    div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
        flex: 1 1 calc(50% - 12px) !important;
        width: calc(50% - 12px) !important;
        min-width: 0 !important;
        max-width: calc(50% - 12px) !important;
    }
    .hero .day { font-size: 3rem; }
    .brand .name { font-size: 4.2rem; }
    .tile .tv { font-size: 1.7rem; }
}

/* جوال */
@media (max-width: 600px) {
    .block-container {
        padding: 12px 10px 24px !important;
    }
    div[data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: 10px !important;
    }
    div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
        flex: 1 1 100% !important;
        width: 100% !important;
        min-width: 0 !important;
        max-width: 100% !important;
    }
    section[data-testid="stSidebar"] {
        width: min(86vw, 320px) !important;
        min-width: min(86vw, 320px) !important;
        max-width: 86vw !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        padding: 14px 11px 24px !important;
    }
    .banner {
        min-height: 175px !important;
        padding: 14px !important;
        border-radius: 20px !important;
        background-position: center !important;
    }
    .hero { padding: 5px 2px 12px !important; }
    .hero .chip { font-size: .68rem !important; letter-spacing: .12em !important; }
    .hero .day { font-size: 2.25rem !important; }
    .hero .date { font-size: .9rem !important; }
    .hero .hello { font-size: 1.05rem !important; }
    .brand { padding: 20px 0 12px !important; }
    .brand .name { font-size: 3.2rem !important; }
    .brand .en { letter-spacing: .25em !important; }
    .quote { padding: 15px 17px !important; font-size: 1rem !important; border-radius: 18px !important; }
    .tile { padding: 15px !important; min-height: 112px !important; border-radius: 19px !important; }
    .tile .tv { font-size: 1.55rem !important; }
    .card { padding: 15px !important; border-radius: 19px !important; }
    .card .big { font-size: 1.65rem !important; }
    .pcard .pic { height: 165px !important; }
    .stitle { font-size: 1.2rem !important; }
    .feature { gap: 14px !important; }
    .ring { width: 125px !important; height: 125px !important; }
    .ring span { font-size: 1.8rem !important; }
    .stApp .stButton > button,
    .stApp .stFormSubmitButton > button {
        min-height: 44px !important;
        padding: .6rem .8rem !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        overflow-x: auto !important;
        justify-content: flex-start !important;
        border-radius: 16px !important;
    }
    .stTabs button[data-baseweb="tab"] {
        white-space: nowrap !important;
        padding: 8px 13px !important;
    }
}

/* جوالات صغيرة جداً */
@media (max-width: 380px) {
    .block-container { padding-left: 7px !important; padding-right: 7px !important; }
    .hero .day { font-size: 1.95rem !important; }
    .tile .tv { font-size: 1.35rem !important; }
    .ring { width: 108px !important; height: 108px !important; }
}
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


# ----------------------------------------------------------------------------
# صفحة الدخول والتسجيل
# ----------------------------------------------------------------------------
def login_page():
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
                    put_user(key, {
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
                    })
                    st.session_state.username = key
                    st.rerun()


# ----------------------------------------------------------------------------
# الصفحة الرئيسية
# ----------------------------------------------------------------------------
def home_header(u, c):
    d = today()
    render(
        f'<div class="hero"><div class="chip">YOMAK</div><div class="day">{DAYS[d.weekday()]}</div>'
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
        f'<div class="card"><div class="feature"><div class="ring" style="--p:{pct:.0f}"><span>{pct:.0f}%</span></div>'
        f'<div><div class="label">قربك من الوزن المثالي</div><h3>{msg}</h3>'
        f'<div class="note">المدى المثالي لطولك: {c["lo"]:.0f} إلى {c["hi"]:.0f} كجم</div></div></div></div>'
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
            with col:
                pcard(img(name, ex_emoji(name, muscle), i), name,
                      f"{rounds_text(rounds)} × {reps}", f"💪 {muscle}", is_done)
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
            if all(done):
                st.balloons()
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
    macro_tiles(u, c)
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
                pcard(img(MEAL_KEYS[i], MEAL_ICONS[i], i), f"{meal_name} · {kcal} سعرة", "", meals[i])


def tab_water_sleep(u):
    water_tip(u)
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

    report_tiles(u, c)

    band = pd.DataFrame({"y": [c["lo"], c["hi"]]})
    y_axis = alt.Y("weight:Q", title="الوزن (كجم)", scale=alt.Scale(zero=False))
    line = (
        alt.Chart(df)
        .mark_line(point=True, color="#EC4899", strokeWidth=3)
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
    chart = alt.layer(rules, line).properties(height=340, padding=16).configure(background="#0d0919").configure_axis(labelColor="#cfc6e8", titleColor="#F5C451", gridColor="#2a2240", domainColor="#3a2f58").configure_view(strokeWidth=0)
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


QUOTES = [
    "ابدأ من وين ما أنت، المهم تبدأ.",
    "الجسم يسمع كل شي يقوله عقلك، فقل له: أقدر.",
    "تعب اليوم هو فخر باچر.",
    "ما فيه اختصار، فيه استمرار.",
    "كل تمرين تسويه هو صوت لك مو عليك.",
    "الانضباط هو الجسر بين الهدف والإنجاز.",
    "خطوة صغيرة كل يوم أحسن من قفزة وحدة وتوقف.",
]


def quote_card():
    q = QUOTES[today().toordinal() % len(QUOTES)]
    render(f'<div class="quote">{q}</div>')


def bmi_scale(bmi):
    pos = max(0, min(100, (bmi - 15) / 25 * 100))
    render(
        f'<div class="card"><div class="label">مكانك على مقياس BMI</div>'
        f'<div class="scale"><i style="left:{pos:.0f}%">📍</i></div>'
        f'<div class="scale-l"><span>نحافة</span><span>مثالي</span><span>وزن زائد</span><span>سمنة</span></div></div>'
    )


def user_stats(u):
    daily = u.get("daily", {})
    xp = full = 0
    for rec in daily.values():
        done = rec.get("done", [])
        xp += 10 * sum(done) + 5 * rec.get("water", 0)
        if done and all(done):
            xp += 20
            full += 1
        if rec.get("sleep", 0) >= 8:
            xp += 10

    def active(d):
        r = daily.get(d.isoformat(), {})
        return sum(r.get("done", [])) > 0 or r.get("water", 0) > 0

    d = today()
    if not active(d):
        d -= timedelta(days=1)
    streak = 0
    while active(d):
        streak += 1
        d -= timedelta(days=1)
    return {"xp": xp, "full": full, "streak": streak, "level": xp // 100 + 1, "into": xp % 100}


def sidebar_level(u):
    st_ = user_stats(u)
    render(
        f'<div class="lvl">المستوى {st_["level"]} <small>· 🔥 {st_["streak"]} يوم</small>'
        f'{bar(st_["into"])}<small>{st_["into"]}/100 نقطة للمستوى الجاي</small></div>'
    )


def mini_ring(pct, text, label):
    render(
        f'<div class="card"><div class="mini"><div class="ring sm" style="--p:{pct:.0f}"><span>{text}</span></div>'
        f'<div><b>{label}</b></div></div></div>'
    )


def home_extras(u):
    stitle("يومك اليوم")
    done = st.session_state.done
    cols = st.columns(3)
    with cols[0]:
        mini_ring(sum(done) / len(done) * 100, f"{sum(done)}/{len(done)}", "تمارين اليوم")
    with cols[1]:
        w = st.session_state.water
        mini_ring(w / WATER_GOAL * 100, f"{w}/{WATER_GOAL}", "أكواب الموية")
    with cols[2]:
        h = st.session_state.sleep
        mini_ring(min(h / 8, 1) * 100, f"{h:g}س", "ساعات النوم")
    stt = user_stats(u)
    t = st.columns(3)
    with t[0]:
        tile("أيام متتالية", f'{stt["streak"]} يوم', "لا تكسر السلسلة", "t2", "🔥")
    with t[1]:
        tile("مستواك", f'المستوى {stt["level"]}', f'{stt["xp"]} نقطة', "t1", "👑")
    with t[2]:
        tile("تمارين كاملة", f'{stt["full"]}', "أيام خلصت فيها كل تمارينك", "t3", "🏅")


def macro_tiles(u, c):
    mult = {"لياقة": 2.0, "نقصان": 1.8, "زيادة": 1.6}.get(u["goal"], 1.4)
    protein = u["weight"] * mult
    fat = c["target"] * 0.25 / 9
    carbs = max(0, (c["target"] - protein * 4 - fat * 9) / 4)
    t = st.columns(3)
    with t[0]:
        tile("بروتين", f"{protein:.0f} جم", "للعضلات", "t1", "🥩")
    with t[1]:
        tile("كربوهيدرات", f"{carbs:.0f} جم", "للطاقة", "t3", "🍚")
    with t[2]:
        tile("دهون", f"{fat:.0f} جم", "صحية", "t2", "🥑")


def water_tip(u):
    liters = u["weight"] * 0.033
    t = st.columns(2)
    with t[0]:
        tile("احتياجك من الموية", f"{liters:.1f} لتر", f"تقريباً {liters * 4:.0f} أكواب", "t1", "💧")
    with t[1]:
        tile("النوم المثالي", "7 - 9 ساعات", "عشان عضلاتك ترجع", "t4", "🌙")


def week_chart(u, key, title, color):
    rows = []
    for k in range(6, -1, -1):
        d = today() - timedelta(days=k)
        r = u.get("daily", {}).get(d.isoformat(), {})
        rows.append({"day": DAYS[d.weekday()], "ex": sum(r.get("done", [])), "water": r.get("water", 0)})
    df = pd.DataFrame(rows)
    chart = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=10, cornerRadiusTopRight=10, color=color, size=26)
        .encode(x=alt.X("day:N", sort=list(df["day"]), title=None), y=alt.Y(f"{key}:Q", title=title))
        .properties(height=240, padding=12)
        .configure(background="#0d0919")
        .configure_axis(labelColor="#cfc6e8", titleColor="#F5C451", gridColor="#2a2240", domainColor="#3a2f58")
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(chart, theme=None)


def page_achievements(u):
    c = calc(u)
    stt = user_stats(u)
    daily = u.get("daily", {}).values()
    t = st.columns(4)
    with t[0]:
        tile("المستوى", f'{stt["level"]}', f'{stt["into"]}/100 للجاي', "t1", "👑")
    with t[1]:
        tile("أيام متتالية", f'{stt["streak"]}', "يوم نشاط", "t2", "🔥")
    with t[2]:
        tile("مجموع النقاط", f'{stt["xp"]}', "XP", "t3", "⭐")
    with t[3]:
        tile("تمارين كاملة", f'{stt["full"]}', "يوم", "t4", "🏅")
    render(f'<div class="card"><div class="label">تقدمك للمستوى {stt["level"] + 1}</div>{bar(stt["into"])}'
           f'<div class="note">تمرين = 10 نقاط، كوب موية = 5، يوم كامل = 20، نوم ممتاز = 10</div></div>')
    stitle("أوسمتك")
    badges = [
        ("🔥", "3 أيام متتالية", stt["streak"] >= 3),
        ("⚡", "7 أيام متتالية", stt["streak"] >= 7),
        ("🏋️", "أول تمرين كامل", stt["full"] >= 1),
        ("💪", "5 أيام كاملة", stt["full"] >= 5),
        ("💧", "8 أكواب موية", any(r.get("water", 0) >= 8 for r in daily)),
        ("🌙", "نوم ممتاز", any(r.get("sleep", 0) >= 8 for r in daily)),
        ("🎯", "وصلت المثالي", dist_to_range(u["weight"], c["lo"], c["hi"]) == 0),
        ("🥇", "المستوى 5", stt["level"] >= 5),
    ]
    render('<div class="badges">' + "".join(
        f'<div class="bd {"" if ok else "lock"}"><div class="e">{e}</div><b>{n}</b></div>'
        for e, n, ok in badges) + '</div>')
    stitle("آخر 7 أيام")
    a, b = st.columns(2)
    with a:
        week_chart(u, "ex", "تمارين", "#8B5CF6")
    with b:
        week_chart(u, "water", "أكواب موية", "#EC4899")


PAGES = ["🏠 الرئيسية", "🏋️ تماريني", "🍽️ أكلي", "💧 موية ونوم", "📈 تقدمي", "🏆 إنجازاتي", "👤 حسابي"]
IMG_DIR = Path(__file__).resolve().parent / "images"
PALETTES = [("#7C3AED", "#EC4899"), ("#EC4899", "#F5C451"), ("#4F46E5", "#8B5CF6"),
            ("#F59E0B", "#EC4899"), ("#0EA5E9", "#8B5CF6")]
EX_EMOJI = [("صدر", "🏋️"), ("ظهر", "🚣"), ("سحب", "🚣"), ("تجديف", "🚣"), ("بطن", "🔥"), ("بلانك", "🔥"),
            ("أكتاف", "🤸"), ("كتف", "🤸"), ("بايسبس", "💪"), ("ترايسبس", "💪"), ("ديبس", "💪"),
            ("يوغا", "🧘"), ("تمدد", "🧘"), ("مشي", "🚶"), ("جري", "🏃"), ("نط", "🏃"),
            ("بيربي", "⚡"), ("سكوات", "🦵"), ("أرجل", "🦵"), ("سمانة", "🦵"), ("لونجز", "🦵")]


def ex_emoji(name, muscle):
    text = f"{name} {muscle}"
    return next((e for k, e in EX_EMOJI if k in text), "🏋️")


def b64(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return base64.b64encode(data).decode()


def art(emoji, c1, c2, wide=False):
    w, h, size = (1200, 320, 190) if wide else (400, 220, 110)
    row = emoji if not wide else "  ".join(emoji)
    x = 260 if wide else 200
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/>'
        f'<stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
        f'<rect width="{w}" height="{h}" fill="url(#g)"/>'
        f'<circle cx="{w - 70}" cy="40" r="{h // 2}" fill="#fff" opacity=".13"/>'
        f'<circle cx="60" cy="{h}" r="{h // 2.4:.0f}" fill="#000" opacity=".2"/>'
        f'<text x="{x}" y="{h // 2 + size // 3}" font-size="{size}" text-anchor="middle">{row}</text></svg>'
    )
    return "data:image/svg+xml;base64," + b64(svg)


@lru_cache(maxsize=64)
def photo(name):
    """لو حطيت صورة باسم التمرين أو الوجبة داخل مجلد images يستخدمها التطبيق."""
    for ext in ("jpg", "jpeg", "png", "webp"):
        f = IMG_DIR / f"{name}.{ext}"
        if f.exists():
            mime = "jpeg" if ext in ("jpg", "jpeg") else ext
            return f"data:image/{mime};base64," + b64(f.read_bytes())
    return None


def img(key, emoji, idx):
    return photo(key) or art(emoji, *PALETTES[idx % len(PALETTES)])


def pcard(src, title, sub="", note="", done=False):
    tick = '<div class="tick">✅</div>' if done else ""
    render(
        f'<div class="pcard {"done" if done else ""}">{tick}<img class="pic" src="{src}">'
        f'<div class="pb"><h4>{title}</h4><div class="ps">{sub}</div><div class="pn">{note}</div></div></div>'
    )


def tile(label, value, sub, cls, icon):
    render(
        f'<div class="tile {cls}"><div class="ico">{icon}</div><div class="tl">{label}</div>'
        f'<div class="tv">{value}</div><div class="ts">{sub}</div></div>'
    )


def stitle(text):
    render(f'<div class="stitle">{text}</div>')


def weight_report(u, c):
    """يحسب تلقائياً كم وصلت: التغيّر من أول وزن، الباقي للمثالي، والنسبة والمدة."""
    ws = sorted(u.get("weights", []), key=lambda e: e["date"])
    start = ws[0]["weight"] if ws else u["weight"]
    cur = u["weight"]
    left = dist_to_range(cur, c["lo"], c["hi"])
    return {
        "start": start, "cur": cur, "change": cur - start, "left": left,
        "pct": ideal_progress(start, cur, c["lo"], c["hi"]) * 100,
        "weeks": math.ceil(left / 0.5) if left else 0,
    }


def report_tiles(u, c):
    r = weight_report(u, c)
    ch = r["change"]
    if abs(ch) < 0.05:
        moved = "ما تغيّر وزنك"
    else:
        moved = f'{"نزلت" if ch < 0 else "زدت"} {abs(ch):.1f} كجم'
    if r["left"] == 0:
        left_v, left_s = "وصلت! 🎉", "وزنك داخل المدى المثالي"
    else:
        left_v = f'{r["left"]:.1f} كجم'
        left_s = "تحتاج زيادة" if r["cur"] < c["lo"] else "تحتاج نقصان"
    t = st.columns(4)
    with t[0]:
        tile("وصلت لين الحين", moved, f'من {r["start"]:.1f} إلى {r["cur"]:.1f} كجم', "t1", "🏁")
    with t[1]:
        tile("قربك من المثالي", f'{r["pct"]:.0f}%', "محسوب تلقائياً من أوزانك", "t2", "🎯")
    with t[2]:
        tile("الباقي للمثالي", left_v, left_s, "t3", "📍")
    with t[3]:
        weeks = f'{r["weeks"]} أسبوع' if r["weeks"] else "—"
        tile("الوقت المتوقع", weeks, "بمعدل نص كيلو بالأسبوع", "t4", "⏳")


def page_home(u, c):
    d = today()
    src = photo("hero") or art(["🏋️", "🥗", "💧", "🌙"], "#4C1D95", "#BE185D", wide=True)
    render(
        f'<div class="banner" style="background-image:url({src})"><div class="hero">'
        f'<div class="chip">YOMAK · يومك</div><div class="day">{DAYS[d.weekday()]}</div>'
        f'<div class="date">{d.day} {MONTHS[d.month - 1]} {d.year}</div>'
        f'<div class="hello">هلا فيك يا {escape(u["name"])} 👋</div></div></div>'
    )
    quote_card()
    t = st.columns(4)
    adj = c["adjust"]
    with t[0]:
        tile("وزنك الحالي", f'{u["weight"]:.1f} كجم', GOAL_LABELS[u["goal"]], "t1", "⚖️")
    with t[1]:
        tile("مؤشر BMI", f'{c["bmi"]:.1f}', bmi_label(c["bmi"]), "t2", "❤️")
    with t[2]:
        tile("الوزن المثالي", f'{c["lo"]:.0f}-{c["hi"]:.0f}', "كجم", "t3", "🎯")
    with t[3]:
        tile("سعراتك اليومية", f'{c["target"]:,.0f}',
             f"{adj:+d} حسب هدفك" if adj else "بدون زيادة أو نقصان", "t4", "🔥")
    bmi_scale(c["bmi"])
    stitle("وصلت كم؟")
    report_tiles(u, c)
    r = weight_report(u, c)
    msg = "🎉 وزنك داخل المدى المثالي" if r["left"] == 0 else f'باقي {r["left"]:.1f} كجم وتوصل'
    render(
        f'<div class="card"><div class="feature"><div class="ring" style="--p:{r["pct"]:.0f}">'
        f'<span>{r["pct"]:.0f}%</span></div><div><div class="label">قربك من الوزن المثالي</div>'
        f'<h3>{msg}</h3><div class="note">المدى المثالي لطولك: {c["lo"]:.0f} إلى {c["hi"]:.0f} كجم</div>'
        f'</div></div></div>'
    )


def main():
    st.set_page_config(page_title="يومك | YOMAK", page_icon="🌙", layout="wide",
                       initial_sidebar_state="expanded")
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
        render(f'<div class="sb-brand">يومك<small>YOMAK</small></div>')
        render(
            f'<div class="sb-user"><div class="av">{escape(u["name"][:1])}</div>'
            f'<div><b>{escape(u["name"])}</b><br><span>{GOAL_LABELS[u["goal"]]}</span></div></div>'
        )
        sidebar_level(u)
        page = st.radio("القائمة", PAGES, key="page", label_visibility="collapsed")
        st.button("🚪 تسجيل خروج", key="logout_sb", on_click=logout)

    if page != PAGES[0]:
        stitle(page[2:].strip())
    if page == PAGES[0]:
        page_home(u, c)
        home_extras(u)
    elif page == PAGES[1]:
        tab_exercises(u)
    elif page == PAGES[2]:
        tab_meals(u, c)
    elif page == PAGES[3]:
        tab_water_sleep(u)
    elif page == PAGES[4]:
        tab_progress(u, c)
    elif page == PAGES[5]:
        page_achievements(u)
    else:
        tab_account(u)


main()
