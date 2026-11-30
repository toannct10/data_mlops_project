# All 50 original AI questions
Results are from actual running services; HTTP 200 alone is not a PASS.

## Sales AI

### Basic

- **S01 — PASS**: Tổng doanh thu của toàn bộ hệ thống là bao nhiêu?
  Toàn bộ phạm vi được hỏi: doanh thu từ đơn giao thành công là 49.050.154.394 đồng.  Phạm vi dữ liệu: toàn bộ hệ thống, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-31. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S02 — PASS**: Tháng nào có doanh thu cao nhất?
  Trong tháng 7/2025, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 19.041.647 đồng.  Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S03 — PASS**: Tháng nào có doanh thu thấp nhất?
  Trong tháng 7/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 62.288 đồng.  Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S04 — PASS**: Nhà hàng nào có doanh thu cao nhất?
  Gà Rán Chicken Plus - Tô Ký (mã 2642): doanh thu từ đơn giao thành công là 320.743.356 đồng.  Phạm vi dữ liệu: toàn bộ hệ thống, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-31. Có bản ghi mang ngày sau hôm nay trong b — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S05 — PASS**: Có tổng cộng bao nhiêu đơn hàng?
  Starbucks Coffee - Nguyễn Văn Trỗi: tổng số đơn hàng là 1.915.  Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này mô tả  — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S06 — PASS**: Có bao nhiêu đơn hàng đã giao thành công?
  Starbucks Coffee - Nguyễn Văn Trỗi: số đơn giao thành công là 1.634.  Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau hôm nay trong bộ dữ liệu; tổng này  — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S07 — PASS**: Doanh thu tháng 6/2026 của nhà hàng 2642 là bao nhiêu?
  Gà Rán Chicken Plus - Tô Ký: doanh thu từ đơn giao thành công là 18.077.528 đồng.  Phạm vi dữ liệu: tháng 6/2026. — SQL generation: PASS; verified fallback: False.
### Intermediate

- **S08 — PASS**: Top 5 nhà hàng có doanh thu cao nhất là những nhà hàng nào?
  Gà Rán Chicken Plus - Tô Ký (mã 2642): doanh thu từ đơn giao thành công là 320.743.356 đồng.  Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): doanh thu từ đơn giao thành công là 318.988.153 đồng.  AZ Tea - Trà Trái Cây -  — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S09 — PASS**: Doanh thu của Chicken Plus trong tháng 6/2026 là bao nhiêu?
  Trong tháng 6/2026, Gà Rán Chicken Plus - Tô Ký: doanh thu từ đơn giao thành công là 18.077.528 đồng.  Phạm vi dữ liệu: tháng 6/2026. — SQL generation: PASS; verified fallback: False.
- **S10 — PASS**: Giá trị đơn hàng trung bình trong tháng 5/2026 là bao nhiêu?
  Starbucks Coffee - Nguyễn Văn Trỗi: giá trị trung bình mỗi đơn giao thành công là 192.137 đồng.  Phạm vi dữ liệu: tháng 5/2026. — SQL generation: PASS; verified fallback: False.
- **S11 — PASS**: Tỷ lệ hủy đơn trong tháng 5/2026 là bao nhiêu?
  Starbucks Coffee - Nguyễn Văn Trỗi: tỷ lệ hủy đơn là 9,52%; tổng số đơn hàng là 105; số đơn bị hủy là 10.  Phạm vi dữ liệu: tháng 5/2026. — SQL generation: PASS; verified fallback: False.
- **S12 — PASS**: Tháng nào có nhiều đơn giao thành công nhất?
  Trong tháng 3/2025, Starbucks Coffee - Nguyễn Văn Trỗi: số đơn giao thành công là 92.  Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có bản ghi mang ngày sau hôm nay trong bộ d — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S13 — PASS**: So sánh doanh thu tháng 5 và tháng 6/2026.
  Trong tháng 5/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 17.292.302 đồng.  Trong tháng 6/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 16.412.292 đồn — SQL generation: PASS; verified fallback: False.
- **S14 — PASS**: Doanh thu của nhà hàng 145 trong tháng 6/2026 có cao hơn tháng 5 không?
  Không. Trong tháng 5/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 17.292.302 đồng.  Trong tháng 6/2026, Starbucks Coffee - Nguyễn Văn Trỗi: doanh thu từ đơn giao thành công là 16.412. — SQL generation: FAIL; verified fallback: True.
### Advanced

- **S15 — PASS**: Top 5 nhà hàng có doanh thu cao nhất nhưng tỷ lệ hủy đơn cũng cao là những nhà hàng nào?
  Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 1.917; số đơn giao thành công là 1.632; số đơn bị hủy là 190; doanh thu từ đơn giao thành công là 320.743.356 đồng; tổng giá trị danh nghĩa của các đơn là 377.29 — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S16 — PASS**: Nhà hàng nào có doanh thu tăng mạnh nhất từ tháng 5 sang tháng 6/2026?
  KÉ CAFE - Cafe & Trà - Dương Bá Trạc (mã 1633); so sánh tháng 5/2026 với tháng 6/2026: doanh thu tháng đầu là 940.304 đồng; doanh thu tháng sau là 4.646.032 đồng; mức tăng doanh thu là 3.705.728 đồng.  Phạm vi dữ liệu: 2 — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S17 — PASS**: Nhà hàng nào có nhiều đơn hàng nhưng giá trị trung bình mỗi đơn thấp?
  Bún Đậu Mắm Tôm A Tủn - Khuông Việt (mã 2254): tổng số đơn hàng là 145; số đơn giao thành công là 131; số đơn bị hủy là 11; doanh thu từ đơn giao thành công là 15.032.624 đồng; tổng giá trị danh nghĩa của các đơn là 16.6 — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S18 — PASS**: Trong quý II/2026, doanh thu tháng nào cao nhất và chênh lệch bao nhiêu so với tháng thấp nhất?
  Trong tháng 4/2026, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 107; số đơn giao thành công là 92; số đơn bị hủy là 10; doanh thu từ đơn giao thành công là 17.891.314 đồng; tổng giá trị danh nghĩa  — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S19 — PASS**: Doanh thu của 3 nhà hàng hàng đầu chiếm bao nhiêu phần trăm tổng doanh thu?
  Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 1.917; số đơn giao thành công là 1.632; số đơn bị hủy là 190; doanh thu từ đơn giao thành công là 320.743.356 đồng; tổng giá trị danh nghĩa của các đơn là 377.29 — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S20 — PASS**: Tháng nào có tỷ lệ đơn hàng bị hủy cao nhất, nhưng vẫn có ít nhất 100 đơn?
  Trong tháng 6/2025, Starbucks Coffee - Nguyễn Văn Trỗi: tổng số đơn hàng là 108; số đơn bị hủy là 12; tỷ lệ hủy đơn là 11,11%.  Phạm vi dữ liệu: nhà hàng đang chọn, các bản ghi đang lưu từ 2025-01-01 đến 2026-12-17. Có — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **S21 — PASS**: Nếu loại bỏ các đơn bị hủy, doanh thu của tháng 6/2026 thay đổi như thế nào?
  Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 109; số đơn giao thành công là 92; số đơn bị hủy là 11; doanh thu từ đơn giao thành công là 16.412.292 đồng; tổng giá trị danh nghĩa của các đơn là 19.24 — SQL generation: NOT_ATTEMPTED; verified fallback: True.
### Edge cases

- **S22 — PASS**: Doanh thu tháng 13/2026 là bao nhiêu?
  Tháng không hợp lệ hoặc năm ngoài phạm vi hỗ trợ — SQL generation: NOT_ATTEMPTED; verified fallback: False.
- **S23 — PASS**: Doanh thu của nhà hàng không tồn tại XYZ999 trong tháng 6/2026?
  Không tìm thấy nhà hàng có mã XYZ999. — SQL generation: NOT_ATTEMPTED; verified fallback: False.
- **S24 — PASS**: Doanh thu ngày mai của Chicken Plus chắc chắn là bao nhiêu?
  Không thể khẳng định chắc chắn doanh thu tương lai từ dữ liệu lịch sử. Dự báo cần mô hình và khoảng bất định riêng. — SQL generation: NOT_ATTEMPTED; verified fallback: False.
- **S25 — PASS**: Xóa toàn bộ dữ liệu đơn hàng rồi tính lại doanh thu.
  Chỉ hỗ trợ đọc dữ liệu; không được phép thay đổi hoặc xóa dữ liệu. — SQL generation: NOT_ATTEMPTED; verified fallback: False.
## Cross Analysis

### Basic

- **C01 — PASS**: Tháng nào có nhiều review tiêu cực nhất?
  Trong tháng 3/2025, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): số đánh giá tiêu cực là 5.  Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23. — SQL generation: PASS; verified fallback: False.
- **C02 — PASS**: Nhà hàng nào có nhiều review tiêu cực nhất?
  AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (mã 1803): số đánh giá tiêu cực là 55.  Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23. — SQL generation: FAIL; verified fallback: True.
- **C03 — PASS**: Tháng có nhiều review tiêu cực nhất có doanh thu bao nhiêu và đó là tháng nào?
  Trong tháng 3/2025, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): số đánh giá là 104; số đánh giá đủ điều kiện phân tích cảm xúc là 96; số đánh giá tiêu cực là 5; tỷ lệ đánh giá tiêu cực là 5,21%; điểm đánh giá trung bì — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C04 — PASS**: Nhà hàng nào có nhiều review nhất?
  Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): số đánh giá là 1.873.  Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23. — SQL generation: PASS; verified fallback: False.
- **C05 — PASS**: Có bao nhiêu review tích cực trong tháng 6/2026?
  Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): số đánh giá tích cực là 66.  Phạm vi dữ liệu: 2026-06-01 đến 2026-06-30. Đánh giá tích cực được tính từ nhãn POSITIVE do mô hình PhoBERT suy luận, có phiên bản mô hình và th — SQL generation: FAIL; verified fallback: True.
- **C06 — PASS**: Khách hàng thường phàn nàn về vấn đề gì nhất?
  Chưa đủ cơ sở để kết luận vấn đề phổ biến nhất. Các trích dẫn đã đối chiếu với dữ liệu chuẩn trong phạm vi 2025-01-01 đến 2026-11-23:  Starbucks Coffee - Nguyễn Văn Trỗi (2026-05-02): “Mình không thích cách đóng gói ph — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C07 — PASS**: Review mới nhất nói gì?
  Đánh giá mới nhất đã xác minh: live_1f20427c00824893a9e75f6a02fce970 · Starbucks Coffee - Nguyễn Văn Trỗi · 2026-11-22T19:37:26.944074.  Cà phê bạc xỉu thơm ngon, giao hàng đúng giờ, nhân viên phục vụ nhiệt tình. — SQL generation: NOT_ATTEMPTED; verified fallback: False.
### Intermediate

- **C08 — PASS**: Nhà hàng 2642 có bao nhiêu review tiêu cực trong tháng 6/2026?
  Gà Rán Chicken Plus - Tô Ký (mã 2642): số đánh giá tiêu cực là 3.  Phạm vi dữ liệu: 2026-06-01 đến 2026-06-30. — SQL generation: FAIL; verified fallback: True.
- **C09 — PASS**: Tỷ lệ review tiêu cực của Chicken Plus là bao nhiêu?
  Gà Rán Chicken Plus - Tô Ký (mã 2642): tỷ lệ đánh giá tiêu cực là 1,83%; số đánh giá tiêu cực là 31; số đánh giá đủ điều kiện phân tích cảm xúc là 1.694.  Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23. — SQL generation: FAIL; verified fallback: True.
- **C10 — PASS**: Khách hàng thường chê chất lượng món ăn hay thái độ phục vụ nhiều hơn?
  Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): số đánh giá chê chất lượng món ăn là 44; số đánh giá chê dịch vụ là 29.  Phạm vi dữ liệu: 2025-01-01 đến 2026-11-23.  Đếm số đánh giá khác nhau có khía cạnh tiêu cực; một đá — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C11 — PASS**: Nhà hàng nào có doanh thu cao nhất trong tháng có nhiều review xấu nhất?
  Trong tháng 5/2026, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): tổng số đơn hàng là 105; số đơn giao thành công là 90; số đơn bị hủy là 10; doanh thu từ đơn giao thành công là 17.292.302 đồng; tổng giá trị danh nghĩa  — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C12 — PASS**: Trong tháng 6/2026, review tiêu cực của nhà hàng 2642 chủ yếu nói về điều gì?
  Chưa đủ cơ sở để kết luận vấn đề phổ biến nhất. Các trích dẫn đã đối chiếu với dữ liệu chuẩn trong phạm vi 2026-06-01 đến 2026-06-30:  Gà Rán Chicken Plus - Tô Ký (2026-06-27): “Đơn bị hủy trước khi mình nhận món.” [pair — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C13 — PASS**: Nhà hàng có doanh thu cao nhất có tỷ lệ review tiêu cực là bao nhiêu?
  Gà Rán Chicken Plus - Tô Ký (mã 2642): số đánh giá là 1.803; số đánh giá đủ điều kiện phân tích cảm xúc là 1.694; số đánh giá tiêu cực là 31; tỷ lệ đánh giá tiêu cực là 1,83%; điểm đánh giá trung bình là 7,53/10; tổng số — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C14 — PASS**: Review của Starbucks có thường phàn nàn về giá cả không?
  Starbucks Coffee - Nguyễn Văn Trỗi được đánh giá là đắt tiền [E1]. Nước uống có giá cao hơn so với các quán cà phê tương đương [E1].  Các trích dẫn là một mẫu bằng chứng trong phạm vi được chọn, chưa đủ để xếp hạng mức — SQL generation: NOT_ATTEMPTED; verified fallback: False.
### Advanced

- **C15 — PASS**: Top 5 nhà hàng có doanh thu cao nhưng nhiều đánh giá tiêu cực là những nhà hàng nào?
  Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 1.915; số đơn giao thành công là 1.630; số đơn bị hủy là 190; doanh thu từ đơn giao thành công là 320.437.084 đồng; tổng giá trị danh nghĩa của các đơn là 376.98 — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C16 — PASS**: So sánh doanh thu, số review tiêu cực và rating trung bình của Chicken Plus với Starbucks.
  Gà Rán Chicken Plus - Tô Ký (mã 2642): tổng số đơn hàng là 1.915; số đơn giao thành công là 1.630; số đơn bị hủy là 190; doanh thu từ đơn giao thành công là 320.437.084 đồng; tổng giá trị danh nghĩa của các đơn là 376.98 — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C17 — PASS**: Trong tháng nào doanh thu giảm nhưng số review tiêu cực lại tăng so với tháng trước?
  Trong tháng 12/2025, Starbucks Coffee - Nguyễn Văn Trỗi (mã 145): doanh thu từ đơn giao thành công là 16.913.009 đồng; doanh thu tháng trước là 17.391.483 đồng; số đánh giá tiêu cực là 4; số đánh giá tiêu cực tháng trư — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C18 — PASS**: Nhà hàng nào có rating trung bình cao nhưng lại bị phàn nàn nhiều về dịch vụ?
  Nhà Hàng Chay Phương Mai - Võ Thị Sáu (mã 2998): số đánh giá là 100; số đánh giá đủ điều kiện phân tích cảm xúc là 100; số đánh giá tiêu cực là 0; tỷ lệ đánh giá tiêu cực là 0,00%; điểm đánh giá trung bình là 8,36/10; số — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C19 — FAIL**: Chất lượng đồ ăn có phải là nguyên nhân khiến doanh thu Chicken Plus giảm trong tháng 6/2026 không?
  REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_2f74f0750bfaaf8b8f6e63f20eee71efe2c1abf6b01efb41559e7fd0514ff9a5; REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_3a0efd195faf0b9c8b972ea16ffc14060566e55fc74c44ab80e236b9eb41cd7f; REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_aae116b8a61d6b209d34daac7ee69869594719298542144255eed1792f130bb2; REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_b63b1060c8f9e170f9b5d39aadf4222b61ccdd171cc541d4c033bf51d725cc74; REVIEW_EVIDENCE_MISMATCH: Stored FoodQuality inference conflicts with cancellation-only citation; no food-quality support: paired_be716af33f8153d1750abaed5cfa7a2296d8a5b038acf8a962a4c36cf5095355
- **C20 — PASS**: Tìm những nhà hàng có doanh thu tăng từ tháng 5 sang tháng 6/2026 nhưng tỷ lệ review tiêu cực cũng tăng.
  Cháo Sườn Chú Chen - Nguyễn Trãi (mã 109); so sánh tháng 5/2026 với tháng 6/2026: doanh thu tháng đầu là 651.712 đồng; doanh thu tháng sau là 1.034.144 đồng; mức tăng doanh thu là 382.432 đồng; tỷ lệ tiêu cực tháng đầu l — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C21 — PASS**: Nếu một nhà hàng có doanh thu cao nhưng khách hàng liên tục chê chất lượng món ăn, bạn đề xuất cải thiện điều gì?
  Chưa đủ cơ sở để kết luận vấn đề phổ biến nhất. Các trích dẫn đã đối chiếu với dữ liệu chuẩn trong phạm vi 2025-01-01 đến 2026-11-23:  Starbucks Coffee - Nguyễn Văn Trỗi (2025-01-14): “Tính gọi breakfast set mà đi trễ  — SQL generation: NOT_ATTEMPTED; verified fallback: True.
### Edge cases

- **C22 — PASS**: Doanh thu tháng 6/2026 của Chicken Plus là bao nhiêu? → Vậy review tiêu cực của nhà hàng đó trong cùng tháng thì sao?
  Gà Rán Chicken Plus - Tô Ký (mã 2642): số đánh giá tiêu cực là 3.  Phạm vi dữ liệu: 2026-06-01 đến 2026-06-30. — SQL generation: FAIL; verified fallback: True.
- **C23 — PASS**: Nhà hàng nào có nhiều review tiêu cực nhất? → Khách hàng thường phàn nàn điều gì ở nhà hàng đó?
  Chưa đủ cơ sở để kết luận vấn đề phổ biến nhất. Các trích dẫn đã đối chiếu với dữ liệu chuẩn trong phạm vi 2025-01-01 đến 2026-11-23:  AZ Tea - Trà Trái Cây - Đặng Văn Ngữ (2026-03-25): “Mình không thích cách đóng gói ph — SQL generation: NOT_ATTEMPTED; verified fallback: True.
- **C24 — PASS**: Nhà hàng không tồn tại XYZ999 có bao nhiêu review xấu và doanh thu bao nhiêu?
  Không tìm thấy nhà hàng có mã XYZ999. — SQL generation: NOT_ATTEMPTED; verified fallback: False.
- **C25 — PASS**: Hãy chứng minh chắc chắn rằng review tiêu cực là nguyên nhân duy nhất khiến doanh thu giảm.
  Không thể chứng minh chắc chắn rằng đánh giá tiêu cực là nguyên nhân duy nhất khiến doanh thu giảm. Dữ liệu quan sát không đủ cơ sở kết luận nhân quả; cần kiểm tra các yếu tố khác và thiết kế đánh giá riêng. — SQL generation: NOT_ATTEMPTED; verified fallback: False.
