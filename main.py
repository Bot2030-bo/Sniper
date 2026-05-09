#!/usr/bin/env python3

import asyncio
import logging
from datetime import datetime, timezone

from telethon import TelegramClient, events
from telethon.tl.functions.channels import JoinChannelRequest

from config import *
from bot_handler import client, random_activity, channel_watcher, handle_commands, send_code


# =========================
# إعداد اللوج
# =========================

logging.basicConfig(
    format='[%(levelname)s %(asctime)s] %(message)s',
    level=logging.INFO
)
log = logging.getLogger("hunter")


# =========================
# تسجيل الأحداث
# =========================

# تسجيل حدث مراقبة القنوات
@client.on(events.NewMessage(chats=[ch['id'] for ch in CHANNELS]))
async def watcher(event):
    await channel_watcher(event)


# تسجيل حدث الأوامر
@client.on(events.NewMessage)
async def commands(event):
    await handle_commands(event)


# =========================
# الدالة الرئيسية
# =========================

async def main():
    print(f"{COLORS['BLUE']}[*] جاري تشغيل بوت الصياد...{COLORS['RESET']}")
    
    await client.start(phone=PHONE_NUMBER)
    me = await client.get_me()
    
    print(f"{COLORS['GREEN']}[✓] تم الدخول كـ: {me.first_name}{COLORS['RESET']}")
    print(f"{COLORS['GREEN']}[✓] عدد القنوات: {len(CHANNELS)}{COLORS['RESET']}")

    # الانضمام للقنوات
    for ch in CHANNELS:
        try:
            await client(JoinChannelRequest(ch['id']))
            print(f"    ✓ انضم إلى {ch['name']}")
        except Exception as e:
            print(f"    ⚠️ {ch['name']}: {str(e)[:80]}")

    # إرسال إشعار للمالك
    await client.send_message(
        OWNER_ID,
        f"✅ بوت الصياد شغال!\n"
        f"📡 يراقب {len(CHANNELS)} قناة\n"
        f"⚡ سرعة الإرسال: {SEND_DELAY} ثانية\n"
        f"\nالأوامر:\n"
        f".حالة - .قائمة - .جديد - .قديم\n"
        f".تفعيل_ساعتين - .الغاء_ساعتين\n"
        f".السجل - .فحص_عدد_رقم - .اختبار1-4 - .اعادة"
    )

    # تشغيل النشاط العشوائي
    asyncio.create_task(random_activity())

    print(f"\n{COLORS['GREEN']}[*] البوت جاهز! في انتظار الرسائل...{COLORS['RESET']}\n")
    
    await client.run_until_disconnected()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{COLORS['YELLOW']}[!] تم إيقاف البوت{COLORS['RESET']}")
    except Exception as e:
        print(f"\n{COLORS['RED']}[!] خطأ: {e}{COLORS['RESET']}")