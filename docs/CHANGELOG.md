# Nhật ký thay đổi

## 30/11/2026 — Giai đoạn 7 (Cross Analysis và báo cáo kiểm thử)

- File mới: `src/sales/complaints.py`, `scripts/ai_eval/`, `tests/test_question_routing.py`, `docs/AI_TESTING.md`, `docs/testing/Cross_Analysis_Test_Report.docx`.
- File sửa: `compound.py`, `cross_hybrid.py`, `cross_router.py`, `cross_sql.py`, `order_questions.py`, `text_to_sql.py`, `verified_simple.py` (trong `src/sales/`).
- Sửa lỗi: câu so sánh, xếp hạng, tỷ trọng bị trả bằng một con số; bỏ sót đồng hạng; câu "phàn nàn nhiều nhất" dựa trên vài đánh giá; đánh giá chỉ nói về hủy đơn bị tính là chê món ăn; so khớp chuỗi con; mất phạm vi ở câu nối tiếp; Qwen sinh JSON chậm do ràng buộc độ dài.
- Model không đổi.
- Kết quả: 50 câu gốc từ 60% lên 98% Pass; 15 câu diễn đạt lại từ 0% lên 60%. Bộ 50 câu đã dùng để sửa lỗi nên con số 98% lạc quan.

## 30/11/2026 — Giai đoạn 6, phần 4 (dừng sớm và kiểm thử hủy đơn)

- File sửa: `dags/` và `review_dags/foody_cloud_incremental.py`, `scripts/ci_check_dags.sh`.
- Task thiếu kết quả của bước trước nay dừng ngay thay vì thử lại khoảng 13 phút.
- Đã kiểm tra hủy đơn lúc đang chuẩn bị, đang giao, đã giao và đã hủy; đối soát khớp (xem `SYNC.md`).

## 30/11/2026 — Giai đoạn 6, phần 3 (kiểm thử thật và sửa mart)

- File sửa: bốn model mart dbt, `src/ordering/sales_automation.py`, `deploy/host/enable-sync.sh`, `tests/test_sync_pipeline.py`; thêm 4 test dbt trong `dbt_foody/foody_analytics/tests/`.
- Kết quả: 50 test đạt; dbt 23/23; đối soát PostgreSQL và Snowflake khớp; độ trễ trung bình khoảng 100 giây đến khi mart cập nhật (xem `SYNC.md`).

## 30/11/2026 — Giai đoạn 6, phần 2 (Airflow trên Kubernetes)

- Đã chạy SQL thiết lập `FOODY_PORTABLE`; kiểm tra bằng khóa: đủ bảng, quyền đúng, không đọc được database `FOODY` cũ.
- File mới: `deploy/k8s/airflow.yaml`, `deploy/k8s/network.yaml`, `deploy/host/enable-sync.sh`, `devops/aws/sync-events-policy.json`.
- Bật đồng bộ trên EC2: dbt lần đầu 19/19 đạt, preflight đạt.
- Lỗi phát hiện khi chạy thật: image Airflow thiếu `prometheus_client` nên không đẩy được sự kiện lên S3. Đã thêm thư viện; CI nay import cả các module mà task dùng.
- SQL thiết lập chạy toàn bộ bằng `ACCOUNTADMIN` để chạy lại được sau lần chạy dở.

## 30/11/2026 — Giai đoạn 6, phần 1 (sửa pipeline, chưa kết nối cloud)

- File mới: `src/snowflake_auth.py`, `sql/snowflake/portable_setup.sql`, `deploy/snowflake/prepare-setup.sh`, `tests/test_sync_pipeline.py`, `docs/SYNC.md`.
- Sửa lỗi: ngưỡng Sales bằng 0 làm luồng đơn hàng lỗi; đánh giá bị chặn bởi nhánh đơn hàng; hai mart tổng hợp không được làm mới; đánh giá bị đánh dấu đã đồng bộ trước khi dbt chạy; lần thành công che lần lỗi trong nhật ký trạng thái; Airflow chạy dbt bản beta (nay dùng venv bản ổn định); warehouse bị đánh thức mỗi 2 phút khi không có dữ liệu.
- Thêm: đăng nhập Snowflake bằng khóa; preflight dùng IAM Role, tên role cấu hình được, cho phép tài khoản dùng chung khi đặt cờ rõ ràng.
- File sửa: `review_dags/` và `dags/foody_cloud_incremental.py`, `src/ordering/*_automation.py`, `src/monitoring/cloud_pipeline.py`, `src/portable/control.py`, `src/cloud_incremental.py`, `src/sales/cross_sql.py`, `profiles.yml`, `docker-compose.portable.yml`, `.env.example`.
- Kiểm tra: 48 test đạt; DAG và `dbt parse` đạt trong image Airflow; luồng đặt, hủy, giao đơn và outbox đạt trên local.

## 30/11/2026 — Giai đoạn 5 (Prometheus và Grafana trên Kubernetes)

- File mới: `deploy/k8s/monitoring/`, `deploy/prepare-manifests.sh`, `docs/MONITORING.md`.
- File sửa: `.github/workflows/ci.yml`, `deploy/k8s/kustomization.yaml`, `deploy/host/bootstrap.sh` (mật khẩu Grafana), `deploy/aws/foody-cloud.ps1` (lệnh `monitoring`), `.gitignore`, `README.md`.
- Đã kiểm tra trên EC2: target, health check, luật cảnh báo, datasource và dashboard Grafana; thử một cảnh báo thật.
- Lỗi đã sửa: số liệu ổ đĩa trống do dùng mount `/` thay vì `/var`.
- Sau khi sửa: 14/14 target, ổ đĩa đo được 22,4%, 20 luật cảnh báo hợp lệ, không ô hạ tầng nào trống; đường hầm SSH tới Grafana và Prometheus trả 200.

## 30/11/2026 — Giai đoạn 4 (Kubernetes, Argo CD, EC2)

- File mới: `deploy/` (manifest, Argo CD, script máy chủ, script AWS), `docs/DEPLOY.md`.
- File sửa: `.github/workflows/ci.yml` (kiểm tra manifest và shell script, job cập nhật nhánh `deploy`), `README.md`, `docs/CI.md`.
- AWS: VPC riêng, security group, IAM role chỉ đọc artifact, key pair, EC2 `t3.xlarge` ổ 100 GB, Elastic IP.
- Đã kiểm tra: Argo CD `Synced Healthy`; hai trang HTTPS trả 401 khi thiếu hoặc sai mật khẩu, 200 khi đúng, WebSocket 101; cổng 8000, 5432, 8193, 8501, 8502, 6443, 9090 đóng; Pod không truy cập được metadata AWS; tự đồng bộ sau khi push; tắt và bật lại máy phục hồi đủ dịch vụ.
- Lỗi đã sửa: sai đường dẫn file chính sách IAM; lệnh `start` báo sẵn sàng quá sớm.
- Chưa kiểm tra: đặt món trên cloud, giao diện trên trình duyệt thật. Qwen chậm (xem `DEPLOY.md`).

## 30/11/2026 — Giai đoạn 3 (model và dữ liệu trên S3)

- File mới: `src/portable/artifacts.py`, `config/portable/artifacts.json` (93 file, 3,2 GB), `tests/test_artifacts.py`, `devops/aws/artifacts-read-policy.json`, `docs/ARTIFACTS.md`.
- File sửa: `docker-compose.portable.yml` (service `artifacts`, mount `app/assets`), `START_FOODY.ps1` (kiểm tra và tải trước khi khởi động), `portable_common.ps1` (thông báo lỗi), `.env.example`, `README.md`.
- AWS: tạo một bucket private ở `ap-southeast-1` (chặn public, SSE-S3, versioning, chỉ TLS, hủy upload dở sau 3 ngày); upload 93 file.
- Kiểm tra: 38 test đạt; tải vào volume trống 93/93 (192 giây trên máy phát triển); chạy lại khi không có mạng dùng lại 93/93 (11 giây); file hỏng được tải lại; mất mạng hoặc thiếu credentials thì dừng với mã lỗi; `START_FOODY.ps1` và `CHECK_FOODY.ps1` đạt.
- Sự cố khi upload: lần đầu dừng ở file lớn và công cụ che mất lỗi gốc; đã sửa xử lý lỗi, thêm thử lại, chạy tiếp thành công.
- Chưa kiểm tra: tải bằng IAM Role trên EC2.

## 30/11/2026 — Rút gọn CI

- Bỏ bước dọn ổ đĩa runner.
- `ci.yml` bỏ qua thay đổi chỉ gồm tài liệu; secret scan tách sang `secret-scan.yml` để vẫn quét mọi thay đổi.
- Sửa lệnh chạy test trong `README.md` (thêm kho gói PyTorch CPU).

## 30/11/2026 — Giai đoạn 2 (CI)

- File mới: `.github/workflows/ci.yml`, `ruff.toml`, `scripts/ci_check_dags.sh`, `docs/CI.md`.
- File sửa: `src/portable/control.py` và `src/ui/teammate_ordering/__init__.py` (ruff sửa dòng trống, thứ tự import), `README.md`.
- Chạy thử local trước khi push: ruff đạt; Compose và Prometheus hợp lệ; gitleaks không phát hiện; image app 22 test đạt và import API được; image Airflow qua `pip check` và import đủ DAG.
- Kết quả trên GitHub: xem tab Actions.

## 30/11/2026 — Giai đoạn 0 (mốc chạy thử) và 1 (repository)

### File đã sửa
| File | Thay đổi |
|---|---|
| `src/portable/control.py` | Rào chắn bucket/tài khoản so sánh bằng SHA256, không còn tên thật trong code |
| `src/cloud_incremental.py` | Bỏ tên bucket mặc định; phải cấu hình `FOODY_S3_BUCKET` |
| `.gitignore` | Loại secrets, model, dữ liệu, ảnh sản phẩm, file tạm, file trợ lý |

### File mới
`.gitattributes`, `README.md`, `docs/PROJECT_AUDIT.md`, `docs/CHANGELOG.md`, `pytest.ini`, `requirements-test.txt`, `tests/`.

### Kết quả kiểm tra
- pytest trong image ứng dụng: 22 passed; `pip check`: không có xung đột.
- Build image `foody-portable-final-app:20261128`: thành công.
- Chạy Core local (cổng thay thế, volume mới): `CHECK_FOODY.ps1` PASS; menu 3 nhà hàng trả về; Sales AI trả doanh thu 06/2026 của nhà hàng 2642 là 18.077.528 VND; PostgreSQL có 405.412 đơn, 20.865 đánh giá, outbox 0.
- Chưa kiểm tra: Qwen, Airflow, monitoring, đặt đơn, cloud.
