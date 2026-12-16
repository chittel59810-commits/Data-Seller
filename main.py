import os
import json
import time
import base64
import threading
import datetime
import requests
import yt_dlp
import telebot
from flask import Flask, render_template_string, jsonify
from apscheduler.schedulers.background import BackgroundScheduler

# ==========================================
# ၁။ API KEYS & CONFIG
# ==========================================
GEMINI_API_KEY = os.environ.get(
    "GEMINI_API_KEY",
    "AQ.Ab8RN6JnhBVINdFT-8FJX5bSc-hzXX-UFSniyZB3J5pjKMUD1A"
)
TG_BOT_TOKEN = os.environ.get(
    "TG_BOT_TOKEN",
    "9163252058:AAFR1D89y-pS8iPpwiYDP6lZTZE0ZCa4VMA"
)
FIREBASE_URL = os.environ.get(
    "FIREBASE_URL",
    "https://tiktok-cd6ec-default-rtdb.firebaseio.com"
).rstrip("/")
PORT = int(os.environ.get("PORT", 5000))

MMT = datetime.timezone(datetime.timedelta(hours=6, minutes=30))
DATA_FILE = "market_data.json"

bot = telebot.TeleBot(TG_BOT_TOKEN)
app = Flask(__name__)
scan_lock = threading.Lock()


def today_mmt_str():
    return datetime.datetime.now(MMT).strftime("%Y-%m-%d")


# ==========================================
# ၂။ DATA STORAGE (JSON + Firebase Sync)
# ==========================================
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    if FIREBASE_URL:
        try:
            resp = requests.get(f"{FIREBASE_URL}/tiktok_fabric_monitor.json", timeout=10)
            if resp.status_code == 200 and resp.json():
                data = resp.json()
                data.setdefault("shops", [])
                data.setdefault("items", [])
                data.setdefault("chat_ids", [])
                with open(DATA_FILE, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                return data
        except Exception as e:
            print("Firebase load error:", e)
    return {"shops": [], "items": [], "chat_ids": []}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    if FIREBASE_URL:
        try:
            requests.put(f"{FIREBASE_URL}/tiktok_fabric_monitor.json", json=data, timeout=10)
        except Exception as e:
            print("Firebase sync error:", e)


# ==========================================
# ၃။ TIKTOK FETCHER (tikwm API + yt-dlp fallback)
# ==========================================
def fetch_tiktok_posts(username, max_videos=6):
    clean_user = username.lstrip("@").strip().lower()
    posts = []
    today_yyyymmdd = datetime.datetime.now(MMT).strftime("%Y%m%d")

    # Method 1: tikwm API (works well on Render cloud IPs)
    try:
        r = requests.get(
            "https://www.tikwm.com/api/user/posts",
            params={"unique_id": clean_user, "count": max_videos},
            timeout=15
        )
        res = r.json()
        if res.get("code") == 0 and res.get("data", {}).get("videos"):
            for v in res["data"]["videos"]:
                vid_id = str(v.get("video_id", ""))
                create_ts = v.get("create_time", 0)
                dt_str = datetime.datetime.fromtimestamp(create_ts, tz=MMT).strftime("%Y%m%d") if create_ts else today_yyyymmdd
                posts.append({
                    "id": vid_id,
                    "shop": f"@{clean_user}",
                    "url": f"https://www.tiktok.com/@{clean_user}/video/{vid_id}",
                    "caption": v.get("title") or "",
                    "thumbnail": v.get("cover") or v.get("origin_cover") or "",
                    "date": dt_str
                })
            return posts
    except Exception as e:
        print(f"tikwm error for {clean_user}: {e}")

    # Method 2: yt-dlp fallback
    try:
        ydl_opts = {
            "quiet": True,
            "extract_flat": True,
            "playlistend": max_videos,
            "ignoreerrors": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"https://www.tiktok.com/@{clean_user}", download=False)
            if info and "entries" in info:
                for entry in info["entries"]:
                    if not entry:
                        continue
                    vid_id = str(entry.get("id", ""))
                    posts.append({
                        "id": vid_id,
                        "shop": f"@{clean_user}",
                        "url": entry.get("url") or f"https://www.tiktok.com/@{clean_user}/video/{vid_id}",
                        "caption": entry.get("title") or entry.get("description") or "",
                        "thumbnail": entry.get("thumbnail") or "",
                        "date": entry.get("upload_date") or today_yyyymmdd
                    })
    except Exception as e:
        print(f"yt-dlp error for {clean_user}: {e}")
    return posts


def fetch_single_video(video_url):
    try:
        r = requests.get("https://www.tikwm.com/api/", params={"url": video_url}, timeout=15)
        res = r.json()
        if res.get("code") == 0 and res.get("data"):
            d = res["data"]
            author = d.get("author", {}).get("unique_id", "unknown")
            return {
                "id": str(d.get("id", int(time.time()))),
                "shop": f"@{author}",
                "url": video_url,
                "caption": d.get("title") or "",
                "thumbnail": d.get("cover") or "",
                "date": today_mmt_str()
            }
    except Exception:
        pass

    try:
        with yt_dlp.YoutubeDL({"quiet": True, "ignoreerrors": True}) as ydl:
            info = ydl.extract_info(video_url, download=False)
            if info:
                uploader = info.get("uploader_id") or info.get("uploader") or "unknown"
                return {
                    "id": str(info.get("id", int(time.time()))),
                    "shop": f"@{uploader}".replace("@@", "@"),
                    "url": video_url,
                    "caption": info.get("description") or info.get("title") or "",
                    "thumbnail": info.get("thumbnail") or "",
                    "date": info.get("upload_date") or today_mmt_str()
                }
    except Exception as e:
        print("Single video error:", e)
    return None


# ==========================================
# ၄။ GEMINI AI ANALYZER (Supports AQ. Vertex & AIza Keys)
# ==========================================
def analyze_with_gemini(post):
    prompt = f"""
မင်းဟာ မြန်မာ့ အထည်အလိပ်နဲ့ ပိတ်စဈေးကွက် ကျွမ်းကျင်သူ AI ဖြစ်တယ်။
အောက်ပါ TikTok ပို့စ် အချက်အလက်ကို စစ်ဆေးပြီး JSON တစ်ခုတည်းသာ ပြန်ဖြေပေးပါ။

ဆိုင်အမည်: {post['shop']}
Caption: {post['caption']}

ခွဲခြမ်းစိတ်ဖြာရမယ့် အချက်များ:
1. is_relevant: အထည် (Ready-made) သို့မဟုတ် ပိတ်စ (Fabric) ရောင်းချတဲ့ ပို့စ် ဟုတ်/မဟုတ် (true/false)
2. category: "အထည်" သို့မဟုတ် "ပိတ်စ" သို့မဟုတ် "နှစ်မျိုးလုံး"
3. fabric_type: ပိတ်စအသား အမျိုးအစား (ဥပမာ - ချည်သား, စပန့်, ဝါ, ပိုးသား, ဂျင်း, ဇာ, မသိရ)
4. item_name: ရောင်းချသည့် ပစ္စည်းအမည် အတိုချုပ် (မြန်မာလို)
5. price_text: ပို့စ်ထဲတွင် ပါဝင်သော ဈေးနှုန်းစာသား (ဥပမာ - "၁ ကိုက် ၃,၅၀၀ ကျပ်" သို့မဟုတ် "မဖော်ပြထား")
6. price_numeric: နှိုင်းယှဉ်ရန် အနိမ့်ဆုံး ဂဏန်းတန်ဖိုး (ကျပ်)၊ မသိရလျှင် 0 ထည့်ပါ
7. is_cheap: ဈေးသက်သာသည့် ပရိုမိုးရှင်း/လက်ကားဈေး ဟုတ်/မဟုတ် (true/false)
8. cheap_reason: ဘာကြောင့် ဈေးသက်သာလဲ (မြန်မာလို ရှင်းရှင်းလင်းလင်း ရေးပါ)

JSON Format အတိအကျ:
{{
  "is_relevant": true,
  "category": "ပိတ်စ",
  "fabric_type": "ချည်သား",
  "item_name": "နွေရာသီ ချည်သားပိတ်စ",
  "price_text": "၁ ကိုက် ၃,၂၀၀ ကျပ်",
  "price_numeric": 3200,
  "is_cheap": true,
  "cheap_reason": "စက်ရုံတိုက်ရိုက် လက်ကားဈေးဖြင့် ရောင်းချနေခြင်း"
}}
"""
    parts = [{"text": prompt}]
    if post.get("thumbnail"):
        try:
            img_resp = requests.get(post["thumbnail"], timeout=8)
            if img_resp.status_code == 200 and len(img_resp.content) < 2_000_000:
                b64 = base64.b64encode(img_resp.content).decode("utf-8")
                parts.append({
                    "inlineData": {
                        "mimeType": "image/jpeg",
                        "data": b64
                    }
                })
        except Exception:
            pass

    if GEMINI_API_KEY.startswith("AQ."):
        endpoint = f"https://aiplatform.googleapis.com/v1/publishers/google/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    else:
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"

    payload = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.2
        }
    }

    try:
        resp = requests.post(endpoint, json=payload, timeout=25)
        if resp.status_code != 200:
            err_msg = resp.text[:250]
            print("Gemini HTTP error:", resp.status_code, err_msg)
            return None, f"HTTP {resp.status_code}: {err_msg}"
        data = resp.json()
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(raw_text), None
    except Exception as e:
        print("Gemini exception:", e)
        return None, str(e)


# ==========================================
# ၅။ DAILY SCAN ENGINE & REPORT
# ==========================================
def run_full_scan():
    with scan_lock:
        data = load_data()
        existing_ids = {item["id"] for item in data["items"]}
        today_iso = today_mmt_str()
        today_compact = datetime.datetime.now(MMT).strftime("%Y%m%d")

        fetched_total = 0
        new_count = 0
        last_err = None

        for shop in data["shops"]:
            posts = fetch_tiktok_posts(shop, max_videos=6)
            time.sleep(1.2)
            for p in posts:
                if p.get("date") and p["date"] != today_compact and p["date"] != today_iso:
                    continue
                fetched_total += 1
                if p["id"] in existing_ids:
                    continue
                analysis, err = analyze_with_gemini(p)
                if err:
                    last_err = err
                    continue
                if analysis and analysis.get("is_relevant"):
                    record = {
                        "id": p["id"],
                        "scan_date": today_iso,
                        "shop": p["shop"],
                        "url": p["url"],
                        "caption": p["caption"],
                        "category": analysis.get("category", "မသိရ"),
                        "fabric_type": analysis.get("fabric_type", "မသိရ"),
                        "item_name": analysis.get("item_name", "ပိတ်စ/အထည်"),
                        "price_text": analysis.get("price_text", "မဖော်ပြထား"),
                        "price_numeric": analysis.get("price_numeric", 0),
                        "is_cheap": analysis.get("is_cheap", False),
                        "cheap_reason": analysis.get("cheap_reason", "-")
                    }
                    data["items"].append(record)
                    existing_ids.add(p["id"])
                    new_count += 1
                time.sleep(0.8)

        save_data(data)
        return data, new_count, fetched_total, last_err


def build_report_text(items):
    today_iso = today_mmt_str()
    today_items = [x for x in items if x.get("scan_date") == today_iso]
    if not today_items:
        return "ဒီနေ့အတွက် စာရင်းမရှိသေးပါဘူး။ `/add @shopname` နဲ့ ဆိုင်ထည့်ပြီး `/scan` နှိပ်ပါ။"

    priced = sorted(
        [x for x in today_items if x.get("price_numeric", 0) > 0],
        key=lambda x: x["price_numeric"]
    )
    unpriced = [x for x in today_items if x.get("price_numeric", 0) <= 0]

    lines = [f"📊 *{today_iso} TikTok အထည်/ပိတ်စ နေ့စဉ်စာရင်း* ({len(today_items)} ခု)\n"]

    if priced:
        best = priced[0]
        lines.append(
            f"🏆 *ဈေးအသက်သာဆုံး:* {best['shop']} ({best['price_text']})\n"
            f"🧵 အသား: {best['fabric_type']} | {best['category']}\n"
            f"💡 အကြောင်းရင်း: {best['cheap_reason']}\n"
        )
        lines.append("💰 *ဈေးနှုန်းအလိုက် စာရင်း (အသက်သာဆုံးမှ အပေါ်ဆုံး):*")
        for i, it in enumerate(priced[:10], 1):
            lines.append(
                f"{i}. *{it['shop']}* — {it['item_name']}\n"
                f"   💵 {it['price_text']} | 🧵 {it['fabric_type']} ({it['category']})\n"
                f"   📝 {it['cheap_reason']}\n"
                f"   🔗 [Video ကြည့်ရန်]({it['url']})"
            )

    if unpriced:
        lines.append(f"\n📌 *ဈေးနှုန်းမဖော်ပြထားသော ပို့စ် ({len(unpriced)} ခု):*")
        for it in unpriced[:5]:
            lines.append(f"• {it['shop']} ({it['fabric_type']}): {it['item_name']}")

    return "\n".join(lines)


def scheduled_daily_job():
    data, _, _, _ = run_full_scan()
    msg = build_report_text(data["items"])
    for cid in data.get("chat_ids", []):
        try:
            bot.send_message(cid, msg, parse_mode="Markdown", disable_web_page_preview=True)
        except Exception as e:
            print("Send error:", e)


# ==========================================
# ၆။ TELEGRAM BOT COMMANDS
# ==========================================
def register_chat(chat_id):
    data = load_data()
    if chat_id not in data["chat_ids"]:
        data["chat_ids"].append(chat_id)
        save_data(data)


@bot.message_handler(commands=["start", "help"])
def cmd_start(message):
    register_chat(message.chat.id)
    txt = (
        "👋 *TikTok အထည်/ပိတ်စ ဈေးကွက်စောင့်ကြည့် Bot*\n\n"
        "• `/add @shopname` — စောင့်ကြည့်မည့်ဆိုင် ထည့်ရန်\n"
        "• `/remove @shopname` — ဆိုင်ဖယ်ရှားရန်\n"
        "• `/shops` — စောင့်ကြည့်နေသော ဆိုင်စာရင်းကြည့်ရန်\n"
        "• `/scan` — ဒီနေ့ပို့စ်များ ချက်ချင်းစစ်ဆေးရန်\n"
        "• `/report` — ဒီနေ့ ဈေးအသက်သာဆုံးစာရင်း ကြည့်ရန်\n\n"
        "💡 TikTok Video Link တိုက်ရိုက်ပို့ပြီးလည်း စစ်ဆေးနိုင်ပါတယ်။"
    )
    bot.reply_to(message, txt, parse_mode="Markdown")


@bot.message_handler(commands=["add"])
def cmd_add(message):
    register_chat(message.chat.id)
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "ဥပမာ: `/add @jytextilex` လို့ ရိုက်ထည့်ပါ။", parse_mode="Markdown")
        return
    shop = parts[1].strip().lstrip("@").lower()
    data = load_data()
    if shop not in data["shops"]:
        data["shops"].append(shop)
        save_data(data)
    bot.reply_to(message, f"✅ @{shop} ကို စောင့်ကြည့်စာရင်းထဲ ထည့်လိုက်ပါပြီ။")


@bot.message_handler(commands=["remove"])
def cmd_remove(message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "ဥပမာ: `/remove @shopname`", parse_mode="Markdown")
        return
    shop = parts[1].strip().lstrip("@").lower()
    data = load_data()
    data["shops"] = [s for s in data["shops"] if s != shop]
    save_data(data)
    bot.reply_to(message, f"🗑 @{shop} ကို ဖယ်ရှားပြီးပါပြီ။")


@bot.message_handler(commands=["shops", "list"])
def cmd_shops(message):
    register_chat(message.chat.id)
    data = load_data()
    shops = data.get("shops", [])
    if not shops:
        bot.reply_to(message, "ဆိုင်စာရင်း မရှိသေးပါ။ `/add @shopname` နဲ့ ထည့်ပါ။", parse_mode="Markdown")
        return
    txt = f"🏬 *စောင့်ကြည့်နေသော ဆိုင်များ ({len(shops)}):*\n" + "\n".join([f"• @{s}" for s in shops])
    bot.reply_to(message, txt, parse_mode="Markdown")


@bot.message_handler(commands=["scan"])
def cmd_scan(message):
    register_chat(message.chat.id)
    bot.reply_to(message, "⏳ ဒီနေ့ TikTok ပို့စ်တွေကို စစ်ဆေးနေပါတယ်...")
    data, new_count, fetched_total, last_err = run_full_scan()
    report = build_report_text(data["items"])
    status_line = f"🔎 ဒီနေ့ပို့စ် {fetched_total} ခုတွေ့ | အသစ် {new_count} ခုထည့်ပြီး"
    if last_err:
        status_line += f"\n⚠️ AI Error: `{last_err}`"
    bot.send_message(
        message.chat.id,
        f"{status_line}\n\n{report}",
        parse_mode="Markdown",
        disable_web_page_preview=True
    )


@bot.message_handler(commands=["report"])
def cmd_report(message):
    register_chat(message.chat.id)
    data = load_data()
    bot.reply_to(message, build_report_text(data["items"]), parse_mode="Markdown", disable_web_page_preview=True)


@bot.message_handler(func=lambda m: m.text and "tiktok.com" in m.text)
def handle_link(message):
    register_chat(message.chat.id)
    bot.reply_to(message, "🔍 TikTok Link ကို စစ်ဆေးနေပါတယ်...")
    post = fetch_single_video(message.text.strip())
    if not post:
        bot.reply_to(message, "❌ Link မှ အချက်အလက် ဆွဲယူ၍မရပါ။")
        return
    analysis, err = analyze_with_gemini(post)
    if err or not analysis:
        bot.reply_to(message, f"❌ AI စစ်ဆေးမှု မအောင်မြင်ပါ။\nError: `{err}`", parse_mode="Markdown")
        return

    today_iso = today_mmt_str()
    record = {
        "id": post["id"],
        "scan_date": today_iso,
        "shop": post["shop"],
        "url": post["url"],
        "caption": post["caption"],
        "category": analysis.get("category", "မသိရ"),
        "fabric_type": analysis.get("fabric_type", "မသိရ"),
        "item_name": analysis.get("item_name", "ပိတ်စ/အထည်"),
        "price_text": analysis.get("price_text", "မဖော်ပြထား"),
        "price_numeric": analysis.get("price_numeric", 0),
        "is_cheap": analysis.get("is_cheap", False),
        "cheap_reason": analysis.get("cheap_reason", "-")
    }
    if analysis.get("is_relevant"):
        data = load_data()
        data["items"] = [x for x in data["items"] if x["id"] != record["id"]]
        data["items"].append(record)
        save_data(data)

    reply = (
        f"📌 *{record['shop']}*\n"
        f"• အမျိုးအစား: {record['category']} | 🧵 {record['fabric_type']}\n"
        f"• ပစ္စည်း: {record['item_name']}\n"
        f"• 💵 ဈေးနှုန်း: {record['price_text']}\n"
        f"• 💡 သုံးသပ်ချက်: {record['cheap_reason']}"
    )
    bot.reply_to(message, reply, parse_mode="Markdown")


# ==========================================
# ၇။ FLASK WEB DASHBOARD & API
# ==========================================
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="my">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>TikTok အထည်/ပိတ်စ နေ့စဉ်စာရင်း</title>
  <style>
    body { font-family: sans-serif; background: #0f172a; color: #f8fafc; max-width: 720px; margin: 0 auto; padding: 14px; }
    .top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }
    button { background: #38bdf8; color: #0f172a; border: none; padding: 8px 14px; border-radius: 8px; font-weight: bold; cursor: pointer; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 12px; margin-bottom: 10px; }
    .best { border-color: #22c55e; }
    .price { color: #22c55e; font-weight: bold; }
    .reason { background: rgba(245,158,11,0.15); border-left: 3px solid #f59e0b; padding: 6px; margin-top: 6px; font-size: 0.85rem; }
    a { color: #38bdf8; font-size: 0.82rem; text-decoration: none; }
  </style>
</head>
<body>
  <div class="top">
    <h3>🧵 TikTok အထည်/ပိတ်စ ဈေးကွက်</h3>
    <button onclick="scanNow()">🔄 စစ်ဆေးမည်</button>
  </div>
  <div id="shops" style="margin-bottom:12px; font-size:0.85rem; color:#94a3b8;"></div>
  <div id="list"></div>
  <script>
    async function load() {
      const res = await fetch('/api/report');
      const d = await res.json();
      document.getElementById('shops').textContent = 'စောင့်ကြည့်ဆိုင်များ: ' + (d.shops.map(s => '@' + s).join(', ') || 'မရှိသေး');
      const items = (d.items || []).sort((a, b) => (a.price_numeric || 999999999) - (b.price_numeric || 999999999));
      document.getElementById('list').innerHTML = items.length ? items.map((x, i) => `
        <div class="card ${i === 0 && x.price_numeric > 0 ? 'best' : ''}">
          <div style="display:flex;justify-content:space-between;">
            <b>${x.shop} — ${x.item_name}</b>
            <span class="price">${x.price_text}</span>
          </div>
          <div style="font-size:0.82rem;color:#cbd5e1;margin-top:4px;">📦 ${x.category} | 🧵 ${x.fabric_type}</div>
          <div class="reason">💡 ${x.cheap_reason}</div>
          <a href="${x.url}" target="_blank">🔗 Video ကြည့်ရန်</a>
        </div>
      `).join('') : '<p style="color:#94a3b8;">ဒီနေ့အတွက် စာရင်းမရှိသေးပါ။</p>';
    }
    async function scanNow() {
      await fetch('/api/scan', { method: 'POST' });
      load();
    }
    load();
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(DASHBOARD_HTML)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "today": today_mmt_str()})


@app.route("/api/report")
def api_report():
    data = load_data()
    today_iso = today_mmt_str()
    today_items = [x for x in data.get("items", []) if x.get("scan_date") == today_iso]
    return jsonify({"shops": data.get("shops", []), "items": today_items})


@app.route("/api/scan", methods=["POST"])
def api_scan():
    data, new_count, fetched_total, last_err = run_full_scan()
    return jsonify({
        "new_count": new_count,
        "fetched_total": fetched_total,
        "error": last_err,
        "shops": data.get("shops", [])
    })


# ==========================================
# ၈။ START SCHEDULER, BOT & SERVER
# ==========================================
def run_bot():
    while True:
        try:
            bot.infinity_polling(timeout=30, long_polling_timeout=20)
        except Exception as e:
            print("Bot error:", e)
            time.sleep(5)


if __name__ == "__main__":
    scheduler = BackgroundScheduler(timezone=MMT)
    scheduler.add_job(scheduled_daily_job, "cron", hour=20, minute=0)
    scheduler.start()

    threading.Thread(target=run_bot, daemon=True).start()
    app.run(host="0.0.0.0", port=PORT)
