# Nhật ký thay đổi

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
