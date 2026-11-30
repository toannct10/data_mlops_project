# Foody Intelligence — portable nội bộ 28/11/2026

Một ZIP chứa source hiện tại, UI Ordering mới, relevance gate và PhoBERT UI đã sửa,
đủ model local và snapshot demo đã làm sạch. Chỉ chia sẻ nội bộ theo giấy phép kèm
THIRD_PARTY_NOTICES.md; không phải quyền phát hành công khai/thương mại.

## Yêu cầu và dung lượng
Windows x64, PowerShell 5.1/7, Docker Desktop đang chạy Linux containers/WSL2.
Không cần cài Python trên Windows. Lần đầu cần Internet để lấy public Docker base
images và Python packages đã pin. ZIP không chứa Docker image tar; Dockerfile và
lockfiles đã kèm. Không tải thêm model khi chạy: Qwen2.5-3B GGUF, MiniLM ONNX,
PhoBERT ABSA/tokenizer/relevance và hai baseline đều có checksum.

Model: 2.907 GB; cây giải nén khoảng 3.21 GB. App image khoảng 2.99 GB; Airflow
optional khoảng 3 GB, chưa kể PostgreSQL/Qwen/monitoring images, cache và volumes.
Dự trù ít nhất 25 GB trống nếu cùng ổ cho ZIP, giải nén, Docker và build cache;
nếu Docker đặt ổ khác, bảo đảm cả hai ổ có headroom. Đây là dự trù, không phải
minimum đã chứng nhận. Core được kiểm tra trên Docker allocation 7.4 GiB; khuyến
nghị máy 16 GB RAM và Docker 8 GB cho Core; Full AI nên Docker 16 GB. Full AI
minimum và CUDA chưa được chứng nhận; mặc định CPU, không tự khởi động Qwen.

## Giải nén và chạy
Đối chiếu SHA256 của ZIP với file .zip.sha256 được bàn giao qua nguồn tin cậy.
Giải nén một lần vào thư mục có quyền ghi bất kỳ; mở PowerShell tại thư mục chứa
START_FOODY.ps1. Không dùng lại .env hoặc Docker volumes của deployment khác.

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\START_FOODY.ps1 -Initialize
.\CHECK_FOODY.ps1
```

-Initialize là đồng ý khởi tạo CHỈ volumes portable mới từ seed sanitized kèm theo
và tạo hai operational feedback changes 011/012 trong database mới. Không chạy
migrations/seed trên deployment gốc. Nếu volume đã có, không restore lại.
Startup lần đầu sinh mật khẩu, invitation code, tracking key và operator token
ngẫu nhiên riêng, lưu .env.portable, không in ra màn hình; setup kiểm tra hashes
model và dừng rõ ràng nếu thiếu/hỏng, không thay model tự động.

```powershell
.\START_FOODY.ps1                      # lần sau, giữ nguyên dữ liệu
.\START_FOODY.ps1 -AI -Monitoring      # opt-in Qwen + Prometheus/Grafana
.\STOP_FOODY.ps1                      # stop, không xóa volume
```

Để xem mã mời/operator token CHỈ trên máy mình: mở `notepad .env.portable`.
Không chụp/chia sẻ file đó. Order Control yêu cầu operator token ở backend;
Ordering container không nhận operator token. Không mở port bằng router/tunnel
mặc định; mọi port publish chỉ loopback. Không có tunnel hoặc credentials gốc.

URLs mặc định: Ordering http://localhost:8502; Intelligence http://localhost:8501;
API/docs http://localhost:8000/docs; Qwen :8193 khi -AI; Prometheus :9090 và Grafana
:3000 khi -Monitoring; Airflow :8088 chỉ khi -CloudSync. Grafana/Airflow user admin,
mật khẩu sinh riêng trong .env.portable. PostgreSQL loopback :5433, Docker DNS
postgres. Có xung đột cổng: đổi PORTABLE_*_PORT trong .env.portable, không dừng
ứng dụng khác. Project cố định foody-portable-final; START/STOP/CHECK dùng chung
một env file, compose file, network và named volumes.

## Offline và Cloud
Core không cần AWS/Snowflake: BI local, menu/cart/order tracking/review persistence,
aspect predictions/relevance hoạt động với local artifacts; inference nặng cần RAM
thực. RAG/Dense/PhoBERT dùng model kèm; generation và Qwen Text-to-SQL cần -AI.
Nếu Qwen chưa chạy, đường fallback/giới hạn hiện có được giữ, không giả kết quả.

Cloud sync là ngoại lệ opt-in, không hoạt động offline. Cần một AWS bucket/prefix,
Snowflake ACCOUNT/warehouse/database/roles riêng đã được owner cấp quyền; account,
bucket và database accepted của tác giả bị chặn. Không nhập credentials production.
Owner phải review/provision RAW/STAGING/MART và roles FOODY_PIPELINE/FOODY_DBT/
FOODY_AI_READER từ bootstrap/cloud_owner_template.sql và SQL kèm, thay placeholders
trên bản được review; KHÔNG chạy tự động. Dữ liệu canonical cloud phải được owner
chuẩn bị riêng; ZIP không tự upload/reload CSV. Full cloud acceptance NOT TESTED.

Trong .env.portable tự cấu hình AWS_*/SNOWFLAKE_*, FOODY_S3_BUCKET/PREFIX (prefix
bắt đầu foody-portable), PORTABLE_MODE=cloud, PORTABLE_CLOUD_WRITES=true. Sau đó
nếu muốn Cross Analysis đọc Snowflake, đặt thêm PORTABLE_CROSS_BACKEND=snowflake.
Chạy START_FOODY.ps1 -CloudSync: preflight đọc kiểm tra target/roles/permissions,
preflight chạy trong ephemeral Airflow container; chỉ start Airflow với dedicated review DAG và các publisher Sales/Review scoped.
Không bật general incremental DAG hay backfill. Opt-in này cho phép ghi cloud
các event mới của bản portable; không dùng nếu owner chưa cấp quyền. STOP trước
khi đổi lại Local và đặt PORTABLE_MODE=local, PORTABLE_CLOUD_WRITES=false.
Local xóa credentials cloud khỏi effective container environment.

## Dữ liệu và kiểm chứng
Seed được tái sử dụng nguyên hash từ snapshot đã làm sạch 23/11: 405412 orders,
20865 reviews, 60267 aspects; 0 operational feedback/outbox ban đầu. Đây không
phải sao chép database live mới nhất. Nguồn/BM25/Chroma: 20490 documents, loại 40
contact-bearing documents, cùng ID/citation/restaurant mapping; không re-embed.
Các địa chỉ nhà hàng công khai được giữ; không có private delivery/contact records.

Đã thực thi: fresh staging Core restore/start, restricted DB role, loopback health,
menu/images/cart trên trình duyệt, political review -> Not Relevant trong BI,
source compilation, 80 tests PASS/1 SKIPPED, app/Airflow Docker build và pip check,
DAG parse Local/scoped Cloud không gọi network, accepted relevance inference.
Chạy lại START trên PowerShell 5.1 giữ nguyên volume. Các phép thử này trên máy
build; KHÔNG phải acceptance trên máy sạch khác. ZIP CRC/checksum/security được
kiểm tra sau khi tạo. Full Qwen/RAG generation, full PhoBERT parity và cloud writes
NOT TESTED vì bảo toàn tài nguyên/deployment đang chạy. Có cảnh báo sklearn
1.6.1 artifact / 1.7.2 runtime; không suy diễn accuracy từ smoke test.

Troubleshooting: CHECK_FOODY.ps1; `docker compose --env-file .env.portable -f
 docker-compose.portable.yml ps` và `logs --tail 80 rag-backend ordering-web
 streamlit`. Không đăng logs/env đầy đủ công khai. Không dùng down -v/prune/reset.
Nếu init bị gián đoạn, dừng và kiểm tra log; START không tự xóa/khởi tạo lại volume.

Ordering Web chỉ nhận API URL và các cờ giao diện, không nhận DB/Grafana/cloud
credentials hoặc operator token. AWS chỉ vào Airflow; Snowflake reader config chỉ
vào backend/BI khi Cloud được chọn rõ ràng. Local luôn xóa chúng khỏi environment.
