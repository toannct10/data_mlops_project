"""Counted answers about complaints, prices and improvements.

Retrieval returns a handful of reviews, which cannot show what customers complain
about *most*. These questions are answered by counting aspect-level predictions over
every eligible review in scope, with quotations as illustrations only.
"""

import re

from src.sales.semantic_plan import plain
from src.sales.vietnamese import number

ASPECTS = {
    "FOOD#QUALITY": "chất lượng món ăn",
    "FOOD#PRICES": "giá món ăn",
    "FOOD#STYLE&OPTIONS": "sự đa dạng món ăn",
    "DRINKS#QUALITY": "chất lượng đồ uống",
    "DRINKS#PRICES": "giá đồ uống",
    "DRINKS#STYLE&OPTIONS": "sự đa dạng đồ uống",
    "SERVICE#GENERAL": "dịch vụ",
    "RESTAURANT#GENERAL": "nhà hàng nói chung",
    "RESTAURANT#PRICES": "giá chung của quán",
    "RESTAURANT#MISCELLANEOUS": "vấn đề khác về quán",
    "AMBIENCE#GENERAL": "không gian",
    "LOCATION#GENERAL": "vị trí",
}
PRICE_ASPECTS = ["FOOD#PRICES", "DRINKS#PRICES", "RESTAURANT#PRICES"]
ADVICE = {
    "FOOD#QUALITY": "rà soát công thức, nguyên liệu và khâu giữ nhiệt khi giao; nếm kiểm tra theo ca",
    "DRINKS#QUALITY": "chuẩn hóa định lượng pha chế và kiểm tra đá tan, đóng gói khi giao",
    "SERVICE#GENERAL": "đo thời gian chờ theo khung giờ, bổ sung người giờ cao điểm và hướng dẫn xử lý khiếu nại",
    "FOOD#PRICES": "đối chiếu giá với khẩu phần, nêu rõ định lượng hoặc thử combo",
    "DRINKS#PRICES": "đối chiếu giá với dung tích, thử combo hoặc cỡ nhỏ",
}
# A review that only reports a cancelled order says nothing about the food itself.
CANCELLATION = re.compile(r"don (hang )?(da )?bi huy|huy don|bi huy truoc")
FOOD_WORDS = re.compile(
    r"\b(ngon|do an|thuc an|do uong|huong vi|mui vi|man|ngot|nhat|tuoi|nguoi|song|khet|oi thiu"
    r"|chat luong)\b"
)


def cancellation_only(text):
    q = plain(text or "")
    return bool(CANCELLATION.search(q)) and not FOOD_WORDS.search(q)


def focus_aspects(question):
    q = plain(question)
    if re.search(r"chat luong|mon an|do an|thuc an", q):
        return ["FOOD#QUALITY"]
    if re.search(r"dich vu|phuc vu|thai do|nhan vien", q):
        return ["SERVICE#GENERAL"]
    return []


def intent(question):
    q = plain(question)
    if re.search(r"bao nhieu|nhieu hon|nha hang nao|quan nao|thang nao", q):
        return None
    if re.search(r"gia ca|gia cao|gia ban|dat tien|dat qua|ve gia\b|\bche\b.{0,30}\bdat\b", q):
        return "price"
    if re.search(r"de xuat|cai thien|nen lam gi|giam phan nan|khac phuc", q):
        return "recommend"
    negative = r"phan nan|\bche\b|bi che|khong hai long"
    review = r"tieu cuc|review xau|danh gia xau"
    topic = r"noi ve|noi gi|chu yeu|dieu gi|ve gi|khia canh nao|van de"
    if re.search(negative, q) or (re.search(review, q) and re.search(topic, q)):
        return "complaint"
    return None


def _rows(conn, sql, params):
    cursor = conn.execute(sql, params)
    return [dict(zip([c.name for c in cursor.description], r, strict=True)) for r in cursor.fetchall()]


SCOPE = (
    " r.review_date >= %s::date AND r.review_date <= %s::date"
    " AND (%s::text[] IS NULL OR r.restaurant_id = ANY(%s::text[])) AND r.is_valid_sentiment"
)


def _params(ids, start, end):
    return [start, end, ids or None, ids or None]


def aspect_counts(conn, ids, start, end, sentiment="negative"):
    sql = (
        "SELECT a.aspect, COUNT(DISTINCT r.review_id) AS reviews FROM ai_cross.reviews r"
        " JOIN fact_review_aspect a USING (review_id) WHERE" + SCOPE
        + " AND LOWER(a.sentiment) = %s GROUP BY a.aspect ORDER BY reviews DESC, a.aspect"
    )
    return _rows(conn, sql, _params(ids, start, end) + [sentiment])


def adjusted_counts(conn, ids, start, end):
    """Counts per aspect without food/drink labels on cancellation-only reviews.

    Returns (adjusted rows in rank order, label counts by aspect, number of reviews removed).
    """
    sql = (
        "SELECT a.aspect, r.review_id, r.review_text FROM ai_cross.reviews r"
        " JOIN fact_review_aspect a USING (review_id) WHERE" + SCOPE
        + " AND LOWER(a.sentiment) = 'negative'"
    )
    labelled, kept, removed = {}, {}, set()
    for row in _rows(conn, sql, _params(ids, start, end)):
        aspect, review = row["aspect"], row["review_id"]
        labelled.setdefault(aspect, set()).add(review)
        if aspect.startswith(("FOOD", "DRINKS")) and cancellation_only(row["review_text"]):
            removed.add(review)
            continue
        kept.setdefault(aspect, set()).add(review)
    ranked = sorted(
        ({"aspect": a, "reviews": len(ids_), "labelled": len(labelled[a])} for a, ids_ in kept.items()),
        key=lambda r: (-r["reviews"], r["aspect"]),
    )
    return ranked, {a: len(v) for a, v in labelled.items()}, len(removed)


def negative_total(conn, ids, start, end):
    sql = (
        "SELECT COUNT(*) AS negative, (SELECT COUNT(*) FROM ai_cross.reviews r WHERE" + SCOPE
        + ") AS eligible FROM ai_cross.reviews r WHERE" + SCOPE
        + " AND r.overall_sentiment = 'NEGATIVE'"
    )
    return _rows(conn, sql, _params(ids, start, end) * 2)[0]


def quotes(conn, ids, start, end, aspects, limit=3):
    sql = (
        "SELECT DISTINCT r.review_id, r.restaurant_id, r.restaurant_name, r.review_date, r.review_text"
        " FROM ai_cross.reviews r JOIN fact_review_aspect a USING (review_id) WHERE" + SCOPE
        + " AND LOWER(a.sentiment) = 'negative' AND a.aspect = ANY(%s)"
        " ORDER BY r.review_date DESC, r.review_id LIMIT 200"
    )
    found, seen, excluded = [], set(), 0
    food = any(a.startswith(("FOOD", "DRINKS")) for a in aspects)
    for row in _rows(conn, sql, _params(ids, start, end) + [aspects]):
        if food and cancellation_only(row["review_text"]):
            excluded += 1
            continue
        key = plain(row["review_text"] or "")
        if key in seen or len(found) >= limit:
            continue
        seen.add(key)
        found.append({
            "review_id": row["review_id"], "restaurant_id": row["restaurant_id"],
            "restaurant_name": row["restaurant_name"], "date": str(row["review_date"]),
            "text": row["review_text"],
        })
    return found, excluded


def _quote_lines(evidence):
    lines = []
    for item in evidence:
        text = " ".join((item["text"] or "").split())
        text = text if len(text) <= 220 else text[:217] + "..."
        lines.append(f"- {item['restaurant_name']} ({item['date']}): “{text}” [{item['review_id']}]")
    return "\n".join(lines)


def answer(conn, question, *, ids, start, end, name):
    """Return (text, evidence, rows) or None when the question is not a complaint question."""
    kind = intent(question)
    if kind is None:
        return None
    scope = f"{name}, từ {start} đến {end}"
    total = negative_total(conn, ids, start, end)
    if kind == "price":
        sql = (
            "SELECT LOWER(a.sentiment) AS sentiment, COUNT(DISTINCT r.review_id) AS reviews"
            " FROM ai_cross.reviews r JOIN fact_review_aspect a USING (review_id) WHERE" + SCOPE
            + " AND a.aspect = ANY(%s) GROUP BY 1"
        )
        counts = {r["sentiment"]: r["reviews"] for r in _rows(conn, sql, _params(ids, start, end) + [PRICE_ASPECTS])}
        bad, good = counts.get("negative", 0), counts.get("positive", 0)
        mentioned = bad + good + counts.get("neutral", 0)
        if not mentioned:
            return (f"{scope}: không có đánh giá đủ điều kiện nào nhắc đến giá, nên chưa thể kết luận.", [], [counts])
        share = bad / mentioned * 100
        verdict = (
            "Không, phàn nàn về giá không phổ biến" if share < 25
            else "Có một tỷ lệ đáng kể phàn nàn về giá" if share < 50
            else "Có, phần lớn nhận xét về giá là phàn nàn"
        )
        evidence, _ = quotes(conn, ids, start, end, PRICE_ASPECTS, limit=2)
        text = (
            f"{verdict}. {scope}: trong các đánh giá nhắc đến giá, có {number(bad)} đánh giá chê, "
            f"{number(good)} đánh giá khen và {number(counts.get('neutral', 0))} đánh giá trung lập; "
            f"phần chê chiếm {number(share, 1)}% (một đánh giá có thể thuộc nhiều nhóm)."
        )
        if evidence:
            text += "\n\nVí dụ đánh giá chê giá (chỉ để minh họa):\n" + _quote_lines(evidence)
        return text, evidence, [{"price_" + k: v for k, v in counts.items()}]

    counts, labelled, removed = adjusted_counts(conn, ids, start, end)
    focus = focus_aspects(question)
    if not counts:
        if total["negative"]:
            return _negative_contents(conn, ids, start, end, scope, total, removed)
        return (f"{scope}: không có đánh giá tiêu cực đủ điều kiện nào.", [], [])
    chosen = focus or [r["aspect"] for r in counts if r["reviews"] == counts[0]["reviews"]]
    evidence, _ = quotes(conn, ids, start, end, chosen)
    ranked = ", ".join(
        f"{ASPECTS.get(r['aspect'], r['aspect'])}: {number(r['reviews'])}" for r in counts[:4]
    )
    top = " và ".join(ASPECTS.get(a, a) for a in chosen)
    if kind == "recommend":
        steps = "; ".join(dict.fromkeys(
            ADVICE.get(a, "đọc từng phản hồi, phân loại nguyên nhân và đo lại sau khi sửa") for a in chosen))
        text = (
            f"Đề xuất cải thiện {top}: {steps}. Sau đó theo dõi số đánh giá chê khía cạnh này theo tháng.\n\n"
            f"Cơ sở số liệu ({scope}): số đánh giá có khía cạnh bị chê — {ranked}."
        )
        if re.search(r"neu mot nha hang", plain(question)):
            text += " Đây là đề xuất có điều kiện; số liệu và trích dẫn chỉ minh họa từ nhà hàng đang chọn."
    else:
        leaders = [r for r in counts if r["reviews"] == counts[0]["reviews"]]
        verdict = "Khách hàng phàn nàn nhiều nhất về " + " và ".join(
            ASPECTS.get(r["aspect"], r["aspect"]) for r in leaders)
        text = (
            f"{verdict} ({number(counts[0]['reviews'])} đánh giá). {scope}: "
            f"{number(total['negative'])} đánh giá tiêu cực trên {number(total['eligible'])} đánh giá đủ điều kiện. "
            f"Số đánh giá có khía cạnh bị chê — {ranked} (một đánh giá có thể thuộc nhiều khía cạnh)."
        )
    if removed:
        changed = sorted(
            (a for a, n in labelled.items()
             if n != next((r["reviews"] for r in counts if r["aspect"] == a), 0)),
            key=lambda a: -labelled[a])
        detail = ", ".join(f"{ASPECTS.get(a, a)} {number(labelled[a])}" for a in changed)
        text += (
            f" Đã loại {number(removed)} đánh giá chỉ nói về việc hủy đơn nhưng bị mô hình gắn nhãn "
            f"món ăn/đồ uống (số theo nhãn gốc: {detail})."
        )
    if evidence:
        text += "\n\nTrích dẫn minh họa:\n" + _quote_lines(evidence)
    return text, evidence, counts


def _negative_contents(conn, ids, start, end, scope, total, removed):
    """No usable aspect remains: report what the negative reviews actually say."""
    sql = (
        "SELECT r.review_id, r.restaurant_id, r.restaurant_name, r.review_date, r.review_text"
        " FROM ai_cross.reviews r WHERE" + SCOPE + " AND r.overall_sentiment = 'NEGATIVE'"
        " ORDER BY r.review_date DESC, r.review_id LIMIT 200"
    )
    rows = _rows(conn, sql, _params(ids, start, end))
    groups = {}
    for row in rows:
        groups.setdefault(" ".join((row["review_text"] or "").split()), []).append(row)
    ranked = sorted(groups.items(), key=lambda item: -len(item[1]))[:3]
    evidence = [
        {"review_id": r[0]["review_id"], "restaurant_id": r[0]["restaurant_id"],
         "restaurant_name": r[0]["restaurant_name"], "date": str(r[0]["review_date"]), "text": text}
        for text, r in ranked
    ]
    cancelled = sum(cancellation_only(row["review_text"]) for row in rows)
    subject = ""
    if rows and cancelled == len(rows):
        subject = " Tất cả đều nói về việc đơn bị hủy, không nói về chất lượng món ăn hay dịch vụ."
    elif cancelled:
        subject = f" Trong đó {number(cancelled)} đánh giá nói về việc đơn bị hủy."
    lines = "\n".join(f"- {number(len(r))} đánh giá: “{text[:220]}” [{r[0]['review_id']}]" for text, r in ranked)
    text = (
        f"{scope}: có {number(total['negative'])} đánh giá tiêu cực trên "
        f"{number(total['eligible'])} đánh giá đủ điều kiện.{subject}\n\nNội dung:\n{lines}"
    )
    return text, evidence, [{"negative_reviews": total["negative"], "cancellation_only": removed}]


def causal_evidence(conn, question, *, ids, start, end):
    """Monthly complaint counts for a causal question, with off-topic reviews removed."""
    aspects = focus_aspects(question) or ["FOOD#QUALITY"]
    sql = (
        "SELECT DATE_TRUNC('month', r.review_date)::date AS period, r.review_id, r.review_text"
        " FROM ai_cross.reviews r JOIN fact_review_aspect a USING (review_id) WHERE" + SCOPE
        + " AND LOWER(a.sentiment) = 'negative' AND a.aspect = ANY(%s)"
    )
    months, excluded = {}, set()
    for row in _rows(conn, sql, _params(ids, start, end) + [aspects]):
        if aspects[0].startswith("FOOD") and cancellation_only(row["review_text"]):
            excluded.add(row["review_id"])
            continue
        months.setdefault(str(row["period"])[:7], set()).add(row["review_id"])
    evidence, _ = quotes(conn, ids, start, end, aspects)
    label = ASPECTS.get(aspects[0], aspects[0])
    first, last = str(start)[:7], str(end)[:7]
    text = (
        f"Số đánh giá chê {label}: tháng {first} là {len(months.get(first, ()))}, "
        f"tháng {last} là {len(months.get(last, ()))}."
    )
    if excluded:
        text += f" Đã loại {len(excluded)} đánh giá chỉ nói về việc hủy đơn dù bị gắn nhãn {label}."
    if evidence:
        text += "\n\nTrích dẫn minh họa:\n" + _quote_lines(evidence)
    else:
        text += " Không có trích dẫn nào thật sự nói về khía cạnh này, nên không có bằng chứng định tính."
    return text, evidence
