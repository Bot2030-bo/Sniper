#!/bin/bash

# بوت صيد الأكواد - تشغيل في الخلفية

cd ~/telegram-code-hunter

# إيقاف أي نسخة قديمة
pkill -f "python main.py"

# حذف الجلسات العالقة
rm -f *.session

# منع السكون العميق
termux-wake-lock

# تشغيل البوت
python main.py > bot.log 2>&1 &

echo "✅ بوت الصياد شغال في الخلفية"
echo "📝 لمشاهدة السجل: tail -f bot.log"