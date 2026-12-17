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

# ================= CONFIG (Render Environment Variables) =================
DATA_BOT_TOKEN = os.environ.get("DATA_BOT_TOKEN", "")
DATA_ADMIN_ID = os.environ.get("DATA_ADMIN_ID", "7102568821")
PROOF_CHANNEL_ID = os.environ.get("PROOF_CHANNEL_ID", "-1004300725921")

MLBB_BOT_TOKEN = os.environ.get("MLBB_BOT_TOKEN", "")
MLBB_ADMIN_ID = os.environ.get("MLBB_ADMIN_ID", "7102568821")

FIREBASE_URL = os.environ.get("FIREBASE_URL", "https://dataseller-e4c0e-default-rtdb.firebaseio.com")
WEB_URL = os.environ.get("WEB_URL", "https://data-seller-7pfm.onrender.com")
APK_DIRECT_URL = os.environ.get("APK_DIRECT_URL", "https://github.com/chittel59810-commits/Data-Seller/releases/download/v1.0/Easy.Data.apk")

# OCR.space & SMS Forwarder Secret Key
OCR_SPACE_API_KEY = os.environ.get("OCR_SPACE_API_KEY", "")
MERCHANT_PHONES = ["09688022655", "9688022655", "688022655"]
MERCHANT_NAMES = ["htet wai yan", "htetwaiyan"]
SMS_SECRET_KEY = os.environ.get("SMS_SECRET_KEY", "htet7701_sms")

data_bot = telebot.TeleBot(DATA_BOT_TOKEN, threaded=False)
mlbb_bot = telebot.TeleBot(MLBB_BOT_TOKEN, threaded=False)

app = Flask(__name__)
CORS(app)

sys_random = random.SystemRandom()

DEFAULT_PACKAGES = {
    "anyb1": {"cat": "any_bill", "name": "1,000 Ks ဖုန်းဘေလ် (All Operators)", "price": 980, "provider": "Any Bill", "order": 0},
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
    "ab1": {"cat": "atom_bill", "name": "1,000 Ks ဖုန်းဘေလ်", "price": 980, "provider": "Eagle App", "order": 13},
    "an1": {"cat": "atom_normal", "name": "870MB (3 Days)", "price": 1000, "provider": "Eagle App", "order": 14},
    "ap1": {"cat": "atom_plan", "name": "24GB + 8000 Min + 5000 SMS", "price": 13900, "provider": "Eagle App", "order": 15},
    "ap2": {"cat": "atom_plan", "name": "135GB Only", "price": 28000, "provider": "Eagle App", "order": 16},
    "apt1": {"cat": "atom_point", "name": "500 Points (7 Days)", "price": 600, "provider": "Eagle App", "order": 17},
    "aotp1": {"cat": "atom_otp", "name": "1.5GB အထက် OTP Data (မကုန်မချင်း သက်တမ်းတိုး)", "price": 1200, "provider": "Eagle App", "order": 18},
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
        # Channel Proof အောက်တွင် ဝယ်ယူရန် Inline Button ထည့်သွင်းခြင်း
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton("🛒 Easy Data App မှ ဝယ်ယူရန်", url=f"{WEB_URL}/app")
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

# ================= ROUTES =================
@app.route('/', methods=['GET'])
def index():
    return "Easy Data Server V34 (Env Vars + Inline Channel Button + Full Phone) is Running!", 200

@app.route('/app', methods=['GET'])
def serve_app_ui():
    return send_from_directory('.', 'index.html')

@app.route('/popup_config', methods=['GET'])
def fetch_popup_config():
    return jsonify(get_popup_config())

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
            return jsonify({"status": "error", "msg": "⚠️ ဖုန်းနံပါတ် မှားယွင်းနေပါသည်။"})
        if user:
            return jsonify({"status": "error", "msg": "⚠️ ဤဖုန်းနံပါတ်ဖြင့် အကောင့်ရှိပြီးသားဖြစ်ပါသည်။"})
        valid_referrer_phone = ""
        if ref_code:
            owner_phone = get_phone_by_invite_code(ref_code)
            if not owner_phone or owner_phone == phone:
                return jsonify({"status": "error", "msg": "⚠️ မိတ်ဆက်ကုဒ် (Invite Code) မှားယွင်းနေပါသည်။"})
            valid_referrer_phone = owner_phone

        new_invite_code = generate_random_invite_code()
        save_user(phone, {
            "password": password, "balance": 0, "invite_code": new_invite_code,
            "referred_by": valid_referrer_phone, "ref_bonus_paid": False,
            "ref_count": 0, "ref_earned": 0, "registered_ts": int(time.time()),
            "points": 0, "checkin_streak": 0, "last_checkin_date": "",
            "spin_tickets": 0, "free_1gb_vouchers": 0, "saved_numbers": []
        })
        requests.put(f"{FIREBASE_URL}/invite_codes/{new_invite_code}.json", json=phone)
        return jsonify({"status": "success", "msg": "✅ အကောင့်သစ်ဖွင့်ခြင်း အောင်မြင်ပါသည်။ Login ပြန်ဝင်ပါ။"})

    elif mode == 'login':
        if user and str(user.get("password")) == str(password):
            inv_code = ensure_user_invite_code(phone, user)
            return jsonify({"status": "success", "balance": user.get("balance", 0), "invite_code": inv_code})
        return jsonify({"status": "error", "msg": "ဖုန်းနံပါတ် သို့မဟုတ် Password မှားယွင်းနေပါသည်။"})

@app.route('/user_data/<phone>', methods=['GET'])
def user_data(phone):
    user = get_user(phone)
    if not user:
        return jsonify({"balance": 0, "history": [], "ref_count": 0, "ref_earned": 0, "invite_code": "", "points": 0, "checkin_streak": 0, "checked_in_today": False, "spin_tickets": 0, "free_1gb_vouchers": 0, "saved_numbers": [], "can_bind_invite": False, "latest_alert": "", "latest_alert_ts": 0})
    today_iso = get_mm_date_iso()
    reg_ts = int(user.get("registered_ts", 0))
    return jsonify({
        "balance": user.get("balance", 0),
        "history": get_history(phone, limit=25),
        "ref_count": user.get("ref_count", 0),
        "ref_earned": user.get("ref_earned", 0),
        "invite_code": ensure_user_invite_code(phone, user),
        "referred_by": user.get("referred_by", ""),
        "can_bind_invite": (not bool(user.get("referred_by")) and reg_ts > 0 and (int(time.time()) - reg_ts) <= 86400),
        "points": int(user.get("points", 0)),
        "checkin_streak": int(user.get("checkin_streak", 0)),
        "checked_in_today": (str(user.get("last_checkin_date", "")) == today_iso),
        "spin_tickets": int(user.get("spin_tickets", 0)),
        "free_1gb_vouchers": int(user.get("free_1gb_vouchers", 0)),
        "saved_numbers": user.get("saved_numbers") if isinstance(user.get("saved_numbers"), list) else [],
        "latest_alert": user.get("latest_alert", ""),
        "latest_alert_ts": int(user.get("latest_alert_ts", 0))
    })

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
        if cur_vouchers <= 0 or not is_1gb_pkg:
            return jsonify({"status": "error", "msg": "⚠️ 1G လက်ဆောင် Voucher အသုံးပြု၍ မရပါ။"})
        charged_price = 0
        save_user(user_phone, {"free_1gb_vouchers": cur_vouchers - 1})
        voucher_used_note = "🎁 [1G လက်ဆောင် Voucher] "
    else:
        if current_bal < price:
            return jsonify({"status": "error", "type": "low_balance", "msg": "သင့်အကောင့်ထဲတွင် လက်ကျန်ငွေ မလုံလောက်ပါ။"})
        save_user(user_phone, {"balance": current_bal - price})

    remember_saved_number(user_phone, get_user(user_phone), target_phone)
    ts = int(time.time())
    add_history(user_phone, f"ord_{ts}", {
        "type": "buy", "title": f"{voucher_used_note}{pkg_name} -> {target_phone}",
        "amount": charged_price, "status": "⏳ ပို့ဆောင်နေဆဲ",
        "time": get_mm_time(), "timestamp": ts
    })

    markup = InlineKeyboardMarkup()
    markup.row(
        InlineKeyboardButton("✅ ပို့ပြီး (Done)", callback_data=f"done_{user_phone}_{ts}"),
        InlineKeyboardButton("🔄 ငွေပြန်အမ်း (Refund)", callback_data=f"refund_{user_phone}_{charged_price}_{ts}")
    )
    order_msg = (
        f"📦 <b>Data / Bill အော်ဒါအသစ်</b>\n\n"
        f"📱 ထည့်ပေးရမည့်ဖုန်း: <code>{target_phone}</code>\n"
        f"🎁 Package: <b>{voucher_used_note}{pkg_name}</b>\n"
        f"⚙️ App: <b>{provider}</b>\n"
        f"💵 ဖြတ်ငွေ: {charged_price:,} Ks\n"
        f"👤 ဝယ်သူ: <code>{user_phone}</code>\n"
        f"🕒 အချိန်: {get_mm_time()}"
    )
    data_bot.send_message(DATA_ADMIN_ID, order_msg, parse_mode="HTML", reply_markup=markup)
    return jsonify({"status": "success", "msg": "✅ အော်ဒါတင်ပြီးပါပြီ။ မကြာမီ ရောက်ရှိလာပါမည်။"})

@data_bot.callback_query_handler(func=lambda call: True)
def handle_data_callbacks(call):
    try:
        data = call.data.split('_')
        action, user_phone = data[0], data[1]

        if action == "done":
            ts = data[2]
            add_history(user_phone, f"ord_{ts}", {"status": "✅ ဝယ်ယူပြီး"})
            set_user_alert(user_phone, "✅ သင်မှာယူထားသော Data/Bill အော်ဒါ ပို့ဆောင်ပြီးပါပြီ!")

            ord_res = requests.get(f"{FIREBASE_URL}/history/{user_phone}/ord_{ts}.json")
            if ord_res.status_code == 200 and ord_res.json():
                ord_title = str(ord_res.json().get("title", ""))
                if "->" in ord_title:
                    pkg_part, phone_part = ord_title.split("->", 1)
                    post_order_proof_to_channel(pkg_part.strip(), phone_part.strip())

            data_bot.answer_callback_query(call.id, "✅ ပို့ပြီးကြောင်း မှတ်သားပြီး Channel သို့ တင်ပြီးပါပြီ!")
            data_bot.edit_message_text(text=f"{call.message.text}\n\n✅ <b>ပို့ဆောင်ပြီး (Done)</b> - {get_mm_time()}", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")

        elif action == "refund":
            price, ts = int(data[2]), data[3]
            user = get_user(user_phone)
            save_user(user_phone, {"balance": (user.get("balance", 0) if user else 0) + price})
            add_history(user_phone, f"ord_{ts}", {"status": "🔄 ငွေပြန်အမ်းပြီး (Refunded)", "type": "topup"})
            set_user_alert(user_phone, f"🔄 အော်ဒါမအောင်မြင်သဖြင့် Wallet ထဲသို့ {price:,} Ks ပြန်အမ်းပေးပြီးပါပြီ။")
            data_bot.answer_callback_query(call.id, "🔄 ငွေပြန်အမ်းပေးပြီးပါပြီ!")
            data_bot.edit_message_text(text=f"{call.message.text}\n\n🔄 <b>ငွေပြန်အမ်းပြီး ({price:,} Ks)</b>", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")
    except Exception as e:
        data_bot.answer_callback_query(call.id, f"Error: {str(e)}", show_alert=True)

@app.route('/webhook_data', methods=['POST'])
def webhook_data():
    try:
        data_bot.process_new_updates([telebot.types.Update.de_json(request.get_data().decode('UTF-8'))])
    except Exception as e:
        print("Data Webhook Error:", e)
    return "OK", 200

@app.route('/webhook_mlbb', methods=['POST'])
def webhook_mlbb():
    try:
        mlbb_bot.process_new_updates([telebot.types.Update.de_json(request.get_data().decode('UTF-8'))])
    except Exception as e:
        print("MLBB Webhook Error:", e)
    return "OK", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
