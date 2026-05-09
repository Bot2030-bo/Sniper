import re

def extract_codes(text: str):
    """استخراج الأكواد من النص - طريقة قوية للتعرف على الأكواد حتى داخل النص العربي"""
    if not text:
        return []

    codes = []
    
    # إزالة علامات الترقيم والاقتباس
    cleaned_text = re.sub(r'[`\'"*_~]', '', text)
    
    # الأنماط المختلفة للأكواد
    patterns = [
        # نمط HEX: 16-32 حرف (أرقام وحروف a-f فقط)
        r'[a-f0-9]{16,32}',
        
        # نمط الأكواد التي تحتوي على _ (مثل 3_A8auO4L)
        r'[A-Za-z0-9_]{8,15}',
        
        # نمط الأكواد العادية (حروف وأرقام)
        r'[A-Za-z0-9]{8,20}',
        
        # نمط عام لأي سلسلة بدون مسافات بطول 8-32
        r'\S{8,32}'
    ]
    
    # البحث في النص كاملاً
    for pattern in patterns:
        matches = re.findall(pattern, cleaned_text)
        for match in matches:
            # استبعاد الأرقام فقط (قيم الجوائز)
            if match.isdigit():
                continue
            
            # استبعاد النص العربي
            if re.search(r'[\u0600-\u06FF]', match):
                continue
            
            # استبعاد الكلمات الطويلة جداً
            if len(match) > 32:
                continue
            
            # استبعاد الكلمات القصيرة جداً
            if len(match) < 6:
                continue
            
            # إضافة الكود
            if match not in codes:
                codes.append(match)
    
    # إذا لم يتم العثور على أكواد، ابحث عن أي شيء بعد نقطتين
    if not codes:
        colon_pattern = r'[:：]\s*([A-Za-z0-9_]{6,32})'
        matches = re.findall(colon_pattern, cleaned_text)
        for match in matches:
            if match.isdigit():
                continue
            if not re.search(r'[\u0600-\u06FF]', match):
                if match not in codes and len(match) >= 6:
                    codes.append(match)
    
    return codes


def format_time():
    """إرجاع الوقت الحالي بشكل منسق"""
    from datetime import datetime
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def save_success_code(code, bot_name, response):
    """حفظ الكود الناجح في ملف"""
    from datetime import datetime
    with open('success_codes.txt', 'a', encoding='utf-8') as f:
        f.write(f"{datetime.now()} | {code} | {bot_name} | {response[:100]}\n")