"""Ask the local model what an unfamiliar question wants; never ask it for figures.

The model only picks from fixed lists. Dates, restaurants, limits and the SQL itself
come from code, so a wrong reading cannot produce an invented number, and the answer
states the reading so the user can see it.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from src.sales.request_parser import GROUPS, METRICS

PROMPT_VERSION = "cross_understanding_v2"


class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid")
    metrics: list[Literal[METRICS]] = Field(max_length=4)
    group_by: Literal[GROUPS]
    order: Literal["none", "highest", "lowest"]
    calculation: Literal["value", "share", "compare"]
    supported: bool


# The verdict comes last: the model decides after it has named what is being asked.
GRAMMAR = {
    "type": "object",
    "properties": {
        "metrics": {"type": "array", "items": {"type": "string", "enum": list(METRICS)}},
        "group_by": {"type": "string", "enum": list(GROUPS)},
        "order": {"type": "string", "enum": ["none", "highest", "lowest"]},
        "calculation": {"type": "string", "enum": ["value", "share", "compare"]},
        "supported": {"type": "boolean"},
    },
    "required": ["metrics", "group_by", "order", "calculation", "supported"],
    "additionalProperties": False,
}

SYSTEM = """Bạn đọc câu hỏi tiếng Việt, kể cả cách nói đời thường, về đơn hàng và đánh giá của các quán ăn, rồi ghi lại người hỏi muốn xem con số nào. Không trả lời, không tính toán. Chỉ trả về JSON.

metrics (chọn đúng những gì được hỏi):
delivered_revenue: doanh thu, tiền bán được, tiền vào quán, quán thu được hay kiếm được bao nhiêu
total_orders: tổng số đơn, số lần khách đặt hay mua, lượt khách, đông hay vắng khách
delivered_orders: đơn giao tới tay khách
cancelled_orders: đơn bị hủy, khách bỏ đơn
refunded_orders: đơn phải trả lại tiền
pending_orders: đơn còn đang chờ
average_order_value: một đơn hay một lần mua khách chi trung bình bao nhiêu tiền
cancellation_rate: tỷ lệ đơn bị hủy, mức độ hay bị hủy
refund_rate: tỷ lệ hoàn tiền
cancelled_value: số tiền của các đơn bị hủy, tiền bị mất do hủy
refunded_value: số tiền đã hoàn
gross_value: tổng giá trị mọi đơn kể cả đơn hủy
review_count: số đánh giá, số lần được nhận xét
positive_reviews: số đánh giá khen, khách hài lòng, khách vui
negative_reviews: số đánh giá chê, khách bực, khách không vui
positive_rate: tỷ lệ khen
negative_rate: tỷ lệ chê
average_rating_10: điểm đánh giá, số sao, được chấm mấy điểm

group_by: restaurant khi hỏi quán nào; month khi hỏi tháng nào, lúc nào hoặc diễn biến từng tháng; day khi hỏi ngày nào; quarter khi hỏi quý nào; còn lại none.
order: highest khi tìm cái lớn nhất, đông nhất; lowest khi tìm cái nhỏ nhất, vắng nhất; còn lại none.
calculation: compare khi so hai mốc hoặc hai quán; share khi hỏi chiếm bao nhiêu phần; còn lại value.
supported: true khi câu hỏi trả lời được bằng các con số trên; false khi cần thông tin khác (lợi nhuận, món ăn, khách hàng cụ thể, thời tiết, dự báo, nguyên nhân).

Ví dụ:
"Quán nào ế nhất?" -> {"metrics":["total_orders"],"group_by":"restaurant","order":"lowest","calculation":"value","supported":true}
"Mỗi lần mua khách chi cỡ bao nhiêu?" -> {"metrics":["average_order_value"],"group_by":"none","order":"none","calculation":"value","supported":true}
"Tiền đổ về quán trong tháng 2 được bao nhiêu?" -> {"metrics":["delivered_revenue"],"group_by":"none","order":"none","calculation":"value","supported":true}
"Quán được người ta chấm cỡ nào?" -> {"metrics":["average_rating_10"],"group_by":"none","order":"none","calculation":"value","supported":true}
"Lúc nào khách bỏ đơn dữ nhất?" -> {"metrics":["cancelled_orders"],"group_by":"month","order":"highest","calculation":"value","supported":true}
"Công thức nước chấm của quán là gì?" -> {"metrics":[],"group_by":"none","order":"none","calculation":"value","supported":false}"""


def read_question(question, gateway_factory=None):
    """Return ``(Reading, usage)``; raises when the model is busy, absent or off format."""
    if gateway_factory is None:
        from src.rag_v3.cli import selected_v3_gateway

        gateway_factory = selected_v3_gateway
    with gateway_factory() as gateway:
        raw, usage = gateway.generate(
            system=SYSTEM,
            user=f'"{question.strip()}" ->',
            response_schema=GRAMMAR,
            prompt_version=PROMPT_VERSION,
            max_new_tokens=120,
            component="cross_analysis_understanding",
            timeout_seconds=120,
            cache_prompt=True,
        )
    return Reading.model_validate(raw), usage
