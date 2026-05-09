import asyncio
import os
import time
import random
from datetime import datetime, timezone, timedelta

from telethon import TelegramClient, events
from telethon.errors import FloodWaitError
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.account import UpdateStatusRequest

from config import *
from utils import extract_codes, save_success_code


# =========================
# متغيرات عامة
# =========================

client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

last_message_id = {}
sent_codes = {}
startup_time = datetime.now(timezone.utc)
scan_last_2hours = False


# =========================
# الدوال الأساسية
# =========================

async def find_and_click_button(bot, keywords_list):
    """البحث عن زر يحتوي على كلمة مفتاحية والضغط عليه"""
    try:
        async for msg in client.iter_messages(bot, limit=20):
            if not msg.buttons:
                continue
            for row in msg.buttons:
                for btn in row:
                    btn_text = (btn.text or "").lower()
                    for keyword in keywords_list:
                        if keyword.lower() in btn_text:
                            await btn.click()
                            await asyncio.sleep(1)
                            return True
        return False
    except Exception as e:
        print(f"⚠️ خطأ في البحث عن الزر: {e}")
        return False


async def send_code(code: str, bot_name: str, keywords_list):
    """إرسال الكود إلى البوت والتحقق من النتيجة"""
    try:
        bot = await client.get_entity(bot_name)

        await client.send_message(bot, '/start')
        await asyncio.sleep(2)

        await find_and_click_button(bot, keywords_list)

        await client.send_message(bot, code)
        await asyncio.sleep(2)

        async for msg in client.iter_messages(bot, limit=3):
            if msg.from_id and getattr(msg.from_id, "user_id", None) == bot.id:
                reply_text = (msg.text or "").lower()
                if any(word in reply_text for word in WIN_KEYWORDS):
                    print(f"{COLORS['GREEN']}[✓] نجح! {code} → {bot_name}{COLORS['RESET']}")
                    save_success_code(code, bot_name, msg.text)
                    return True
                else:
                    print(f"{COLORS['RED']}[✗] فشل: {code} → {bot_name}{COLORS['RESET']}")
                    return False

        print(f"[?] لا رد: {code} → {bot_name}")
        return False

    except FloodWaitError as e:
        print(f"{COLORS['YELLOW']}⚠️ FloodWait: الانتظار {e.seconds} ثانية{COLORS['RESET']}")
        await asyncio.sleep(e.seconds)
        return False
    except Exception as e:
        print(f"{COLORS['RED']}[!] خطأ في الإرسال: {e}{COLORS['RESET']}")
        return False


async def random_activity():
    """نشاط عشوائي للحساب (إبقاءه أونلاين)"""
    while True:
        await asyncio.sleep(random.randint(120, 300))
        try:
            await client(UpdateStatusRequest(offline=False))
        except Exception:
            pass


async def scan_old_messages():
    """فحص الرسائل القديمة (آخر ساعتين)"""
    global scan_last_2hours, last_message_id, sent_codes
    
    if not scan_last_2hours:
        return
    
    print("[*] جاري فحص آخر ساعتين من الرسائل القديمة...")
    
    check_time = datetime.now(timezone.utc) - timedelta(hours=2)
    
    for channel in CHANNELS:
        cid = channel['id']
        name = channel['name']
        try:
            async for msg in client.iter_messages(cid, limit=MAX_MESSAGES_PER_SCAN):
                if msg.date.replace(tzinfo=timezone.utc) < check_time:
                    continue
                
                if cid not in last_message_id or msg.id > last_message_id.get(cid, 0):
                    last_message_id[cid] = msg.id
                
                codes = extract_codes(msg.text or "")
                if codes:
                    print(f"[+] {len(codes)} كود من {name} (آخر ساعتين)")
                    for code in codes:
                        code_key = f"{cid}_{code}"
                        if code_key in sent_codes:
                            continue
                        sent_codes[code_key] = True
                        print(f"    → {code}")
                        await send_code(code, channel['bot'], channel['keywords'])
                        await asyncio.sleep(SEND_DELAY)
        except Exception as e:
            print(f"⚠️ خطأ في فحص {name}: {e}")
    
    print("[✓] انتهى فحص الرسائل القديمة")


# =========================
# حدث مراقبة القنوات
# =========================

async def channel_watcher(event):
    """التعامل مع الرسائل الجديدة في القنوات"""
    global startup_time, sent_codes, scan_last_2hours

    if scan_last_2hours:
        check_time = datetime.now(timezone.utc) - timedelta(hours=2)
    else:
        check_time = startup_time

    if event.message.date.replace(tzinfo=timezone.utc) < check_time:
        return

    cid = event.chat_id
    msg = event.message

    if cid not in last_message_id or msg.id > last_message_id.get(cid, 0):
        last_message_id[cid] = msg.id

    # البحث عن القناة في الإعدادات
    channel = None
    for ch in CHANNELS:
        if ch['id'] == cid:
            channel = ch
            break
    
    if not channel:
        return

    codes = extract_codes(msg.text or "")
    if not codes:
        return

    print(f"[+] {len(codes)} كود من {channel['name']}")

    for code in codes:
        code_key = f"{cid}_{code}"
        if code_key in sent_codes:
            continue

        sent_codes[code_key] = True
        print(f"    → {code}")
        await send_code(code, channel['bot'], channel['keywords'])
        await asyncio.sleep(SEND_DELAY)


# =========================
# أوامر التحكم
# =========================

async def handle_commands(event):
    """معالجة أوامر المالك"""
    if event.sender_id != OWNER_ID:
        return

    global startup_time, last_message_id, sent_codes, scan_last_2hours

    text = (event.raw_text or "").strip()

    if text == '.حالة':
        total = len(sent_codes)
        status_2h = "مفعل ✅" if scan_last_2hours else "غير مفعل ❌"
        await event.reply(
            f"✅ البوت يعمل\n"
            f"📡 قنوات: {len(CHANNELS)}\n"
            f"📝 أكواد مرسلة: {total}\n"
            f"📅 فحص آخر ساعتين: {status_2h}"
        )

    elif text == '.قائمة':
        msg = "📋 القنوات والبوتات:\n\n"
        for i, ch in enumerate(CHANNELS, 1):
            msg += f"{i}. 📢 {ch['name']}\n   🤖 {ch['bot']}\n   🔑 كلمات: {', '.join(ch['keywords'])}\n\n"
        await event.reply(msg)

    elif text == '.جديد':
        scan_last_2hours = False
        startup_time = datetime.now(timezone.utc)
        last_message_id.clear()
        sent_codes.clear()
        await event.reply("✅ تم الضبط - يقرأ من الآن فقط")

    elif text == '.قديم':
        scan_last_2hours = False
        startup_time = datetime(2024, 1, 1, tzinfo=timezone.utc)
        last_message_id.clear()
        sent_codes.clear()
        await event.reply("✅ تم الضبط - يقرأ جميع الأكواد (قديمة وجديدة)")

    elif text == '.تفعيل_ساعتين':
        scan_last_2hours = True
        startup_time = datetime.now(timezone.utc) - timedelta(hours=2)
        last_message_id.clear()
        sent_codes.clear()
        await event.reply("✅ يتم الآن فحص آخر ساعتين...")
        asyncio.create_task(scan_old_messages())

    elif text == '.الغاء_ساعتين':
        scan_last_2hours = False
        startup_time = datetime.now(timezone.utc)
        last_message_id.clear()
        sent_codes.clear()
        await event.reply("✅ تم إلغاء فحص آخر ساعتين - يقرأ من الآن فقط")

    elif text == '.السجل':
        if os.path.exists('success_codes.txt'):
            with open('success_codes.txt', 'r', encoding='utf-8') as f:
                lines = f.readlines()[-10:]
                if lines:
                    msg = "🏆 آخر 10 أكواد ناجحة:\n\n"
                    for line in lines:
                        msg += f"• {line[:80]}...\n"
                    await event.reply(msg)
                else:
                    await event.reply("لا توجد أكواد ناجحة")
        else:
            await event.reply("لا توجد أكواد ناجحة")

    elif text.startswith('.فحص_'):
        try:
            parts = text.split('_')
            if len(parts) == 3:
                limit = int(parts[1])
                channel_num = int(parts[2])
                if 1 <= channel_num <= len(CHANNELS):
                    channel = CHANNELS[channel_num - 1]
                    await event.reply(f"🔍 جاري فحص آخر {limit} رسالة في قناة {channel['name']}...")
                    try:
                        cid = channel['id']
                        count = 0
                        async for msg in client.iter_messages(cid, limit=limit):
                            codes = extract_codes(msg.text or "")
                            if codes:
                                for code in codes:
                                    code_key = f"{cid}_{code}"
                                    if code_key not in sent_codes:
                                        sent_codes[code_key] = True
                                        count += 1
                                        await send_code(code, channel['bot'], channel['keywords'])
                                        await asyncio.sleep(SEND_DELAY)
                        await event.reply(f"✅ تم فحص {limit} رسالة، تم العثور على {count} كود جديد.")
                    except Exception as e:
                        await event.reply(f"❌ خطأ: {e}")
                else:
                    await event.reply(f"❌ رقم القناة غير صحيح. المتاح: 1 إلى {len(CHANNELS)}")
            else:
                await event.reply("❌ الصيغة: `.فحص_عدد_رقم` مثال: `.فحص_100_1`")
        except Exception as e:
            await event.reply(f"❌ خطأ: {e}")

    elif text == '.اختبار1' and len(CHANNELS) >= 1:
        await test_channel(0, event)
    elif text == '.اختبار2' and len(CHANNELS) >= 2:
        await test_channel(1, event)
    elif text == '.اختبار3' and len(CHANNELS) >= 3:
        await test_channel(2, event)
    elif text == '.اختبار4' and len(CHANNELS) >= 4:
        await test_channel(3, event)

    elif text == '.اعادة':
        await event.reply("🔄 جاري إعادة التشغيل...")
        await asyncio.sleep(1)
        await client.disconnect()
        os._exit(0)


async def test_channel(index, event):
    channel = CHANNELS[index]
    await event.reply(f"🧪 اختبار: {channel['name']} → {channel['bot']}")
    try:
        async for msg in client.iter_messages(channel['id'], limit=1):
            codes = extract_codes(msg.text or "")
            if codes:
                code = codes[0]
                await event.reply(f"🔍 كود: `{code}`\n📤 جاري الإرسال...")
                result = await send_code(code, channel['bot'], channel['keywords'])
                if result:
                    await event.reply("✅ تم الإرسال بنجاح!")
                else:
                    await event.reply("⚠️ تم الإرسال لكن لم يتم التأكيد")
            else:
                await event.reply("❌ لا يوجد كود في آخر رسالة")
            break
    except Exception as e:
        await event.reply(f"❌ خطأ: {e}")