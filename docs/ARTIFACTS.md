# Model và dữ liệu trên AWS S3

Model, dữ liệu, database dump và ảnh món không nằm trong Git. Chúng được lưu trong một bucket S3 private và tải về khi khởi động.

## Cấu trúc bucket

```
s3://<bucket>/foody/<phiên bản>/
├── models/qwen_v3/            Qwen2.5-3B GGUF (khoảng 2,1 GB)
├── models/phobert_absa/       PhoBERT ABSA, relevance, tokenizer (khoảng 549 MB)
├── models/embeddings/         MiniLM ONNX (khoảng 252 MB)
├── models/*.joblib            Baseline TF-IDF (khoảng 1 MB)
├── data/foody/                Dữ liệu, chỉ mục BM25 và Chroma (khoảng 252 MB)
├── bootstrap/foody.dump       Database khởi tạo (khoảng 24 MB)
└── app/assets/                Ảnh món và ảnh bìa (khoảng 21 MB)
```

Tổng 93 file, khoảng 3,2 GB. Bucket chặn toàn bộ truy cập công khai, mã hóa SSE-S3, bật versioning, từ chối kết nối không mã hóa và tự hủy upload dở sau 3 ngày.

## Manifest

`config/portable/artifacts.json` ghi đường dẫn, kích thước và SHA256 của từng file. Manifest được commit và đóng vào image, nên mỗi image gắn với đúng một bộ model.

## Cách hoạt động khi tải

1. Kiểm tra file tại chỗ bằng kích thước và SHA256. File hợp lệ được giữ nguyên, không tải lại.
2. Chỉ khi thiếu hoặc sai mới gọi S3. Nếu mọi file hợp lệ thì khởi động được cả khi S3 không truy cập được.
3. Tải vào file `.part`, kiểm tra, rồi mới đổi tên. File hỏng không bao giờ thay thế file đích.
4. Lỗi tạm thời được thử lại tối đa 3 lần. Lỗi thiếu quyền, thiếu object hoặc thiếu credentials dừng ngay.
5. Thất bại thì trả mã lỗi khác 0 và dừng khởi động, kèm tên file và loại lỗi.

## Cấu hình trên máy Windows

Thêm vào `.env.portable`:

```
FOODY_ARTIFACT_BUCKET=<tên bucket>
FOODY_ARTIFACT_PREFIX=foody/20261128
FOODY_ARTIFACT_REGION=ap-southeast-1
FOODY_ARTIFACT_AWS_DIR=C:/Users/<tên>/.aws
```

`START_FOODY.ps1` tự chạy bước kiểm tra và tải trước khi khởi động. Credentials chỉ được mount chỉ đọc vào container tải một lần, không vào các dịch vụ đang chạy.

Máy mới chưa có file nào: file `.env.portable` được tạo ở lần chạy đầu (lần đó sẽ dừng vì thiếu model); điền cấu hình trên rồi chạy lại.

## Trên EC2 (giai đoạn 4)

Gắn IAM Role cho instance với quyền trong `devops/aws/artifacts-read-policy.json` (thay `REPLACE_BUCKET`), để trống `FOODY_ARTIFACT_AWS_DIR`:

```bash
docker run --rm --user 0 -v /srv/foody:/artifacts \
  -e FOODY_ARTIFACT_BUCKET=<tên bucket> -e FOODY_ARTIFACT_REGION=ap-southeast-1 \
  ghcr.io/toannct10/data_mlops_project-app:<sha> \
  python -m src.portable.artifacts download --root /artifacts
```

Chạy lệnh này trên máy host (không phải trong Pod). Container Docker lấy quyền của instance role qua metadata nên instance cần IMDSv2 hop limit bằng 2. Phần này chưa được thử trên EC2.

## Phát hành phiên bản mới

```bash
python -m src.portable.artifacts build-manifest --root . --version <phiên bản mới>
python -m src.portable.artifacts upload --root .     # cần quyền ghi S3
```

Đặt `FOODY_ARTIFACT_PREFIX=foody/<phiên bản mới>` và commit manifest. Model mới còn phải cập nhật `config/portable/model_manifest.json`.

## Lưu ý

- `data/` chỉ được chép vào Docker volume khi khởi tạo lần đầu; tải dữ liệu mới không tự cập nhật volume đã có.
- `bootstrap/foody.dump` chỉ được khôi phục vào volume PostgreSQL trống.
- Giấy phép model và dữ liệu vẫn áp dụng; xem `THIRD_PARTY_NOTICES.md`.
