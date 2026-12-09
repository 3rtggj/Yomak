
    
  
# -*- coding: utf-8 -*-
"""
يومك - YOMAK
تطبيق يومي للتمارين والأكل والموية والنوم.
التشغيل:  streamlit run app.py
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

