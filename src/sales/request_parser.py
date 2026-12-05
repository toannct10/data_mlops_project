"""Turn a Vietnamese analytics question into a structured request.

Every recognised phrase is removed from the text. A request is trusted without the
model only when nothing but filler words is left; otherwise the question contains
wording the rules do not understand and must not be answered from keywords alone.
"""

import re
from dataclasses import dataclass, field

from src.sales.periods import WORDS, Period, parse_periods, previous_of
from src.sales.semantic_plan import plain

ORDER_METRICS = (
    "delivered_revenue", "total_orders", "delivered_orders", "cancelled_orders",
    "refunded_orders", "pending_orders", "average_order_value", "cancellation_rate",
    "refund_rate", "cancelled_value", "refunded_value", "gross_value",
)
REVIEW_METRICS = (
    "review_count", "positive_reviews", "negative_reviews", "positive_rate",
    "negative_rate", "average_rating_10",
)
METRICS = ORDER_METRICS + REVIEW_METRICS
# Matched from a bare "don" or "danh gia"; the model may replace these.
WEAK = {"total_orders", "review_count"}
ADDITIVE = {
    "delivered_revenue", "total_orders", "delivered_orders", "cancelled_orders", "refunded_orders",
    "pending_orders", "cancelled_value", "refunded_value", "gross_value", "review_count",
    "positive_reviews", "negative_reviews",
}
GROUPS = ("none", "restaurant", "month", "quarter", "day")

RATE = r"(?:ty le|ti le|phan tram|%)"
ORDER = r"don(?: hang)?"
REVIEW = r"(?:danh gia|review|nhan xet|phan hoi|binh luan)"
BAD = r"(?:tieu cuc|xau|te|kem|khong tot)"
GOOD = r"(?:tich cuc|tot)"
CANCEL = rf"(?:(?:cac )?{ORDER} )?(?:da )?(?:bi )?huy(?: bo)?(?: {ORDER})?"
REFUND = rf"(?:(?:cac )?{ORDER} )?(?:da )?(?:bi |duoc )?hoan(?: tien| tra)?(?: {ORDER})?"

# Order matters: longer and more specific phrases first.
LEXICON = [
    ("cancellation_rate", rf"{RATE} {CANCEL}"),
    ("refund_rate", rf"{RATE} {REFUND}"),
    ("positive_rate", rf"{RATE} (?:{REVIEW} )?(?:tich cuc|khen)|{RATE} {REVIEW} tot"),
    ("negative_rate", rf"{RATE} (?:{REVIEW} )?(?:tieu cuc|che|phan nan|khong hai long)|{RATE} {REVIEW} {BAD}"),
    ("cancelled_value",
     rf"(?:gia tri|so tien|tong tien|tien)(?: cua)? {CANCEL}"
     rf"|{CANCEL} (?:da )?(?:lam |khien )?(?:mat|that thoat)(?: di)?(?: bao nhieu| may)?(?: tien)?"
     rf"|(?:mat|that thoat)(?: bao nhieu)?(?: tien)? (?:vi|do|boi|tu) {CANCEL}"),
    ("refunded_value", rf"(?:gia tri|so tien|tong tien|tien)(?: cua)? {REFUND}"),
    ("gross_value", rf"(?:tong )?gia tri (?:danh nghia|(?:cua )?(?:tat ca|moi) (?:cac )?{ORDER})"),
    ("average_order_value",
     rf"gia tri trung binh(?: cua)?(?: moi| mot| tren)?(?: {ORDER})?(?: giao thanh cong)?"
     rf"|(?:doanh thu|doanh so) trung binh(?: tren| cua)?(?: moi| mot| 1)? {ORDER}"
     rf"|trung binh (?:moi|mot) {ORDER}(?: gia tri| bao nhieu tien| la bao nhieu tien)?"
     rf"|gia tri {ORDER} trung binh|{ORDER} trung binh(?: bao nhieu tien| gia tri)?|\baov\b"
     rf"|(?:moi|mot) {ORDER} (?:trung binh )?(?:bao nhieu tien|gia bao nhieu)"),
    ("delivered_revenue",
     r"doanh thu|doanh so|thu ve|thu duoc|kiem duoc|ban duoc(?: bao nhieu)? tien|tien ban(?: hang| duoc)?|\brevenue\b|\bsales\b"),
    ("cancelled_orders",
     rf"(?:so |luong )?{ORDER} (?:da )?(?:bi )?(?:huy(?: bo)?|bom)|(?:bi )?huy(?: mat)?(?: bao nhieu| may)? {ORDER}"
     rf"|(?:bi )?huy {ORDER}|(?:so )?(?:luot )?(?:bi )?\bhuy\b|\bcancell?ed\b"),
    ("refunded_orders",
     rf"(?:so |luong )?{ORDER} (?:da )?(?:bi |duoc |phai )?hoan(?: tien| tra)?|(?:bi )?hoan(?: tien| tra)(?: bao nhieu)?(?: {ORDER})?"),
    ("pending_orders", rf"(?:so )?{ORDER} (?:dang |con )?(?:cho(?: xu ly| giao)?|pending|chua giao|dang xu ly)"),
    ("delivered_orders",
     rf"(?:so |luong )?{ORDER} (?:da )?(?:duoc )?(?:giao(?: hang)?(?: thanh cong| xong)?|hoan thanh|thanh cong)"
     rf"|(?:da )?(?:giao(?: hang)? thanh cong|hoan thanh)|giao duoc(?: bao nhieu| may)? {ORDER}|\bdelivered\b"),
    ("negative_reviews",
     rf"khong hai long|(?:so |luot )?{REVIEW} {BAD}|(?:so |luot )?{REVIEW} che|\btieu cuc\b|(?:bi )?che(?: bai)?\b|phan nan|than phien"),
    ("positive_reviews",
     rf"(?:so |luot )?{REVIEW} {GOOD}|loi khen|(?:duoc )?\bkhen(?: ngoi)?\b|\btich cuc\b|hai long"),
    ("average_rating_10",
     rf"(?:diem )?{REVIEW} trung binh|diem trung binh(?: {REVIEW})?|(?:diem )?\brating\b(?: trung binh)?|diem {REVIEW}|so sao(?: trung binh)?|diem so|\bdiem\b|(?:bao nhieu|may) sao"),
    ("review_count", rf"(?:so |tong so |luot )?(?:luot )?{REVIEW}|\bfeedback\b"),
    ("total_orders", rf"(?:tong )?(?:so |luong )?{ORDER}(?: dat)?|\borders?\b|(?:so )?luot (?:mua|dat)(?: hang)?"),
]

# Wording that asks for something these figures cannot express.
UNSUPPORTED = [
    (r"loi nhuan|lai lo|\blai rong\b|chi phi|tien von", "dữ liệu không có chi phí nên không tính được lợi nhuận"),
    (r"du bao|du doan|sap toi|thang toi|tuan toi|nam sau|ngay mai", "hệ thống chỉ phân tích dữ liệu đã có, không dự báo"),
    (r"khach (?:hang )?nao|ai (?:la nguoi )?(?:dat|mua)|khach quen|khach moi", "chưa có thống kê theo từng khách hàng"),
    (r"khuyen mai|voucher|ma giam gia", "dữ liệu không có thông tin khuyến mãi"),
    (r"shipper|tai xe|thanh toan|momo|tien mat", "dữ liệu không có thông tin giao nhận hay thanh toán"),
    (r"mon nao|mon (?:an )?(?:gi )?ban chay|ban chay nhat|best seller|san pham nao", "chưa có thống kê theo từng món"),
    (r"gio nao|khung gio|buoi (?:sang|trua|chieu|toi)", "chưa có thống kê theo giờ"),
    (r"thanh pho|khu vuc|quan huyen|\bphuong\b|tinh nao", "chưa lọc được theo khu vực"),
]
# Questions about the content of reviews or about causes belong to the retrieval and complaint paths.
QUALITATIVE = re.compile(
    r"noi gi|noi ve|nhan xet gi|binh luan gi|phan nan (?:ve )?(?:dieu )?gi|che (?:dieu )?gi|khen (?:dieu )?gi|ve (?:dieu )?gi\b"
    r"|khia canh|van de gi|vi sao|tai sao|nguyen nhan|de xuat|cai thien|nen lam|khac phuc|trich dan|vi du"
    r"|chat luong|mon an|do an|thuc an|do uong|dich vu|phuc vu|thai do|nhan vien|giao hang cham|gia ca|ve gia\b|dat qua|dat tien"
    r"|chu yeu|tuong quan|moi quan he|anh huong|xu huong|giong nhau"
)
# "Trung binh" about a single order or a score is a figure of its own, not a total divided by time.
PER_ORDER = re.compile(
    r"\bgia tri\b.*\btrung binh\b|\btrung binh\b.*\bgia tri\b|\baov\b"
    r"|\btrung binh (?:tren |cua )?(?:moi |mot |1 )?don\b|\b(?:moi|mot|1|tren) don(?: hang)?\b.*\btrung binh\b"
    r"|\bdon(?: hang)? trung binh (?:bao nhieu tien|gia)"
)
SCORE = re.compile(r"\bdiem\b|\brating\b|\bsao\b|\bty le\b|\bti le\b|(?<!so )(?<!luong )(?<!luot )\bdanh gia trung binh\b")
UNITS = {"ngay": "day", "thang": "month", "quy": "quarter", "nha hang": "restaurant", "quan": "restaurant"}
UNIT = r"(ngay|thang|quy|nha hang|quan)\b(?!\s*(?:\d|nay\b|truoc\b|do\b|ay\b|nao\b|qua\b|gan\b))"
PER_UNIT = (
    rf"(?<!theo )\b(?:moi|mot|1|(?<!nha )hang) {UNIT}",
    rf"\btrung binh (?:theo |tren |cua )?(?:cac |nhung )?(?:moi |mot |1 |tung |hang )?{UNIT}",
)
LATEST = re.compile(r"moi nhat|gan nhat|gan day nhat|vua dat|latest|most recent")

FILLER = set(
    "a ai anh bao ban bang biet bieu bo ca cac can cho chi co con cong cua cung da dang dat danh den do doi dong "
    "duoc dung em gi gian gio giup ha hang hay he hien hoi khi khoang ky la lai liet ke long luc luong ma may minh moi mot "
    "muon nao nhan nay nha nhe nhi nhu nhung o oi quan ra roi sach sao so tai tat the theo thi thoi thong tien tinh to toan toi "
    "tong tu tung va vao vay ve vi voi vui xem xep xin thay nhieu it cao thap lon nho top thang ngay quy nam trong".split()
)


@dataclass
class Request:
    metrics: list = field(default_factory=list)
    restaurant_ids: list = field(default_factory=list)
    periods: list = field(default_factory=list)
    group: str = "none"
    order: str = "none"  # none | highest | lowest
    limit: int | None = None
    calculation: str = "value"  # value | share | compare
    threshold: tuple | None = None  # (count metric, ">=" or ">", number)
    whole_system: bool = False
    follow_up: bool = False
    explicit_restaurants: bool = False
    assumed_year: int | None = None
    default_period: bool = False
    average: tuple = ()  # units the totals are divided by: day, month, quarter, restaurant
    wants_average: bool = False  # "trung binh" asked without naming the unit


@dataclass
class Parsed:
    request: Request
    unknown: list
    unsupported: str | None = None
    qualitative: bool = False
    latest: bool = False

    @property
    def confident(self):
        return bool(
            self.request.metrics and not self.unknown and not self.unsupported
            and not self.qualitative and not self.latest and not problem(self.request)
        )


def problem(request):
    """Why a request cannot be executed as it stands, or None."""
    if not request.metrics:
        return "chưa rõ bạn muốn xem chỉ số nào"
    if request.average:
        if any(m not in ADDITIVE for m in request.metrics):
            return "chỉ tính được trung bình theo thời gian hoặc nhà hàng cho số lượng và doanh thu"
        finer = {"month": ("day",), "quarter": ("day", "month"), "restaurant_month": ("day",), "day": ()}
        times = [u for u in request.average if u != "restaurant"]
        if request.group in finer and any(u not in finer[request.group] for u in times):
            return "đơn vị tính trung bình phải nhỏ hơn đơn vị đang liệt kê"
        if "restaurant" in request.average and request.group in ("restaurant", "restaurant_month"):
            return "chưa rõ bạn muốn xem từng nhà hàng hay trung bình của các nhà hàng"
    if request.calculation == "compare" and len(request.periods) < 2 and len(request.restaurant_ids) < 2:
        return "chưa rõ hai mốc thời gian hoặc hai nhà hàng cần so sánh"
    if request.order != "none" and request.group == "none":
        return "chưa rõ bạn muốn xếp hạng theo nhà hàng, tháng hay ngày"
    if request.calculation == "share" and request.metrics[0] not in ADDITIVE:
        return "chỉ tính được tỷ trọng cho số lượng hoặc doanh thu"
    if request.calculation == "share" and request.group == "none" and not request.restaurant_ids:
        return "chưa rõ cần tính tỷ trọng của nhà hàng hay nhóm nào"
    return None


def _blank(text, match):
    return text[: match.start()] + " " * (match.end() - match.start()) + text[match.end():]


def _consume(text, pattern):
    matched = False
    while match := re.search(pattern, text):
        if match.end() == match.start():
            break
        text, matched = _blank(text, match), True
    return text, matched


def _average(text):
    """Take "trung binh moi thang" out of the text; return (text, units, asked)."""
    if not re.search(r"\btrung binh\b", text) or PER_ORDER.search(text) or SCORE.search(text):
        return text, (), False
    units = []
    for pattern in PER_UNIT:
        while match := re.search(pattern, text):
            units.append(UNITS[match.group(1)])
            text = _blank(text, match)
    text, _ = _consume(text, r"\btrung binh\b")
    return text, tuple(dict.fromkeys(units)), True


def default_unit(request):
    """The unit meant by a bare "trung binh": months over a long range, days inside a month."""
    if request.group == "restaurant":
        return "month"
    longest = max((p.end - p.start).days + 1 for p in request.periods)
    return "month" if longest > 31 and request.group == "none" else "day"


def _restaurants(question, text, catalog):
    if re.search(r"quận\s*\d", question.casefold()):
        return None, text, "chưa lọc được theo quận, huyện"
    known = {str(r["restaurant_id"]) for r in catalog}
    ids = []
    for row in catalog:
        rid, full = str(row["restaurant_id"]), plain(row["restaurant_name"] or "")
        aliases = {full} if len(full.split()) > 1 else set()
        if row.get("is_live_demo"):
            prefix = full.split(" - ")[0]
            aliases.update({prefix, prefix.replace("ga ran ", "")})
            if prefix and len(prefix.split()[0]) >= 5:
                aliases.add(prefix.split()[0])
        for alias in sorted((a for a in aliases if a), key=len, reverse=True):
            text, hit = _consume(text, r"(?<!\w)" + re.escape(alias) + r"(?!\w)")
            if hit:
                ids.append(rid)
    prefix = r"\b(?:nha hang|quan|id|ma(?: so)?|restaurant)\s*(?:so\s*|ma\s*|id\s*)?(\d+)\b(?!\s*(?:/|don\b|danh gia|review|thang|ngay))"
    while match := re.search(prefix, text):
        if match.group(1) not in known:
            raise ValueError("Không tìm thấy nhà hàng có mã " + match.group(1) + ".")
        ids.append(match.group(1))
        text = _blank(text, match)
        # "nha hang 145 va 2642"
        while more := re.match(r"\s*(?:,|va|voi|so voi)\s*(\d+)\b", text[match.end():]):
            if more.group(1) not in known:
                break
            ids.append(more.group(1))
            start = match.end() + more.start(1)
            text = text[:start] + " " * len(more.group(1)) + text[start + len(more.group(1)):]
    return list(dict.fromkeys(ids)), text, None


def _metrics(text):
    """Return (metric -> position, remaining text)."""
    found = {}
    # "doanh thu tu cac don giao thanh cong" describes revenue; it does not ask for an order count.
    patterns = dict(LEXICON)
    if re.search(patterns["average_order_value"], text) or re.search(patterns["delivered_revenue"], text):
        text, _ = _consume(text, rf"\b(?:tu|cua|cho|tren) (?:cac |nhung )?{ORDER} (?:da )?(?:duoc )?(?:giao(?: hang)? thanh cong|hoan thanh|da giao)")
    for name, body in LEXICON:
        pattern = "(?<![a-z0-9])(?:" + body + ")(?![a-z0-9])"
        if name == "total_orders" and found.keys() & {m for m in ORDER_METRICS if m != "delivered_revenue"}:
            if not re.search(rf"\btong (?:so )?{ORDER}", text):
                continue
        while match := re.search(pattern, text):
            found.setdefault(name, match.start())
            text = _blank(text, match)
    if "review_count" in found and found.keys() & (set(REVIEW_METRICS) - {"review_count"}):
        del found["review_count"]
    return found, text


def settle_average(request):
    """Decide what a "trung binh" request divides by, once the metrics are known."""
    if not request.wants_average or not request.metrics:
        return request
    if any(m not in ADDITIVE for m in request.metrics):
        # A ratio or a score cannot be divided by time; naming a unit then means listing by it.
        unit = next((u for u in request.average if u != "restaurant"), None)
        if unit and request.group == "none":
            request.group = unit
        request.average = ()
    elif not request.average:
        request.average = (default_unit(request),)
    return request


def parse(question, catalog, *, selected_id=None, start=None, end=None, today, state=None):
    from datetime import date

    state = state or {}
    text = plain(question)
    text = re.sub(r"[?!.\"“”'():;]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\btiem\b(?! nang| an)", "quan", text)
    text = re.sub(r"\b(?:trunh|trun|trug|trugn|tring|trung) (?:binh|bin|bnh)\b|\bbinh quan\b|\btb\b", "trung binh", text)
    request = Request()
    request.follow_up = bool(
        re.match(r"(?:the )?con\b|vay\b|the thi\b|and\b", text)
        or re.search(r"\b(?:quan|nha hang) (?:do|ay)\b|\b(?:thang|quy|nam|ky) (?:do|ay)\b|\bcung (?:thang|ky|quan)\b", text)
    )
    latest = bool(LATEST.search(text))
    qualitative = bool(QUALITATIVE.search(text))
    unsupported = next((reason for pattern, reason in UNSUPPORTED if re.search(pattern, text)), None)

    ids, text, district = _restaurants(question, text, catalog)
    unsupported = district or unsupported
    ids = ids or []
    text, whole = _consume(
        text, r"\b(?:tren )?(?:toan (?:bo )?(?:he thong|nen tang)|ca he thong|he thong|(?:tat ca|toan bo) (?:cac )?(?:quan|nha hang))\b")
    text, demo = _consume(text, r"\b(?:ca |trong )(?:3|ba) (?:quan|nha hang)(?: demo)?\b|\b(?:3|ba) (?:quan|nha hang) demo\b")
    text, this_one = _consume(text, r"\b(?:quan|nha hang) (?:nay|minh|cua (?:toi|minh|chung toi))\b")
    text, that_one = _consume(text, r"\b(?:quan|nha hang) (?:do|ay)\b")
    text, _ = _consume(text, r"\b(?:cung )?(?:thang|quy|nam|ky) (?:do|ay)\b|\bcung ky\b(?! nam)")
    request.explicit_restaurants = bool(ids or demo)
    if demo:
        ids = ids or [str(r["restaurant_id"]) for r in catalog if r.get("is_live_demo")]

    text, units, averaging = _average(text)
    request.average, request.wants_average = units, averaging

    default_year = None
    if start and end and str(start)[:4] == str(end)[:4]:
        default_year = int(str(start)[:4])
    # Thresholds are read before dates so that their numbers are not taken for months.
    unit = rf"(?:{ORDER}|danh gia|review)"
    threshold = re.search(
        rf"\b(?:co )?(tu|it nhat|toi thieu|tren|hon|nhieu hon)\s*(\d+)\s*({unit})(?: tro len)?\b"
        rf"|\b(?:co )?()(\d+)\s*({unit}) tro len\b", text)
    if threshold:
        word, number, kind = threshold.group(1, 2, 3) if threshold.group(2) else threshold.group(4, 5, 6)
        request.threshold = (
            "total_orders" if kind.startswith("don") else "review_count",
            ">" if word in ("tren", "hon", "nhieu hon") else ">=", int(number))
        text = _blank(text, threshold)
    nouns = {"quan": "restaurant", "nha hang": "restaurant", "thang": "month", "ngay": "day", "quy": "quarter"}
    counts = r"(\d{1,2}|hai|ba|bon|sau|bay|tam|chin|muoi)"
    group = None
    top = re.search(rf"\btop\s*{counts}\b(?:\s+(quan|nha hang|thang|ngay|quy))?", text)
    if not top:
        top = re.search(rf"(?<!thang )(?<!ngay )(?<!quy )\b{counts}\s+(quan|nha hang|thang|ngay|quy)\b(?!\s*(?:\d|qua\b|gan|vua|tro|dau|cuoi))", text)
    if top:
        request.limit = WORDS.get(top.group(1)) or int(top.group(1))
        group = nouns.get(top.group(2)) if top.group(2) else None
        text = _blank(text, top)
        if top.group(0).startswith("top"):
            request.order = "highest"
    elif re.search(r"\btop\b", text):
        request.order = "highest"
        text, _ = _consume(text, r"\btop\b")

    times = parse_periods(text, today=today, default_year=default_year)
    text, request.periods, request.assumed_year = times.rest, times.periods, times.assumed_year

    text, comparing = _consume(
        text, r"\bso sanh\b|\bso voi\b|\bso\b(?= .*\bvoi\b)|\btang hay giam\b|\btang giam\b|\bchenh lech\b|\bchenh\b|\bthay doi\b|\bkhac (?:nhau|biet)\b|\bhon kem\b")
    positions, text = _metrics(text)

    for pattern, name in (
        (r"\b(?:nha hang|quan) nao\b|\b(?:theo|moi|tung|cac|nhung) (?:nha hang|quan)\b", "restaurant"),
        (r"\bthang nao\b|\b(?:theo|tung|cac|nhung) thang\b|\bhang thang\b|\bmoi thang\b", "month"),
        (r"\bquy nao\b|\b(?:theo|tung|cac|moi) quy\b", "quarter"),
        (r"\bngay nao\b|\b(?:theo|tung|cac|nhung|moi) ngay\b|\bhang ngay\b", "day"),
    ):
        text, hit = _consume(text, pattern)
        if hit:
            group = group or name
    nhat = re.search(r"\bnhat\b", text)
    ranking_at = nhat.start() if nhat else None
    if re.search(r"\b(?:it|thap|nho|kem|te|yeu|vang|bet)\b.*\bnhat\b|\bdung cuoi\b|\bcuoi bang\b", text):
        request.order = "lowest"
        text, _ = _consume(text, r"\bnhat\b|\bdung cuoi\b|\bcuoi bang\b|\b(?:kem|te|yeu|vang|bet)\b")
    elif re.search(r"\b(?:nhieu|cao|lon|tot|dong|manh|khung)\b.*\bnhat\b|\b(?:dung|dan) dau\b|\bvo dich\b", text):
        request.order = "highest"
        text, _ = _consume(text, r"\bnhat\b|\b(?:dung|dan) dau\b|\bvo dich\b|\b(?:tot|dong(?! gop)|manh|khung)\b")
    if not group and (request.order != "none" or request.limit) and not ids:
        if re.search(r"\b(?:nha hang|quan)\b", text):
            group = "restaurant"
        elif re.search(r"\bthang\b", text):
            group = "month"
        elif re.search(r"\bngay\b", text):
            group = "day"
    if group and request.limit and request.order == "none":
        request.order = "highest"

    # The ranked figure is the one next to the superlative; the others are shown beside it.
    ordered = sorted(positions, key=positions.get)
    if request.order != "none" and ranking_at is not None and len(ordered) > 1:
        before = [m for m in ordered if positions[m] < ranking_at]
        primary = before[-1] if before else ordered[0]
        ordered = [primary] + [m for m in ordered if m != primary]
    request.metrics = ordered

    text, shared = _consume(
        text, r"\bchiem(?: bao nhieu| may)?(?: phan tram| ty trong| %)?|\bdong gop(?: bao nhieu| may)?(?: phan tram| %)?"
        r"|\bty trong\b|(?:bao nhieu |may )?(?:phan tram|%)")
    if shared:
        request.calculation = "share"
    elif comparing or times.previous:
        request.calculation = "compare"
        text, _ = _consume(text, r"\btang(?: truong)?\b|\bgiam\b|\bhon\b|\bso\b|\bben nao\b|\bkem\b")
    if times.previous:
        base = request.periods[-1] if request.periods else None
        if base is None:
            first = today.replace(day=1)
            base = Period(first, today)
        request.periods = [previous_of(base, times.previous), base]

    group = group or "none"
    if group == "none" and request.calculation == "compare" and len(ids) > 1 and len(request.periods) < 2:
        group = "restaurant"
    if group == "none" and len(ids) > 1:
        group = "restaurant"
    if group == "none" and len(request.periods) > 1 and request.calculation == "value":
        # Several months named: add them up only when asked to, otherwise set them side by side.
        if not re.search(r"\btong(?: cong)?\b|\bgop\b", plain(question)):
            request.calculation = "compare"
    request.group = group

    # Follow-up questions inherit whatever they do not restate.
    previous_metrics = [m for m in state.get("previous_metrics", []) if m in METRICS]
    # "Con thang 6?" after a ranking of restaurants ranks them again; "quan do" means the winner.
    saved = str(state.get("previous_intent", "")).split(":")
    reranking = (
        request.follow_up and not that_one and state.get("analytics_dimension") == "restaurant"
        and saved[0] == "structured" and len(saved) >= 4 and saved[1] != "none"
    )
    if request.follow_up:
        if not request.metrics and previous_metrics:
            request.metrics = previous_metrics
            if saved[0] == "structured" and len(saved) >= 4:
                request.order = saved[1] if request.order == "none" else request.order
                request.calculation = saved[2] if request.calculation == "value" else request.calculation
                request.limit = request.limit or (int(saved[3]) if saved[3].isdigit() else None)
                if request.group == "none":
                    request.group = state.get("analytics_dimension") or "none"
        if not request.periods and len(state.get("period_scope", [])) == 2:
            a, b = (date.fromisoformat(str(v)) for v in state["period_scope"])
            request.periods = [Period(a, b)]

    known = {str(r["restaurant_id"]) for r in catalog}
    request.whole_system = whole
    if not ids and not whole and not (reranking and request.group == "restaurant"):
        if (that_one or request.follow_up) and state.get("restaurant_scope") is not None:
            ids = [str(r) for r in state["restaurant_scope"] if str(r) in known]
        elif selected_id and (this_one or request.group != "restaurant"):
            ids = [str(selected_id)]
    request.restaurant_ids = ids
    if not request.periods:
        first = date.fromisoformat(str(start)) if start else date(today.year, 1, 1)
        last = date.fromisoformat(str(end)) if end else today
        if first > last:
            raise ValueError("Khoảng ngày không hợp lệ.")
        request.periods, request.default_period = [Period(first, last)], True
    if request.calculation == "compare" and len(request.periods) > 1:
        request.periods = sorted(request.periods, key=lambda p: p.start)
    if request.follow_up and not request.wants_average and len(saved) == 5 and saved[4] and not positions:
        request.average, request.wants_average = tuple(saved[4].split("+")), True
    settle_average(request)

    text = re.sub(r"\b(?:co |phai |dung )?khong\s*$|\bhay khong\b|\bco\b(.*?)\bkhong\b", r"\1", text.strip())
    unknown = [t for t in re.findall(r"[a-z0-9%]+", text) if t not in FILLER]
    return Parsed(request, unknown, unsupported, qualitative, latest)
