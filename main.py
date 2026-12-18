import os
import re
import time
import json
import base64
import random
import string
from datetime import datetime, timedelta
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ================= CONFIG (Bot ၂ ခုအတွက် Token နှင့် Admin ID များ) =================
DATA_BOT_TOKEN = os.environ.get("DATA_BOT_TOKEN", "")
DATA_ADMIN_ID = os.environ.get("DATA_ADMIN_ID", "7102568821")
PROOF_CHANNEL_ID = os.environ.get("PROOF_CHANNEL_ID", "-1004300725921")

MLBB_BOT_TOKEN = os.environ.get("MLBB_BOT_TOKEN", "")
MLBB_ADMIN_ID = os.environ.get("MLBB_ADMIN_ID", "7102568821")

FIREBASE_URL = "https://dataseller-e4c0e-default-rtdb.firebaseio.com"
WEB_URL = os.environ.get("WEB_URL", "https://data-seller-1.onrender.com")
APK_DIRECT_URL = "https://github.com/chittel59810-commits/Data-Seller/releases/download/v1.0/Easy.Data.apk"

# OCR.space Receipt Verification & Merchant Receiver Config
OCR_SPACE_API_KEY = os.environ.get("OCR_SPACE_API_KEY", "")
MERCHANT_PHONES = ["09688022655", "9688022655", "688022655"]
MERCHANT_NAMES = ["htet wai yan", "htetwaiyan"]

# MacroDroid / SMS Forwarder Secret Key (Optional Backup)
SMS_SECRET_KEY = os.environ.get("SMS_SECRET_KEY", "htet7701_sms")

data_bot = telebot.TeleBot(DATA_BOT_TOKEN, threaded=False)
mlbb_bot = telebot.TeleBot(MLBB_BOT_TOKEN, threaded=False)

app = Flask(__name__)
CORS(app)

sys_random = random.SystemRandom()

DEFAULT_PACKAGES = {
    # Any Bill Package (1K = 980 Ks)
    "anyb1": {"cat": "any_bill", "name": "1,000 Ks ဖုန်းဘေလ် (All Operators)", "price": 980, "provider": "Any Bill", "order": 0},

    # Mytel Packages
    "mb1": {"cat": "mytel_bill", "name": "1,000 Ks ဖုန်းဘေလ်", "price": 980, "provider": "Mytel Agent App", "order": 1},
    "mn1": {"cat": "mytel_normal", "name": "1GB (3 Days)", "price": 930, "provider": "Mytel Agent App", "order": 2},
    "mn2": {"cat": "mytel_normal", "name": "1GB (1 Month)", "price": 1030, "provider": "Mytel Agent App", "order": 3},
    "mm1": {"cat": "mytel_min", "name": "100 Min Onnet (1 Month)", "price": 850, "provider": "Mytel App", "order": 4},
    "mm2": {"cat": "mytel_min", "name": "41 Min Anynet (10 Days)", "price": 850, "provider": "Mytel App", "order": 5},
    "mm3": {"cat": "mytel_min", "name": "114 Min Anynet (1 Month)", "price": 2400, "provider": "Mytel App", "order": 6},
    "mm4": {"cat": "mytel_min", "name": "69 Min + 69 SMS (7 Days)", "price": 950, "provider": "Mytel App", "order": 7},
    "mm5": {"cat": "mytel_min", "name": "138 Min + 138 SMS (1 Month)", "price": 1900, "provider": "Mytel App", "order": 8},
    "mp1": {"cat": "mytel_plan", "name": "15GB Only (1 Month)", "price": 12000, "provider": "Mytel MBCCS App", "order": 9},
    "mp2": {"cat": "mytel_plan", "name": "15GB + 8000 Min + 5000 SMS (1 Month)", "price": 13900, "provider": "Mytel MBCCS App", "order": 10},
    "mp3": {"cat": "mytel_plan", "name": "40GB + 250 Min + Offnet 25 Min", "price": 18000, "provider": "Mytel MBCCS App", "order": 11},
    "mp4": {"cat": "mytel_plan", "name": "120GB Only", "price": 27500, "provider": "Mytel Agent App", "order": 12},

    # Atom Packages
    "ab1": {"cat": "atom_bill", "name": "1,000 Ks ဖုန်းဘေလ်", "price": 980, "provider": "Eagle App", "order": 13},
    "an1": {"cat": "atom_normal", "name": "870MB (3 Days)", "price": 1000, "provider": "Eagle App", "order": 14},
    "ap1": {"cat": "atom_plan", "name": "24GB + 8000 Min + 5000 SMS", "price": 13900, "provider": "Eagle App", "order": 15},
    "ap2": {"cat": "atom_plan", "name": "135GB Only", "price": 28000, "provider": "Eagle App", "order": 16},
    "apt1": {"cat": "atom_point", "name": "500 Points (7 Days)", "price": 600, "provider": "Eagle App", "order": 17},
    "aotp1": {"cat": "atom_otp", "name": "1.5GB အထက် OTP Data (မကုန်မချင်း သက်တမ်းတိုး)", "price": 1200, "provider": "Eagle App", "order": 18},

    # U9 Packages
    "un1": {"cat": "u9_normal", "name": "1G", "price": 930, "provider": "U9 App", "order": 19},
    "un2": {"cat": "u9_normal", "name": "3G", "price": 2750, "provider": "U9 App", "order": 20},
    "up1": {"cat": "u9_plan", "name": "15GB + 100 Any", "price": 12800, "provider": "U9 App", "order": 21},
    "up2": {"cat": "u9_plan", "name": "20GB + 200 Any", "price": 17000, "provider": "U9 App", "order": 22},
    "up3": {"cat": "u9_plan", "name": "25GB + 250 Any", "price": 17000, "provider": "U9 App", "order": 23},
    "up4": {"cat": "u9_plan", "name": "30GB + 300 Any", "price": 26000, "provider": "U9 App", "order": 24},
    "um1": {"cat": "u9_min", "name": "Onnet 69min (15D)", "price": 950, "provider": "U9 App", "order": 25},
    "um2": {"cat": "u9_min", "name": "Onnet 138min (30D)", "price": 1900, "provider": "U9 App", "order": 26},
    "um3": {"cat": "u9_min", "name": "Any 45min (15D)", "price": 950, "provider": "U9 App", "order": 27},
    "um4": {"cat": "u9_min", "name": "Any 91min (30D)", "price": 1900, "provider": "U9 App", "order": 28}
}

VALID_CATEGORIES = [
    "any_bill",
    "mytel_bill", "mytel_normal", "mytel_min", "mytel_plan",
    "atom_bill", "atom_normal", "atom_plan", "atom_point", "atom_otp",
    "u9_normal", "u9_plan", "u9_min"
]

APP_MAP = {
    "agent": "Mytel Agent App",
    "myid": "Mytel App",
    "mbccs": "Mytel MBCCS App",
    "eagle": "Eagle App",
    "any": "Any Bill",
    "u9": "U9 App"
}

DEFAULT_POPUP = {
    "enabled": True,
    "title": "📢 အသိပေး ကြော်ငြာချက်",
    "body": "Easy Data & MLBB Arena မှ ကြိုဆိုပါတယ်!\n\n✅ 24 နာရီ Data, U9 & Any Bill (1K = 980 Ks) ဝယ်ယူနိုင်ပါပြီ။\n✅ နေ့စဉ် 7 ရက်ဝင်နှိပ်ရုံဖြင့် 100 Points ရရှိပြီး 500 Points ပြည့်ပါက Wallet ထဲ 500 Ks Auto ဝင်ပါမည်။\n✅ ငွေသွင်း 50,000 Ks မှစ၍ Spin Ticket များရရှိပြီး ငွေသားဆုမဲနှင့် ကြိုက်နှစ်သက်ရာ 1G လက်ဆောင်များ ကံစမ်းနိုင်ပါပြီ။"
}

# Spin Wheel (10 Slots) အတိအကျ:
# 100ks / 300ks / Thank U 😄 / 50ks / ကြိုက်နှစ်သက်ရာ 1Gလက်ဆောင် / Thank U😃 / 500ks / 150ks / 500ks / Thank U😃
SPIN_SLOTS = [
    {"id": 0, "type": "cash", "value": 100, "label": "100ks", "weight": 15},
    {"id": 1, "type": "cash", "value": 300, "label": "300ks", "weight": 7},
    {"id": 2, "type": "thanks", "value": 0, "label": "Thank U 😄", "weight": 16},
    {"id": 3, "type": "cash", "value": 50, "label": "50ks", "weight": 20},
    {"id": 4, "type": "free_1gb", "value": 1, "label": "ကြိုက်နှစ်သက်ရာ 1Gလက်ဆောင်", "weight": 3},
    {"id": 5, "type": "thanks", "value": 0, "label": "Thank U😃", "weight": 14},
    {"id": 6, "type": "cash", "value": 500, "label": "500ks", "weight": 2},
    {"id": 7, "type": "cash", "value": 150, "label": "150ks", "weight": 10},
    {"id": 8, "type": "cash", "value": 500, "label": "500ks", "weight": 2},
    {"id": 9, "type": "thanks", "value": 0, "label": "Thank U😃", "weight": 11},
]

def mask_phone(phone):
    p = str(phone).strip()
    if len(p) >= 8:
        return p[:5] + "****" + p[-2:]
    return "****"

def post_order_proof_to_channel(pkg_name, target_phone, title="✅ Order ပို့ဆောင်ပြီးစီးပါပြီ!"):
    if not PROOF_CHANNEL_ID:
        return
    try:
        channel_msg = (
            f"<b>{title}</b>\n\n"
            f"📦 Package: <b>{pkg_name}</b>\n"
            f"📱 ဖုန်းနံပါတ်: <code>{target_phone}</code>\n"
            f"🕒 အချိန်: {get_mm_time()}\n"
            f"🙏 Easy Data ကို ယုံကြည်စွာ အားပေးသည့်အတွက် ကျေးဇူးတင်ပါသည်။"
        )
        markup = InlineKeyboardMarkup()
        markup.add(
                    InlineKeyboardButton("🛒 Easy Data App မှ ဝယ်ယူရန်", url="https://data-seller-1.onrender.com/app")
        )
        data_bot.send_message(PROOF_CHANNEL_ID, channel_msg, parse_mode="HTML", reply_markup=markup)
    except Exception as e:
        print("Channel Proof Post Error:", e)

def get_mm_now():
    return datetime.utcnow() + timedelta(hours=6, minutes=30)

def get_mm_time():
    return get_mm_now().strftime("%d/%m/%Y %I:%M %p")

def get_mm_today_str():
    return get_mm_now().strftime("%d/%m/%Y")

def get_mm_date_iso():
    return get_mm_now().strftime("%Y-%m-%d")

def is_valid_mm_phone(phone):
    return bool(re.match(r"^09\d{7,9}$", str(phone).strip()))

def calculate_spin_tickets_for_topup(amount):
    """50,000 -> 1 ကဒ် | 100,000 -> 2 ကဒ် | 200,000+ -> 5 ကဒ်"""
    amt = int(amount)
    if amt >= 200000:
        return 5
    elif amt >= 100000:
        return 2
    elif amt >= 50000:
        return 1
    return 0

def generate_random_invite_code():
    chars = string.ascii_uppercase + string.digits
    while True:
        code = "ED" + "".join(sys_random.choices(chars, k=6))
        check = requests.get(f"{FIREBASE_URL}/invite_codes/{code}.json").json()
        if not check:
            return code

def ensure_user_invite_code(phone, user_obj):
    code = user_obj.get("invite_code") if isinstance(user_obj, dict) else None
    if not code:
        code = generate_random_invite_code()
        save_user(phone, {"invite_code": code})
        requests.put(f"{FIREBASE_URL}/invite_codes/{code}.json", json=phone)
    return code

def get_phone_by_invite_code(code):
    clean_code = str(code).strip().upper()
    if not clean_code:
        return None
    res = requests.get(f"{FIREBASE_URL}/invite_codes/{clean_code}.json")
    if res.status_code == 200 and res.json():
        return str(res.json())
    return None

def get_user(phone):
    res = requests.get(f"{FIREBASE_URL}/users/{phone}.json")
    if res.status_code == 200 and res.json():
        return res.json()
    return None

def save_user(phone, data):
    requests.patch(f"{FIREBASE_URL}/users/{phone}.json", json=data)

def set_user_alert(phone, alert_msg):
    save_user(phone, {
        "latest_alert": alert_msg,
        "latest_alert_ts": int(time.time())
    })

def remember_saved_number(phone, user, target_phone):
    if not is_valid_mm_phone(target_phone):
        return
    saved = user.get("saved_numbers") if (user and isinstance(user.get("saved_numbers"), list)) else []
    saved = [p for p in saved if p != target_phone]
    saved.insert(0, target_phone)
    save_user(phone, {"saved_numbers": saved[:5]})

def get_popup_config():
    res = requests.get(f"{FIREBASE_URL}/settings/popup.json")
    if res.status_code == 200 and res.json():
        return res.json()
    requests.put(f"{FIREBASE_URL}/settings/popup.json", json=DEFAULT_POPUP)
    return DEFAULT_POPUP

def get_all_packages():
    res = requests.get(f"{FIREBASE_URL}/packages.json")
    if res.status_code == 200 and res.json():
        existing = res.json()
        if "mb1" not in existing:
            requests.put(f"{FIREBASE_URL}/packages.json", json=DEFAULT_PACKAGES)
            return DEFAULT_PACKAGES
        if "anyb1" not in existing or "un1" not in existing:
            requests.patch(f"{FIREBASE_URL}/packages.json", json=DEFAULT_PACKAGES)
            existing.update(DEFAULT_PACKAGES)
        return existing
    requests.put(f"{FIREBASE_URL}/packages.json", json=DEFAULT_PACKAGES)
    return DEFAULT_PACKAGES

def add_history(phone, item_id, record):
    requests.patch(f"{FIREBASE_URL}/history/{phone}/{item_id}.json", json=record)

def get_history(phone, limit=25):
    res = requests.get(f"{FIREBASE_URL}/history/{phone}.json")
    if res.status_code == 200 and res.json():
        data = res.json()
        items = [v for v in data.values() if isinstance(v, dict)]
        items.sort(key=lambda x: x.get('timestamp', 0), reverse=True)
        return items[:limit]
    return []

def generate_daily_profit_report(target_date_str=None):
    if not target_date_str:
        target_date_str = get_mm_today_str()

    hist_res = requests.get(f"{FIREBASE_URL}/history.json")
    all_hist = hist_res.json() if (hist_res.status_code == 200 and hist_res.json()) else {}

    total_topup = 0
    topup_count = 0
    auto_topup_count = 0

    total_data_sales = 0
    data_order_count = 0

    total_withdraw = 0
    withdraw_count = 0

    total_exchange_vol = 0
    exchange_count = 0
    exchange_fee_profit = 0

    total_ref_bonus_paid = 0
    total_promo_bonus_paid = 0
    mlbb_commission_profit = 0

    for u_phone, user_records in all_hist.items():
        if not isinstance(user_records, dict):
            continue
        for rec_id, rec in user_records.items():
            if not isinstance(rec, dict):
                continue
            rec_time = str(rec.get("time", ""))
            if not rec_time.startswith(target_date_str):
                continue

            amt = int(rec.get("amount", 0))
            title = str(rec.get("title", ""))
            status = str(rec.get("status", ""))

            if rec_id.startswith("topup_") or "Wallet ငွေသွင်း" in title:
                if "ငွေဝင်ပြီး" in status:
                    total_topup += amt
                    topup_count += 1
                    if "Auto" in status:
                        auto_topup_count += 1

            elif rec_id.startswith("ord_") or ("->" in title and "ငွေချိန်း" not in title and "Wave Pass" not in title):
                if "ပြန်အမ်း" not in status and "Refund" not in status and "ပယ်ဖျက်" not in status:
                    total_data_sales += amt
                    data_order_count += 1

            elif rec_id.startswith("wd_") or "💸 ငွေထုတ်" in title:
                if "ပယ်ဖျက်" not in status and "ပြန်အမ်း" not in status:
                    total_withdraw += amt
                    withdraw_count += 1

            elif rec_id.startswith("ex_") or "💱" in title:
                if "ပယ်ဖျက်" not in status:
                    total_exchange_vol += amt
                    exchange_count += 1
                    exchange_fee_profit += 300

            elif rec_id.startswith("wpwd_") or "🔐 Wave Pass" in title:
                if "ပယ်ဖျက်" not in status:
                    total_exchange_vol += amt
                    exchange_count += 1
                    exchange_fee_profit += 200

            elif rec_id.startswith("refbonus_") or "မိတ်ဆက်ဆုကြေး" in title:
                total_ref_bonus_paid += amt

            elif rec_id.startswith("checkin_") or rec_id.startswith("spin_"):
                total_promo_bonus_paid += amt

            elif rec_id.startswith("mlbb_win_") and "5%" in title:
                mlbb_commission_profit += int(round(amt * 5 / 95))

    net_cash_flow = total_topup - total_withdraw
    est_data_margin = int(round(total_data_sales * 0.05))
    net_estimated_profit = (est_data_margin + exchange_fee_profit + mlbb_commission_profit) - (total_ref_bonus_paid + total_promo_bonus_paid)

    users_res = requests.get(f"{FIREBASE_URL}/users.json")
    users_data = users_res.json() if (users_res.status_code == 200 and users_res.json()) else {}
    total_user_wallet_liability = sum(
        int(u.get("balance", 0)) for u in users_data.values() if isinstance(u, dict)
    )

    profit_icon = "📈" if net_estimated_profit >= 0 else "📉"
    cash_icon = "🟢" if net_cash_flow >= 0 else "🔴"

    report_lines = [
        "📊 <b>နေ့စဉ် အရှုံး/အမြတ် စာရင်းချုပ် (Daily Report)</b>",
        f"📅 ရက်စွဲ: <b>{target_date_str}</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        "",
        "💳 <b>၁။ ငွေသွင်းစုစုပေါင်း (Top-up In):</b>",
        f"   💰 ပမာဏ: <b>+{total_topup:,} Ks</b>",
        f"   🧾 အကြိမ်ရေ: {topup_count} ကြိမ် (⚡ Auto: {auto_topup_count} | 👆 Manual: {topup_count - auto_topup_count})",
        "",
        "📦 <b>၂။ Data & Bill ရောင်းရငွေ (Sales):</b>",
        f"   💵 ရောင်းရငွေ: <b>{total_data_sales:,} Ks</b> ({data_order_count} ခု)",
        f"   💱 ငွေချိန်း/WavePass ပမာဏ: {total_exchange_vol:,} Ks ({exchange_count} ခု)",
        "",
        "💸 <b>၃။ ငွေထုတ်ပေးရငွေ (Withdraw Out):</b>",
        f"   🔻 ထုတ်ပေးငွေ: <b>-{total_withdraw:,} Ks</b> ({withdraw_count} ကြိမ်)",
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        f"{cash_icon} <b>အသားတင် ငွေသားလက်ကျန် (ငွေသွင်း - ငွေထုတ်):</b>",
        f"   👉 <b>{net_cash_flow:+,} Ks</b>",
        "",
        f"{profit_icon} <b>ခန့်မှန်း အသားတင်အမြတ် (Net Profit):</b>",
        f"   • Data အရောင်းအမြတ် (~5%): +{est_data_margin:,} Ks",
        f"   • ငွေချိန်း/WavePass ဝန်ဆောင်ခ: +{exchange_fee_profit:,} Ks",
        f"   • MLBB ပွဲကော်မရှင် (5%): +{mlbb_commission_profit:,} Ks",
        f"   • Referral & Spin/Checkin ဆုကြေး: -{(total_ref_bonus_paid + total_promo_bonus_paid):,} Ks",
        f"   🏆 <b>စုစုပေါင်း အသားတင်အမြတ်: {net_estimated_profit:+,} Ks</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"🏦 <i>User များထံ ရှိနေသော Wallet လက်ကျန်စုစုပေါင်း: {total_user_wallet_liability:,} Ks</i>",
        "💡 <i>တခြားရက်စစ်ရန်: /report 05/12/2026</i>"
    ]
    return "\n".join(report_lines)

def format_user_history_for_admin(phone, filter_mode="all"):
    user = get_user(phone)
    if not user:
        return "❌ ဤဖုန်းနံပါတ်ဖြင့် အကောင့်မရှိပါ။"

    bal = user.get("balance", 0)
    items = get_history(phone, limit=50)

    if filter_mode == "topup":
        items = [i for i in items if i.get("type") == "topup" or "ငွေသွင်း" in i.get("title", "")]
        header_title = f"💳 <b>{phone} ၏ ငွေသွင်းမှတ်တမ်း (Top-ups)</b>"
    elif filter_mode == "withdraw":
        items = [i for i in items if "ငွေထုတ်" in i.get("title", "")]
        header_title = f"💸 <b>{phone} ၏ ငွေထုတ်မှတ်တမ်း (Withdrawals)</b>"
    else:
        header_title = f"📜 <b>{phone} ၏ မှတ်တမ်းအားလုံး (History)</b>"

    if not items:
        return f"{header_title}\n💰 လက်ရှိလက်ကျန်ငွေ: <b>{bal:,} Ks</b>\n\n⚠️ မှတ်တမ်း မရှိသေးပါ။"

    lines = [
        header_title,
        f"💰 လက်ရှိလက်ကျန်ငွေ: <b>{bal:,} Ks</b>",
        "--------------------------------"
    ]

    for idx, item in enumerate(items[:25], start=1):
        is_topup = item.get("type") == "topup"
        sign = "+" if is_topup else "-"
        amt = item.get("amount", 0)
        title = item.get("title", "N/A")
        status = item.get("status", "")
        t_str = item.get("time", "အချိန်မသိ")

        lines.append(
            f"{idx}. <b>{title}</b>\n"
            f"   💵 ပမာဏ: <b>{sign}{amt:,} Ks</b> | {status}\n"
            f"   🕒 အချိန်: <code>{t_str}</code>"
        )

    result = "\n".join(lines)
    if len(result) > 4000:
        result = result[:3950] + "\n... (နောက်ဆုံးမှတ်တမ်းများသာ ပြသထားပါသည်)"
    return result

# ================= OCR.SPACE RECEIPT VERIFICATION (WITH AUTO-FILL TID) =================
def verify_receipt_with_ocr_space(image_bytes, filename, expected_amount, expected_tid_last6=""):
    if not OCR_SPACE_API_KEY:
        return False, "No OCR API Key", expected_tid_last6, None

    parsed_text = ""
    last_err = ""

    for engine in ["2", "1"]:
        try:
            resp = requests.post(
                "https://api.ocr.space/parse/image",
                files={"file": (filename or "receipt.jpg", image_bytes)},
                data={
                    "apikey": OCR_SPACE_API_KEY,
                    "language": "eng",
                    "isOverlayRequired": "false",
                    "scale": "true",
                    "OCREngine": engine
                },
                timeout=18
            )
            if resp.status_code == 200:
                res_json = resp.json()
                if res_json.get("IsErroredOnProcessing"):
                    err_msg = res_json.get("ErrorMessage") or "Processing Error"
                    last_err = str(err_msg)
                    continue
                results = res_json.get("ParsedResults") or []
                if results:
                    parsed_text = "\n".join(r.get("ParsedText", "") for r in results).strip()
                    if parsed_text:
                        break
            else:
                last_err = f"HTTP {resp.status_code}"
        except Exception as e:
            last_err = str(e)

    if not parsed_text:
        return False, f"OCR ဖတ်မရပါ ({last_err})", expected_tid_last6, None
    mm_to_en = str.maketrans("၀၁၂၃၄၅၆၇၈၉", "0123456789")
    parsed_text = parsed_text.translate(mm_to_en)
    
    clean_text = parsed_text.replace(",", "")
    lower_text = clean_text.lower()

    if any(bad in lower_text for bad in ["unsuccessful", "failed", "rejected", "cancelled", "မအောင်မြင်"]):
        return False, "ငွေလွှဲမအောင်မြင်သည့် ပြေစာ ဖြစ်နေပါသည်", expected_tid_last6, {"raw": parsed_text[:200]}

    digits_only_stream = re.sub(r"\D", "", clean_text)

    labeled_tid = re.search(
        r"(?:transaction\s*id|trans\s*id|txn\s*id|ref(?:erence)?\s*(?:no|id)?|လုပ်ငန်းစဉ်အမှတ်)[:.\s#-]*(\d{6,25})",
        lower_text
    )
    all_num_tokens = re.findall(r"\d{6,25}", clean_text)
    non_phone_tokens = [t for t in all_num_tokens if not (t.startswith("09") and 9 <= len(t) <= 11)]

    detected_full_tid = ""
    if labeled_tid:
        detected_full_tid = labeled_tid.group(1)
    elif non_phone_tokens:
        detected_full_tid = max(non_phone_tokens, key=len)
    elif all_num_tokens:
        detected_full_tid = all_num_tokens[-1]

    detected_last6 = detected_full_tid[-6:] if len(detected_full_tid) >= 6 else detected_full_tid

    tid_str = str(expected_tid_last6 or "").strip()
    if tid_str:
        tid_matched = any(tok.endswith(tid_str) for tok in all_num_tokens) or (tid_str in digits_only_stream)
        if not tid_matched:
            found_ids = ", ".join(non_phone_tokens[-3:]) if non_phone_tokens else "မတွေ့"
            return False, f"ID နောက်ဆုံး ၆ လုံး (#{tid_str}) မကိုက်ညီပါ (ပုံထဲတွင်: {found_ids})", tid_str, {"raw": parsed_text[:200]}
        final_last6 = tid_str
    else:
        if not detected_last6 or len(detected_last6) < 6:
            return False, "ပြေစာပုံထဲမှ Transaction ID ကို Auto ဖတ်မရပါ (ID ၆ လုံး ရိုက်ထည့်၍ ထပ်တင်ပါ)", "", {"raw": parsed_text[:200]}
        final_last6 = detected_last6

    exp_amt = int(expected_amount)
    amt_candidates = set()
    for m in re.findall(r"(?:^|[^\d])(\d{3,9})(?:\.00)?\s*(?:ks|mmk|kyat)?", lower_text):
        try:
            amt_candidates.add(int(m))
        except Exception:
            pass

    if exp_amt not in amt_candidates:
        return False, f"ငွေပမာဏ ({exp_amt:,} Ks) နှင့် ပုံထဲမှ ပမာဏ မကိုက်ညီပါ", final_last6, {"raw": parsed_text[:200]}

    compact_alpha = re.sub(r"[^a-z]", "", lower_text)
    name_matched = any(n.replace(" ", "") in compact_alpha for n in MERCHANT_NAMES)
    phone_matched = any(p in digits_only_stream for p in MERCHANT_PHONES)
    if not phone_matched and ("09688" in digits_only_stream and "655" in digits_only_stream):
        phone_matched = True

    if not (name_matched or phone_matched):
        return False, "လက်ခံသူ အမည် (Htet Wai Yan) သို့မဟုတ် ဖုန်း (09688022655) မတွေ့ပါ", final_last6, {"raw": parsed_text[:200]}

    matched_who = "Htet Wai Yan" if name_matched else "09688022655"
    return True, "OCR Verified (Amount + ID + Receiver Matched)", final_last6, {"receiver": matched_who}

# ================= AUTO TOP-UP PARSER & REFERRAL HELPER =================
def parse_mm_payment_sms(text):
    clean_text = text.replace(",", "")
    
    outgoing_keywords = ["transferred to", "sent to", "paid to", "လွှဲပြောင်းပြီးပါပြီ", "ငွေလွှဲပြီးပါပြီ", "ပေးချေပြီးပါပြီ", "deducted"]
    if any(k in clean_text.lower() for k in outgoing_keywords) and "received" not in clean_text.lower() and "လက်ခံရရှိ" not in clean_text:
        return None, None

    amt_match = re.search(
        r'(?:received|ဝင်ငွေ|လက်ခံရရှိ(?:ပါ)?သည်|Amount[:\s]*|ငွေ)\s*(\d+(?:\.\d+)?)\s*(?:Ks|MMK|ကျပ်)',
        clean_text,
        re.IGNORECASE
    )
    if not amt_match:
        amt_match = re.search(r'(?:ကျပ်|Ks|MMK)\s*(\d+(?:\.\d+)?)', clean_text, re.IGNORECASE)
    if not amt_match:
        amt_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:Ks|MMK|ကျပ်)', clean_text, re.IGNORECASE)

    tid_match = re.search(
        r'(?:Ref(?:\s*No)?|Trans(?:action)?\s*ID|Txn\s*ID|ID|လုပ်ငန်းစဉ်အမှတ်)[:.\s#-]*(\d{6,25})',
        clean_text,
        re.IGNORECASE
    )
    if not tid_match:
        long_nums = re.findall(r'\b\d{10,25}\b', clean_text)
        full_tid = long_nums[-1] if long_nums else None
    else:
        full_tid = tid_match.group(1)

    if amt_match and full_tid:
        amount = int(float(amt_match.group(1)))
        last6 = full_tid[-6:]
        return amount, last6
    return None, None

def apply_referral_bonus_if_eligible(user_phone, user, amount):
    bonus_note = ""
    if user and user.get("referred_by") and not user.get("ref_bonus_paid") and amount >= 10000:
        ref_phone = user.get("referred_by")
        ref_user = get_user(ref_phone)
        if ref_user:
            save_user(ref_phone, {
                "balance": ref_user.get("balance", 0) + 1000,
                "ref_count": ref_user.get("ref_count", 0) + 1,
                "ref_earned": ref_user.get("ref_earned", 0) + 1000
            })
            save_user(user_phone, {"ref_bonus_paid": True})

            ts_now = int(time.time())
            add_history(ref_phone, f"refbonus_{user_phone}_{ts_now}", {
                "type": "topup",
                "title": "🎁 မိတ်ဆက်ဆုကြေး (သူငယ်ချင်း 10k+ ငွေသွင်းမှု)",
                "amount": 1000,
                "status": "✅ ဆုကြေးဝင်ပြီး",
                "time": get_mm_time(),
                "timestamp": ts_now
            })
            set_user_alert(ref_phone, f"🎁 သူငယ်ချင်း {user_phone} မှ 10,000 Ks+ ငွေသွင်းမှုအတွက် မိတ်ဆက်ဆုကြေး 1,000 Ks ဝင်ရောက်ပါပြီ!")
            bonus_note = f"\n🎁 မိတ်ဆက်သူ <code>{ref_phone}</code> ထံ 1,000 Ks Auto ထည့်ပေးပြီးပါပြီ!"
    return bonus_note

def grant_topup_tickets_if_eligible(user_phone, user, amount):
    earned_tickets = calculate_spin_tickets_for_topup(amount)
    if earned_tickets > 0 and user:
        cur_tickets = int(user.get("spin_tickets", 0))
        save_user(user_phone, {"spin_tickets": cur_tickets + earned_tickets})
        return f"\n🎟 Spin Ticket <b>+{earned_tickets} ကဒ်</b> Auto ထည့်ပေးပြီးပါပြီ!"
    return ""

def process_incoming_payment_notification(sender, message):
    amount, last6 = parse_mm_payment_sms(message)
    if not amount or not last6:
        return {"status": "ignored", "msg": "Not a valid incoming payment notification"}, 200

    tid_record = requests.get(f"{FIREBASE_URL}/used_tids/{last6}.json").json()
    if tid_record and isinstance(tid_record, dict):
        if tid_record.get("status") == "confirmed":
            return {"status": "already_confirmed"}, 200
        if tid_record.get("status") == "pending" and int(tid_record.get("amount", 0)) == amount:
            user_phone = tid_record.get("user")
            user = get_user(user_phone)
            if user:
                save_user(user_phone, {"balance": user.get("balance", 0) + amount})
                add_history(user_phone, f"topup_{last6}", {"status": "✅ Auto ငွေဝင်ပြီး"})
                requests.patch(f"{FIREBASE_URL}/used_tids/{last6}.json", json={
                    "status": "confirmed",
                    "confirmed_by": "auto_noti",
                    "confirmed_at": get_mm_time()
                })
                bonus_txt = apply_referral_bonus_if_eligible(user_phone, user, amount)
                ticket_txt = grant_topup_tickets_if_eligible(user_phone, get_user(user_phone), amount)
                set_user_alert(user_phone, f"✅ ငွေသွင်း {amount:,} Ks အောင်မြင်စွာ ဝင်ရောက်ပြီးပါပြီ!")
                data_bot.send_message(
                    DATA_ADMIN_ID,
                    f"⚡ <b>Noti/SMS မှတစ်ဆင့် Auto ငွေထည့်ပေးပြီးပါပြီ!</b>\n\n"
                    f"👤 အကောင့်: <code>{user_phone}</code>\n"
                    f"📱 Source: {sender}\n"
                    f"🔢 ID: <code>{last6}</code>\n"
                    f"💰 ပမာဏ: <b>{amount:,} Ks</b>\n"
                    f"🕒 အချိန်: {get_mm_time()}{bonus_txt}{ticket_txt}",
                    parse_mode="HTML"
                )
                return {"status": "auto_matched", "user": user_phone, "amount": amount}, 200

    requests.put(f"{FIREBASE_URL}/verified_sms/{last6}.json", json={
        "amount": amount,
        "sender": sender,
        "raw": message,
        "time": get_mm_time(),
        "timestamp": int(time.time())
    })
    return {"status": "saved", "amount": amount, "last6": last6}, 200

# ================= WEB, DOWNLOAD & OTA UI ROUTES =================
@app.route('/', methods=['GET'])
def index():
    return "Easy Data 24Hr, U9, Any Bill, OCR Auto-TID, 7-Day Check-in & Custom 10-Slot Spin Wheel Server V35 (Full Commands + Env Vars + Channel Button) is Running!", 200

@app.route('/app', methods=['GET'])
def serve_app_ui():
    return send_from_directory('.', 'index.html')

@app.route('/popup_config', methods=['GET'])
def fetch_popup_config():
    return jsonify(get_popup_config())

@app.route('/download', methods=['GET'])
def download_page():
    return f"""
    <!DOCTYPE html>
    <html lang="my">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Easy Data App Download</title>
        <style>
            body {{ font-family: sans-serif; background: #f4f6f9; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 20px; text-align: center; }}
            .box {{ background: white; padding: 25px; border-radius: 16px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); max-width: 380px; width: 100%; }}
            h2 {{ color: #1a73e8; margin-top: 0; margin-bottom: 8px; }}
            .btn {{ display: block; background: #28a745; color: white; text-decoration: none; padding: 14px; border-radius: 10px; font-weight: bold; font-size: 16px; margin-top: 15px; box-shadow: 0 4px 10px rgba(40,167,69,0.3); }}
            .guide {{ text-align: left; background: #f8f9fa; padding: 12px; border-radius: 10px; font-size: 12.5px; color: #444; margin-top: 18px; line-height: 1.6; border: 1px solid #e9ecef; }}
        </style>
    </head>
    <body>
        <div class="box">
            <h2>📲 Easy Data & MLBB App</h2>
            <p style="color:#555; font-size:14px; margin:0;">24Hr Data, U9 & Any Bill ဝယ်ယူမှု၊ ငွေချိန်း နှင့် MLBB Custom Match App</p>
            <a class="btn" href="{APK_DIRECT_URL}">⬇️ Download APK (8.66 MB)</a>
            <div class="guide">
                <strong>📌 App သွင်းနည်း လမ်းညွှန် -</strong><br>
                ၁။ အပေါ်က အစိမ်းရောင် <b>Download APK</b> ခလုတ်ကို နှိပ်ပါ။<br>
                ၂။ ဒေါင်းလုဒ်ပြီးပါက ဖိုင်ကိုဖွင့်ပြီး <b>Install</b> နှိပ်ပါ။<br>
                ၃။ Xiaomi/Redmi ဖုန်းများဖြစ်ပါက Settings မှ <b>Allow from this source</b> ကို ဖွင့်ပြီး <b>Continue installing</b> နှိပ်ပါ။
            </div>
        </div>
    </body>
    </html>
    """, 200

@app.route('/packages', methods=['GET'])
def fetch_packages():
    pkgs = get_all_packages()
    grouped = {cat: [] for cat in VALID_CATEGORIES}
    sorted_items = sorted(pkgs.values(), key=lambda x: x.get('order', 99))
    for item in sorted_items:
        cat = item.get("cat")
        if cat in grouped:
            grouped[cat].append(item)
    return jsonify(grouped)

@app.route('/auth', methods=['POST'])
def auth():
    data = request.json
    mode = data.get('mode')
    phone = str(data.get('phone', '')).strip()
    password = str(data.get('password', '')).strip()
    ref_code = str(data.get('ref_code', '')).strip().upper()

    user = get_user(phone)

    if mode == 'register':
        if not is_valid_mm_phone(phone):
            return jsonify({
                "status": "error",
                "msg": "⚠️ ဖုန်းနံပါတ် မှားယွင်းနေပါသည်။ 09 ဖြင့်စသော ဂဏန်းသီးသန့် (၉ လုံး မှ ၁၁ လုံးအတွင်း) သာ ရိုက်ထည့်ပါ။"
            })
        if user:
            return jsonify({"status": "error", "msg": "⚠️ ဤဖုန်းနံပါတ်ဖြင့် အကောင့်တစ်ကောင့် ဖွင့်ထားပြီးသားဖြစ်ပါသည်။"})

        valid_referrer_phone = ""
        if ref_code:
            owner_phone = get_phone_by_invite_code(ref_code)
            if not owner_phone:
                return jsonify({"status": "error", "msg": "⚠️ မိတ်ဆက်ကုဒ် (Invite Code) မှားယွင်းနေပါသည်။ မှန်ကန်သော Invite Code ထည့်ပါ (မရှိပါက အလွတ်ထားပါ)။"})
            if owner_phone == phone:
                return jsonify({"status": "error", "msg": "⚠️ မိမိ၏ Invite Code ကို ပြန်ထည့်၍ မရပါ။"})
            valid_referrer_phone = owner_phone

        new_invite_code = generate_random_invite_code()
        save_user(phone, {
            "password": password,
            "balance": 0,
            "invite_code": new_invite_code,
            "referred_by": valid_referrer_phone,
            "ref_bonus_paid": False,
            "ref_count": 0,
            "ref_earned": 0,
            "registered_ts": int(time.time()),
            "points": 0,
            "checkin_streak": 0,
            "last_checkin_date": "",
            "spin_tickets": 0,
            "free_1gb_vouchers": 0,
            "saved_numbers": []
        })
        requests.put(f"{FIREBASE_URL}/invite_codes/{new_invite_code}.json", json=phone)

        return jsonify({"status": "success", "msg": "✅ အကောင့်သစ်ဖွင့်ခြင်း အောင်မြင်ပါသည်။ Login ပြန်ဝင်ပါ။"})

    elif mode == 'login':
        if user and str(user.get("password")) == str(password):
            inv_code = ensure_user_invite_code(phone, user)
            return jsonify({
                "status": "success",
                "balance": user.get("balance", 0),
                "invite_code": inv_code
            })
        return jsonify({"status": "error", "msg": "ဖုန်းနံပါတ် သို့မဟုတ် Password မှားယွင်းနေပါသည်။"})

@app.route('/user_data/<phone>', methods=['GET'])
def user_data(phone):
    user = get_user(phone)
    if not user:
        return jsonify({
            "balance": 0,
            "history": [],
            "ref_count": 0,
            "ref_earned": 0,
            "invite_code": "",
            "points": 0,
            "checkin_streak": 0,
            "checked_in_today": False,
            "spin_tickets": 0,
            "free_1gb_vouchers": 0,
            "saved_numbers": [],
            "can_bind_invite": False,
            "latest_alert": "",
            "spin_slots": [{"id": s["id"], "label": s["label"], "type": s["type"]} for s in SPIN_SLOTS]
        })

    bal = user.get("balance", 0)
    ref_count = user.get("ref_count", 0)
    ref_earned = user.get("ref_earned", 0)
    inv_code = ensure_user_invite_code(phone, user)
    hist = get_history(phone, limit=25)

    today_iso = get_mm_date_iso()
    last_ci = str(user.get("last_checkin_date", ""))
    checked_in_today = (last_ci == today_iso)

    reg_ts = int(user.get("registered_ts", 0))
    can_bind_invite = (
        not bool(user.get("referred_by"))
        and reg_ts > 0
        and (int(time.time()) - reg_ts) <= 86400
    )

    return jsonify({
        "balance": bal,
        "history": hist,
        "ref_count": ref_count,
        "ref_earned": ref_earned,
        "invite_code": inv_code,
        "referred_by": user.get("referred_by", ""),
        "can_bind_invite": can_bind_invite,
        "points": int(user.get("points", 0)),
        "checkin_streak": int(user.get("checkin_streak", 0)),
        "checked_in_today": checked_in_today,
        "spin_tickets": int(user.get("spin_tickets", 0)),
        "free_1gb_vouchers": int(user.get("free_1gb_vouchers", 0)),
        "saved_numbers": user.get("saved_numbers") if isinstance(user.get("saved_numbers"), list) else [],
        "latest_alert": user.get("latest_alert", ""),
        "spin_slots": [{"id": s["id"], "label": s["label"], "type": s["type"]} for s in SPIN_SLOTS]
    })

# ================= LATE INVITE CODE BINDING (WITHIN 24 HOURS) =================
@app.route('/bind_invite', methods=['POST'])
def bind_invite():
    data = request.json or {}
    phone = str(data.get('user_phone', '')).strip()
    ref_code = str(data.get('ref_code', '')).strip().upper()

    user = get_user(phone)
    if not user:
        return jsonify({"status": "error", "msg": "အကောင့် မတွေ့ပါ။"})

    if user.get("referred_by"):
        return jsonify({"status": "error", "msg": "⚠️ မိတ်ဆက်ကုဒ် ဖြည့်သွင်းပြီးသား ဖြစ်ပါသည်။"})

    reg_ts = int(user.get("registered_ts", 0))
    if reg_ts > 0 and (int(time.time()) - reg_ts) > 86400:
        return jsonify({"status": "error", "msg": "⚠️ အကောင့်ဖွင့်ပြီး ၂၄ နာရီ ကျော်လွန်သွားပြီ ဖြစ်ပါသည်။"})

    owner_phone = get_phone_by_invite_code(ref_code)
    if not owner_phone:
        return jsonify({"status": "error", "msg": "⚠️ မိတ်ဆက်ကုဒ် (Invite Code) မှားယွင်းနေပါသည်။"})
    if owner_phone == phone:
        return jsonify({"status": "error", "msg": "⚠️ မိမိ၏ Invite Code ကို ပြန်ထည့်၍ မရပါ။"})

    save_user(phone, {"referred_by": owner_phone})
    return jsonify({"status": "success", "msg": "✅ မိတ်ဆက်ကုဒ် ချိတ်ဆက်ပြီးပါပြီ! ပထမဆုံး 10,000 Ks+ ငွေသွင်းပါက မိတ်ဆက်သူ ဆုကြေးရရှိပါမည်။"})

# ================= DAILY 7-DAY CHECK-IN (7 DAYS -> 100 PTS | 500 PTS -> AUTO 500 KS WALLET) =================
@app.route('/daily_checkin', methods=['POST'])
def daily_checkin():
    data = request.json or {}
    phone = str(data.get('user_phone', '')).strip()
    user = get_user(phone)
    if not user:
        return jsonify({"status": "error", "msg": "အကောင့် မတွေ့ပါ။"})

    now_mm = get_mm_now()
    today_iso = now_mm.strftime("%Y-%m-%d")
    yesterday_iso = (now_mm - timedelta(days=1)).strftime("%Y-%m-%d")

    last_ci = str(user.get("last_checkin_date", ""))
    if last_ci == today_iso:
        return jsonify({"status": "error", "msg": "⚠️ ယနေ့အတွက် Daily Check-in ဝင်ရောက်ပြီးသား ဖြစ်ပါသည်။ မနက်ဖြန်မှ ထပ်မံဝင်ရောက်ပါ။"})

    prev_streak = int(user.get("checkin_streak", 0))
    if last_ci == yesterday_iso:
        new_streak = prev_streak + 1
    else:
        new_streak = 1

    cur_points = int(user.get("points", 0))
    cur_bal = int(user.get("balance", 0))
    ts = int(time.time())

    earned_pts = 0
    converted_ks = 0
    msg = f"✅ Day {new_streak}/7 Check-in အောင်မြင်ပါပြီ! ၇ ရက်ပြည့်ပါက 100 Points ရရှိပါမည်။"

    if new_streak >= 7:
        earned_pts = 100
        cur_points += 100
        new_streak = 0
        msg = f"🎉 ၇ ရက်ဆက်တိုက် Check-in ပြည့်မြောက်၍ 100 Points ရရှိပါပြီ! (လက်ရှိ Points: {cur_points})"

        if cur_points >= 500:
            converted_ks = (cur_points // 500) * 500
            cur_points = cur_points % 500
            cur_bal += converted_ks
            add_history(phone, f"checkin_conv_{ts}", {
                "type": "topup",
                "title": f"🎁 Check-in 500 Points ပြည့် Auto Wallet ({converted_ks:,} Ks)",
                "amount": converted_ks,
                "status": "✅ Auto ငွေဝင်ပြီး",
                "time": get_mm_time(),
                "timestamp": ts
            })
            set_user_alert(phone, f"🎉 Check-in Points 500 ပြည့်မြောက်၍ Main Wallet ထဲသို့ {converted_ks:,} Ks Auto ဝင်ရောက်သွားပါပြီ!")
            msg = f"🏆 ၇ ရက်ပြည့် 100 Points ရရှိပြီး စုစုပေါင်း 500 Points ပြည့်သွားသဖြင့် Main Wallet ထဲသို့ {converted_ks:,} Ks Auto ဝင်ရောက်သွားပါပြီ!"

    save_user(phone, {
        "last_checkin_date": today_iso,
        "checkin_streak": new_streak,
        "points": cur_points,
        "balance": cur_bal
    })

    return jsonify({
        "status": "success",
        "msg": msg,
        "checkin_streak": new_streak,
        "points": cur_points,
        "balance": cur_bal,
        "earned_points": earned_pts,
        "converted_ks": converted_ks
    })

# ================= SPIN WHEEL (TRUE RANDOM SELECTION USING SYSTEM ENTROPY) =================
@app.route('/spin_wheel', methods=['POST'])
def spin_wheel():
    data = request.json or {}
    phone = str(data.get('user_phone', '')).strip()
    user = get_user(phone)
    if not user:
        return jsonify({"status": "error", "msg": "အကောင့် မတွေ့ပါ။"})

    tickets = int(user.get("spin_tickets", 0))
    if tickets <= 0:
        return jsonify({"status": "error", "msg": "⚠️ Spin Ticket မရှိသေးပါ။ တစ်ကြိမ်တည်း 50,000 Ks နှင့်အထက် ငွေသွင်းပြီး Ticket ရယူပါ။"})

    # os.urandom (SystemRandom) ဖြင့် အချိန်မရွေး ကျပန်း (True Random) ရွေးချယ်မည်
    total_weight = sum(s["weight"] for s in SPIN_SLOTS)
    r = sys_random.uniform(0, total_weight)
    upto = 0
    chosen = SPIN_SLOTS[0]
    for s in SPIN_SLOTS:
        if upto + s["weight"] >= r:
            chosen = s
            break
        upto += s["weight"]

    new_tickets = tickets - 1
    cur_bal = int(user.get("balance", 0))
    cur_vouchers = int(user.get("free_1gb_vouchers", 0))
    ts = int(time.time())

    if chosen["type"] == "cash":
        prize_ks = int(chosen["value"])
        cur_bal += prize_ks
        add_history(phone, f"spin_cash_{ts}", {
            "type": "topup",
            "title": f"🎡 Spin Wheel ဆုမဲ ({prize_ks:,} Ks)",
            "amount": prize_ks,
            "status": "✅ Auto ငွေဝင်ပြီး",
            "time": get_mm_time(),
            "timestamp": ts
        })
        set_user_alert(phone, f"🎉 Spin Wheel မှ {prize_ks:,} Ks ဆုမဲပေါက်၍ Wallet ထဲ Auto ဝင်ရောက်ပြီးပါပြီ!")
        result_msg = f"🎉 ဂုဏ်ယူပါတယ်! {prize_ks:,} Ks ဆုမဲပေါက်ပြီး Main Wallet ထဲသို့ Auto ဝင်ရောက်သွားပါပြီ!"

    elif chosen["type"] == "free_1gb":
        cur_vouchers += 1
        add_history(phone, f"spin_1gb_{ts}", {
            "type": "topup",
            "title": "🎁 Spin Wheel ဆုမဲ (ကြိုက်နှစ်သက်ရာ 1Gလက်ဆောင်)",
            "amount": 0,
            "status": "✅ 1G Voucher ရရှိပြီး",
            "time": get_mm_time(),
            "timestamp": ts
        })
        set_user_alert(phone, "🎁 Spin Wheel မှ 'ကြိုက်နှစ်သက်ရာ 1Gလက်ဆောင်' ဆုမဲပေါက်ပါပြီ! 1GB Data ဝယ်ယူရာတွင် အခမဲ့ အသုံးပြုနိုင်ပါသည်။")
        result_msg = "🎁 ဂုဏ်ယူပါတယ်! 'ကြိုက်နှစ်သက်ရာ 1Gလက်ဆောင်' ဆုမဲပေါက်ပါပြီ! 1GB Data ဝယ်ယူရာတွင် အခမဲ့ (0 Ks) ဖြင့် အသုံးပြုနိုင်ပါပြီ။"

    else:
        result_msg = f"😊 {chosen['label']}! နောက်တစ်ကြိမ် ထပ်မံကံစမ်းကြည့်ပါဗျ။"

    save_user(phone, {
        "spin_tickets": new_tickets,
        "balance": cur_bal,
        "free_1gb_vouchers": cur_vouchers
    })

    return jsonify({
        "status": "success",
        "slot_id": chosen["id"],
        "prize_type": chosen["type"],
        "prize_label": chosen["label"],
        "prize_value": chosen["value"],
        "msg": result_msg,
        "spin_tickets": new_tickets,
        "balance": cur_bal,
        "free_1gb_vouchers": cur_vouchers
    })

# ================= 1A. OPTIONAL WEBHOOKS (BACKUP) =================
@app.route('/payment_webhook', methods=['GET', 'POST'])
def payment_webhook():
    data = {}
    if request.args:
        data.update(request.args.to_dict())
    if request.form:
        data.update(request.form.to_dict())
    json_data = request.get_json(silent=True)
    if isinstance(json_data, dict):
        data.update(json_data)

    sender = str(data.get("sender") or data.get("from") or data.get("title") or "Noti Forwarder")
    message = str(data.get("msg") or data.get("message") or data.get("text") or "")

    res_body, status_code = process_incoming_payment_notification(sender, message)
    return jsonify(res_body), status_code

@app.route('/sms_webhook', methods=['GET', 'POST'])
def sms_webhook():
    data = {}
    if request.args:
        data.update(request.args.to_dict())
    if request.form:
        data.update(request.form.to_dict())
    json_data = request.get_json(silent=True)
    if isinstance(json_data, dict):
        data.update(json_data)

    secret = str(data.get("secret", "")).strip()
    if secret != SMS_SECRET_KEY:
        return jsonify({"status": "error", "msg": "Invalid secret"}), 403

    sender = str(data.get("sender", ""))
    message = str(data.get("message") or data.get("msg") or "")

    res_body, status_code = process_incoming_payment_notification(sender, message)
    return jsonify(res_body), status_code

# ================= 1B. WALLET TOPUP (OCR AUTO-FILL TID + AUTO TICKET GRANT) =================
@app.route('/upload_receipt', methods=['POST'])
def upload_receipt():
    user_phone = request.form.get('user_phone')
    amount = int(request.form.get('amount'))
    method = request.form.get('method')
    raw_tid = request.form.get('tid', '').strip()
    receipt_img = request.files['receipt']

    if raw_tid and len(raw_tid) < 4:
        return jsonify({"status": "error", "msg": "ပြေစာပေါ်မှ လုပ်ငန်းစဉ်အမှတ် (နောက်ဆုံး ၆ လုံး) မှန်ကန်စွာ ထည့်ပါ (သို့မဟုတ် Auto ဖတ်ရန် အလွတ်ထားပါ)။"})

    input_last6 = raw_tid[-6:] if len(raw_tid) >= 6 else raw_tid

    img_bytes = receipt_img.read()
    img_filename = receipt_img.filename or "receipt.jpg"

    user = get_user(user_phone)

    ocr_ok, ocr_reason, resolved_last6, ocr_data = verify_receipt_with_ocr_space(img_bytes, img_filename, amount, input_last6)

    clean_tid = resolved_last6 or input_last6 or f"m{int(time.time()) % 1000000:06d}"

    tid_check = requests.get(f"{FIREBASE_URL}/used_tids/{clean_tid}.json").json()
    if tid_check:
        return jsonify({"status": "error", "msg": f"⚠️ ဤပြေစာ (#{clean_tid}) ကို အသုံးပြုပြီးသား ဖြစ်နေပါသည်!"})

    verified = requests.get(f"{FIREBASE_URL}/verified_sms/{clean_tid}.json").json()
    sms_ok = bool(verified and isinstance(verified, dict) and int(verified.get("amount", 0)) == amount)

    if ocr_ok or sms_ok:
        verify_source = "ocr_space" if ocr_ok else "auto_noti"
        requests.put(f"{FIREBASE_URL}/used_tids/{clean_tid}.json", json={
            "user": user_phone,
            "amount": amount,
            "status": "confirmed",
            "confirmed_by": verify_source,
            "confirmed_at": get_mm_time()
        })
        if sms_ok:
            requests.delete(f"{FIREBASE_URL}/verified_sms/{clean_tid}.json")

        current_bal = user.get("balance", 0) if user else 0
        save_user(user_phone, {"balance": current_bal + amount})

        add_history(user_phone, f"topup_{clean_tid}", {
            "type": "topup",
            "title": f"Wallet ငွေသွင်း ({method} - #{clean_tid})",
            "amount": amount,
            "status": "✅ Auto ငွေဝင်ပြီး (OCR Verified)",
            "time": get_mm_time(),
            "timestamp": int(time.time())
        })

        bonus_txt = apply_referral_bonus_if_eligible(user_phone, user, amount)
        ticket_txt = grant_topup_tickets_if_eligible(user_phone, get_user(user_phone), amount)
        earned_tickets = calculate_spin_tickets_for_topup(amount)

        alert_msg = f"✅ ငွေသွင်း {amount:,} Ks (#{clean_tid}) Auto ဝင်ရောက်ပြီးပါပြီ!"
        if earned_tickets > 0:
            alert_msg += f" 🎟 Spin Ticket +{earned_tickets} ကဒ် ရရှိပါသည်။"
        set_user_alert(user_phone, alert_msg)

        ocr_detail_line = ""
        if ocr_data and isinstance(ocr_data, dict) and ocr_data.get("receiver"):
            ocr_detail_line = f"\n🤖 OCR စစ်ဆေးချက်: <code>{ocr_data.get('receiver')}</code>"

        caption = (
            f"⚡ <b>OCR Auto Top-up အောင်မြင်သည်! (Confirm နှိပ်ရန်မလို)</b>\n\n"
            f"👤 အကောင့်: <code>{user_phone}</code>\n"
            f"💳 Payment: {method}\n"
            f"🔢 နောက်ဆုံး ၆ လုံး: <code>{clean_tid}</code>\n"
            f"💰 ပမာဏ: <b>{amount:,} Ks</b>{ocr_detail_line}\n"
            f"🕒 အချိန်: {get_mm_time()}{bonus_txt}{ticket_txt}"
        )
        data_bot.send_photo(DATA_ADMIN_ID, (img_filename, img_bytes), caption=caption, parse_mode="HTML")

        user_reply = f"✅ ပြေစာ (#{clean_tid}) အတည်ပြုပြီးပါပြီ! သင့်အကောင့်ထဲသို့ {amount:,} Ks ချက်ချင်း ဝင်ရောက်သွားပါပြီ။"
        if earned_tickets > 0:
            user_reply += f"\n🎟 Spin Ticket +{earned_tickets} ကဒ် ရရှိပါပြီ! ယခုပဲ Spin တန်းလှည့်နိုင်ပါပြီ။"

        return jsonify({
            "status": "success",
            "msg": user_reply,
            "earned_tickets": earned_tickets,
            "auto_verified": True
        })

    requests.put(f"{FIREBASE_URL}/used_tids/{clean_tid}.json", json={
        "user": user_phone,
        "amount": amount,
        "status": "pending"
    })

    add_history(user_phone, f"topup_{clean_tid}", {
        "type": "topup",
        "title": f"Wallet ငွေသွင်း ({method} - #{clean_tid})",
        "amount": amount,
        "status": "⏳ စစ်ဆေးဆဲ",
        "time": get_mm_time(),
        "timestamp": int(time.time())
    })

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("✅ အတည်ပြုပါ (Confirm)", callback_data=f"confirm_{user_phone}_{amount}_{clean_tid}"),
        InlineKeyboardButton("❌ ပယ်ဖျက်မည်", callback_data=f"reject_{user_phone}_{clean_tid}")
    )

    ref_note = ""
    if user and user.get("referred_by") and not user.get("ref_bonus_paid") and amount >= 10000:
        ref_note = f"\n🎁 <i>(ပထမဆုံး 10k+ ငွေသွင်းမှုဖြစ်၍ မိတ်ဆက်သူ <code>{user.get('referred_by')}</code> ထံ 1,000 Ks Auto ဝင်ပါမည်)</i>"

    ticket_note = ""
    est_tickets = calculate_spin_tickets_for_topup(amount)
    if est_tickets > 0:
        ticket_note = f"\n🎟 <i>(Confirm နှိပ်ပြီးပါက Spin Ticket +{est_tickets} ကဒ် Auto ဝင်ပါမည်)</i>"

    caption = (
        f"🔔 <b>Wallet ငွေဖြည့်သွင်းမှု အသစ် (Manual စစ်ရန်)</b>\n"
        f"⚠️ <i>OCR မှတ်ချက်: {ocr_reason}</i>\n\n"
        f"👤 အကောင့်: <code>{user_phone}</code>\n"
        f"💳 Payment: {method}\n"
        f"🔢 နောက်ဆုံး ၆ လုံး: <code>{clean_tid}</code>\n"
        f"💰 ပမာဏ: <b>{amount:,} Ks</b>\n"
        f"🕒 အချိန်: {get_mm_time()}{ref_note}{ticket_note}"
    )

    data_bot.send_photo(DATA_ADMIN_ID, (img_filename, img_bytes), caption=caption, parse_mode="HTML", reply_markup=markup)
    return jsonify({"status": "success", "msg": "ပြေစာပို့ပြီးပါပြီ။ Admin အတည်ပြုပြီးပါက အကောင့်ထဲ ငွေဝင်လာပါမည်။", "auto_verified": False})

# ================= 2A. ငွေချိန်း & MYTELPAY ငွေဖြည့် (DATA BOT) =================
@app.route('/exchange_request', methods=['POST'])
def exchange_request():
    user_phone = request.form.get('user_phone')
    ex_type = request.form.get('ex_type')
    amount = int(request.form.get('amount'))
    recv_phone = request.form.get('recv_phone', '').strip()
    recv_name = request.form.get('recv_name', '').strip()
    tid = request.form.get('tid', '').strip()
    receipt_img = request.files['receipt']

    if not tid or len(tid) < 4:
        return jsonify({"status": "error", "msg": "ပြေစာပေါ်မှ လုပ်ငန်းစဉ်အမှတ် (နောက်ဆုံး ၆ လုံး) မှန်ကန်စွာ ထည့်ပါ။"})

    tid_check = requests.get(f"{FIREBASE_URL}/used_tids/ex_{tid}.json").json()
    if tid_check:
        return jsonify({"status": "error", "msg": "⚠️ ဤပြေစာကို အသုံးပြုပြီးသား ဖြစ်နေပါသည်!"})

    requests.put(f"{FIREBASE_URL}/used_tids/ex_{tid}.json", json={"user": user_phone, "amount": amount})

    ts = int(time.time())
    add_history(user_phone, f"ex_{ts}", {
        "type": "buy",
        "title": f"💱 {ex_type} -> {recv_phone} ({recv_name})",
        "amount": amount,
        "status": "⏳ ငွေချိန်း/လွှဲပေးနေဆဲ",
        "time": get_mm_time(),
        "timestamp": ts
    })

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("✅ လွှဲပြီးပြီ (Done)", callback_data=f"exdone_{user_phone}_{ts}"),
        InlineKeyboardButton("❌ ပယ်ဖျက်မည်", callback_data=f"exrej_{user_phone}_{ts}")
    )

    caption = (
        f"💱 <b>ငွေချိန်း / MytelPay အော်ဒါအသစ်</b>\n\n"
        f"🔄 အမျိုးအစား: <b>{ex_type}</b>\n"
        f"💰 ပမာဏ: <b>{amount:,} Ks</b> (300 Ks အပိုပါ/မပါ စစ်ပါ)\n"
        f"📱 ပြန်လွှဲပေးရမည့် ဖုန်း (နှိပ်၍ Copy ယူပါ):\n"
        f"👉 <code>{recv_phone}</code>\n"
        f"👤 အကောင့်နာမည်: <b>{recv_name}</b>\n"
        f"🔢 ပြေစာ No: <code>{tid}</code>\n"
        f"👤 တင်သူအကောင့်: <code>{user_phone}</code>\n"
        f"🕒 အချိန်: {get_mm_time()}"
    )

    data_bot.send_photo(DATA_ADMIN_ID, receipt_img, caption=caption, parse_mode="HTML", reply_markup=markup)
    return jsonify({"status": "success", "msg": "ပြေစာပို့ပြီးပါပြီ! Admin စစ်ဆေးပြီးပါက လွှဲပေးပါမည်။"})

# ================= 2B. WAVE ID & PASSWORD ငွေထုတ်ခြင်း (DATA BOT - 200 KS FEE) =================
@app.route('/wave_pass_withdraw', methods=['POST'])
def wave_pass_withdraw():
    data = request.json
    user_phone = data.get('user_phone')
    wave_id = data.get('wave_id', '').strip()
    wave_pass = data.get('wave_pass', '').strip()
    recv_method = data.get('recv_method', '').strip()
    recv_phone = data.get('recv_phone', '').strip()
    recv_name = data.get('recv_name', '').strip()
    amount = int(data.get('amount', 0))

    if len(wave_pass) != 6 or not wave_pass.isdigit():
        return jsonify({"status": "error", "msg": "⚠️ Wave Password ဂဏန်း (၆) လုံး အတိအကျ ရိုက်ထည့်ပါ။"})

    if amount <= 200:
        return jsonify({"status": "error", "msg": "⚠️ ထုတ်ယူမည့် ငွေပမာဏသည် ဝန်ဆောင်ခ ၂၀၀ ကျပ် ထက် များရပါမည်။"})

    net_receive = amount - 200
    ts = int(time.time())

    add_history(user_phone, f"wpwd_{ts}", {
        "type": "buy",
        "title": f"🔐 Wave Pass ငွေထုတ် -> {recv_method} ({recv_phone})",
        "amount": amount,
        "status": "⏳ Admin ဆောင်ရွက်နေဆဲ",
        "time": get_mm_time(),
        "timestamp": ts
    })

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("✅ ထုတ်လွှဲပြီးပြီ (Done)", callback_data=f"wpwddone_{user_phone}_{ts}"),
        InlineKeyboardButton("❌ ပယ်ဖျက်မည်", callback_data=f"wpwdrej_{user_phone}_{ts}")
    )

    msg = (
        f"🔐 <b>Wave ID & Password ငွေထုတ်အော်ဒါအသစ်</b>\n\n"
        f"📱 <b>Wave ID (နှိပ်၍ Copy ယူပါ):</b>\n"
        f"👉 <code>{wave_id}</code>\n"
        f"🔑 <b>Wave Password (6 လုံး):</b> <code>{wave_pass}</code>\n"
        f"------------------------\n"
        f"💰 Wave ထဲမှ ထုတ်ရမည့်ငွေ: <b>{amount:,} Ks</b>\n"
        f"✂️ ဝန်ဆောင်ခ နုတ်ယူငွေ: <b>200 Ks</b>\n"
        f"💵 <b>ပြန်လွှဲပေးရမည့် အသားတင်ငွေ: {net_receive:,} Ks</b>\n"
        f"------------------------\n"
        f"💳 လက်ခံမည့် အမျိုးအစား: <b>{recv_method}</b>\n"
        f"📲 လက်ခံမည့် ဖုန်း (Copy ယူပါ):\n"
        f"👉 <code>{recv_phone}</code>\n"
        f"👤 အကောင့်နာမည်: <b>{recv_name}</b>\n"
        f"👤 တင်သူအကောင့်: <code>{user_phone}</code>\n"
        f"🕒 အချိန်: {get_mm_time()}"
    )
    data_bot.send_message(DATA_ADMIN_ID, msg, parse_mode="HTML", reply_markup=markup)

    return jsonify({
        "status": "success",
        "msg": f"✅ Wave Password ငွေထုတ်အော်ဒါ တင်ပြီးပါပြီ!\nဝန်ဆောင်ခ 200 Ks နုတ်ပြီး {net_receive:,} Ks ကို မကြာမီ လွှဲပေးပါမည်။"
    })

# ================= 3. WALLET ငွေထုတ်ခြင်း (MLBB BOT) =================
@app.route('/withdraw', methods=['POST'])
def withdraw_money():
    data = request.json
    user_phone = data.get('user_phone')
    amount = int(data.get('amount', 0))
    method = data.get('method')
    recv_phone = data.get('recv_phone', '').strip()
    recv_name = data.get('recv_name', '').strip()

    if amount < 5000:
        return jsonify({"status": "error", "msg": "⚠️ အနည်းဆုံး ၅,၀၀၀ ကျပ် (5,000 Ks) မှသာ ငွေထုတ်ယူနိုင်ပါသည်။"})

    user = get_user(user_phone)
    current_bal = user.get("balance", 0) if user else 0

    if current_bal < amount:
        return jsonify({"status": "error", "msg": f"လက်ကျန်ငွေ မလုံလောက်ပါ။ (လက်ကျန်: {current_bal:,} Ks)"})

    save_user(user_phone, {"balance": current_bal - amount})

    ts = int(time.time())
    add_history(user_phone, f"wd_{ts}", {
        "type": "buy",
        "title": f"💸 ငွေထုတ် ({method} - {recv_phone} / {recv_name})",
        "amount": amount,
        "status": "⏳ ငွေထုတ်ပေးနေဆဲ",
        "time": get_mm_time(),
        "timestamp": ts
    })

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("✅ ငွေလွှဲပြီးပြီ (Paid)", callback_data=f"wddone_{user_phone}_{ts}"),
        InlineKeyboardButton("🔄 ပယ်ဖျက်/ငွေပြန်အမ်း", callback_data=f"wdrej_{user_phone}_{amount}_{ts}")
    )

    msg = (
        f"💸 <b>ငွေထုတ်ယူမှု အသစ် (Withdraw)</b>\n\n"
        f"👤 အကောင့်: <code>{user_phone}</code>\n"
        f"💳 နည်းလမ်း: <b>{method}</b>\n"
        f"📱 လက်ခံမည့်ဖုန်း (နှိပ်၍ Copy ယူပါ):\n"
        f"👉 <code>{recv_phone}</code>\n"
        f"👤 အကောင့်နာမည်: <b>{recv_name}</b>\n"
        f"💰 ထုတ်ယူငွေ: <b>{amount:,} Ks</b> (Wallet မှ ဖြတ်ပြီး)\n"
        f"🕒 အချိန်: {get_mm_time()}"
    )
    mlbb_bot.send_message(MLBB_ADMIN_ID, msg, parse_mode="HTML", reply_markup=markup)

    return jsonify({"status": "success", "msg": "✅ ငွေထုတ်ယူရန် တင်ပြီးပါပြီ! Admin မှ မကြာမီ လွှဲပေးပါမည်။"})

# ================= 4. DATA / U9 / PLAN / ANY BILL ဝယ်ယူခြင်း (SUPPORTS FREE 1G VOUCHER) =================
@app.route('/buy_package', methods=['POST'])
def buy_package():
    data = request.json
    user_phone = data.get('user_phone')
    target_phone = data.get('target_phone', '').strip()
    pkg_name = str(data.get('pkg_name', ''))
    price = int(data.get('price'))
    provider = str(data.get('provider', ''))
    use_free_1gb = bool(data.get('use_free_1gb', False))

    if provider != "Any Bill":
        if "Mytel" in provider and not target_phone.startswith("096"):
            return jsonify({"status": "error", "msg": "⚠️ Mytel အတွက် 096 ဖြင့်စသော ဖုန်းနံပါတ်သာ ထည့်သွင်းပါ။"})
        if "Eagle" in provider and not target_phone.startswith("097"):
            return jsonify({"status": "error", "msg": "⚠️ Atom အတွက် 097 ဖြင့်စသော ဖုန်းနံပါတ်သာ ထည့်သွင်းပါ။"})
        if "U9" in provider and not target_phone.startswith("099"):
            return jsonify({"status": "error", "msg": "⚠️ U9 အတွက် 099 ဖြင့်စသော ဖုန်းနံပါတ်သာ ထည့်သွင်းပါ။"})

    user = get_user(user_phone)
    current_bal = user.get("balance", 0) if user else 0
    cur_vouchers = int(user.get("free_1gb_vouchers", 0)) if user else 0

    charged_price = price
    voucher_used_note = ""

    if use_free_1gb:
        is_1gb_pkg = any(k in pkg_name.lower() for k in ["1gb", "1g", "870mb"]) and "ဖုန်းဘေလ်" not in pkg_name and "min" not in pkg_name.lower() and "15gb" not in pkg_name.lower() and "120gb" not in pkg_name.lower() and "135gb" not in pkg_name.lower()
        if cur_vouchers <= 0:
            return jsonify({"status": "error", "msg": "⚠️ 1G လက်ဆောင် Voucher မရှိပါ။"})
        if not is_1gb_pkg:
            return jsonify({"status": "error", "msg": "⚠️ 1G လက်ဆောင် Voucher ကို 1GB Data Package များတွင်သာ အသုံးပြုနိုင်ပါသည်။"})

        charged_price = 0
        save_user(user_phone, {"free_1gb_vouchers": cur_vouchers - 1})
        voucher_used_note = "🎁 [1G လက်ဆောင် Voucher] "
    else:
        if current_bal < price:
            return jsonify({"status": "error", "type": "low_balance", "msg": "သင့်အကောင့်ထဲတွင် လက်ကျန်ငွေ မလုံလောက်ပါ။"})
        save_user(user_phone, {"balance": current_bal - price})

    remember_saved_number(user_phone, get_user(user_phone), target_phone)

    ts = int(time.time())
    order_id = f"ord_{ts}"
    add_history(user_phone, order_id, {
        "type": "buy",
        "title": f"{voucher_used_note}{pkg_name} -> {target_phone}",
        "amount": charged_price,
        "status": "⏳ ပို့ဆောင်နေဆဲ",
        "time": get_mm_time(),
        "timestamp": ts
    })

    markup = InlineKeyboardMarkup()
    markup.row(
        InlineKeyboardButton("✅ ပို့ပြီး (Done)", callback_data=f"done_{user_phone}_{ts}"),
        InlineKeyboardButton("🔄 ငွေပြန်အမ်း (Refund)", callback_data=f"refund_{user_phone}_{charged_price}_{ts}")
    )

    mm_now = get_mm_now()
    is_mb_time = (7 <= mm_now.hour < 19)
    time_note = "" if is_mb_time else "\n⚠️ <i>(ညပိုင်း Order ဖြစ်ပါသည် - MB/Data ဖြစ်ပါက မနက် 7:00 တွင် ထည့်ပေးရန်)</i>"

    order_msg = (
        f"📦 <b>Data / Bill အော်ဒါအသစ် ဝင်ပါသည်</b>\n\n"
        f"📱 ထည့်ပေးရမည့်ဖုန်း (နှိပ်၍ Copy ယူပါ):\n"
        f"👉 <code>{target_phone}</code>\n\n"
        f"🎁 Package: <b>{voucher_used_note}{pkg_name}</b>\n"
        f"⚙️ အမျိုးအစား/App: <b>{provider}</b>\n"
        f"💵 ဖြတ်ထားသောငွေ: {charged_price:,} Ks\n"
        f"👤 ဝယ်သူအကောင့်: <code>{user_phone}</code>\n"
        f"🕒 အချိန်: {get_mm_time()}{time_note}"
    )
    data_bot.send_message(DATA_ADMIN_ID, order_msg, parse_mode="HTML", reply_markup=markup)

    if is_mb_time or provider == "Any Bill" or "ဖုန်းဘေလ်" in pkg_name:
        reply_msg = "✅ အော်ဒါတင်ပြီးပါပြီ။ မကြာမီ သင့်ဖုန်းသို့ ရောက်ရှိလာပါမည်။"
    else:
        reply_msg = "✅ အော်ဒါလက်ခံရရှိပါပြီ! MB/Data ထည့်သွင်းချိန်သည် မနက် 7:00 မှ ည 7:00 အတွင်း ဖြစ်သောကြောင့် မနက် 7:00 နာရီတွင် ဦးစားပေး ပို့ဆောင်ပေးပါမည်။"

    return jsonify({"status": "success", "msg": reply_msg})

# ================= 5. MLBB CUSTOM MATCH =================
@app.route('/mlbb/matches', methods=['GET'])
def get_mlbb_matches():
    res = requests.get(f"{FIREBASE_URL}/mlbb_matches.json")
    if res.status_code == 200 and res.json():
        data = res.json()
        open_matches = [v for v in data.values() if isinstance(v, dict) and v.get("status") == "open"]
        open_matches.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
        return jsonify(open_matches)
    return jsonify([])

@app.route('/mlbb/create', methods=['POST'])
def create_mlbb_match():
    data = request.json
    user_phone = data.get('user_phone')
    game_id = data.get('game_id')
    contact = data.get('contact')
    mode = data.get('mode')
    heroes = data.get('heroes')
    bet = int(data.get('bet', 0))
    rules = data.get('rules', 'စည်းကမ်း မသတ်မှတ်ထားပါ')

    if bet <= 0:
        return jsonify({"status": "error", "msg": "ကြေးပမာဏ မှန်ကန်စွာ ထည့်ပါ။"})

    user = get_user(user_phone)
    current_bal = user.get("balance", 0) if user else 0

    if current_bal < bet:
        return jsonify({"status": "error", "msg": f"လက်ကျန်ငွေ မလုံလောက်ပါ။ (လိုအပ်ငွေ: {bet:,} Ks)"})

    save_user(user_phone, {"balance": current_bal - bet})

    ts = int(time.time())
    match_id = f"match_{ts}"

    match_data = {
        "match_id": match_id,
        "creator_phone": user_phone,
        "game_id": game_id,
        "contact": contact,
        "mode": mode,
        "heroes": heroes,
        "bet": bet,
        "rules": rules,
        "status": "open",
        "time": get_mm_time(),
        "timestamp": ts
    }
    requests.put(f"{FIREBASE_URL}/mlbb_matches/{match_id}.json", json=match_data)

    add_history(user_phone, f"mlbb_c_{ts}", {
        "type": "buy",
        "title": f"🎮 MLBB ပွဲရှာ ({mode} - {heroes})",
        "amount": bet,
        "status": "⚔️ ပွဲရှာနေဆဲ",
        "time": get_mm_time(),
        "timestamp": ts
    })

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("🔄 ပွဲဖျက်ပြီး ငွေပြန်အမ်းမည် (Cancel)", callback_data=f"mlbbcancel_{user_phone}_{bet}_{match_id}_{ts}")
    )

    msg = (
        f"🚨 <b>New MLBB Match Request</b> 🚨\n\n"
        f"👤 အကောင့်: <code>{user_phone}</code>\n"
        f"🆔 Game ID: <code>{game_id}</code>\n"
        f"📞 ဆက်သွယ်ရန်: {contact}\n"
        f"🎮 Mode: <b>{mode}</b>\n"
        f"⚔️ Hero: <b>{heroes}</b>\n"
        f"💰 ကြေးပမာဏ: <b>{bet:,} Ks</b> (ငွေဖြတ်ပြီး)\n"
        f"📜 Rules:\n- {rules}\n"
        f"🕒 အချိန်: {get_mm_time()}"
    )
    mlbb_bot.send_message(MLBB_ADMIN_ID, msg, parse_mode="HTML", reply_markup=markup)

    return jsonify({"status": "success", "msg": "ပွဲအသစ် တင်ပြီးပါပြီ! ငွေဖြတ်တောက်ပြီးပါပြီ။"})

@app.route('/mlbb/accept', methods=['POST'])
def accept_mlbb_match():
    data = request.json
    match_id = data.get('match_id')
    acceptor_phone = data.get('user_phone')
    acc_game_id = data.get('game_id')
    acc_contact = data.get('contact')

    m_res = requests.get(f"{FIREBASE_URL}/mlbb_matches/{match_id}.json")
    if m_res.status_code != 200 or not m_res.json():
        return jsonify({"status": "error", "msg": "ဤပွဲကို ရှာမတွေ့တော့ပါ။"})

    match = m_res.json()
    if match.get("status") != "open":
        return jsonify({"status": "error", "msg": "⚠️ ဤပွဲကို တခြားသူတစ်ဦး လက်ခံသွားပြီး ဖြစ်ပါသည်။"})

    if match.get("creator_phone") == acceptor_phone:
        return jsonify({"status": "error", "msg": "မိမိကိုယ်တိုင် တင်ထားသော ပွဲကို ပြန်လက်ခံ၍ မရပါ။"})

    bet = int(match.get("bet", 0))
    user = get_user(acceptor_phone)
    current_bal = user.get("balance", 0) if user else 0

    if current_bal < bet:
        return jsonify({"status": "error", "msg": f"လက်ကျန်ငွေ မလုံလောက်ပါ။ (လိုအပ်ငွေ: {bet:,} Ks)"})

    save_user(acceptor_phone, {"balance": current_bal - bet})

    requests.patch(f"{FIREBASE_URL}/mlbb_matches/{match_id}.json", json={
        "status": "matched",
        "acceptor_phone": acceptor_phone,
        "acceptor_game_id": acc_game_id,
        "acceptor_contact": acc_contact
    })

    ts = int(time.time())
    add_history(acceptor_phone, f"mlbb_a_{ts}", {
        "type": "buy",
        "title": f"🎮 MLBB ပွဲလက်ခံ ({match['mode']} - {match['heroes']})",
        "amount": bet,
        "status": "✅ ပွဲဖြစ်မြောက်ပြီး",
        "time": get_mm_time(),
        "timestamp": ts
    })

    orig_ts = match.get("timestamp")
    if orig_ts:
        add_history(match['creator_phone'], f"mlbb_c_{orig_ts}", {"status": "✅ ပြိုင်ဘက်တွေ့ပြီး"})

    total_pot = bet * 2
    net_prize = int(total_pot * 0.95)

    win_markup = InlineKeyboardMarkup()
    win_markup.row(
        InlineKeyboardButton(f"🏆 Player 1 နိုင် ({net_prize:,} Ks)", callback_data=f"mlbbwin_{match['creator_phone']}_{net_prize}_{match_id}"),
        InlineKeyboardButton(f"🏆 Player 2 နိုင် ({net_prize:,} Ks)", callback_data=f"mlbbwin_{acceptor_phone}_{net_prize}_{match_id}")
    )

    accept_msg = (
        f"✅ <b>MLBB Match Accepted!</b> ✅\n\n"
        f"🎯 Mode: <b>{match['mode']}</b> | Hero: <b>{match['heroes']}</b>\n"
        f"💰 တစ်ဖက်ကြေး: <b>{bet:,} Ks</b> (စုစုပေါင်း: {total_pot:,} Ks)\n"
        f"🎁 5% နုတ်ပြီး နိုင်သူရမည့်ငွေ: <b>{net_prize:,} Ks</b>\n"
        f"------------------------\n"
        f"🔴 <b>Player 1 (စိန်ခေါ်သူ):</b>\n"
        f"   Acc: <code>{match['creator_phone']}</code>\n"
        f"   ID: <code>{match['game_id']}</code> | Ph: {match['contact']}\n"
        f"------------------------\n"
        f"🔵 <b>Player 2 (လက်ခံသူ):</b>\n"
        f"   Acc: <code>{acceptor_phone}</code>\n"
        f"   ID: <code>{acc_game_id}</code> | Ph: {acc_contact}\n\n"
        f"👇 <b>ပွဲပြီးပါက အနိုင်ရသူကို ရွေးချယ်ပေးပါ:</b>"
    )
    mlbb_bot.send_message(MLBB_ADMIN_ID, accept_msg, parse_mode="HTML", reply_markup=win_markup)

    return jsonify({"status": "success", "msg": "✅ ပွဲကို အောင်မြင်စွာ လက်ခံလိုက်ပါပြီ! Admin မှ ဆက်သွယ်ပေးပါမည်။"})

# ================= DATA BOT COMMANDS & CALLBACKS =================
@data_bot.message_handler(func=lambda m: m.text and m.text.startswith('/'))
def handle_data_commands(message):
    if str(message.chat.id) != str(DATA_ADMIN_ID):
        return

    parts = message.text.strip().split()
    cmd = parts[0].lower()

    if cmd in ['/start', '/help']:
        help_text = (
            "🛠 Data & Exchange Admin Bot (V33 - Auto Channel Proof + Spin)\n\n"
            "📊 နေ့စဉ် အရှုံး/အမြတ် စာရင်းချုပ်ကြည့်ရန်:\n"
            "/report (ယနေ့စာရင်း) | /report 05/12/2026\n\n"
            "📢 App အဝင် ကြော်ငြာ Popup ပြင်ရန်:\n"
            "/setpopup ခေါင်းစဉ် | စာသားအပြည့်အစုံ\n"
            "🔕 Popup ဖွင့်/ပိတ်ရန်: /popup on (သို့) /popup off\n\n"
            "👥 သုံးစွဲသူ စာရင်း: /users\n"
            "🗑 အကောင့်/နံပါတ်အပို ဖျက်ရန်:\n"
            "/deluser ဖုန်းနံပါတ်အမည်\n\n"
            "📜 User မှတ်တမ်းအားလုံး စစ်ရန်: /history 09xxxxxxxxx\n"
            "💳 ငွေသွင်းမှတ်တမ်း: /topups 09xxxxxxxxx\n"
            "💸 ငွေထုတ်မှတ်တမ်း: /withdraws 09xxxxxxxxx\n"
            "💰 စိတ်ကြိုက်ငွေထည့်ရန်: /addbal 09xxxxxxxxx 5000\n"
            "🎟 Spin Ticket ထည့်ရန်: /addticket 09xxxxxxxxx 2\n"
            "🔍 အကောင့်စစ်ရန်: /check 09xxxxxxxxx\n"
            "🔑 Password ပြောင်းရန်: /setpass 09xxxxxxxxx စကားဝှက်\n"
            "📋 Package စာရင်း: /prices\n"
            "💵 ဈေးပြောင်းရန်: /setprice ကုဒ် ဈေးနှုန်း\n"
            "➕ အသစ်တိုးရန်: /addpkg ကုဒ် အမျိုးအစား App ဈေး နာမည်\n"
            "🗑 Package ဖျက်ရန်: /delpkg ကုဒ်"
        )
        data_bot.reply_to(message, help_text)

    elif cmd == '/report':
        target_date = parts[1].strip() if len(parts) >= 2 else get_mm_today_str()
        if not re.match(r"^\d{2}/\d{2}/\d{4}$", target_date):
            data_bot.reply_to(message, "⚠️ ရက်စွဲပုံစံ မှားနေပါသည်။ ဥပမာ - /report 06/12/2026 (သို့) /report ဟုသာ ရိုက်ပါ။")
            return
        report_msg = generate_daily_profit_report(target_date)
        data_bot.reply_to(message, report_msg, parse_mode="HTML")

    elif cmd == '/setpopup':
        raw_text = message.text[len('/setpopup'):].strip()
        if not raw_text:
            data_bot.reply_to(message, "⚠️ ဥပမာ -\n/setpopup 📢 အထူးကြော်ငြာ | ဒီနေ့ Mytel 1GB 900 Ks ဖြင့် ရပါပြီ!")
            return
        if '|' in raw_text:
            title_part, body_part = raw_text.split('|', 1)
            title_part = title_part.strip()
            body_part = body_part.strip()
        else:
            title_part = "📢 အသိပေး ကြော်ငြာချက်"
            body_part = raw_text

        requests.put(f"{FIREBASE_URL}/settings/popup.json", json={
            "enabled": True,
            "title": title_part,
            "body": body_part
        })
        data_bot.reply_to(message, f"✅ App အဝင် ကြော်ငြာ Popup ပြောင်းလဲပြီးပါပြီ!\n\n📌 <b>{title_part}</b>\n{body_part}", parse_mode="HTML")

    elif cmd == '/popup':
        if len(parts) < 2 or parts[1].lower() not in ['on', 'off']:
            data_bot.reply_to(message, "⚠️ /popup on သို့မဟုတ် /popup off ဟု ရိုက်ပါ။")
            return
        is_on = (parts[1].lower() == 'on')
        requests.patch(f"{FIREBASE_URL}/settings/popup.json", json={"enabled": is_on})
        data_bot.reply_to(message, f"✅ App ကြော်ငြာ Popup ကို {'ဖွင့် (ON)' if is_on else 'ပိတ် (OFF)'} လိုက်ပါပြီ။")

    elif cmd == '/deluser':
        target_key = message.text[len('/deluser'):].strip()
        if not target_key:
            data_bot.reply_to(message, "⚠️ ဖျက်လိုသော အကောင့်နာမည်/ဖုန်းနံပါတ် အတိအကျ ရိုက်ပါ။\nဥပမာ - /deluser 09682888911 အထည်မမ")
            return
        user = get_user(target_key)
        if not user:
            data_bot.reply_to(message, f"❌ '{target_key}' အမည်ဖြင့် အကောင့် မတွေ့ပါ။ (/users ရိုက်ပြီး နာမည်အတိအကျ စစ်ကြည့်ပါ)")
            return
        inv_code = user.get("invite_code")
        if inv_code:
            requests.delete(f"{FIREBASE_URL}/invite_codes/{inv_code}.json")
        requests.delete(f"{FIREBASE_URL}/users/{target_key}.json")
        requests.delete(f"{FIREBASE_URL}/history/{target_key}.json")
        data_bot.reply_to(message, f"🗑 အကောင့် <b>{target_key}</b> ကို အပြီးတိုင် ဖျက်လိုက်ပါပြီ!", parse_mode="HTML")

    elif cmd in ['/history', '/topups', '/withdraws']:
        if len(parts) < 2:
            data_bot.reply_to(message, f"⚠️ စစ်လိုသော ဖုန်းနံပါတ် ထည့်ရိုက်ပါ။ ဥပမာ - {cmd} 09688022655")
            return
        phone = parts[1].strip()
        mode = "topup" if cmd == '/topups' else ("withdraw" if cmd == '/withdraws' else "all")
        report = format_user_history_for_admin(phone, filter_mode=mode)
        data_bot.reply_to(message, report, parse_mode="HTML")

    elif cmd == '/addbal':
        if len(parts) < 3:
            data_bot.reply_to(message, "⚠️ ဥပမာ - /addbal 09688022655 5000 (ငွေနုတ်လိုပါက -5000 ဟု ရိုက်ပါ)")
            return
        phone = parts[1]
        try:
            amt = int(parts[2])
        except ValueError:
            data_bot.reply_to(message, "⚠️ ငွေပမာဏကို ဂဏန်းသီးသန့် ရိုက်ပါ။")
            return
        user = get_user(phone)
        if not user:
            data_bot.reply_to(message, "❌ ဤဖုန်းနံပါတ်ဖြင့် အကောင့်မရှိပါ။")
            return
        new_bal = max(0, user.get("balance", 0) + amt)
        save_user(phone, {"balance": new_bal})
        ts = int(time.time())
        add_history(phone, f"adm_{ts}", {
            "type": "topup" if amt >= 0 else "buy",
            "title": "🎁 Admin မှ ငွေထည့်ပေးခြင်း" if amt >= 0 else "⚙️ Admin မှ ငွေပြင်ဆင်ခြင်း",
            "amount": abs(amt),
            "status": "✅ အတည်ပြုပြီး",
            "time": get_mm_time(),
            "timestamp": ts
        })
        data_bot.reply_to(message, f"✅ {phone} အကောင့်သို့ {amt:,} Ks ပြင်ဆင်ပြီးပါပြီ!\n💰 လက်ရှိလက်ကျန်ငွေ: {new_bal:,} Ks")

    elif cmd == '/addticket':
        if len(parts) < 3:
            data_bot.reply_to(message, "⚠️ ဥပမာ - /addticket 09688022655 2")
            return
        phone = parts[1]
        try:
            cnt = int(parts[2])
        except ValueError:
            data_bot.reply_to(message, "⚠️ အရေအတွက်ကို ဂဏန်းသီးသန့် ရိုက်ပါ။")
            return
        user = get_user(phone)
        if not user:
            data_bot.reply_to(message, "❌ အကောင့်မရှိပါ။")
            return
        new_t = max(0, int(user.get("spin_tickets", 0)) + cnt)
        save_user(phone, {"spin_tickets": new_t})
        data_bot.reply_to(message, f"🎟 {phone} အကောင့်သို့ Spin Ticket {cnt} ကဒ် ပြင်ဆင်ပြီးပါပြီ! (စုစုပေါင်း: {new_t} ကဒ်)")

    elif cmd == '/users':
        res = requests.get(f"{FIREBASE_URL}/users.json")
        if res.status_code == 200 and res.json():
            users_data = res.json()
            total_users = len(users_data)
            lines = [f"👥 <b>စုစုပေါင်း သုံးစွဲသူ: {total_users} ဦး</b>\n"]
            for idx, (u_phone, u_info) in enumerate(users_data.items(), start=1):
                bal = u_info.get('balance', 0) if isinstance(u_info, dict) else 0
                lines.append(f"{idx}. <code>{u_phone}</code> (လက်ကျန်: {bal:,} Ks)")
            lines.append("\n💡 ဖျက်လိုပါက: /deluser နံပါတ်")
            msg_text = "\n".join(lines)
            if len(msg_text) > 4000:
                data_bot.reply_to(message, f"👥 <b>စုစုပေါင်း သုံးစွဲသူ: {total_users} ဦး</b> ရှိပါသည်။", parse_mode="HTML")
            else:
                data_bot.reply_to(message, msg_text, parse_mode="HTML")
        else:
            data_bot.reply_to(message, "👥 လက်ရှိ အကောင့်ဖွင့်ထားသူ မရှိသေးပါ။")

    elif cmd == '/check':
        if len(parts) < 2:
            data_bot.reply_to(message, "⚠️ ဥပမာ - /check 09688022655")
            return
        phone = parts[1]
        user = get_user(phone)
        if not user:
            data_bot.reply_to(message, "❌ အကောင့်မရှိပါ။")
        else:
            inv = ensure_user_invite_code(phone, user)
            msg = (
                f"👤 <code>{phone}</code>\n"
                f"🔑 Pass: <code>{user.get('password')}</code>\n"
                f"🎁 Invite Code: <code>{inv}</code>\n"
                f"💰 Bal: <b>{user.get('balance', 0):,} Ks</b>\n"
                f"⭐ Points: <b>{user.get('points', 0)}</b> (Day {user.get('checkin_streak', 0)}/7)\n"
                f"🎟 Spin Tickets: <b>{user.get('spin_tickets', 0)}</b> | 🎁 1G Vouchers: <b>{user.get('free_1gb_vouchers', 0)}</b>\n\n"
                f"📜 မှတ်တမ်းစစ်ရန်: <code>/history {phone}</code>"
            )
            data_bot.reply_to(message, msg, parse_mode="HTML")

    elif cmd == '/setpass':
        if len(parts) < 3:
            data_bot.reply_to(message, "⚠️ ဥပမာ - /setpass 09688022655 123456")
            return
        phone, new_pass = parts[1], parts[2]
        if not get_user(phone):
            data_bot.reply_to(message, "❌ အကောင့်မရှိပါ။")
        else:
            save_user(phone, {"password": new_pass})
            data_bot.reply_to(message, f"✅ {phone} Password ကို {new_pass} သို့ ပြောင်းပြီးပါပြီ။")

    elif cmd in ['/prices', '/price']:
        pkgs = get_all_packages()
        lines = ["📋 Package စာရင်း\n"]
        for code, info in sorted(pkgs.items(), key=lambda x: x[1].get('order', 99)):
            lines.append(f"🔹 {code} ({info['cat']}): {info['name']} = {info['price']:,} Ks")
        data_bot.reply_to(message, "\n".join(lines))

    elif cmd == '/setprice':
        if len(parts) < 3:
            data_bot.reply_to(message, "⚠️ ဥပမာ - /setprice mn1 950")
            return
        code = parts[1].lower()
        new_price = int(parts[2])
        pkgs = get_all_packages()
        if code not in pkgs:
            data_bot.reply_to(message, "❌ ကုဒ်မှားနေပါသည်။")
            return
        requests.patch(f"{FIREBASE_URL}/packages/{code}.json", json={"price": new_price})
        data_bot.reply_to(message, f"✅ {pkgs[code]['name']} ကို {new_price:,} Ks သို့ ပြောင်းပြီးပါပြီ!")

    elif cmd == '/addpkg':
        raw_parts = message.text.strip().split(maxsplit=5)
        if len(raw_parts) < 6:
            data_bot.reply_to(message, "⚠️ ဥပမာ - /addpkg mn3 mytel_normal agent 1800 2GB (5 Days)")
            return
        code, cat, app_key, price, name = raw_parts[1].lower(), raw_parts[2].lower(), raw_parts[3].lower(), int(raw_parts[4]), raw_parts[5]
        if cat not in VALID_CATEGORIES or app_key not in APP_MAP:
            data_bot.reply_to(message, "❌ အမျိုးအစား သို့မဟုတ် App အမည် မှားနေပါသည်။")
            return
        requests.put(f"{FIREBASE_URL}/packages/{code}.json", json={"cat": cat, "name": name, "price": price, "provider": APP_MAP[app_key], "order": int(time.time())})
        data_bot.reply_to(message, f"✅ {name} ({code}) ထပ်တိုးပြီးပါပြီ!")

    elif cmd == '/delpkg':
        if len(parts) < 2:
            data_bot.reply_to(message, "⚠️ ဥပမာ - /delpkg mn3")
            return
        code = parts[1].lower()
        pkgs = get_all_packages()
        if code not in pkgs:
            data_bot.reply_to(message, "❌ ကုဒ်မရှိပါ။")
            return
        requests.delete(f"{FIREBASE_URL}/packages/{code}.json")
        data_bot.reply_to(message, f"🗑 {code} ကို ဖျက်လိုက်ပါပြီ!")

@data_bot.callback_query_handler(func=lambda call: True)
def handle_data_callbacks(call):
    try:
        data = call.data.split('_')
        action = data[0]
        user_phone = data[1]

        if action == "confirm":
            amount = int(data[2])
            tid = data[3] if len(data) > 3 else "000"

            tid_record = requests.get(f"{FIREBASE_URL}/used_tids/{tid}.json").json()
            if tid_record and isinstance(tid_record, dict) and tid_record.get("status") == "confirmed":
                data_bot.answer_callback_query(call.id, "⚠️ ဤပြေစာကို Auto ငွေထည့်ပေးပြီးသား ဖြစ်ပါသည်!", show_alert=True)
                data_bot.edit_message_caption(
                    caption=f"{call.message.caption}\n\n⚡ <b>Auto ငွေဝင်ပြီးသား ဖြစ်ပါသည်</b>",
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    parse_mode="HTML"
                )
                return

            requests.patch(f"{FIREBASE_URL}/used_tids/{tid}.json", json={
                "status": "confirmed",
                "confirmed_by": "manual_admin",
                "confirmed_at": get_mm_time()
            })

            user = get_user(user_phone)
            current_bal = user.get("balance", 0) if user else 0
            save_user(user_phone, {"balance": current_bal + amount})
            add_history(user_phone, f"topup_{tid}", {"status": "✅ ငွေဝင်ပြီး"})

            bonus_caption = apply_referral_bonus_if_eligible(user_phone, user, amount)
            ticket_caption = grant_topup_tickets_if_eligible(user_phone, get_user(user_phone), amount)
            set_user_alert(user_phone, f"✅ Admin မှ ငွေသွင်း {amount:,} Ks အတည်ပြုပေးပြီးပါပြီ!")

            data_bot.answer_callback_query(call.id, "✅ ငွေထည့်ပေးပြီးပါပြီ!")
            data_bot.edit_message_caption(
                caption=f"{call.message.caption}\n\n✅ အတည်ပြုပြီး ({amount:,} Ks) - {get_mm_time()}{bonus_caption}{ticket_caption}",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                parse_mode="HTML"
            )

        elif action == "reject":
            tid = data[2] if len(data) > 2 else "000"
            tid_record = requests.get(f"{FIREBASE_URL}/used_tids/{tid}.json").json()
            if tid_record and isinstance(tid_record, dict) and tid_record.get("status") == "confirmed":
                data_bot.answer_callback_query(call.id, "⚠️ ဤပြေစာကို Auto အတည်ပြုပြီးသား ဖြစ်နေပါသည်!", show_alert=True)
                return

            requests.delete(f"{FIREBASE_URL}/used_tids/{tid}.json")
            add_history(user_phone, f"topup_{tid}", {"status": "❌ ပယ်ဖျက်ခံရသည်"})
            data_bot.answer_callback_query(call.id, "❌ ငြင်းပယ်လိုက်ပါပြီ!")
            data_bot.edit_message_caption(caption=f"{call.message.caption}\n\n❌ ငြင်းပယ်လိုက်ပါသည်", chat_id=call.message.chat.id, message_id=call.message.message_id)

        elif action == "done":
            ts = data[2]
            add_history(user_phone, f"ord_{ts}", {"status": "✅ ဝယ်ယူပြီး"})
            set_user_alert(user_phone, "✅ သင်မှာယူထားသော Data/Bill အော်ဒါ ပို့ဆောင်ပြီးပါပြီ!")

            # Order တင်တဲ့ အကောင့်နံပါတ် မပါဘဲ Channel ဆီ Auto Post တင်မည်
            ord_res = requests.get(f"{FIREBASE_URL}/history/{user_phone}/ord_{ts}.json")
            if ord_res.status_code == 200 and ord_res.json():
                ord_title = str(ord_res.json().get("title", ""))
                if "->" in ord_title:
                    pkg_part, phone_part = ord_title.split("->", 1)
                    post_order_proof_to_channel(pkg_part.strip(), phone_part.strip())

            data_bot.answer_callback_query(call.id, "✅ ပို့ပြီးကြောင်း မှတ်သားပြီး Channel သို့ တင်ပြီးပါပြီ!")
            data_bot.edit_message_text(text=f"{call.message.text}\n\n✅ <b>ပို့ဆောင်ပြီး (Done)</b> - {get_mm_time()}", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "refund":
            price = int(data[2])
            ts = data[3]
            user = get_user(user_phone)
            current_bal = user.get("balance", 0) if user else 0
            save_user(user_phone, {"balance": current_bal + price})
            add_history(user_phone, f"ord_{ts}", {"status": "🔄 ငွေပြန်အမ်းပြီး (Refunded)", "type": "topup"})
            set_user_alert(user_phone, f"🔄 အော်ဒါမအောင်မြင်သဖြင့် Wallet ထဲသို့ {price:,} Ks ပြန်အမ်းပေးပြီးပါပြီ။")

            data_bot.answer_callback_query(call.id, "🔄 ငွေပြန်အမ်းပေးပြီးပါပြီ!")
            data_bot.edit_message_text(text=f"{call.message.text}\n\n🔄 <b>ငွေပြန်အမ်းပြီး ({price:,} Ks)</b>", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "exdone":
            ts = data[2]
            add_history(user_phone, f"ex_{ts}", {"status": "✅ ငွေချိန်း/လွှဲပေးပြီးပါပြီ"})
            data_bot.answer_callback_query(call.id, "✅ ငွေချိန်းပြီးကြောင်း အတည်ပြုပြီးပါပြီ!")
            data_bot.edit_message_caption(caption=f"{call.message.caption}\n\n✅ <b>ငွေချိန်းပြီးပါပြီ</b> - {get_mm_time()}", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "exrej":
            ts = data[2]
            add_history(user_phone, f"ex_{ts}", {"status": "❌ ပယ်ဖျက်ခံရသည်"})
            data_bot.answer_callback_query(call.id, "❌ ပယ်ဖျက်လိုက်ပါပြီ!")
            data_bot.edit_message_caption(caption=f"{call.message.caption}\n\n❌ <b>ပယ်ဖျက်လိုက်ပါသည်</b>", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "wpwddone":
            ts = data[2]
            add_history(user_phone, f"wpwd_{ts}", {"status": "✅ Wave Pass ငွေထုတ်လွှဲပြီးပါပြီ"})
            data_bot.answer_callback_query(call.id, "✅ ငွေထုတ်လွှဲပြီးကြောင်း အတည်ပြုပြီးပါပြီ!")
            data_bot.edit_message_text(text=f"{call.message.text}\n\n✅ <b>ထုတ်လွှဲပြီးပါပြီ (Done)</b> - {get_mm_time()}", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "wpwdrej":
            ts = data[2]
            add_history(user_phone, f"wpwd_{ts}", {"status": "❌ ပယ်ဖျက်ခံရသည်"})
            data_bot.answer_callback_query(call.id, "❌ ပယ်ဖျက်လိုက်ပါပြီ!")
            data_bot.edit_message_text(text=f"{call.message.text}\n\n❌ <b>ပယ်ဖျက်လိုက်ပါသည်</b>", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

    except Exception as e:
        data_bot.answer_callback_query(call.id, f"Error: {str(e)}", show_alert=True)

# ================= MLBB BOT COMMANDS & CALLBACKS =================
@mlbb_bot.message_handler(func=lambda m: m.text and m.text.startswith('/'))
def handle_mlbb_commands(message):
    if str(message.chat.id) != str(MLBB_ADMIN_ID):
        return

    parts = message.text.strip().split()
    cmd = parts[0].lower()

    if cmd in ['/start', '/help']:
        help_text = (
            "🎮 MLBB Custom Match & Withdraw Admin Bot\n\n"
            "📊 နေ့စဉ် အရှုံး/အမြတ် စာရင်းချုပ်ကြည့်ရန်:\n"
            "/report (ယနေ့စာရင်း) | /report 05/12/2026\n\n"
            "📜 User မှတ်တမ်းအားလုံး စစ်ရန်:\n"
            "/history 09xxxxxxxxx\n"
            "💳 User ငွေသွင်းမှတ်တမ်း သီးသန့်စစ်ရန်:\n"
            "/topups 09xxxxxxxxx\n"
            "💸 User ငွေထုတ်မှတ်တမ်း သီးသန့်စစ်ရန်:\n"
            "/withdraws 09xxxxxxxxx\n\n"
            "💰 စိတ်ကြိုက်ငွေထည့်ရန်:\n"
            "/addbal 09xxxxxxxxx 5000\n"
            "🏆 ဆုကြေး သီးသန့်ထည့်ရန်:\n"
            "/win 09xxxxxxxxx 9500\n"
            "🔍 အကောင့် လက်ကျန်ငွေ စစ်ရန်:\n"
            "/check 09xxxxxxxxx"
        )
        mlbb_bot.reply_to(message, help_text)

    elif cmd == '/report':
        target_date = parts[1].strip() if len(parts) >= 2 else get_mm_today_str()
        if not re.match(r"^\d{2}/\d{2}/\d{4}$", target_date):
            mlbb_bot.reply_to(message, "⚠️ ရက်စွဲပုံစံ မှားနေပါသည်။ ဥပမာ - /report 06/12/2026 (သို့) /report ဟုသာ ရိုက်ပါ။")
            return
        report_msg = generate_daily_profit_report(target_date)
        mlbb_bot.reply_to(message, report_msg, parse_mode="HTML")

    elif cmd in ['/history', '/topups', '/withdraws']:
        if len(parts) < 2:
            mlbb_bot.reply_to(message, f"⚠️ စစ်လိုသော ဖုန်းနံပါတ် ထည့်ရိုက်ပါ။ ဥပမာ - {cmd} 09688022655")
            return
        phone = parts[1].strip()
        mode = "topup" if cmd == '/topups' else ("withdraw" if cmd == '/withdraws' else "all")
        report = format_user_history_for_admin(phone, filter_mode=mode)
        mlbb_bot.reply_to(message, report, parse_mode="HTML")

    elif cmd == '/addbal':
        if len(parts) < 3:
            mlbb_bot.reply_to(message, "⚠️ ဥပမာ - /addbal 09688022655 5000")
            return
        phone = parts[1]
        try:
            amt = int(parts[2])
        except ValueError:
            mlbb_bot.reply_to(message, "⚠️ ငွေပမာဏကို ဂဏန်းသီးသန့် ရိုက်ပါ။")
            return
        user = get_user(phone)
        if not user:
            mlbb_bot.reply_to(message, "❌ ဤဖုန်းနံပါတ်ဖြင့် အကောင့်မရှိပါ။")
            return
        new_bal = max(0, user.get("balance", 0) + amt)
        save_user(phone, {"balance": new_bal})
        ts = int(time.time())
        add_history(phone, f"adm_{ts}", {
            "type": "topup" if amt >= 0 else "buy",
            "title": "🎁 Admin မှ ငွေထည့်ပေးခြင်း",
            "amount": abs(amt),
            "status": "✅ အတည်ပြုပြီး",
            "time": get_mm_time(),
            "timestamp": ts
        })
        mlbb_bot.reply_to(message, f"✅ {phone} အကောင့်သို့ {amt:,} Ks ထည့်ပေးပြီးပါပြီ!\n💰 လက်ရှိလက်ကျန်ငွေ: {new_bal:,} Ks")

    elif cmd == '/win':
        if len(parts) < 3:
            mlbb_bot.reply_to(message, "⚠️ ဥပမာ - /win 09688022655 9500")
            return
        phone = parts[1]
        prize = int(parts[2])
        user = get_user(phone)
        if not user:
            mlbb_bot.reply_to(message, "❌ အကောင့်မရှိပါ။")
            return
        save_user(phone, {"balance": user.get("balance", 0) + prize})
        ts = int(time.time())
        add_history(phone, f"mlbb_win_{ts}", {
            "type": "topup",
            "title": "🏆 MLBB ပွဲနိုင်ဆုကြေးငွေ",
            "amount": prize,
            "status": "✅ ဆုကြေးဝင်ပြီး",
            "time": get_mm_time(),
            "timestamp": ts
        })
        mlbb_bot.reply_to(message, f"🏆 {phone} အကောင့်ထဲသို့ ဆုကြေးငွေ {prize:,} Ks ထည့်ပေးပြီးပါပြီ!")

    elif cmd == '/check':
        if len(parts) < 2:
            mlbb_bot.reply_to(message, "⚠️ ဥပမာ - /check 09688022655")
            return
        phone = parts[1]
        user = get_user(phone)
        if not user:
            mlbb_bot.reply_to(message, "❌ အကောင့်မရှိပါ။")
        else:
            mlbb_bot.reply_to(message, f"👤 {phone}\n💰 လက်ကျန်ငွေ: {user.get('balance', 0):,} Ks\n📜 မှတ်တမ်းစစ်ရန်: /history {phone}")

@mlbb_bot.callback_query_handler(func=lambda call: True)
def handle_mlbb_callbacks(call):
    try:
        data = call.data.split('_')
        action = data[0]

        if action == "mlbbcancel":
            user_phone = data[1]
            bet = int(data[2])
            match_id = f"{data[3]}_{data[4]}"
            ts = data[5]

            m_res = requests.get(f"{FIREBASE_URL}/mlbb_matches/{match_id}.json")
            if m_res.status_code == 200 and m_res.json():
                if m_res.json().get("status") != "open":
                    mlbb_bot.answer_callback_query(call.id, "⚠️ ဤပွဲကို တခြားသူ လက်ခံပြီးဖြစ်၍ ပယ်ဖျက်မရပါ!", show_alert=True)
                    return

            requests.patch(f"{FIREBASE_URL}/mlbb_matches/{match_id}.json", json={"status": "cancelled"})
            user = get_user(user_phone)
            current_bal = user.get("balance", 0) if user else 0
            save_user(user_phone, {"balance": current_bal + bet})
            add_history(user_phone, f"mlbb_c_{ts}", {"status": "🔄 ပွဲဖျက်သိမ်း/ငွေပြန်အမ်းပြီး", "type": "topup"})

            mlbb_bot.answer_callback_query(call.id, "🔄 MLBB ပွဲဖျက်သိမ်းပြီး ငွေပြန်အမ်းပေးလိုက်ပါပြီ!")
            mlbb_bot.edit_message_text(text=f"{call.message.text}\n\n🔄 <b>ပွဲဖျက်သိမ်းပြီး ({bet:,} Ks ပြန်အမ်းပြီးပါပြီ)</b>", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "mlbbwin":
            winner_phone = data[1]
            net_prize = int(data[2])
            match_id = f"{data[3]}_{data[4]}"

            m_res = requests.get(f"{FIREBASE_URL}/mlbb_matches/{match_id}.json")
            if m_res.status_code == 200 and m_res.json():
                if m_res.json().get("status") == "completed":
                    mlbb_bot.answer_callback_query(call.id, "⚠️ ဤပွဲအတွက် ဆုကြေးပေးပြီးသား ဖြစ်ပါသည်!", show_alert=True)
                    return

            requests.patch(f"{FIREBASE_URL}/mlbb_matches/{match_id}.json", json={"status": "completed", "winner": winner_phone})
            user = get_user(winner_phone)
            current_bal = user.get("balance", 0) if user else 0
            save_user(winner_phone, {"balance": current_bal + net_prize})

            ts = int(time.time())
            add_history(winner_phone, f"mlbb_win_{ts}", {
                "type": "topup",
                "title": "🏆 MLBB ပွဲနိုင်ဆုကြေး (5% နုတ်ပြီး)",
                "amount": net_prize,
                "status": "✅ ဆုကြေးဝင်ပြီး",
                "time": get_mm_time(),
                "timestamp": ts
            })

            mlbb_bot.answer_callback_query(call.id, f"🏆 {winner_phone} ထံ {net_prize:,} Ks ထည့်ပေးပြီးပါပြီ!")
            mlbb_bot.edit_message_text(text=f"{call.message.text}\n\n🏆 <b>အနိုင်ရသူ: {winner_phone} ထံ {net_prize:,} Ks (5% နုတ်ပြီး) Auto ထည့်ပေးပြီးပါပြီ!</b>", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "wddone":
            user_phone = data[1]
            ts = data[2]
            add_history(user_phone, f"wd_{ts}", {"status": "✅ ငွေထုတ်ပြီးပါပြီ"})
            mlbb_bot.answer_callback_query(call.id, "✅ ငွေထုတ်ပြီးကြောင်း အတည်ပြုပြီးပါပြီ!")
            mlbb_bot.edit_message_text(text=f"{call.message.text}\n\n✅ <b>ငွေထုတ်ပြီးပါပြီ</b> - {get_mm_time()}", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "wdrej":
            user_phone = data[1]
            amount = int(data[2])
            ts = data[3]
            user = get_user(user_phone)
            current_bal = user.get("balance", 0) if user else 0
            save_user(user_phone, {"balance": current_bal + amount})
            add_history(user_phone, f"wd_{ts}", {"status": "🔄 ငွေထုတ်ပယ်ဖျက်/ပြန်အမ်းပြီး", "type": "topup"})

            mlbb_bot.answer_callback_query(call.id, "🔄 ငွေထုတ်ပယ်ဖျက်ပြီး Wallet ထဲ ပြန်ထည့်ပေးပါပြီ!")
            mlbb_bot.edit_message_text(text=f"{call.message.text}\n\n🔄 <b>ပယ်ဖျက်ပြီး ({amount:,} Ks ပြန်ထည့်ပေးပြီးပါပြီ)</b>", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

    except Exception as e:
        mlbb_bot.answer_callback_query(call.id, f"Error: {str(e)}", show_alert=True)

# ================= DUAL WEBHOOK ENDPOINTS =================
@app.route('/webhook_data', methods=['POST'])
def webhook_data():
    try:
        json_str = request.get_data().decode('UTF-8')
        update = telebot.types.Update.de_json(json_str)
        data_bot.process_new_updates([update])
    except Exception as e:
        print("Data Webhook Error:", e)
    return "OK", 200

@app.route('/webhook_mlbb', methods=['POST'])
def webhook_mlbb():
    try:
        json_str = request.get_data().decode('UTF-8')
        update = telebot.types.Update.de_json(json_str)
        mlbb_bot.process_new_updates([update])
    except Exception as e:
        print("MLBB Webhook Error:", e)
    return "OK", 200

@app.route('/set_webhook')
def set_webhook():
    data_bot.remove_webhook()
    mlbb_bot.remove_webhook()
    time.sleep(1)
    data_bot.set_webhook(url=f"{WEB_URL}/webhook_data", drop_pending_updates=True)
    mlbb_bot.set_webhook(url=f"{WEB_URL}/webhook_mlbb", drop_pending_updates=True)
    return "✅ Data Bot နှင့် MLBB Bot (၂) ခုလုံး Webhook ချိတ်ဆက်မှု အောင်မြင်ပါပြီ!"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
