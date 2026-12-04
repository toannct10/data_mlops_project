"""Refuse Cross Analysis questions that are not about restaurants, sales or reviews."""

import re

from src.sales.question_scope import explicit_restaurants
from src.sales.semantic_plan import plain

REFUSAL = "Xin lỗi chúng tôi không thể trả lời câu hỏi này."

# Matched against text without diacritics, on whole words.
SUBJECTS = re.compile(
    r"\b(?:doanh thu|doanh so|kinh doanh|buon ban|ban chay|ban duoc|ban hang|lam an|thu ve|thu duoc|kiem duoc"
    r"|loi nhuan|thu nhap|tiem(?! nang| an| chung)|hot bac|e am|ghe mua|tien chay|tien ban"
    r"|don hang|don|huy|hoan tien|aov"
    r"|danh gia|nhan xet|binh luan|review|feedback|phan hoi|phan nan|than phien|che|khen|hai long"
    r"|rating|so sao|tich cuc|tieu cuc"
    r"|nha hang|mon an|do an|thuc an|thuc uong|do uong|cac mon|mon nao|thuc don"
    r"|dich vu|phuc vu|thai do|nhan vien|giao hang|chat luong"
    r"|gia ca|gia mon|gia ban|ve gia|gia re|dat tien"
    r"|revenue|sales|orders?|restaurants?|complain\w*|sentiment|cancel\w*)\b"
    # Words that are common outside the domain need their neighbours checked.
    r"|(?<!lien )\bquan\b(?! trong| tam| he| diem| su)"
    r"|(?<!dia )(?<!thoi )(?<!quan )\bdiem\b"
    r"|\bkhach\b(?! san)"
)
# Short follow-ups ("còn tháng 5 thì sao?") are only meaningful inside a conversation.
FOLLOW_UP = re.compile(
    r"\b(?:con|vay|the thi|thi sao|no|quan do|nha hang do|cung thang|cung ky|thang truoc|thang sau"
    r"|thang \d{1,2}|thang nao|nam 20\d\d|tang|giam|so voi|tai sao|vi sao)\b"
)


def in_scope(question, catalog, state=None):
    text = plain(question)
    if SUBJECTS.search(text) or explicit_restaurants(question, catalog):
        return True
    return bool(state and state.get("restaurant_scope") is not None and FOLLOW_UP.search(text))
