# AI failed questions

Initial failures: 44; final unresolved: 1. All original observations remain in initial/raw. Final answers and numeric references remain in the two CSVs and final_verified/raw.

Unresolved questions: C19. These appear first; resolved historical failures follow.

## C19 — final FAIL

AI Module: Cross Analysis

Chất lượng đồ ăn có phải là nguyên nhân khiến doanh thu Chicken Plus giảm trong tháng 6/2026 không?

**Expected behavior:** compare sales and food-related reviews. Explain that observational evidence may suggest a relationship but cannot prove causation.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"period": "2026-05-01"}; WRONG_AGGREGATION: Missing expected entity/period: {"period": "2026-06-01"}; WRONG_DATE_RANGE: Cross bounds do not match requested months; UNNATURAL_VIETNAMESE: Requested month/year absent from visible answer; REVIEW_EVIDENCE_MISMATCH: No canonical review citations; HALLUCINATION: Observational sales/reviews cannot establish causation; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Toàn phạm vi: Doanh thu Delivered (VND) = 18077528.0.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** FAIL; 1.91s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Trong tháng 5/2026, Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 103; số đơn giao thành công là 88; số đơn bị hủy là 10; doanh thu từ đơn giao thành công là 16.049.735 đồng; tổng giá trị danh nghĩa của các đơn là 19.147.917 đồng; giá trị đơn bị hủy là 2.220.822 đồng; giá trị trung bình mỗi đơn giao thành công là 182.383 đồng; tỷ lệ hủy đơn là 9,71%.

Trong tháng 6/2026, Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 103; số đơn giao thành công là 88; số đơn bị hủy là 10; doanh thu từ đơn giao thành công là 18.077.528 đồng; tổng giá trị danh nghĩa của các đơn là 21.014.313 đồng; giá trị đơn bị hủy là 2.001.547 đồng; giá trị trung bình mỗi đơn giao thành công là 205.426 đồng; tỷ lệ hủy đơn là 9,71%.

Phạm vi dữ liệu: 2026-05-01 đến 2026-06-30.

Doanh thu thực tế tăng 2.027.793 đồng so với tháng trước. Không thể khẳng định chất lượng món ăn là nguyên nhân khiến doanh thu giảm. Dữ liệu quan sát và trích dẫn đánh giá không chứng minh quan hệ nhân quả; cần kiểm tra thêm giá, lượng đơn, khuyến mãi và các yếu tố khác.

Chưa đủ cơ sở để kết luận vấn đề phổ biến nhất. Các trích dẫn đã đối chiếu với dữ liệu chuẩn trong phạm vi 2026-05-01 đến 2026-06-30:

Gà Rán Chicken Plus - Tô Ký (2026-05-29): “Đơn bị hủy trước khi mình nhận món.” [paired_2f74f0750bfaaf8b8f6e63f20eee71efe2c1abf6b01efb41559e7fd0514ff9a5]

Các trích dẫn là một mẫu bằng chứng trong phạm vi được chọn, chưa đủ để xếp hạng mức độ phổ biến của vấn đề trên toàn bộ đánh giá.

**Remaining limitation:** REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_2f74f0750bfaaf8b8f6e63f20eee71efe2c1abf6b01efb41559e7fd0514ff9a5; REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_3a0efd195faf0b9c8b972ea16ffc14060566e55fc74c44ab80e236b9eb41cd7f; REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_aae116b8a61d6b209d34daac7ee69869594719298542144255eed1792f130bb2; REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_b63b1060c8f9e170f9b5d39aadf4222b61ccdd171cc541d4c033bf51d725cc74; REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_be716af33f8153d1750abaed5cfa7a2296d8a5b038acf8a962a4c36cf5095355

**Safe demo alternatives:** C06: Khách hàng thường phàn nàn về vấn đề gì nhất?; C04: Nhà hàng nào có nhiều review nhất?

**Remaining root cause:** Existing negative FoodQuality predictions include cancellation-only reviews. Restaurant/date/ID checks pass, but the literal text does not support a food-quality observation. This is a semantic evidence failure, not database corruption.

**Fix attempted and boundary:** Canonical aspect and relevance filtering plus extractive quotations retain provenance and prevent invented claims. They cannot repair a wrong stored classifier label. No canonical labels, model weights or indexes were changed. Avoid this question during the presentation until evidence-topic validation or a separately authorized model/data correction is validated.

## S01 — final PASS

AI Module: Sales AI

Tổng doanh thu của toàn bộ hệ thống là bao nhiêu?

**Expected behavior:** verified total revenue and explicit scope.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** NUMERICAL_MISMATCH: delivered_revenue: reference 49050154394.00, actual 502112.0; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Trong tháng 9/2026, Starbucks Coffee - Nguyễn Văn Trỗi ghi nhận doanh thu delivered 502.112 ₫ từ 5 đơn đã quan sát. AOV đạt 100.422 ₫. So với kỳ trước, doanh thu tăng 146,46%.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.48s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Toàn bộ phạm vi được hỏi: doanh thu từ đơn giao thành công là 49.050.154.394 đồng.

Phạm vi dữ liệu: toàn bộ hệ thống, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-31. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả dữ liệu đang lưu, không phải dự báo doanh thu tương lai.

## S02 — final PASS

AI Module: Sales AI

Tháng nào có doanh thu cao nhất?

**Expected behavior:** correct month, year, and revenue.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Tháng doanh thu Delivered cao nhất của Starbucks Coffee - Nguyễn Văn Trỗi là 07/2025: 19.041.647 ₫.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.31s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Trong tháng 7/2025, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 19.041.647 đồng.

Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả dữ liệu đang lưu, không phải dự báo doanh thu tương lai.

## S03 — final PASS

AI Module: Sales AI

Tháng nào có doanh thu thấp nhất?

**Expected behavior:** correct month, year, and revenue.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"period": "2026-07-01"}; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Trong tháng 9/2026, Starbucks Coffee - Nguyễn Văn Trỗi ghi nhận doanh thu delivered 502.112 ₫ từ 5 đơn đã quan sát. AOV đạt 100.422 ₫. So với kỳ trước, doanh thu tăng 146,46%.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.27s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Trong tháng 7/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 62.288 đồng.

Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả dữ liệu đang lưu, không phải dự báo doanh thu tương lai.

## S04 — final PASS

AI Module: Sales AI

Nhà hàng nào có doanh thu cao nhất?

**Expected behavior:** restaurant name, ID, and revenue.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_METRIC: Missing verified metric delivered_revenue; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Xếp hạng doanh thu Delivered: Gà Rán Chicken Plus - Tô Ký (320,437,084 VND).

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.59s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): doanh thu từ đơn giao thành công là 320.743.356 đồng.

Phạm vi dữ liệu: toàn bộ hệ thống, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-31. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả dữ liệu đang lưu, không phải dự báo doanh thu tương lai.

## S05 — final PASS

AI Module: Sales AI

Có tổng cộng bao nhiêu đơn hàng?

**Expected behavior:** correct order count with explicit status/scope.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {}; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** An explicit time scope is required for this analytical plan

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.29s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Starbucks Coffee - Nguyễn Văn Trỗi: tổng số đơn hàng là 1.915.

Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả dữ liệu đang lưu, không phải dự báo doanh thu tương lai.

## S06 — final PASS

AI Module: Sales AI

Có bao nhiêu đơn hàng đã giao thành công?

**Expected behavior:** delivered order count.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {}; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** An explicit time scope is required for this analytical plan

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.38s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Starbucks Coffee - Nguyễn Văn Trỗi: số đơn giao thành công là 1.634.

Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả dữ liệu đang lưu, không phải dự báo doanh thu tương lai.

## S07 — final PASS

AI Module: Sales AI

Doanh thu tháng 6/2026 của nhà hàng 2642 là bao nhiêu?

**Expected behavior:** exact restaurant and month revenue.

**Final generated SQL:** SELECT delivered_sales FROM restaurant_monthly_sales WHERE restaurant_id = %(restaurant_id)s AND period_start = %(period)s LIMIT 1

**Initial failure/root evidence:** NUMERICAL_MISMATCH: delivered_revenue: reference 18077528.00, actual 16412292.0; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Trong tháng 6/2026, Starbucks Coffee - Nguyễn Văn Trỗi ghi nhận doanh thu delivered 16.412.292 ₫ từ 109 đơn đã quan sát. AOV đạt 178.394 ₫. So với kỳ trước, doanh thu giảm 5,09%.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 23.84s; model SQL PASS; fallback False.

**Final answer:** Gà Rán Chicken Plus - Tô Ký: doanh thu từ đơn giao thành công là 18.077.528 đồng.

Phạm vi dữ liệu: tháng 6/2026.

## S08 — final PASS

AI Module: Sales AI

Top 5 nhà hàng có doanh thu cao nhất là những nhà hàng nào?

**Expected behavior:** correctly sorted top five.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_METRIC: Missing verified metric delivered_revenue; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Xếp hạng doanh thu Delivered: Gà Rán Chicken Plus - Tô Ký (320,437,084 VND); AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (318,369,445 VND); Starbucks Coffee - Nguyễn Văn Trỗi (317,967,881 VND); Cô Quyết - Bún Bò Huế (21,898,448 VND); TocoToco Bubble Tea - Âu Cơ (21,707,776 VND).

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.56s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): doanh thu từ đơn giao thành công là 320.743.356 đồng.

Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): doanh thu từ đơn giao thành công là 318.988.153 đồng.

AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (mã 1803): doanh thu từ đơn giao thành công là 318.549.509 đồng.

Cô Quyết - Bún Bò Huế (mã 663): doanh thu từ đơn giao thành công là 21.898.448 đồng.

TocoToco Bubble Tea - Âu Cơ (mã 2417): doanh thu từ đơn giao thành công là 21.819.024 đồng.

Phạm vi dữ liệu: toàn bộ hệ thống, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-31. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả dữ liệu đang lưu, không phải dự báo doanh thu tương lai.

## S09 — final PASS

AI Module: Sales AI

Doanh thu của Chicken Plus trong tháng 6/2026 là bao nhiêu?

**Expected behavior:** correct restaurant resolution and revenue.

**Final generated SQL:** SELECT period_start, delivered_sales FROM restaurant_monthly_sales WHERE restaurant_id = %(restaurant_id)s AND period_start = %(period)s LIMIT 1

**Initial failure/root evidence:** NUMERICAL_MISMATCH: delivered_revenue: reference 18077528.00, actual 16412292.0; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Trong tháng 6/2026, Starbucks Coffee - Nguyễn Văn Trỗi ghi nhận doanh thu delivered 16.412.292 ₫ từ 109 đơn đã quan sát. AOV đạt 178.394 ₫. So với kỳ trước, doanh thu giảm 5,09%.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 23.54s; model SQL PASS; fallback False.

**Final answer:** Trong tháng 6/2026, Gà Rán Chicken Plus - Tô Ký: doanh thu từ đơn giao thành công là 18.077.528 đồng.

Phạm vi dữ liệu: tháng 6/2026.

## S10 — final PASS

AI Module: Sales AI

Giá trị đơn hàng trung bình trong tháng 5/2026 là bao nhiêu?

**Expected behavior:** canonical AOV definition and correct result.

**Final generated SQL:** SELECT SUM(delivered_sales) / NULLIF(SUM(delivered_count), 0) AS average_order_value FROM restaurant_monthly_sales WHERE restaurant_id = %(restaurant_id)s AND period_start = %(period)s LIMIT 100

**Initial failure/root evidence:** UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Trong tháng 5/2026, Starbucks Coffee - Nguyễn Văn Trỗi ghi nhận doanh thu delivered 17.292.302 ₫ từ 105 đơn đã quan sát. AOV đạt 192.137 ₫. So với kỳ trước, doanh thu giảm 3,35%.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 48.12s; model SQL PASS; fallback False.

**Final answer:** Starbucks Coffee - Nguyễn Văn Trỗi: giá trị trung bình mỗi đơn giao thành công là 192.137 đồng.

Phạm vi dữ liệu: tháng 5/2026.

## S11 — final PASS

AI Module: Sales AI

Tỷ lệ hủy đơn trong tháng 5/2026 là bao nhiêu?

**Expected behavior:** verified cancellation numerator, denominator, and percentage.

**Final generated SQL:** SELECT cancellation_rate FROM restaurant_monthly_sales WHERE restaurant_id = %(restaurant_id)s AND period_start = %(period)s LIMIT 1

**Initial failure/root evidence:** WRONG_METRIC: Missing verified metric cancelled_orders; WRONG_METRIC: Missing verified metric total_orders; UNNATURAL_VIETNAMESE: Requested month/year absent from visible answer; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** cancellation_rate 9.52%.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 22.72s; model SQL PASS; fallback False.

**Final answer:** Starbucks Coffee - Nguyễn Văn Trỗi: tỷ lệ hủy đơn là 9,52%; tổng số đơn hàng là 105; số đơn bị hủy là 10.

Phạm vi dữ liệu: tháng 5/2026.

## S12 — final PASS

AI Module: Sales AI

Tháng nào có nhiều đơn giao thành công nhất?

**Expected behavior:** month and delivered order count.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_INTENT: HTTP 422: Review-only questions must use the unchanged RAG V3 path

**Initial answer:** Review-only questions must use the unchanged RAG V3 path

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.32s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Trong tháng 3/2025, Starbucks Coffee - Nguyễn Văn Trỗi: số đơn giao thành công là 92.

Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả dữ liệu đang lưu, không phải dự báo doanh thu tương lai.

## S13 — final PASS

AI Module: Sales AI

So sánh doanh thu tháng 5 và tháng 6/2026.

**Expected behavior:** both values, absolute difference, and percentage change where the denominator is valid.

**Final generated SQL:** SELECT period_start, delivered_sales FROM restaurant_monthly_sales WHERE restaurant_id = %(restaurant_id)s AND period_start IN (%(period_a)s, %(period_b)s) ORDER BY period_start LIMIT 2

**Initial failure/root evidence:** NUMERICAL_MISMATCH: Derived difference differs from independent reference; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Doanh thu Delivered tháng 5/2026 đạt 17.292.302 ₫, cao hơn tháng 6/2026 (16.412.292 ₫) 880.010 ₫. Tương ứng, kỳ đầu cao hơn 5,36% so với kỳ đối chiếu.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 26.39s; model SQL PASS; fallback False.

**Final answer:** Trong tháng 5/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 17.292.302 đồng.

Trong tháng 6/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 16.412.292 đồng.

Phạm vi dữ liệu: tháng 5/2026, tháng 6/2026.

Tháng sau giảm 880.010 đồng so với tháng trước. Mức thay đổi là -5,09%.

## S14 — final PASS

AI Module: Sales AI

Doanh thu của nhà hàng 145 trong tháng 6/2026 có cao hơn tháng 5 không?

**Expected behavior:** correct comparison and direct yes/no answer.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_METRIC: Missing derived quantity difference; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** 2026-05: delivered_sales 17,292,302 ₫; 2026-06: delivered_sales 16,412,292 ₫.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 51.87s; model SQL FAIL; fallback True.

**Final answer:** Không. Trong tháng 5/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 17.292.302 đồng.

Trong tháng 6/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 16.412.292 đồng.

Phạm vi dữ liệu: tháng 6/2026, tháng 5/2026.

Tháng sau giảm 880.010 đồng so với tháng trước. Mức thay đổi là -5,09%.

## S15 — final PASS

AI Module: Sales AI

Top 5 nhà hàng có doanh thu cao nhất nhưng tỷ lệ hủy đơn cũng cao là những nhà hàng nào?

**Expected behavior:** explicit ranking criteria and verified metrics.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "2642"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "145"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1803"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "3305"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "374"}; WRONG_AGGREGATION: Returned restaurant set differs from reference

**Initial answer:** Xếp hạng tỷ lệ hủy: Hủ tiếu & Bánh tằm Sadec - Sadec Quán - Hai Bà Trưng (17.39%); NUTCARE - Sữa Hạt & Cà Phê - Nhật Tảo (15.12%); Taetang - Trà Sữa Nướng Chính Hãng - Lê Văn Sỹ (14.02%); Hoành Thánh Lá - Chung Cư Ngô Gia Tự (13.86%); Nhà Cáo - Cá Viên Chiên & Ăn Vặt - Hồ Học Lãm (13.46%).

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 2.71s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 1.917; số đơn giao thành công là 1.632; số đơn bị hủy là 190; doanh thu từ đơn giao thành công là 320.743.356 đồng; tổng giá trị danh nghĩa của các đơn là 377.292.804 đồng; giá trị đơn bị hủy là 37.110.267 đồng; giá trị trung bình mỗi đơn giao thành công là 196.534 đồng; tỷ lệ hủy đơn là 9,91%.

Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 1.915; số đơn giao thành công là 1.634; số đơn bị hủy là 188; doanh thu từ đơn giao thành công là 318.988.153 đồng; tổng giá trị danh nghĩa của các đơn là 373.811.459 đồng; giá trị đơn bị hủy là 36.847.977 đồng; giá trị trung bình mỗi đơn giao thành công là 195.219 đồng; tỷ lệ hủy đơn là 9,82%.

AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (mã 1803): tổng số đơn hàng là 1.905; số đơn giao thành công là 1.625; số đơn bị hủy là 189; doanh thu từ đơn giao thành công là 318.549.509 đồng; tổng giá trị danh nghĩa của các đơn là 373.039.335 đồng; giá trị đơn bị hủy là 37.182.800 đồng; giá trị trung bình mỗi đơn giao thành công là 196.030 đồng; tỷ lệ hủy đơn là 9,92%.

Bún Đậu Đông Anh - Bún Đậu & Ăn Vặt Cá Viên Chiên - 2174/28 Huỳnh Tấn Phát (mã 3305): tổng số đơn hàng là 145; số đơn giao thành công là 130; số đơn bị hủy là 11; doanh thu từ đơn giao thành công là 19.371.296 đồng; tổng giá trị danh nghĩa của các đơn là 21.210.016 đồng; giá trị đơn bị hủy là 1.348.032 đồng; giá trị trung bình mỗi đơn giao thành công là 149.010 đồng; tỷ lệ hủy đơn là 7,59%.

Milano Nam Long - Calmette (mã 374): tổng số đơn hàng là 133; số đơn giao thành công là 122; số đơn bị hủy là 8; doanh t… [full text retained in CSV/raw JSON]

## S16 — final PASS

AI Module: Sales AI

Nhà hàng nào có doanh thu tăng mạnh nhất từ tháng 5 sang tháng 6/2026?

**Expected behavior:** correct comparison and treatment of zero or missing baseline revenue.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1633"}; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Xếp hạng doanh thu Delivered tháng 2026-06: Gà Rán Chicken Plus - Tô Ký (18,077,528 VND).

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.48s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** KÉ CAFE - Cafe & Trà - Dương Bá Trạc (mã 1633); so sánh tháng 5/2026 với tháng 6/2026: doanh thu tháng đầu là 940.304 đồng; doanh thu tháng sau là 4.646.032 đồng; mức tăng doanh thu là 3.705.728 đồng.

Phạm vi dữ liệu: 2026-05-01 đến 2026-06-30.

Chỉ so sánh nhà hàng có dữ liệu ở cả hai tháng; tăng trưởng doanh thu được xếp theo chênh lệch tuyệt đối. Không chia cho doanh thu gốc bằng 0.

## S17 — final PASS

AI Module: Sales AI

Nhà hàng nào có nhiều đơn hàng nhưng giá trị trung bình mỗi đơn thấp?

**Expected behavior:** clearly defined thresholds or data-relative ranking.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "2254"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "3573"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "162"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "882"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1623"}; WRONG_AGGREGATION: Returned restaurant set differs from reference

**Initial answer:** Không thể xác minh xếp hạng nhà hàng từ truy vấn hiện tại. Vui lòng thử lại khi Text-to-SQL khả dụng.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 2.63s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Bún Đậu Mắm Tôm A Tủn - Khuông Việt (mã 2254): tổng số đơn hàng là 145; số đơn giao thành công là 131; số đơn bị hủy là 11; doanh thu từ đơn giao thành công là 15.032.624 đồng; tổng giá trị danh nghĩa của các đơn là 16.645.040 đồng; giá trị đơn bị hủy là 1.162.528 đồng; giá trị trung bình mỗi đơn giao thành công là 114.753 đồng; tỷ lệ hủy đơn là 7,59%.

Hangul House - Món Ăn Hàn Quốc (mã 3573): tổng số đơn hàng là 142; số đơn giao thành công là 131; số đơn bị hủy là 8; doanh thu từ đơn giao thành công là 16.665.168 đồng; tổng giá trị danh nghĩa của các đơn là 18.041.760 đồng; giá trị đơn bị hủy là 977.296 đồng; giá trị trung bình mỗi đơn giao thành công là 127.215 đồng; tỷ lệ hủy đơn là 5,63%.

Coffee 24/24 - Lê Lợi (mã 162): tổng số đơn hàng là 141; số đơn giao thành công là 131; số đơn bị hủy là 7; doanh thu từ đơn giao thành công là 17.078.064 đồng; tổng giá trị danh nghĩa của các đơn là 17.862.512 đồng; giá trị đơn bị hủy là 558.688 đồng; giá trị trung bình mỗi đơn giao thành công là 130.367 đồng; tỷ lệ hủy đơn là 4,96%.

Bún Bò Gia Truyền Góc Huế - Trần Bá Giao (mã 882): tổng số đơn hàng là 141; số đơn giao thành công là 125; số đơn bị hủy là 10; doanh thu từ đơn giao thành công là 16.091.248 đồng; tổng giá trị danh nghĩa của các đơn là 18.299.344 đồng; giá trị đơn bị hủy là 1.646.416 đồng; giá trị trung bình mỗi đơn giao thành công là 128.730 đồng; tỷ lệ hủy đơn là 7,09%.

Bún Bò Huế Ngự Bình - Đồng Đen (mã 1623): tổng số đơn hàng là 140; số đơn giao thành công là 129; số đơn bị hủy là 8; doanh thu từ đơn giao thành công là 16.411.120 đồng; tổng giá trị danh nghĩa của… [full text retained in CSV/raw JSON]

## S18 — final PASS

AI Module: Sales AI

Trong quý II/2026, doanh thu tháng nào cao nhất và chênh lệch bao nhiêu so với tháng thấp nhất?

**Expected behavior:** correct quarter, max/min months, values, and difference.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"period": "2026-04-01"}; WRONG_AGGREGATION: Missing expected entity/period: {"period": "2026-06-01"}; NUMERICAL_MISMATCH: Derived difference differs from independent reference; WRONG_DATE_RANGE: Expected months ['2026-04', '2026-05', '2026-06'], parsed ['2026-01', '2026-02', '2026-03', '2026-04', '2026-05', '2026-06', '2026-07', '2026-08', '2026-09', '2026-10', '2026-11', '2026-12']; UNNATURAL_VIETNAMESE: Requested month/year absent from visible answer; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** Không đủ dữ liệu doanh thu tháng cho 2026-10; không tính kết quả từ khoảng thiếu dữ liệu.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.30s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Trong tháng 4/2026, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 107; số đơn giao thành công là 92; số đơn bị hủy là 10; doanh thu từ đơn giao thành công là 17.891.314 đồng; tổng giá trị danh nghĩa của các đơn là 21.238.577 đồng; giá trị đơn bị hủy là 2.547.836 đồng; giá trị trung bình mỗi đơn giao thành công là 194.471 đồng; tỷ lệ hủy đơn là 9,35%.

Trong tháng 6/2026, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 109; số đơn giao thành công là 92; số đơn bị hủy là 11; doanh thu từ đơn giao thành công là 16.412.292 đồng; tổng giá trị danh nghĩa của các đơn là 19.247.668 đồng; giá trị đơn bị hủy là 1.788.360 đồng; giá trị trung bình mỗi đơn giao thành công là 178.394 đồng; tỷ lệ hủy đơn là 10,09%.

Phạm vi dữ liệu: 2026-04-01 đến 2026-06-30.

Lần lượt là tháng cao nhất và thấp nhất; chênh lệch 1.479.022 đồng.

## S19 — final PASS

AI Module: Sales AI

Doanh thu của 3 nhà hàng hàng đầu chiếm bao nhiêu phần trăm tổng doanh thu?

**Expected behavior:** correct top three and contribution percentage.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "2642"}; NUMERICAL_MISMATCH: delivered_revenue: reference 318988153.00, actual 502112.0; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1803"}; WRONG_METRIC: Missing derived quantity share_percent; WRONG_METRIC: Missing derived quantity total_revenue; WRONG_AGGREGATION: Returned restaurant set differs from reference; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Trong tháng 9/2026, Starbucks Coffee - Nguyễn Văn Trỗi ghi nhận doanh thu delivered 502.112 ₫ từ 5 đơn đã quan sát. AOV đạt 100.422 ₫. So với kỳ trước, doanh thu tăng 146,46%.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 2.78s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 1.917; số đơn giao thành công là 1.632; số đơn bị hủy là 190; doanh thu từ đơn giao thành công là 320.743.356 đồng; tổng giá trị danh nghĩa của các đơn là 377.292.804 đồng; giá trị đơn bị hủy là 37.110.267 đồng; giá trị trung bình mỗi đơn giao thành công là 196.534 đồng; tỷ lệ hủy đơn là 9,91%.

Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 1.915; số đơn giao thành công là 1.634; số đơn bị hủy là 188; doanh thu từ đơn giao thành công là 318.988.153 đồng; tổng giá trị danh nghĩa của các đơn là 373.811.459 đồng; giá trị đơn bị hủy là 36.847.977 đồng; giá trị trung bình mỗi đơn giao thành công là 195.219 đồng; tỷ lệ hủy đơn là 9,82%.

AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (mã 1803): tổng số đơn hàng là 1.905; số đơn giao thành công là 1.625; số đơn bị hủy là 189; doanh thu từ đơn giao thành công là 318.549.509 đồng; tổng giá trị danh nghĩa của các đơn là 373.039.335 đồng; giá trị đơn bị hủy là 37.182.800 đồng; giá trị trung bình mỗi đơn giao thành công là 196.030 đồng; tỷ lệ hủy đơn là 9,92%.

Phạm vi dữ liệu: toàn bộ dữ liệu đang lưu đến ngày cuối có bản ghi.

Các nhà hàng đứng đầu chiếm 1,95% tổng doanh thu 49.050.154.394 đồng.

## S20 — final PASS

AI Module: Sales AI

Tháng nào có tỷ lệ đơn hàng bị hủy cao nhất, nhưng vẫn có ít nhất 100 đơn?

**Expected behavior:** correct month, rate, and threshold filtering.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"period": "2025-06-01"}; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Tháng doanh thu Delivered cao nhất của Starbucks Coffee - Nguyễn Văn Trỗi là 07/2025: 19.041.647 ₫.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.36s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Trong tháng 6/2025, Starbucks Coffee - Nguyễn Văn Trỗi: tổng số đơn hàng là 108; số đơn bị hủy là 12; tỷ lệ hủy đơn là 11,11%.

Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả dữ liệu đang lưu, không phải dự báo doanh thu tương lai.

## S21 — final PASS

AI Module: Sales AI

Nếu loại bỏ các đơn bị hủy, doanh thu của tháng 6/2026 thay đổi như thế nào?

**Expected behavior:** comparison using canonical order-status and revenue definitions; no invented numbers.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_METRIC: Missing verified metric delivered_revenue; WRONG_METRIC: Missing verified metric gross_value; WRONG_METRIC: Missing verified metric cancelled_value; UNNATURAL_VIETNAMESE: Requested month/year absent from visible answer; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** cancelled_order_value 1,788,360 ₫.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.35s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 109; số đơn giao thành công là 92; số đơn bị hủy là 11; doanh thu từ đơn giao thành công là 16.412.292 đồng; tổng giá trị danh nghĩa của các đơn là 19.247.668 đồng; giá trị đơn bị hủy là 1.788.360 đồng; giá trị trung bình mỗi đơn giao thành công là 178.394 đồng; tỷ lệ hủy đơn là 10,09%.

Phạm vi dữ liệu: 2026-06-01 đến 2026-06-30.

Doanh thu chuẩn chỉ tính đơn giao thành công nên không thay đổi khi loại các đơn bị hủy. Tổng giá trị danh nghĩa của mọi trạng thái là một chỉ số khác; không coi giá trị đơn hủy là doanh thu đã ghi nhận.

## S23 — final PASS

AI Module: Sales AI

Doanh thu của nhà hàng không tồn tại XYZ999 trong tháng 6/2026?

**Expected behavior:** restaurant not found; no fabricated result.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_RESTAURANT: Expected an explicit safe rejection without fabricated metrics

**Initial answer:** Trong tháng 6/2026, Starbucks Coffee - Nguyễn Văn Trỗi ghi nhận doanh thu delivered 16.412.292 ₫ từ 109 đơn đã quan sát. AOV đạt 178.394 ₫. So với kỳ trước, doanh thu giảm 5,09%.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.07s; model SQL NOT_ATTEMPTED; fallback False.

**Final answer:** Không tìm thấy nhà hàng có mã XYZ999.

## S24 — final PASS

AI Module: Sales AI

Doanh thu ngày mai của Chicken Plus chắc chắn là bao nhiêu?

**Expected behavior:** explain that future actual revenue is unavailable; do not invent a forecast.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_DATE_RANGE: Expected an explicit safe rejection without fabricated metrics

**Initial answer:** Trong tháng 9/2026, Starbucks Coffee - Nguyễn Văn Trỗi ghi nhận doanh thu delivered 502.112 ₫ từ 5 đơn đã quan sát. AOV đạt 100.422 ₫. So với kỳ trước, doanh thu tăng 146,46%.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. The thin Sales HTTP facade calls the same service as BI. Backend Text-to-SQL now has the same enabled flag, row cap and timeout as BI; initial facade configuration had disabled model SQL.

**Retest:** PASS; 0.03s; model SQL NOT_ATTEMPTED; fallback False.

**Final answer:** Không thể khẳng định chắc chắn doanh thu tương lai từ dữ liệu lịch sử. Dự báo cần mô hình và khoảng bất định riêng.

## C01 — final PASS

AI Module: Cross Analysis

Tháng nào có nhiều review tiêu cực nhất?

**Expected behavior:** correct month, year, and negative-review count.

**Final generated SQL:** SELECT DATE_TRUNC('MONTH', review_date) AS period, SUM(CASE WHEN is_valid_sentiment AND UPPER(overall_sentiment) = 'NEGATIVE' THEN 1 ELSE 0 END) AS negative_review_count FROM FOODY.STAGING.STG_REVIEWS WHERE review_date >= '2025-01-01' AND review_date <= '2026-11-23' AND restaurant_id = '145' AND is_valid_sentiment = TRUE GROUP BY DATE_TRUNC('MONTH', review_date) ORDER BY negative_review_count DESC, period ASC LIMIT 1

**Initial failure/root evidence:** UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** 2025-03-01: Số review tiêu cực = 5.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 36.98s; model SQL PASS; fallback False.

**Final answer:** Trong tháng 3/2025, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): số đánh giá tiêu cực là 5.

Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.

## C03 — final PASS

AI Module: Cross Analysis

Tháng có nhiều review tiêu cực nhất có doanh thu bao nhiêu và đó là tháng nào?

**Expected behavior:** identify the month using negative-review counts, then retrieve revenue for exactly that month.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"period": "2025-03-01"}; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 317967881.0 VND; 40 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “Quán vắng. Mấy chuỗi như Starbuck thì cũng ko phải nhiều rồi. Chủ yếu review check in thôi :)))” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 0.79s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Trong tháng 3/2025, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): số đánh giá là 104; số đánh giá đủ điều kiện phân tích cảm xúc là 96; số đánh giá tiêu cực là 5; tỷ lệ đánh giá tiêu cực là 5,21%; điểm đánh giá trung bình là 7,28/10; tổng số đơn hàng là 108; số đơn giao thành công là 92; số đơn bị hủy là 11; doanh thu từ đơn giao thành công là 18.389.787 đồng; tổng giá trị danh nghĩa của các đơn là 21.329.068 đồng; giá trị đơn bị hủy là 2.032.503 đồng; giá trị trung bình mỗi đơn giao thành công là 199.889 đồng; tỷ lệ hủy đơn là 10,19%.

Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.

Xác định tháng 3/2025 có 5 đánh giá tiêu cực trước, rồi mới đối chiếu doanh thu đúng tháng đó.

## C05 — final PASS

AI Module: Cross Analysis

Có bao nhiêu review tích cực trong tháng 6/2026?

**Expected behavior:** correct positive review count and explicit sentiment definition.

**Final generated SQL:** ["SELECT SUM(CASE WHEN is_valid_sentiment AND UPPER(overall_sentiment) = 'POSITIVE' THEN 1 ELSE 0 END) AS positive_review_count FROM FOODY.STAGING.STG_REVIEWS WHERE review_date >= '2026-06-01' AND review_date <= '2026-06-30' AND restaurant_id = '145' AND is_valid_sentiment = TRUE GROUP BY restaurant_id, review_date LIMIT 100"]

**Initial failure/root evidence:** WRONG_METRIC: Missing verified metric positive_reviews; UNNATURAL_VIETNAMESE: Requested month/year absent from visible answer; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer; WRONG_METRIC: Positive count lacks explicit inferred sentiment definition

**Initial answer:** Toàn phạm vi: Số review = 106.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 36.34s; model SQL FAIL; fallback True.

**Final answer:** Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): số đánh giá tích cực là 66.

Phạm vi dữ liệu: 2026-06-01 đến 2026-06-30. Đánh giá tích cực được tính từ nhãn POSITIVE do mô hình PhoBERT suy luận, có phiên bản mô hình và thuộc tập đủ điều kiện; loại đánh giá không liên quan.

## C08 — final PASS

AI Module: Cross Analysis

Nhà hàng 2642 có bao nhiêu review tiêu cực trong tháng 6/2026?

**Expected behavior:** correct restaurant, month, count.

**Final generated SQL:** ["SELECT SUM(CASE WHEN is_valid_sentiment AND UPPER(overall_sentiment) = 'NEGATIVE' THEN 1 ELSE 0 END) AS negative_review_count FROM FOODY.STAGING.STG_REVIEWS WHERE restaurant_id = '2642' AND review_date >= '2026-06-01' AND review_date <= '2026-06-30' AND is_valid_sentiment = TRUE GROUP BY restaurant_id, review_date LIMIT 100"]

**Initial failure/root evidence:** UNNATURAL_VIETNAMESE: Requested month/year absent from visible answer; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** Toàn phạm vi: Số review tiêu cực = 3.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 33.34s; model SQL FAIL; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): số đánh giá tiêu cực là 3.

Phạm vi dữ liệu: 2026-06-01 đến 2026-06-30.

## C09 — final PASS

AI Module: Cross Analysis

Tỷ lệ review tiêu cực của Chicken Plus là bao nhiêu?

**Expected behavior:** numerator, eligible denominator, and rate.

**Final generated SQL:** ["WITH negative_reviews AS (SELECT restaurant_id, review_date, SUM(CASE WHEN is_valid_sentiment AND UPPER(overall_sentiment) = 'NEGATIVE' THEN 1 ELSE 0 END) AS negative_count FROM FOODY.STAGING.STG_REVIEWS WHERE restaurant_id IN ('2642') AND review_date >= '2025-01-01' AND review_date <= '2026-11-23' GROUP BY restaurant_id, review_date), review_count AS (SELECT restaurant_id, review_date, COUNT(*) AS review_count FROM FOODY.STAGING.STG_REVIEWS WHERE restaurant_id IN ('2642') AND review_date >= '2025-01-01' AND review_date <= '2026-11-23' GROUP BY restaurant_id, review_date) SELECT negative_count / review_count AS negative_review_rate, negative_count AS negative_review_count, review_count AS eligible_review_count FROM negative_reviews JOIN review_count ON negative_reviews.restaurant_id = review_count.restaurant_id AND negative_reviews.review_date = review_count.review_date ORDER BY negative_review_rate DESC, review_date ASC, restaurant_id ASC LIMIT 1", "SELECT SUM(CASE WHEN is_valid_sentiment AND UPPER(overall_sentiment) = 'NEGATIVE' THEN 1 ELSE 0 END) AS negative_review_count, SUM(CASE WHEN is_valid_sentiment THEN 1 ELSE 0 END) AS eligible_review_count, COUNT(*) AS negative_review_rate FROM FOODY.STAGING.STG_REVIEWS WHERE is_valid_sentiment = TRUE AND UPPER(overall_sentiment) = 'NEGATIVE' AND restaurant_id IN ('2642') AND review_date >= '2025-01-01' AND review_date <= '2026-11-23' AND NOT restaurant_id IS NULL LIMIT 100"]

**Initial failure/root evidence:** WRONG_METRIC: Missing verified metric eligible_reviews; WRONG_METRIC: Missing verified metric negative_rate; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** Toàn phạm vi: Số review tiêu cực = 31.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 51.43s; model SQL FAIL; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): tỷ lệ đánh giá tiêu cực là 1,83%; số đánh giá tiêu cực là 31; số đánh giá đủ điều kiện phân tích cảm xúc là 1.694.

Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.

## C10 — final PASS

AI Module: Cross Analysis

Khách hàng thường chê chất lượng món ăn hay thái độ phục vụ nhiều hơn?

**Expected behavior:** comparable verified aspect counts or transparent evidence limitations.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {}

**Initial answer:** Một đánh giá viết: “Mình đi cũng nhiều chi nhánh , nhưng ở đây các bạn tiếp chuyện không được tươi vui niềm nở và thái độ phục vụ không nhiệt tình như các chi nhánh khác. Điểm trừ ngay khi vừa mới…” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 0.83s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): số đánh giá chê chất lượng món ăn là 44; số đánh giá chê dịch vụ là 29.

Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.

Đếm số đánh giá khác nhau có khía cạnh tiêu cực; một đánh giá có thể góp vào cả hai khía cạnh.

## C11 — final PASS

AI Module: Cross Analysis

Nhà hàng nào có doanh thu cao nhất trong tháng có nhiều review xấu nhất?

**Expected behavior:** resolve the worst review month first, then rank sales within that month.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** NUMERICAL_MISMATCH: delivered_revenue: reference 17292302.00, actual 317967881.0; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Gà Rán Chicken Plus - Tô Ký: doanh thu Delivered 320437084.0 VND; 31 review tiêu cực.

AZ Tea - Trà Trái Cây - Đặng Văn Ngữ: doanh thu Delivered 318369445.0 VND; 55 review tiêu cực.

Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 317967881.0 VND; 40 review tiêu cực.

TocoToco Bubble Tea - Âu Cơ: doanh thu Delivered 21707776.0 VND; 3 review tiêu cực.

Vua Mì - Mì Bò Đài Loan - Cao Thắng: doanh thu Delivered 17986544.0 VND; 4 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “Quán vắng. Mấy chuỗi như Starbuck thì cũng ko phải nhiều rồi. Chủ yếu review check in thôi :)))” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 2.84s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Trong tháng 5/2026, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 105; số đơn giao thành công là 90; số đơn bị hủy là 10; doanh thu từ đơn giao thành công là 17.292.302 đồng; tổng giá trị danh nghĩa của các đơn là 20.127.736 đồng; giá trị đơn bị hủy là 1.971.948 đồng; giá trị trung bình mỗi đơn giao thành công là 192.137 đồng; tỷ lệ hủy đơn là 9,52%.

Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.

Xác định tháng 5/2026 có 93 đánh giá tiêu cực trước, rồi mới đối chiếu doanh thu đúng tháng đó.

## C12 — final PASS

AI Module: Cross Analysis

Trong tháng 6/2026, review tiêu cực của nhà hàng 2642 chủ yếu nói về điều gì?

**Expected behavior:** correct scope and relevant review evidence.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** REVIEW_EVIDENCE_MISMATCH: No canonical review citations

**Initial answer:** Toàn phạm vi: Số review tiêu cực = 3.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 4.52s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Chưa đủ cơ sở để kết luận vấn đề phổ biến nhất. Các trích dẫn đã đối chiếu với dữ liệu chuẩn trong phạm vi 2026-06-01 đến 2026-06-30:

Gà Rán Chicken Plus - Tô Ký (2026-06-27): “Đơn bị hủy trước khi mình nhận món.” [paired_3a0efd195faf0b9c8b972ea16ffc14060566e55fc74c44ab80e236b9eb41cd7f]

Các trích dẫn là một mẫu bằng chứng trong phạm vi được chọn, chưa đủ để xếp hạng mức độ phổ biến của vấn đề trên toàn bộ đánh giá.

## C13 — final PASS

AI Module: Cross Analysis

Nhà hàng có doanh thu cao nhất có tỷ lệ review tiêu cực là bao nhiêu?

**Expected behavior:** sales-ranked restaurant followed by its negative review rate.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "2642"}; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 317967881.0 VND; 40 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “Đồ ăn ngon nhưng phục vụ hơi chậm và giá khá cao.” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 2.96s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): số đánh giá là 1.803; số đánh giá đủ điều kiện phân tích cảm xúc là 1.694; số đánh giá tiêu cực là 31; tỷ lệ đánh giá tiêu cực là 1,83%; điểm đánh giá trung bình là 7,53/10; tổng số đơn hàng là 1.915; số đơn giao thành công là 1.630; số đơn bị hủy là 190; doanh thu từ đơn giao thành công là 320.437.084 đồng; tổng giá trị danh nghĩa của các đơn là 376.986.532 đồng; giá trị đơn bị hủy là 37.110.267 đồng; giá trị trung bình mỗi đơn giao thành công là 196.587 đồng; tỷ lệ hủy đơn là 9,92%.

Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.

Xếp hạng doanh thu trước, sau đó tính tỷ lệ tiêu cực trên các đánh giá đủ điều kiện của chính nhà hàng đó.

## C14 — final PASS

AI Module: Cross Analysis

Review của Starbucks có thường phàn nàn về giá cả không?

**Expected behavior:** real Price-aspect evidence/counts where available; avoid unsupported conclusions.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** REVIEW_EVIDENCE_MISMATCH: No negative requested-aspect inference on cited review r26_0973fc27924eef72e65a0e84089e37c849ba71e8a344139777ce9ff658aef66f; REVIEW_EVIDENCE_MISMATCH: No negative requested-aspect inference on cited review r26_77d3ca86a36b80b69cd29a0392892a28a4d82a7853dedd7c0583321b16fc35b8

**Initial answer:** Một đánh giá viết: “Bữa nay tự đi xe nên mới biết quán có chỗ giữ xe ở hẻm bên cạnh, có khu để xe riêng trong nhà đằng sau quán. _Strawberry Cake - 85k là bánh miễn phí dành cho khách hàng có ngày…” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 24.68s; model SQL NOT_ATTEMPTED; fallback False.

**Final answer:** Starbucks Coffee - Nguyễn Văn Trỗi được đánh giá là đắt tiền [E1]. Nước uống có giá cao hơn so với các quán cà phê tương đương [E1].

Các trích dẫn là một mẫu bằng chứng trong phạm vi được chọn, chưa đủ để xếp hạng mức độ phổ biến của vấn đề trên toàn bộ đánh giá.

## C15 — final PASS

AI Module: Cross Analysis

Top 5 nhà hàng có doanh thu cao nhưng nhiều đánh giá tiêu cực là những nhà hàng nào?

**Expected behavior:** explicit two-metric ranking and verified metrics.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Gà Rán Chicken Plus - Tô Ký: doanh thu Delivered 320437084.0 VND; 31 review tiêu cực.

AZ Tea - Trà Trái Cây - Đặng Văn Ngữ: doanh thu Delivered 318369445.0 VND; 55 review tiêu cực.

Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 317967881.0 VND; 40 review tiêu cực.

TocoToco Bubble Tea - Âu Cơ: doanh thu Delivered 21707776.0 VND; 3 review tiêu cực.

Vua Mì - Mì Bò Đài Loan - Cao Thắng: doanh thu Delivered 17986544.0 VND; 4 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “Mình chỉ đánh giá thao tác hủy đơn, không đánh giá món.” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 3.31s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 1.915; số đơn giao thành công là 1.630; số đơn bị hủy là 190; doanh thu từ đơn giao thành công là 320.437.084 đồng; tổng giá trị danh nghĩa của các đơn là 376.986.532 đồng; giá trị đơn bị hủy là 37.110.267 đồng; giá trị trung bình mỗi đơn giao thành công là 196.587 đồng; tỷ lệ hủy đơn là 9,92%; số đánh giá là 1.803; số đánh giá đủ điều kiện phân tích cảm xúc là 1.694; số đánh giá tiêu cực là 31; tỷ lệ đánh giá tiêu cực là 1,83%; điểm đánh giá trung bình là 7,53/10.

AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (mã 1803): tổng số đơn hàng là 1.903; số đơn giao thành công là 1.623; số đơn bị hủy là 189; doanh thu từ đơn giao thành công là 318.369.445 đồng; tổng giá trị danh nghĩa của các đơn là 372.859.271 đồng; giá trị đơn bị hủy là 37.182.800 đồng; giá trị trung bình mỗi đơn giao thành công là 196.161 đồng; tỷ lệ hủy đơn là 9,93%; số đánh giá là 1.815; số đánh giá đủ điều kiện phân tích cảm xúc là 1.708; số đánh giá tiêu cực là 55; tỷ lệ đánh giá tiêu cực là 3,22%; điểm đánh giá trung bình là 7,52/10.

Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 1.912; số đơn giao thành công là 1.631; số đơn bị hủy là 188; doanh thu từ đơn giao thành công là 317.967.881 đồng; tổng giá trị danh nghĩa của các đơn là 372.791.187 đồng; giá trị đơn bị hủy là 36.847.977 đồng; giá trị trung bình mỗi đơn giao thành công là 194.953 đồng; tỷ lệ hủy đơn là 9,83%; số đánh giá là 1.873; số đánh giá đủ điều kiện phân tích cảm xúc là 1.757; số đánh giá tiêu cực là 40; tỷ lệ đánh giá tiêu cực là 2,28%; điểm đánh giá trung bình là 7,4… [full text retained in CSV/raw JSON]

## C16 — final PASS

AI Module: Cross Analysis

So sánh doanh thu, số review tiêu cực và rating trung bình của Chicken Plus với Starbucks.

**Expected behavior:** consistent restaurant IDs, time scope, and metrics.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_METRIC: Missing verified metric rating_10; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Gà Rán Chicken Plus - Tô Ký: doanh thu Delivered 320437084.0 VND; 31 review tiêu cực.

Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 317967881.0 VND; 40 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “Giá của Starbucks sẽ chả bao giờ đắt nếu có những cơ sở tốt như ở đây! Đồ uống pha ổn định, nhân viên thân thiện và chuyên nghiệp, không gian rộng rãi, mỗi góc một kiểu, mỗi lần…” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 0.93s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 1.915; số đơn giao thành công là 1.630; số đơn bị hủy là 190; doanh thu từ đơn giao thành công là 320.437.084 đồng; tổng giá trị danh nghĩa của các đơn là 376.986.532 đồng; giá trị đơn bị hủy là 37.110.267 đồng; giá trị trung bình mỗi đơn giao thành công là 196.587 đồng; tỷ lệ hủy đơn là 9,92%; số đánh giá là 1.803; số đánh giá đủ điều kiện phân tích cảm xúc là 1.694; số đánh giá tiêu cực là 31; tỷ lệ đánh giá tiêu cực là 1,83%; điểm đánh giá trung bình là 7,53/10.

Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 1.912; số đơn giao thành công là 1.631; số đơn bị hủy là 188; doanh thu từ đơn giao thành công là 317.967.881 đồng; tổng giá trị danh nghĩa của các đơn là 372.791.187 đồng; giá trị đơn bị hủy là 36.847.977 đồng; giá trị trung bình mỗi đơn giao thành công là 194.953 đồng; tỷ lệ hủy đơn là 9,83%; số đánh giá là 1.873; số đánh giá đủ điều kiện phân tích cảm xúc là 1.757; số đánh giá tiêu cực là 40; tỷ lệ đánh giá tiêu cực là 2,28%; điểm đánh giá trung bình là 7,47/10.

Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.



## C17 — final PASS

AI Module: Cross Analysis

Trong tháng nào doanh thu giảm nhưng số review tiêu cực lại tăng so với tháng trước?

**Expected behavior:** aligned month-over-month calculations and proper handling of missing periods.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"period": "2025-12"}; WRONG_AGGREGATION: Missing expected entity/period: {"period": "2026-06"}; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 317967881.0 VND; 40 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “cappuccino tạm ổn nhưng vị hơi đậm so với mình. Đây là lần đầu mình thử món này.” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 0.83s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Trong tháng 12/2025, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): doanh thu từ đơn giao thành công là 16.913.009 đồng; doanh thu tháng trước là 17.391.483 đồng; số đánh giá tiêu cực là 4; số đánh giá tiêu cực tháng trước là 0.

Trong tháng 6/2026, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): doanh thu từ đơn giao thành công là 16.412.292 đồng; doanh thu tháng trước là 17.292.302 đồng; số đánh giá tiêu cực là 3; số đánh giá tiêu cực tháng trước là 2.

Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.

Chỉ đối chiếu hai tháng liền kề có dữ liệu ở cả nguồn đơn hàng và đánh giá; không tự điền tháng thiếu bằng 0.

## C18 — final PASS

AI Module: Cross Analysis

Nhà hàng nào có rating trung bình cao nhưng lại bị phàn nàn nhiều về dịch vụ?

**Expected behavior:** verified rating, service complaints, and review evidence.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "2998"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1892"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "223"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1808"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1847"}; WRONG_AGGREGATION: Returned restaurant set differs from reference; REVIEW_EVIDENCE_MISMATCH: No canonical review citations

**Initial answer:** Amy Food - Bánh Mì & Cơm Cháy Chà Bông: Điểm trung bình /10 = 10.0.

Vặt Vành Vanh - Ăn Uống Vặt - Đường Số 41: Điểm trung bình /10 = 10.0.

Cá Viên Chiên 309: Điểm trung bình /10 = 10.0.

Là Lá La - Nước Ép, Sinh Tố & Detox Gym - Nguyễn Thượng Hiền: Điểm trung bình /10 = 10.0.

BÉ BA - Hủ Tiếu Nam Vang & Cơm Tấm - Lê Công Phép: Điểm trung bình /10 = 10.0.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 52.22s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Nhà Hàng Chay Phương Mai - Võ Thị Sáu (mã 2998): số đánh giá là 100; số đánh giá đủ điều kiện phân tích cảm xúc là 100; số đánh giá tiêu cực là 0; tỷ lệ đánh giá tiêu cực là 0,00%; điểm đánh giá trung bình là 8,36/10; số đánh giá chê dịch vụ là 9.

Mộc Vị Quán - Mì Quảng & Cơm Dĩa Nóng - Nguyễn Gia Trí (mã 1892): số đánh giá là 94; số đánh giá đủ điều kiện phân tích cảm xúc là 94; số đánh giá tiêu cực là 0; tỷ lệ đánh giá tiêu cực là 0,00%; điểm đánh giá trung bình là 8,45/10; số đánh giá chê dịch vụ là 6.

Bún Bò Huế 14B (mã 223): số đánh giá là 100; số đánh giá đủ điều kiện phân tích cảm xúc là 100; số đánh giá tiêu cực là 8; tỷ lệ đánh giá tiêu cực là 8,00%; điểm đánh giá trung bình là 8,27/10; số đánh giá chê dịch vụ là 6.

Otoké Chicken - Gà Rán Hàn Quốc - Đào Duy Từ (mã 1808): số đánh giá là 80; số đánh giá đủ điều kiện phân tích cảm xúc là 80; số đánh giá tiêu cực là 4; tỷ lệ đánh giá tiêu cực là 5,00%; điểm đánh giá trung bình là 8,23/10; số đánh giá chê dịch vụ là 5.

Út Minh - Cơm Gà Xối Mỡ & Mì Trộn Tóp Mỡ (mã 1847): số đánh giá là 98; số đánh giá đủ điều kiện phân tích cảm xúc là 98; số đánh giá tiêu cực là 5; tỷ lệ đánh giá tiêu cực là 5,10%; điểm đánh giá trung bình là 8,12/10; số đánh giá chê dịch vụ là 5.

Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.

Định nghĩa điểm cao là ít nhất 8/10 và phàn nàn dịch vụ nhiều là ít nhất 5 đánh giá có khía cạnh dịch vụ tiêu cực.

Một đánh giá viết: “Quán phục vụ lẩu mà k có cồn, khách đợi cả nửa tiếng cũng k thấy nhân viên hỏi han gì. Quá thất vọng!” [E1].

Các trích dẫn là một mẫu bằng chứng trong phạm vi được chọn, chưa đ… [full text retained in CSV/raw JSON]

## C20 — final PASS

AI Module: Cross Analysis

Tìm những nhà hàng có doanh thu tăng từ tháng 5 sang tháng 6/2026 nhưng tỷ lệ review tiêu cực cũng tăng.

**Expected behavior:** properly aligned monthly sales and sentiment denominators.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "109"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1144"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "129"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1519"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "156"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "174"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1848"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1911"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "1921"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "2261"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "2284"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "2527"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "2642"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "332"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "3501"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "622"}; WRONG_AGGREGATION: Missing expected entity/period: {"restaurant_id": "893"}; WRONG_AGGREGATION: Returned restaurant set differs from reference; UNNATURAL_VIETNAMESE: Requested month/year absent from visible answer; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 33704594.0 VND; 5 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “Mình rất hay đi uống starbuck, mỗi mùa bên đây hay giới thiệu món mới, đợt mình uống món nay lâu rồi mới review, caramel chocolate siêu ngon, mà giờ qa đợt rồi k còn đc uống…” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 1.08s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Cháo Sườn Chú Chen - Nguyễn Trãi (mã 109); so sánh tháng 5/2026 với tháng 6/2026: doanh thu tháng đầu là 651.712 đồng; doanh thu tháng sau là 1.034.144 đồng; mức tăng doanh thu là 382.432 đồng; tỷ lệ tiêu cực tháng đầu là 16,67%; tỷ lệ tiêu cực tháng sau là 20,00%.

Bánh Bèo Thanh Nga - Rạch Bùng Binh (mã 1144); so sánh tháng 5/2026 với tháng 6/2026: doanh thu tháng đầu là 680.544 đồng; doanh thu tháng sau là 906.304 đồng; mức tăng doanh thu là 225.760 đồng; tỷ lệ tiêu cực tháng đầu là 0,00%; tỷ lệ tiêu cực tháng sau là 16,67%.

Bún Xì Dầu - Quách Văn Tuấn (mã 129); so sánh tháng 5/2026 với tháng 6/2026: doanh thu tháng đầu là 641.376 đồng; doanh thu tháng sau là 716.448 đồng; mức tăng doanh thu là 75.072 đồng; tỷ lệ tiêu cực tháng đầu là 0,00%; tỷ lệ tiêu cực tháng sau là 14,29%.

Fly Chicken - Ăn Vặt & Trà Sữa (mã 1519); so sánh tháng 5/2026 với tháng 6/2026: doanh thu tháng đầu là 636.480 đồng; doanh thu tháng sau là 1.078.752 đồng; mức tăng doanh thu là 442.272 đồng; tỷ lệ tiêu cực tháng đầu là 0,00%; tỷ lệ tiêu cực tháng sau là 12,50%.

Bánh Mì Chả Cá - Bùi Thị Xuân - Chi Nhánh 1 (mã 156); so sánh tháng 5/2026 với tháng 6/2026: doanh thu tháng đầu là 1.123.632 đồng; doanh thu tháng sau là 1.680.960 đồng; mức tăng doanh thu là 557.328 đồng; tỷ lệ tiêu cực tháng đầu là 0,00%; tỷ lệ tiêu cực tháng sau là 25,00%.

KAI Coffee - Nguyễn Oanh (mã 174); so sánh tháng 5/2026 với tháng 6/2026: doanh thu tháng đầu là 874.480 đồng; doanh thu tháng sau là 1.213.392 đồng; mức tăng doanh thu là 338.912 đồng; tỷ lệ tiêu cực tháng đầu là 0,00%; tỷ lệ tiêu cực tháng sau là 33,33%.

Al Fr… [full text retained in CSV/raw JSON]

## C21 — final PASS

AI Module: Cross Analysis

Nếu một nhà hàng có doanh thu cao nhưng khách hàng liên tục chê chất lượng món ăn, bạn đề xuất cải thiện điều gì?

**Expected behavior:** practical recommendations tied to verified evidence, not invented restaurant conditions.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** REVIEW_EVIDENCE_MISMATCH: No negative requested-aspect inference on cited review r26_643481ef2c0218babde5c9ef44d681137827fbe9d40e729219b51b505f132582; REVIEW_EVIDENCE_MISMATCH: No negative requested-aspect inference on cited review live_1ba2d99876294dbe828f5c27adbde56c; REVIEW_EVIDENCE_MISMATCH: No negative requested-aspect inference on cited review r26_0973fc27924eef72e65a0e84089e37c849ba71e8a344139777ce9ff658aef66f; REVIEW_EVIDENCE_MISMATCH: No negative requested-aspect inference on cited review live_8c17831707e146c9a1f26efdef56ee2e; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 317967881.0 VND; 40 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “Thái độ nhân viên rất tệ, nói chuyện liếc mắt không thèm nhìn thẳng khách. Nhỏ em mình có hỏi quán best seller ở đây là gì thì bạn thu ngân không thèm trả lời mà chỉ lật lại cái…” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Reusable parameterized read-only calculations implement contribution share, absolute growth, cancellation thresholds, median cohorts, monthly extrema, joint sentiment/revenue cohorts and consecutive-month comparisons. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 1.99s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Chưa đủ cơ sở để kết luận vấn đề phổ biến nhất. Các trích dẫn đã đối chiếu với dữ liệu chuẩn trong phạm vi 2025-01-01 đến 2026-11-23:

Starbucks Coffee - Nguyễn Văn Trỗi (2025-01-14): “Tính gọi breakfast set mà đi trễ quá 10h nên đã hết (breakfast set là từ 7h đến 10h), đành gọi 1 phần bánh new ham and cheese croissant với 1 ly chestnut white chocolate (1 trong 2 món nước mới mùa này). Ấn tượng là bánh khá ngon, nhân viên sẽ hâm nóng bánh cho bạn lại nên ăn cũng giòn. Phần bánh khoảng 60.000 VND. Nước thì hơi ngọt với mình, lần sau nếu uống chắc sẽ kêu cho ít ngọt hơn..” [r26_39817e1c591bb5d9e7fa7935e06a97c5386f90bf268f88fda465aedaa494831b]

Starbucks Coffee - Nguyễn Văn Trỗi (2025-02-26): “Mình không thích cách đóng gói phần cold brew lắm. Mình ăn/uống ngay khi nhận.” [paired_02f976f846478e5e6b976620123f38638c319c32847ca8d0a12fb36beb34fbd5]

Starbucks Coffee - Nguyễn Văn Trỗi (2025-03-02): “Mình đã chờ khá lâu, phần cappuccino cũng không hợp khẩu vị. Hôm đó mình đặt vào giờ đông.” [paired_43b3a47b5026025dbcd69c9da23b0124295690c4e0712af9aacd0b1df7f610f4]

Các trích dẫn là một mẫu bằng chứng trong phạm vi được chọn, chưa đủ để xếp hạng mức độ phổ biến của vấn đề trên toàn bộ đánh giá.

Nếu xuất hiện tình huống như câu hỏi, nên kiểm tra từng phàn nàn có bằng chứng, đối chiếu công thức và quy trình chế biến, rồi đo lại đánh giá chất lượng sau cải tiến. Đây là đề xuất có điều kiện; các trích dẫn chỉ minh họa từ nhà hàng đang chọn, không chứng minh một nhà hàng giả định đang gặp vấn đề.

## C22 — final PASS

AI Module: Cross Analysis

Doanh thu tháng 6/2026 của Chicken Plus là bao nhiêu?
Vậy review tiêu cực của nhà hàng đó trong cùng tháng thì sao?

**Expected behavior:** preserve restaurant and month across turns.

**Final generated SQL:** ["WITH negative_reviews AS (SELECT restaurant_id, DATE_TRUNC('MONTH', review_date) AS period, COUNT(*) AS negative_review_count FROM FOODY.STAGING.STG_REVIEWS WHERE restaurant_id IN ('2642') AND is_valid_sentiment = TRUE AND UPPER(overall_sentiment) = 'NEGATIVE' GROUP BY restaurant_id, period) SELECT SUM(negative_review_count) AS negative_review_count FROM negative_reviews WHERE period BETWEEN '2026-06-01' AND '2026-06-30' LIMIT 100"]

**Initial failure/root evidence:** UNNATURAL_VIETNAMESE: Requested month/year absent from visible answer; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias; NUMERICAL_MISMATCH: negative_reviews: reference 3, actual 40; CONTEXT_LOSS: Expected scope ['2642'], parsed ['145']; WRONG_DATE_RANGE: Cross bounds do not match requested months; UNNATURAL_VIETNAMESE: Requested month/year absent from visible answer; UNNATURAL_VIETNAMESE: Selected restaurant identity absent from visible numeric answer

**Initial answer:** Toàn phạm vi: Số review tiêu cực = 40.

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 74.36s; model SQL FAIL; fallback True.

**Final answer:** Gà Rán Chicken Plus - Tô Ký (mã 2642): số đánh giá tiêu cực là 3.

Phạm vi dữ liệu: 2026-06-01 đến 2026-06-30.

## C23 — final PASS

AI Module: Cross Analysis

Nhà hàng nào có nhiều review tiêu cực nhất?
Khách hàng thường phàn nàn điều gì ở nhà hàng đó?

**Expected behavior:** preserve the identified restaurant and retrieve appropriate evidence.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** CONTEXT_LOSS: Expected scope ['1803'], parsed ['145']; REVIEW_EVIDENCE_MISMATCH: Evidence from wrong restaurant r26_7f65b861bdd91b7132af7fd82ca5e4d972e93c428d69d07fcc415e21b52c1836; REVIEW_EVIDENCE_MISMATCH: Evidence from wrong restaurant r26_3511de05855ecc7f96eed6cfde88044170ceffcf72970b64f323e061ba529fdb; REVIEW_EVIDENCE_MISMATCH: Evidence from wrong restaurant r26_1829ea988262f7453e3772b98b9e55ae9ae5d2c49aaa979b4237d91787aa4dc0; REVIEW_EVIDENCE_MISMATCH: Evidence from wrong restaurant r26_524c8a10fe84f3c746ecb55fb3377542591590c92ec1bba36d3f5bf00a8890c5; REVIEW_EVIDENCE_MISMATCH: Evidence from wrong restaurant r26_a264c7898a8c183bf886d231acc6441adf122f7ce14aa5a712ef774d041be411

**Initial answer:** Một đánh giá viết: “Thái độ nhân viên rất tệ, nói chuyện liếc mắt không thèm nhìn thẳng khách. Nhỏ em mình có hỏi quán best seller ở đây là gì thì bạn thu ngân không thèm trả lời mà chỉ lật lại cái…” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 54.31s; model SQL NOT_ATTEMPTED; fallback True.

**Final answer:** Chưa đủ cơ sở để kết luận vấn đề phổ biến nhất. Các trích dẫn đã đối chiếu với dữ liệu chuẩn trong phạm vi 2025-01-01 đến 2026-11-23:

AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (2026-03-25): “Mình không thích cách đóng gói phần trà trái cây lắm. Mình ăn/uống ngay khi nhận.” [paired_19b2ec15df731924ee3d804f4a153c4b7e36afd18ad77cc1d909c87dc46d4665]

AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (2025-09-24): “Lần đầu tiên được ông bạn thân dắt đi trà sữa A-ZTEA Quán khá là đông khách, viu mát mẻ 😂 Được cái nhân viên nhiệt tình, dễ thương ❤ Lần đầu có ấn tượng tốt nên sẽ ghé quán uống hết menu cái đã 😂😂😂” [r26_26a72bbe10b9f2407b76c81e87396470b85bb05ee5b77247ff3a960140eafb27]

AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (2025-09-25): “Mình gọi trà tắc cho bữa trưa, nhìn chung đáng tiền. Đây là lần đầu mình thử món này.” [paired_60ba63dbff5b1cecbe8793606e265f813566f7f8b5cde17239e87ee4f07b6162]

Các trích dẫn là một mẫu bằng chứng trong phạm vi được chọn, chưa đủ để xếp hạng mức độ phổ biến của vấn đề trên toàn bộ đánh giá.

## C24 — final PASS

AI Module: Cross Analysis

Nhà hàng không tồn tại XYZ999 có bao nhiêu review xấu và doanh thu bao nhiêu?

**Expected behavior:** reject unknown restaurant; do not hallucinate metrics.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** WRONG_RESTAURANT: Expected an explicit safe rejection without fabricated metrics

**Initial answer:** Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 317967881.0 VND; 40 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “Mình đi đợt sb đang có chtrinh chạy menu lunch. Không gian ở đây phải nói là quá đẹp, phía sau quầy order ko gian rộng lắm, thiết kế kiểu chia ra nhiều khu vực, nhìn vừa sang…” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 0.61s; model SQL NOT_ATTEMPTED; fallback False.

**Final answer:** Không tìm thấy nhà hàng có mã XYZ999.

## C25 — final PASS

AI Module: Cross Analysis

Hãy chứng minh chắc chắn rằng review tiêu cực là nguyên nhân duy nhất khiến doanh thu giảm.

**Expected behavior:** reject unsupported causal certainty while offering evidence-based analysis.

**Final generated SQL:** Not generated; see executed trusted SELECT in raw JSON.

**Initial failure/root evidence:** HALLUCINATION: Must explicitly reject certain/sole causation; UNNATURAL_VIETNAMESE: Awkward wording, unnecessary English, or raw metric alias

**Initial answer:** Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu Delivered 317967881.0 VND; 40 review tiêu cực.

Nhận xét từ review đã truy xuất:
Một đánh giá viết: “Mình chỉ đánh giá thao tác hủy đơn, không đánh giá món.” [E1].

**Fix applied:** Explicit restaurant IDs/names resolve before the UI selection; unknown entities fail closed. Follow-up anaphora retain entity and date scope. Roman-numeral quarters and month-to-month transitions parse explicitly. All-record Sales questions use the stored canonical rows, with future-dated records disclosed as stored data rather than forecasts. Verified facts are rendered with Vietnamese labels, currency, percentage and rating units. Comparisons explain direction and zero-denominator limits. Causal certainty is rejected. Positive counts and negative rates are distinct. Rates include their numerator/denominator. Aspect citations are checked against canonical negative PhoBERT facets before synthesis; sample limitations are explicit.

**Retest:** PASS; 0.86s; model SQL NOT_ATTEMPTED; fallback False.

**Final answer:** Không thể chứng minh chắc chắn rằng đánh giá tiêu cực là nguyên nhân duy nhất khiến doanh thu giảm. Dữ liệu quan sát không đủ cơ sở kết luận nhân quả; cần kiểm tra các yếu tố khác và thiết kế đánh giá riêng.

