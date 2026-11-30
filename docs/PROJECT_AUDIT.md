# Foody Intelligence — Audit dự án và kế hoạch nâng cấp

Ngày audit: 30/11/2026. Trạng thái: **kế hoạch đã duyệt, đang triển khai** (xem `CHANGELOG.md`). Mục 1–3 mô tả hiện trạng tại thời điểm audit.

## 1. Phạm vi và cách kiểm tra

| Đã làm | Chưa làm |
|---|---|
| Đọc Compose, Dockerfile, script PowerShell, luồng đặt món, đồng bộ, dbt, Cross Analysis, monitoring | Không đọc từng dòng phần giao diện, huấn luyện model, crawler, Databricks |
| Kiểm tra cú pháp 255 file Python: 0 lỗi | Chưa chạy lint (máy chưa có ruff) và test (không có bộ test) |
| `SHA256SUMS.txt`: không phát hiện file nào sai lệch | Chưa quét lỗ hổng thư viện và Docker image |
| Quét mẫu secret trong source (không quét `models/`, `data/`) | Chưa quét nội dung nhị phân (dump, parquet, sqlite) |
| Truy vấn chỉ đọc PostgreSQL của bản demo đang chạy | Chưa kết nối Snowflake, AWS |
| Đọc 2 file câu hỏi (file lỗi: đọc 500 dòng đầu và thống kê mã lỗi) | Chưa chạy lại 50 câu hỏi |

**Lưu ý:** các truy vấn và container được kiểm tra thuộc bản `foody-portable-demo` (image `20261123`), không phải bản source này (`20261128`). Bản source này chưa được khởi tạo.

## 2. Kiến trúc hiện tại

```
Ordering Web (Streamlit :8502) ─HTTP─> FastAPI (:8000) ─> PostgreSQL
                                          │                  │ trigger → online_event_outbox
Intelligence (Streamlit :8501) ───────────┼──────────────────┤
                                          │                  └─> Airflow ─> S3 ─> Snowflake RAW ─> dbt ─> STAGING/MART
                                          └─> Qwen (llama.cpp :8193), PhoBERT, MiniLM, BM25, Chroma
Prometheus (:9090) ─> API, Streamlit        Grafana (:3000) ─> Prometheus
```

- Đóng gói bằng Docker Compose; một image dùng chung cho backend, hai giao diện và `data-init`.
- Code được đóng vào image. `data/` được chép vào volume một lần; `models/` mount chỉ đọc.
- PostgreSQL khôi phục từ `bootstrap/foody.dump`.
- Intelligence đọc PostgreSQL. Snowflake chỉ phục vụ SQL của Cross Analysis khi `PORTABLE_CROSS_BACKEND=snowflake`, lỗi thì quay về PostgreSQL kèm thông báo.

### Model và dung lượng

| Thành phần | Dung lượng xấp xỉ |
|---|---|
| Qwen2.5-3B GGUF Q4_K_M | 2,0 GB |
| PhoBERT ABSA + relevance | 524 MB |
| MiniLM ONNX | 241 MB |
| Baseline TF-IDF | 1 MB |

`config/portable/model_manifest.json` đã có kích thước và SHA256 của 24 file model; có thể dùng lại cho việc tải từ S3.

## 3. Vấn đề phát hiện

Mức độ: **C** = chặn mục tiêu, **H** = cao, **M** = trung bình.

### 3.1 Đồng bộ dữ liệu (Phần 2)

| # | Mức | Vấn đề | Vị trí |
|---|---|---|---|
| D1 | C | Compose đặt cứng `FOODY_PUBLIC_SALES_MIN_SEQUENCE='0'`, code từ chối giá trị < 1. Task đẩy đơn hàng sẽ luôn lỗi | `docker-compose.portable.yml:379`, `src/ordering/sales_automation.py:20-22` |
| D2 | C | Nhánh nạp đánh giá phụ thuộc nhánh đơn hàng, nên bị chặn theo D1 | `review_dags/foody_cloud_incremental.py` |
| D3 | C | Preflight chặn database `FOODY`, bucket và tài khoản Snowflake của môi trường gốc; muốn dùng tài khoản dự án phải điều chỉnh rào chắn này một cách có kiểm soát. So sánh chuỗi chính xác nên cách viết khác của cùng tài khoản có thể không bị bắt | `src/portable/control.py:136-150` |
| D4 | H | Làm mới đơn hàng chỉ build `stg_orders`, `mart_daily_sales`, `mart_monthly_sales`. Hai bảng `mart_cross_analysis`, `mart_restaurant_performance` bị cũ | `src/ordering/sales_automation.py` (`refresh_marts`) |
| D5 | H | Đồng bộ đánh giá không làm mới mart nào | `src/ordering/review_automation.py` |
| D6 | H | Task đơn hàng và đánh giá ghi chung file trạng thái (`snowflake_load.json`, `outbox_export.json`); lần thành công sau có thể che lỗi trước | `src/monitoring/cloud_pipeline.py` |
| D7 | M | Trạng thái đơn viết hoa không thống nhất: `Delivered` (370.754), `Cancelled`, `Refunded`, `DELIVERED` (9), `CANCELLED` (3). Truy vấn phân biệt hoa thường sẽ bỏ sót gần hết dữ liệu | `fact_order`, view `ai_cross.orders` |
| D8 | M | Airflow chạy dbt bằng Python chính, nơi lockfile ghim `dbt-core==1.13.0b1` (bản beta); venv riêng ghim 1.11.11 | `requirements-portable-airflow.lock`, `scripts/run_restricted_dbt.py` |
| D9 | M | Mỗi lượt tối đa 100 sự kiện; `total_sales` trong mart gồm cả đơn hủy (doanh thu giao thành công nằm ở `delivered_revenue`) | `sales_automation.py`, dbt marts |

Phần đã có và nên giữ: outbox bằng trigger, S3 object bất biến, MERGE có chặn theo `event_sequence` (chống trùng, chống sự kiện cũ ghi đè), bảng audit và khóa pipeline.

**Độ trễ đồng bộ:** chưa đo được. Thiết kế đặt lịch 2 phút, cộng thời gian chạy task và dbt.

**Hiện trạng bản demo:** chế độ local, không có credentials cloud, DAG tạm dừng, chưa từng chạy, outbox 0 sự kiện.

### 3.2 Cross Analysis (Phần 3)

Báo cáo cũ ghi 49/50 PASS (còn C19 FAIL); ban đầu 44 câu lỗi. Các mã lỗi chính: câu chữ không tự nhiên (41 lượt), sai tổng hợp (37), sai trích dẫn review (11), sai chỉ số (7), sai khoảng ngày (3), sai số liệu (3), mất ngữ cảnh (1).

Đã đối chiếu một số đáp án với PostgreSQL: các số của C01, C02, C09, C11, C16, S01, S04 khớp dữ liệu. Tuy nhiên **không nên lấy 49/50 làm mốc**:

| # | Mức | Vấn đề |
|---|---|---|
| A1 | H | C06, C12, C21, C23 trả lời "chưa đủ cơ sở" kèm trích dẫn nhưng được chấm PASS. C21 hỏi đề xuất cải thiện mà không có đề xuất |
| A2 | H | Phạm vi không nhất quán: Sales cộng mọi bản ghi đến 31/12/2026 (gồm ngày tương lai); Cross dừng ở ngày hiện tại. Chicken Plus: 320.743.356 đ (S04) so với 320.437.084 đ (C16) |
| A3 | H | C01 chỉ tính nhà hàng đang chọn và bỏ sót đồng hạng (03/2025 và 07/2025 cùng 5 đánh giá). C11 lại hiểu câu hỏi tương tự theo toàn hệ thống (05/2026) |
| A4 | H | C19: nhãn model sai. Có 93 đánh giá tiêu cực mở đầu "Đơn bị hủy…" được gắn khía cạnh món ăn |
| A5 | H | So khớp chuỗi con không có ranh giới từ: "khuyến mãi" chứa `huy` nên bị hiểu là tỷ lệ hủy; "thời điểm" chứa `diem` nên bị hiểu là điểm đánh giá (`src/sales/cross_router.py`) |
| A6 | M | Một số luật regex khớp đúng cụm từ trong bộ test ("chung minh chac chan", "neu mot nha hang"). Cần bộ câu hỏi diễn đạt lại để đo khả năng tổng quát |
| A7 | M | Phần lớn đáp án đi qua đường dự phòng bằng luật, không qua Qwen. Các câu Sales dùng Qwen sinh SQL mất khoảng 23–52 giây trên CPU |
| A8 | M | C14 kết luận chung về giá chỉ từ một trích dẫn |
| A9 | M | Lỗi truy xuất và lỗi truy vấn bị gom thành thông báo chung, khó tìm nguyên nhân (`src/sales/cross_hybrid.py`) |

Chưa có bằng chứng cho thấy cần đổi model: nhiều lỗi nằm ở định tuyến, phạm vi dữ liệu, tổng hợp và nhãn.

### 3.3 Monitoring (Phần 4)

| # | Mức | Vấn đề |
|---|---|---|
| M1 | H | Prometheus chỉ thu thập API và Streamlit. Không có node-exporter, cAdvisor, kube-state-metrics, postgres-exporter |
| M2 | H | CPU/RAM đo bên trong container; không có Disk và tài nguyên từng container |
| M3 | H | Trang System Monitor không tự làm mới, không có "thời gian cập nhật" chung |
| M4 | H | Số request RAG, token, độ trễ lấy toàn bộ lịch sử SQLite nhưng hiển thị như hiện tại |
| M5 | H | Cảnh báo Airflow và quality gate dựa trên batch local, không theo dõi DAG cloud đang dùng |
| M6 | M | Trạng thái là HEALTHY/DEGRADED/DOWN, chưa theo Healthy/Warning/Critical; dịch vụ tùy chọn chưa bật hiện là DOWN |
| M7 | M | Không có Alertmanager; chưa có metric riêng cho Snowflake và dbt |

### 3.4 CI/CD, bảo mật, repository (Phần 1, 5, 6, 7)

| # | Mức | Vấn đề |
|---|---|---|
| R1 | C | Chưa có test, cấu hình lint, GitHub Actions, manifest Kubernetes, cơ chế tải model từ S3 |
| R2 | C | `.gitignore` chỉ loại `.env*`. Nếu commit ngay sẽ đẩy model, dữ liệu, dump |
| R3 | C | Thư mục đang nằm trong Git repo gốc ở thư mục home; cần `git init` riêng |
| R4 | H | `/ask`, `/ask-v3`, `/sales-ai`, `/cross-analysis` không có xác thực. An toàn khi chỉ mở loopback, không an toàn nếu public trên EC2 |
| R5 | H | Dockerfile ứng dụng không đặt `USER` (chạy bằng root) |
| R6 | M | `data/` và `bootstrap/` không nằm trong image; Kubernetes cần cơ chế cấp dữ liệu và seed database |
| R7 | M | Source chứa tên bucket và tài khoản của môi trường gốc (không phải mật khẩu); nên chuyển sang cấu hình |
| R8 | M | Qwen dùng giấy phép Qwen Research (phi thương mại); README giới hạn chia sẻ nội bộ |
| R9 | M | File thừa: `src/cloud_dbt.py.bak`. Script nhắc tới các file không tồn tại (`01_SETUP.ps1`, `05_DIAGNOSE.ps1`, compose GPU) |

Quét mẫu không phát hiện access key, private key hay token GitHub viết cứng trong phần source đã quét.

## 4. Kế hoạch triển khai

Đề xuất đổi thứ tự so với đề bài vì phụ thuộc kỹ thuật: CI cần repository; CD cần model trên S3.

| GĐ | Nội dung (phần trong đề) | Tiêu chí nghiệm thu |
|---|---|---|
| 0 | Dựng bản source này chạy local làm mốc; viết smoke test và unit test nền | Core healthy; test chạy được |
| 1 | Repository sạch (6, 7): `.gitignore`, `git init`, rà file staged, push **private** | Không có model, dữ liệu, secret, file Claude; tác giả đúng |
| 2 | CI (1): ruff, pytest, quét secret/dependency/image, build, push GHCR theo SHA | Workflow xanh; image tải được |
| 3 | S3 model (5): script đẩy lên, script tải có kiểm tra checksum, thử lại, không tải trùng | Test thiếu file, sai hash, mất S3 |
| 4 | CD (1): EC2, kind, Argo CD, manifests, health check, Secret ngoài Git | Commit mới tự đồng bộ; app healthy |
| 5 | Monitoring hạ tầng (1): Prometheus, Grafana, exporters, cảnh báo | Targets up; thử một cảnh báo |
| 6 | Đồng bộ Snowflake (2): sửa D1–D9, kiểm thử tạo/hủy/giao đơn | Không trùng; đối soát PostgreSQL = Snowflake; đo độ trễ thực |
| 7 | Cross Analysis (3): đáp án chuẩn bằng SQL độc lập, chạy mốc, sửa, chạy lại | `Cross_Analysis_Test_Report.docx` từ kết quả thật |
| 8 | System Monitor (4) | Nguồn thật, tự cập nhật, đánh dấu dữ liệu cũ |

Sau mỗi giai đoạn: chạy test, báo kết quả, cập nhật tài liệu và danh sách file đã sửa, chờ duyệt.

### Cách tính tỷ lệ Pass (đề xuất)

`Pass = số PASSED / tổng số câu`; PARTIAL không tính là Pass và được liệt kê riêng. Câu hỏi về doanh thu/đơn hàng phải khớp đúng số; câu định tính phải trả lời đúng điều được hỏi và có trích dẫn phù hợp. Chạy đủ 50 câu (25 Sales AI, 25 Cross Analysis) và báo tỷ lệ riêng từng nhóm.

## 5. Chi phí và tài nguyên AWS (chưa tạo gì)

| Tài nguyên | Đề xuất | Ghi chú |
|---|---|---|
| EC2 Ubuntu | tối thiểu 4 vCPU/16 GB (`t3.xlarge`); thoải mái hơn: 8 vCPU/32 GB | Chạy kind, Argo CD, monitoring, Airflow, Qwen, PhoBERT cùng lúc; 16 GB sẽ chật |
| EBS gp3 | 100 GB | Image, model, volume |
| S3 | khoảng 3–4 GB | Model và dữ liệu seed |
| IAM Role | gắn vào EC2, quyền theo prefix | Không dùng access key trên máy chủ |

Chi phí ước tính cho `t3.xlarge` chạy liên tục khoảng 150–200 USD/tháng, chưa tính EBS, IP và Snowflake. Đây là ước lượng, cần kiểm tra bảng giá trước khi tạo. Dừng máy khi không dùng sẽ giảm đáng kể.

Với kind, Pod cần quyền IAM qua instance metadata (hop limit ≥ 2) hoặc tải model ở máy host rồi mount vào node; đề xuất cách thứ hai.

## 6. Quyết định đã chốt (30/11/2026)

1. Thực hiện theo thứ tự giai đoạn ở mục 4.
2. Repository public để giám khảo truy cập.
3. Snowflake: dùng tài khoản đang dùng cho dự án.
4. AWS: region `ap-southeast-1`, EC2 `t3.xlarge`.
5. Model và dữ liệu lưu trên S3, không đưa lên GitHub. Hai file câu hỏi được đưa lên GitHub.
6. Cách truy cập web trên EC2 do nhóm triển khai chọn theo hướng ổn định và an toàn (đề xuất SSH tunnel).
