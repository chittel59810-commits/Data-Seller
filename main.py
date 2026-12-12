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
DATA_BOT_TOKEN = "9232024866:AAGdO3i-s20H16KkLifls500wVmWb5AK_ZA"
DATA_ADMIN_ID = "7102568821"

MLBB_BOT_TOKEN = "9165666227:AAHh5qF4vDppjxcFmQ4k9vcKABiMXBEAzYw"
MLBB_ADMIN_ID = "7102568821"

FIREBASE_URL = "https://dataseller-e4c0e-default-rtdb.firebaseio.com"
WEB_URL = "https://data-seller-7pfm.onrender.com"
APK_DIRECT_URL = "https://github.com/chittel59810-commits/Data-Seller/releases/download/v1.0/Easy.Data.apk"

# Gemini AI Receipt Verification & Merchant Receiver Config
GEMINI_API_KEY = "AQ.Ab8RN6JnhBVINdFT-8FJX5bSc-hzXX-UFSniyZB3J5pjKMUD1A"
MERCHANT_PHONES = ["09688022655", "9688022655", "688022655"]
MERCHANT_NAMES = ["htet wai yan", "htetwaiyan"]

# MacroDroid / SMS Forwarder Secret Key (Optional Backup)
SMS_SECRET_KEY = "htet7701_sms"

data_bot = telebot.TeleBot(DATA_BOT_TOKEN, threaded=False)
mlbb_bot = telebot.TeleBot(MLBB_BOT_TOKEN, threaded=False)

app = Flask(__name__)
CORS(app)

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
    "body": "Easy Data & MLBB Arena မှ ကြိုဆိုပါတယ်!\n\n✅ 24 နာရီ Data, U9 & Any Bill (1K = 980 Ks) ဝယ်ယူနိုင်ပါပြီ။\n✅ သူငယ်ချင်းကို Share ပြီး သူငယ်ချင်းမှ ပထမဆုံး 10,000 Ks ငွေသွင်းပါက 1,000 Ks Auto ဆုကြေးရရှိပါမည်။\n✅ Order မှတ်တမ်းများကို Messenger Group နှင့် Telegram Channel တွင် ဝင်ရောက်ကြည့်ရှုနိုင်ပါပြီ။"
}

def get_mm_now():
    return datetime.utcnow() + timedelta(hours=6, minutes=30)

def get_mm_time():
    return get_mm_now().strftime("%d/%m/%Y %I:%M %p")

def get_mm_today_str():
    return get_mm_now().strftime("%d/%m/%Y")

def is_valid_mm_phone(phone):
    return bool(re.match(r"^09\d{7,9}$", str(phone).strip()))

def generate_random_invite_code():
    chars = string.ascii_uppercase + string.digits
    while True:
        code = "ED" + "".join(random.choices(chars, k=6))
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
    """နေ့စဉ် ငွေသွင်းစုစုပေါင်း၊ Data/Bill ရောင်းရငွေ၊ ငွေထုတ်ပေးရငွေ နှင့် အသားတင်အမြတ် တွက်ချက်ပေးခြင်း"""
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

            # 1. Wallet ငွေသွင်း (Top-up)
            if rec_id.startswith("topup_") or "Wallet ငွေသွင်း" in title:
                if "ငွေဝင်ပြီး" in status:
                    total_topup += amt
                    topup_count += 1
                    if "Auto" in status:
                        auto_topup_count += 1

            # 2. Data / Bill / Plan အရောင်း
            elif rec_id.startswith("ord_") or ("->" in title and "ငွေချိန်း" not in title and "Wave Pass" not in title):
                if "ပြန်အမ်း" not in status and "Refund" not in status and "ပယ်ဖျက်" not in status:
                    total_data_sales += amt
                    data_order_count += 1

            # 3. Wallet ငွေထုတ်ပေးရငွေ (Withdraw)
            elif rec_id.startswith("wd_") or "💸 ငွေထုတ်" in title:
                if "ပယ်ဖျက်" not in status and "ပြန်အမ်း" not in status:
                    total_withdraw += amt
                    withdraw_count += 1

            # 4. ငွေချိန်း & Wave Pass ဝန်ဆောင်ခ အမြတ်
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

            # 5. Referral Bonus ပေးရငွေ
            elif rec_id.startswith("refbonus_") or "မိတ်ဆက်ဆုကြေး" in title:
                total_ref_bonus_paid += amt

            # 6. MLBB Custom Match 5% ကော်မရှင် အမြတ်
            elif rec_id.startswith("mlbb_win_") and "5%" in title:
                mlbb_commission_profit += int(round(amt * 5 / 95))

    net_cash_flow = total_topup - total_withdraw
    est_data_margin = int(round(total_data_sales * 0.05))
    net_estimated_profit = (est_data_margin + exchange_fee_profit + mlbb_commission_profit) - total_ref_bonus_paid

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
        f"   • Referral ဆုကြေးပေးငွေ: -{total_ref_bonus_paid:,} Ks",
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

# ================= AI RECEIPT VERIFICATION (GEMINI VISION OCR) =================
def verify_receipt_with_gemini(image_bytes, mime_type, expected_amount, expected_tid_last6):
    """
    ပြေစာပုံ (Screenshot) ကို Gemini AI Vision ဖြင့် ဖတ်ရှုပြီး
    ၁။ ငွေလွှဲအောင်မြင်ကြောင်း (Success/Completed)
    ၂။ ငွေပမာဏ (Amount) ကိုက်ညီကြောင်း
    ၃။ Transaction ID နောက်ဆုံး ၆ လုံး ကိုက်ညီကြောင်း
    ၄။ လက်ခံသူသည် Htet Wai Yan (သို့) 09688022655 ဖြစ်ကြောင်း
    အတိအကျ စစ်ဆေးပေးပါသည်။
    """
    if not GEMINI_API_KEY:
        return False, "No API Key", None

    b64_img = base64.b64encode(image_bytes).decode("utf-8")
    prompt = (
        "You are a strict Myanmar payment receipt (KBZPay, WavePay, AYA Pay, CB Pay, MytelPay) verifier. "
        "Examine this payment receipt screenshot carefully and extract the details in pure JSON format ONLY (no markdown, no explanation). "
        "Fields required:\n"
        "- is_receipt: boolean (true if this is a valid mobile banking/wallet transfer receipt)\n"
        "- is_success: boolean (true if the transaction status is successful/completed, false if failed/pending)\n"
        "- amount: integer (the transferred amount in Kyats, digits only, ignore decimals like .00)\n"
        "- transaction_id: string (the full transaction ID / reference number / လုပ်ငန်းစဉ်အမှတ်, digits only)\n"
        "- receiver_name: string (the recipient/receiver name shown on receipt, empty string if not shown)\n"
        "- receiver_phone: string (the recipient/receiver phone number or account number shown on receipt, digits only, empty string if not shown)\n"
        "Return ONLY valid JSON."
    )

    models_to_try = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]
    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": mime_type or "image/jpeg", "data": b64_img}}
            ]
        }],
        "generationConfig": {
            "temperature": 0.0
        }
    }

    parsed = None
    last_err = ""
    for model_name in models_to_try:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
            resp = requests.post(url, json=payload, timeout=15)
            if resp.status_code == 200:
                res_json = resp.json()
                raw_text = res_json["candidates"][0]["content"]["parts"][0]["text"].strip()
                raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.IGNORECASE).strip()
                parsed = json.loads(raw_text)
                break
            else:
                last_err = f"HTTP {resp.status_code}"
        except Exception as e:
            last_err = str(e)

    if not parsed or not isinstance(parsed, dict):
        return False, f"AI ဖတ်မရပါ ({last_err})", None

    if not parsed.get("is_receipt") or not parsed.get("is_success"):
        return False, "ပြေစာအောင်မြင်မှု အခြေအနေ မသေချာပါ", parsed

    # ၁။ ငွေပမာဏ စစ်ဆေးခြင်း
    try:
        ocr_amount = int(float(str(parsed.get("amount", 0)).replace(",", "")))
    except Exception:
        ocr_amount = 0

    if ocr_amount != int(expected_amount):
        return False, f"ငွေပမာဏ မကိုက်ညီပါ (ပုံထဲတွင် {ocr_amount:,} Ks)", parsed

    # ၂။ Transaction ID နောက်ဆုံး ၆ လုံး စစ်ဆေးခြင်း
    ocr_tid = re.sub(r"\D", "", str(parsed.get("transaction_id", "")))
    if not ocr_tid or not ocr_tid.endswith(str(expected_tid_last6)):
        return False, f"ID နောက်ဆုံး ၆ လုံး မကိုက်ညီပါ (ပုံထဲတွင် #{ocr_tid[-6:] if ocr_tid else 'မတွေ့'})", parsed

    # ၃။ လက်ခံသူ (Htet Wai Yan သို့မဟုတ် 09688022655) စစ်ဆေးခြင်း
    ocr_recv_name = str(parsed.get("receiver_name", "")).lower().strip()
    ocr_recv_phone = re.sub(r"\D", "", str(parsed.get("receiver_phone", "")))

    phone_matched = any(p in ocr_recv_phone for p in MERCHANT_PHONES) if ocr_recv_phone else False
    # တစ်ခါတလေ WavePay/KBZPay ပြေစာမှာ ဖုန်းနံပါတ်ကို 09688***655 လို့ ဖုံးထားတတ်လို့ အစ/အဆုံးပါ စစ်ပေးမယ်
    if not phone_matched and ocr_recv_phone:
        if ocr_recv_phone.startswith("09688") and ocr_recv_phone.endswith("655"):
            phone_matched = True

    clean_ocr_name = re.sub(r"[^a-z]", "", ocr_recv_name)
    name_matched = any(n.replace(" ", "") in clean_ocr_name for n in MERCHANT_NAMES) if clean_ocr_name else False

    if not (phone_matched or name_matched):
        return False, f"လက်ခံသူ အမည်/ဖုန်း မကိုက်ညီပါ ({parsed.get('receiver_name', '')} / {parsed.get('receiver_phone', '')})", parsed

    return True, "AI Verified (Amount + ID + Receiver Matched)", parsed

# ================= AUTO TOP-UP PARSER & REFERRAL HELPER =================
def parse_mm_payment_sms(text):
    """KBZPay နှင့် WavePay (မြန်မာ/အင်္ဂလိပ်) Noti/SMS စာသားများမှ ငွေပမာဏနှင့် Transaction ID နောက်ဆုံး ၆ လုံးကို ဖြတ်ထုတ်ပေးခြင်း"""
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
    """ပထမဆုံး ငွေသွင်း 10,000 Ks နှင့်အထက် ဖြစ်ပါက မိတ်ဆက်သူကို 1,000 Ks Auto ပေးမည်"""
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
            bonus_note = f"\n🎁 မိတ်ဆက်သူ <code>{ref_phone}</code> ထံ 1,000 Ks Auto ထည့်ပေးပြီးပါပြီ!"
    return bonus_note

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
                data_bot.send_message(
                    DATA_ADMIN_ID,
                    f"⚡ <b>Noti/SMS မှတစ်ဆင့် Auto ငွေထည့်ပေးပြီးပါပြီ!</b>\n\n"
                    f"👤 အကောင့်: <code>{user_phone}</code>\n"
                    f"📱 Source: {sender}\n"
                    f"🔢 ID: <code>{last6}</code>\n"
                    f"💰 ပမာဏ: <b>{amount:,} Ks</b>\n"
                    f"🕒 အချိန်: {get_mm_time()}{bonus_txt}",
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
    return "Easy Data 24Hr, U9, Any Bill, AI Receipt Auto Top-up & Daily Profit Report Server V27 is Running!", 200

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
            "ref_earned": 0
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
        return jsonify({"balance": 0, "history": [], "ref_count": 0, "ref_earned": 0, "invite_code": ""})
    bal = user.get("balance", 0)
    ref_count = user.get("ref_count", 0)
    ref_earned = user.get("ref_earned", 0)
    inv_code = ensure_user_invite_code(phone, user)
    hist = get_history(phone, limit=25)
    return jsonify({
        "balance": bal,
        "history": hist,
        "ref_count": ref_count,
        "ref_earned": ref_earned,
        "invite_code": inv_code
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

# ================= 1B. WALLET TOPUP (AI RECEIPT OCR AUTO MATCH + MANUAL FALLBACK) =================
@app.route('/upload_receipt', methods=['POST'])
def upload_receipt():
    user_phone = request.form.get('user_phone')
    amount = int(request.form.get('amount'))
    method = request.form.get('method')
    tid = request.form.get('tid', '').strip()
    receipt_img = request.files['receipt']

    if not tid or len(tid) < 4:
        return jsonify({"status": "error", "msg": "ပြေစာပေါ်မှ လုပ်ငန်းစဉ်အမှတ် (နောက်ဆုံး ၆ လုံး) မှန်ကန်စွာ ထည့်ပါ။"})

    clean_tid = tid[-6:] if len(tid) > 6 else tid

    tid_check = requests.get(f"{FIREBASE_URL}/used_tids/{clean_tid}.json").json()
    if tid_check:
        return jsonify({"status": "error", "msg": "⚠️ ဤပြေစာ (လုပ်ငန်းစဉ်အမှတ်) ကို အသုံးပြုပြီးသား ဖြစ်နေပါသည်!"})

    # ပုံဖိုင် bytes ကို ဖတ်ထားမည် (AI စစ်ရန် နှင့် Telegram ပို့ရန် နှစ်မျိုးလုံး သုံးနိုင်ရန်)
    img_bytes = receipt_img.read()
    img_filename = receipt_img.filename or "receipt.jpg"
    img_mime = receipt_img.mimetype or "image/jpeg"

    user = get_user(user_phone)

    # ၁။ Gemini AI Vision ဖြင့် ပြေစာပုံထဲမှ Amount + ID နောက်ဆုံး ၆ လုံး + Receiver တိုက်စစ်မည်
    ai_ok, ai_reason, ai_data = verify_receipt_with_gemini(img_bytes, img_mime, amount, clean_tid)

    # ၂။ AI မှန်ကန်ကြောင်း အတည်ပြုနိုင်ပါက (သို့မဟုတ်) verified_sms ရှိပါက Auto ငွေထည့်ပေးမည်
    verified = requests.get(f"{FIREBASE_URL}/verified_sms/{clean_tid}.json").json()
    sms_ok = bool(verified and isinstance(verified, dict) and int(verified.get("amount", 0)) == amount)

    if ai_ok or sms_ok:
        verify_source = "ai_receipt_ocr" if ai_ok else "auto_noti"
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
            "status": "✅ Auto ငွေဝင်ပြီး (AI Verified)",
            "time": get_mm_time(),
            "timestamp": int(time.time())
        })

        bonus_txt = apply_referral_bonus_if_eligible(user_phone, user, amount)

        ai_detail_line = ""
        if ai_data and isinstance(ai_data, dict):
            r_name = ai_data.get("receiver_name") or "-"
            r_phone = ai_data.get("receiver_phone") or "-"
            ai_detail_line = f"\n🤖 AI စစ်ဆေးချက်: <code>{r_name}</code> ({r_phone})"

        caption = (
            f"⚡ <b>AI Auto Top-up အောင်မြင်သည်! (Confirm နှိပ်ရန်မလို)</b>\n\n"
            f"👤 အကောင့်: <code>{user_phone}</code>\n"
            f"💳 Payment: {method}\n"
            f"🔢 နောက်ဆုံး ၆ လုံး: <code>{clean_tid}</code>\n"
            f"💰 ပမာဏ: <b>{amount:,} Ks</b>{ai_detail_line}\n"
            f"🕒 အချိန်: {get_mm_time()}{bonus_txt}"
        )
        data_bot.send_photo(DATA_ADMIN_ID, (img_filename, img_bytes), caption=caption, parse_mode="HTML")
        return jsonify({
            "status": "success",
            "msg": f"✅ ပြေစာအတည်ပြုပြီးပါပြီ! သင့်အကောင့်ထဲသို့ {amount:,} Ks ချက်ချင်း ဝင်ရောက်သွားပါပြီ။"
        })

    # ၃။ AI စစ်ဆေးရာတွင် မကိုက်ညီပါက (သို့မဟုတ် ပုံဝါးနေပါက) Manual Admin စစ်ရန် ပို့ပေးမည်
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

    caption = (
        f"🔔 <b>Wallet ငွေဖြည့်သွင်းမှု အသစ် (Manual စစ်ရန်)</b>\n"
        f"⚠️ <i>AI မှတ်ချက်: {ai_reason}</i>\n\n"
        f"👤 အကောင့်: <code>{user_phone}</code>\n"
        f"💳 Payment: {method}\n"
        f"🔢 နောက်ဆုံး ၆ လုံး: <code>{clean_tid}</code>\n"
        f"💰 ပမာဏ: <b>{amount:,} Ks</b>\n"
        f"🕒 အချိန်: {get_mm_time()}{ref_note}"
    )

    data_bot.send_photo(DATA_ADMIN_ID, (img_filename, img_bytes), caption=caption, parse_mode="HTML", reply_markup=markup)
    return jsonify({"status": "success", "msg": "ပြေစာပို့ပြီးပါပြီ။ Admin အတည်ပြုပြီးပါက အကောင့်ထဲ ငွေဝင်လာပါမည်။"})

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

# ================= 4. DATA / U9 / PLAN / ANY BILL ဝယ်ယူခြင်း (24 HOURS) =================
@app.route('/buy_package', methods=['POST'])
def buy_package():
    data = request.json
    user_phone = data.get('user_phone')
    target_phone = data.get('target_phone', '').strip()
    pkg_name = data.get('pkg_name')
    price = int(data.get('price'))
    provider = data.get('provider')

    if provider != "Any Bill":
        if "Mytel" in provider and not target_phone.startswith("096"):
            return jsonify({"status": "error", "msg": "⚠️ Mytel အတွက် 096 ဖြင့်စသော ဖုန်းနံပါတ်သာ ထည့်သွင်းပါ။"})
        if "Eagle" in provider and not target_phone.startswith("097"):
            return jsonify({"status": "error", "msg": "⚠️ Atom အတွက် 097 ဖြင့်စသော ဖုန်းနံပါတ်သာ ထည့်သွင်းပါ။"})
        if "U9" in provider and not target_phone.startswith("099"):
            return jsonify({"status": "error", "msg": "⚠️ U9 အတွက် 099 ဖြင့်စသော ဖုန်းနံပါတ်သာ ထည့်သွင်းပါ။"})

    user = get_user(user_phone)
    current_bal = user.get("balance", 0) if user else 0

    if current_bal < price:
        return jsonify({"status": "error", "type": "low_balance", "msg": "သင့်အကောင့်ထဲတွင် လက်ကျန်ငွေ မလုံလောက်ပါ။"})

    save_user(user_phone, {"balance": current_bal - price})

    ts = int(time.time())
    order_id = f"ord_{ts}"
    add_history(user_phone, order_id, {
        "type": "buy",
        "title": f"{pkg_name} -> {target_phone}",
        "amount": price,
        "status": "⏳ ပို့ဆောင်နေဆဲ",
        "time": get_mm_time(),
        "timestamp": ts
    })

    markup = InlineKeyboardMarkup()
    markup.row(
        InlineKeyboardButton("✅ ပို့ပြီး (Done)", callback_data=f"done_{user_phone}_{ts}"),
        InlineKeyboardButton("🔄 ငွေပြန်အမ်း (Refund)", callback_data=f"refund_{user_phone}_{price}_{ts}")
    )

    mm_now = get_mm_now()
    is_mb_time = (7 <= mm_now.hour < 19)
    time_note = "" if is_mb_time else "\n⚠️ <i>(ညပိုင်း Order ဖြစ်ပါသည် - MB/Data ဖြစ်ပါက မနက် 7:00 တွင် ထည့်ပေးရန်)</i>"

    order_msg = (
        f"📦 <b>Data / Bill အော်ဒါအသစ် ဝင်ပါသည်</b>\n\n"
        f"📱 ထည့်ပေးရမည့်ဖုန်း (နှိပ်၍ Copy ယူပါ):\n"
        f"👉 <code>{target_phone}</code>\n\n"
        f"🎁 Package: <b>{pkg_name}</b>\n"
        f"⚙️ အမျိုးအစား/App: <b>{provider}</b>\n"
        f"💵 ဖြတ်ထားသောငွေ: {price:,} Ks\n"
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
            "🛠 Data & Exchange Admin Bot (AI Receipt Auto Top-up)\n\n"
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
                f"💰 Bal: <b>{user.get('balance', 0):,} Ks</b>\n\n"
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

            data_bot.answer_callback_query(call.id, "✅ ငွေထည့်ပေးပြီးပါပြီ!")
            data_bot.edit_message_caption(
                caption=f"{call.message.caption}\n\n✅ အတည်ပြုပြီး ({amount:,} Ks) - {get_mm_time()}{bonus_caption}",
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
            data_bot.answer_callback_query(call.id, "✅ ပို့ပြီးကြောင်း မှတ်သားပြီးပါပြီ!")
            data_bot.edit_message_text(text=f"{call.message.text}\n\n✅ <b>ပို့ဆောင်ပြီး (Done)</b> - {get_mm_time()}", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "refund":
            price = int(data[2])
            ts = data[3]
            user = get_user(user_phone)
            current_bal = user.get("balance", 0) if user else 0
            save_user(user_phone, {"balance": current_bal + price})
            add_history(user_phone, f"ord_{ts}", {"status": "🔄 ငွေပြန်အမ်းပြီး (Refunded)", "type": "topup"})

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
