"""Vietnamese time expressions to exact calendar dates. No model is involved.

Works on text without diacritics (see ``semantic_plan.plain``) and removes what it
understood, so the caller can see whether any time wording was left unexplained.
"""

import re
from dataclasses import dataclass
from datetime import date, timedelta

YEAR = r"(20\d{2})"
AFTER_MONTH = rf"(?:\s*/\s*{YEAR}|\s+(?:nam\s+)?{YEAR}(?!\d))?"
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
WORDS = {"mot": 1, "hai": 2, "ba": 3, "bon": 4, "nam": 5, "sau": 6, "bay": 7, "tam": 8, "chin": 9, "muoi": 10}


@dataclass(frozen=True)
class Period:
    start: date
    end: date  # inclusive

    def label(self):
        if self.start == self.end:
            return f"ngày {self.start:%d/%m/%Y}"
        if self.start.day == 1 and self.end == month_end(self.end.year, self.end.month):
            if (self.start.year, self.start.month) == (self.end.year, self.end.month):
                return f"tháng {self.start.month}/{self.start.year}"
            if self.start.year == self.end.year and (self.start.month, self.end.month) == (1, 12):
                return f"năm {self.start.year}"
        return f"từ {self.start:%d/%m/%Y} đến {self.end:%d/%m/%Y}"


@dataclass
class TimeResult:
    periods: list
    rest: str
    assumed_year: int | None = None
    # "month" | "quarter" | "year" | "week" | "yoy" when the question compares with an earlier period.
    previous: str | None = None


def month_end(year, month):
    return date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)


def month_period(year, month):
    if not 1 <= month <= 12:
        raise ValueError("Tháng không hợp lệ: tháng phải từ 1 đến 12.")
    return Period(date(year, month, 1), month_end(year, month))


def quarter_period(year, quarter):
    return Period(date(year, 3 * quarter - 2, 1), month_end(year, 3 * quarter))


def shift_months(year, month, delta):
    index = year * 12 + month - 1 + delta
    return index // 12, index % 12 + 1


def day_value(year, month, day):
    try:
        return date(year, month, day)
    except ValueError:
        raise ValueError(f"Ngày không hợp lệ: {day}/{month}/{year}.") from None


def previous_of(period, unit):
    """The period of the same kind immediately before (or one year before for ``yoy``)."""
    start, end = period.start, period.end
    if unit == "yoy":
        if start.day == 1 and end == month_end(end.year, end.month):
            return Period(date(start.year - 1, start.month, 1), month_end(end.year - 1, end.month))
        return Period(day_value(start.year - 1, start.month, min(start.day, 28)),
                      day_value(end.year - 1, end.month, min(end.day, 28)))
    if unit in ("month", "quarter", "year"):
        # The whole calendar month, quarter or year before, even while the current one is running.
        size = {"month": 1, "quarter": 3, "year": 12}[unit]
        months = max(size, (end.year - start.year) * 12 + end.month - start.month + 1)
        first = shift_months(start.year, start.month, -months)
        last = shift_months(start.year, start.month, -1)
        return Period(date(*first, 1), month_end(*last))
    if unit == "week" or (end - start).days < 27:
        length = (end - start).days + 1
        return Period(start - timedelta(days=length), end - timedelta(days=length))
    months = (end.year - start.year) * 12 + end.month - start.month + 1
    first = shift_months(start.year, start.month, -months)
    last = shift_months(start.year, start.month, -1)
    return Period(date(*first, 1), month_end(*last))


def parse_periods(text, *, today, default_year=None):
    """Return the periods named in ``text`` (already without diacritics), in the order written."""
    found = []  # (position, Period)
    assumed = []
    previous = None
    rest = text
    named_years = re.findall(r"(?<![\d/])(20\d{2})(?!\d)", text) + re.findall(r"/(20\d{2})\b", text)
    only_year = int(named_years[0]) if len(set(named_years)) == 1 else None

    def year_of(*values):
        for value in values:
            if value:
                return int(value)
        if only_year:
            return only_year
        year = default_year or today.year
        assumed.append(year)
        return year

    def take(pattern, build):
        nonlocal rest
        while True:
            match = re.search(pattern, rest)
            if not match:
                return
            built = build(match)
            for number, period in enumerate(built or []):
                found.append((match.start() + number / 100, period))
            rest = rest[: match.start()] + " " * (match.end() - match.start()) + rest[match.end():]

    def compare(unit):
        def build(_match):
            nonlocal previous
            previous = unit
            return []

        return build

    take(r"\bso voi cung ky(?: nam (?:truoc|ngoai|roi))?\b|\bcung ky nam (?:truoc|ngoai|roi)\b", compare("yoy"))
    for word, unit in (("thang", "month"), ("quy", "quarter"), ("nam", "year"), ("tuan", "week")):
        take(rf"\bso (?:voi )?{word} (?:truoc(?: do)?|lien truoc)\b", compare(unit))

    take(r"\b(?:tu truoc (?:den|toi) (?:nay|gio)|tu truoc toi gio|toan bo thoi gian|toan bo du lieu|tat ca thoi gian)\b",
         lambda m: [Period(date(2000, 1, 1), today)])

    # Month ranges come before day ranges: "tu thang 4 den 6/2026" is not a day range.
    def month_span(m):
        first, y1, y2, last, y3, y4 = m.groups()
        last_year = year_of(y3, y4, y1, y2)
        first_year = int(y1 or y2) if (y1 or y2) else last_year
        a, b = month_period(first_year, int(first)), month_period(last_year, int(last))
        if a.start > b.end:
            raise ValueError("Khoảng thời gian không hợp lệ: tháng bắt đầu sau tháng kết thúc.")
        return [Period(a.start, b.end)]

    take(rf"\b(?:tu\s+)?(?:thang|t)\s*(\d{{1,2}}){AFTER_MONTH}\s*(?:den|toi|-)\s*(?:het\s+)?(?:(?:thang|t)\s*)?(\d{{1,2}})(?![\d]){AFTER_MONTH}", month_span)

    def day_span(m):
        d1, m1, y1, d2, m2, y2 = m.groups()
        last_year = year_of(y2, y1)
        end = day_value(last_year, int(m2), int(d2))
        start = day_value(int(y1) if y1 else last_year, int(m1) if m1 else int(m2), int(d1))
        if start > end:
            raise ValueError("Khoảng ngày không hợp lệ.")
        return [Period(start, end)]

    take(r"\b(?:tu\s+)?(?:ngay\s+)?(\d{1,2})(?:\s*/\s*(\d{1,2}))?(?:\s*/\s*(20\d{2}))?\s*(?:den|toi|-)\s*(?:het\s+)?(?:ngay\s+)?(\d{1,2})\s*/\s*(\d{1,2})(?:\s*/\s*(20\d{2}))?\b", day_span)

    def one_day(m):
        d, mo, y = m.group(1), m.group(2), m.group(3)
        value = day_value(year_of(y), int(mo), int(d))
        return [Period(value, value)]

    take(r"\b(?:ngay\s+)?(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(20\d{2})\b", one_day)
    take(r"\bngay\s+(\d{1,2})\s*/\s*(\d{1,2})\b()", one_day)
    take(rf"\bngay\s+(\d{{1,2}})\s+thang\s+(\d{{1,2}})(?:\s+nam\s+{YEAR})?\b", one_day)

    def quarter(m):
        number = ROMAN.get(m.group(1)) or int(m.group(1))
        return [quarter_period(year_of(m.group(2), m.group(3)), number)]

    take(rf"\b(?:quy|q)\s*(iv|iii|ii|i|[1-4])\b{AFTER_MONTH}", quarter)
    current_quarter = (today.month - 1) // 3 + 1
    take(r"\bquy nay\b", lambda m: [Period(quarter_period(today.year, current_quarter).start, today)])
    last_quarter = (today.year - (current_quarter == 1), 4 if current_quarter == 1 else current_quarter - 1)
    take(r"\bquy (?:truoc|vua roi|vua qua|roi)\b", lambda m: [quarter_period(*last_quarter)])

    def half(m):
        which, when = m.group(1), m.group(2)
        year = today.year - 1 if when in ("ngoai", "truoc", "roi") else today.year if when == "nay" else year_of(when)
        return [Period(date(year, 1, 1), date(year, 6, 30)) if which == "dau" else Period(date(year, 7, 1), date(year, 12, 31))]

    take(r"\b(?:(?:6|sau) thang|nua) (dau|cuoi) nam(?:\s+(20\d{2}|nay|ngoai|truoc|roi))?\b", half)

    def recent(m):
        count = WORDS.get(m.group(1)) or int(m.group(1) or 1)
        unit = m.group(2)
        if not 1 <= count <= 366:
            raise ValueError("Số lượng thời gian gần đây phải từ 1 đến 366.")
        if unit == "ngay":
            return [Period(today - timedelta(days=count - 1), today)]
        if unit == "tuan":
            return [Period(today - timedelta(days=7 * count - 1), today)]
        # Recent months are complete months before the current one.
        first = shift_months(today.year, today.month, -count)
        last = shift_months(today.year, today.month, -1)
        return [Period(date(*first, 1), month_end(*last))]

    numbers = r"(\d{1,3}|" + "|".join(WORDS) + ")"
    take(rf"\b{numbers}\s+(ngay|tuan|thang)\s+(?:qua|gan day(?: nhat)?|gan nhat|vua qua|vua roi|tro lai day)\b", recent)
    take(r"\b()(tuan) (?:qua|gan day)\b", recent)

    take(r"\bhom nay\b", lambda m: [Period(today, today)])
    take(r"\bhom qua\b", lambda m: [Period(today - timedelta(days=1), today - timedelta(days=1))])
    take(r"\bhom kia\b", lambda m: [Period(today - timedelta(days=2), today - timedelta(days=2))])
    monday = today - timedelta(days=today.weekday())
    take(r"\btuan nay\b", lambda m: [Period(monday, today)])
    take(r"\btuan (?:truoc|vua roi|vua qua|roi)\b", lambda m: [Period(monday - timedelta(days=7), monday - timedelta(days=1))])
    take(r"\bthang nay\b", lambda m: [Period(today.replace(day=1), today)])
    take(r"\bthang (?:truoc|vua roi|vua qua|roi)\b", lambda m: [month_period(*shift_months(today.year, today.month, -1))])
    take(r"\b(?:tu\s+)?dau nam(?: nay)?(?: (?:den|toi) (?:nay|gio|hien tai))?\b", lambda m: [Period(date(today.year, 1, 1), today)])
    take(r"\bnam nay\b", lambda m: [Period(date(today.year, 1, 1), date(today.year, 12, 31))])
    take(r"\bnam (?:ngoai|truoc|roi|vua roi|vua qua)\b", lambda m: [Period(date(today.year - 1, 1, 1), date(today.year - 1, 12, 31))])

    # "thang 4 va 5/2026", "thang 4, thang 5": one period per month.
    def months(m):
        body = m.group(0)
        parts = re.findall(r"(?<!\d)(\d{1,2})(?!\d)(?:\s*/\s*(20\d{2})|\s+(?:nam\s+)?(20\d{2}))?", body)
        shared = next((int(a or b) for _, a, b in reversed(parts) if a or b), None)
        return [month_period(int(a or b) if (a or b) else shared or year_of(), int(number)) for number, a, b in parts]

    item = r"\d{1,2}(?!\d)(?:\s*/\s*20\d{2}|\s+(?:nam\s+)?20\d{2})?"
    take(rf"\b(?:thang|t)\s*{item}(?:\s*(?:,|va|voi|so voi|hay)\s*(?:(?:thang|t)\s*)?{item}(?!\s*(?:don|quan|nha hang|danh gia|review)))*", months)
    take(r"\b(?:ca |trong )?nam\s+(20\d{2})\b", lambda m: [Period(date(int(m.group(1)), 1, 1), date(int(m.group(1)), 12, 31))])
    take(r"(?<![\d/])\b(202[4-9])\b(?!\s*/)", lambda m: [Period(date(int(m.group(1)), 1, 1), date(int(m.group(1)), 12, 31))])

    periods = list(dict.fromkeys(period for _, period in sorted(found, key=lambda item: item[0])))
    return TimeResult(periods, rest, assumed[0] if assumed else None, previous)
