# Foody Intelligence

[![CI](https://github.com/toannct10/data_mlops_project/actions/workflows/ci.yml/badge.svg)](https://github.com/toannct10/data_mlops_project/actions/workflows/ci.yml)

Demo đặt món cho nhà hàng kèm phân tích doanh thu và đánh giá khách hàng bằng AI (Text-to-SQL, RAG, phân tích khía cạnh tiếng Việt).

```
Ordering Web ─> FastAPI ─> PostgreSQL ─> Intelligence (BI, System Monitor)
                               └─ outbox ─> Airflow ─> S3 ─> Snowflake ─> dbt   (tùy chọn, mặc định tắt)
```

Công nghệ: Streamlit, FastAPI, PostgreSQL, Qwen2.5-3B (llama.cpp), PhoBERT, MiniLM, BM25, Chroma, Airflow, Snowflake, dbt, Prometheus, Grafana, Docker Compose.

## Repository không chứa gì

Model, dữ liệu, database dump và ảnh sản phẩm **không có trên GitHub**:

| Đường dẫn | Nội dung |
|---|---|
| `models/` | Qwen GGUF, PhoBERT ABSA, MiniLM ONNX, baseline TF-IDF |
| `data/` | Dữ liệu và chỉ mục tìm kiếm |
| `bootstrap/foody.dump` | Database khởi tạo |
| `app/assets/` | Ảnh món và ảnh bìa |

Các thành phần này nằm trong một bucket S3 **private** và được tải tự động khi khởi động nếu đã cấu hình quyền truy cập. Không có quyền vào bucket thì chỉ clone repository sẽ **chưa chạy được hệ thống**.

## Chạy local khi đã có đủ model và dữ liệu

Windows, PowerShell, Docker Desktop. Xem hướng dẫn chi tiết trong [README_START_HERE.md](README_START_HERE.md).

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\START_FOODY.ps1 -Initialize   # lần đầu
.\CHECK_FOODY.ps1
.\STOP_FOODY.ps1
```

## Kiểm thử

Test chạy được mà không cần model hay dữ liệu:

```bash
# Linux, Python 3.12. torch bản CPU nằm ở kho gói riêng của PyTorch.
pip install --extra-index-url https://download.pytorch.org/whl/cpu \
  -r requirements-portable-app.lock -r requirements-test.txt
python -m pytest
```

## Nguồn dữ liệu và mô hình

| Nội dung | Nguồn |
|---|---|
| ABSA/review | [ds4v/absa-vlsp-2018](https://github.com/ds4v/absa-vlsp-2018) |
| Tin tức đối chứng | [vanhai123/vietnamese-news-dataset](https://huggingface.co/datasets/vanhai123/vietnamese-news-dataset): file `news_dataset.csv`, cột `content` và `label` |
| PhoBERT | [vinai/phobert-base-v2](https://huggingface.co/vinai/phobert-base-v2) |
| Điều kiện sử dụng dữ liệu VLSP | [vlsp.org.vn/resources-vlsp2018](https://vlsp.org.vn/resources-vlsp2018) |

## Tài liệu

- [Bộ 50 câu hỏi kiểm thử AI](ALL_50_AI_QUESTIONS.md) và [các câu từng trả lời sai](AI_FAILED_QUESTIONS.md) (kết quả của lần chạy trước, chưa được kiểm chứng lại)

## Giấy phép

Xem [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Qwen2.5-3B dùng Qwen Research License (phi thương mại). Việc công khai source code không cấp quyền phân phối model hay dữ liệu.
