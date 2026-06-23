import re

def clean_text(text):
    if not text:
        return ""
    text = str(text).strip()
    
    text = re.sub(r"[a-zA-Z]+(?:\s*:\s*)?", "", text)
    # إزالة الرموز والحروف الخاصة
    text = re.sub(r"\bن\s*\.?\s*م\b", "", text)
    text = re.sub(r"[^\w\s]", " ", text)

    
    # مسافة واحدة بين الكلمات
    text = re.sub(r"\s+", " ", text).strip()
    return text