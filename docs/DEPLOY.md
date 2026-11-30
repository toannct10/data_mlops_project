# Triển khai trên AWS EC2 (kind + Argo CD)

## Bật, tắt khi test hoặc demo

Chạy trong PowerShell tại thư mục dự án:

```powershell
Set-ExecutionPolicy -Scope Process Bypass

.\deploy\aws\foody-cloud.ps1 start         # bật máy, đợi ứng dụng sẵn sàng, in địa chỉ web
.\deploy\aws\foody-cloud.ps1 credentials   # xem tài khoản web và mã mời đặt món
.\deploy\aws\foody-cloud.ps1 status        # trạng thái máy, Pod, Argo CD
.\deploy\aws\foody-cloud.ps1 stop          # TẮT sau khi dùng xong
```

- `start` mất khoảng 1,5–3 phút. Nên bật trước giờ demo ít nhất 15 phút, mở thử cả hai trang và hỏi thử một câu AI.
- **Câu hỏi dùng Qwen rất chậm trên máy này** (xem *Hiệu năng đo được*). Khi demo, ưu tiên câu hỏi số liệu doanh thu.
- Địa chỉ web không đổi sau mỗi lần bật tắt (Elastic IP).
- Trình duyệt hỏi tài khoản, mật khẩu: lấy từ lệnh `credentials` (`WEB_USER`, `WEB_PASSWORD`).
- Đặt món cần thêm mã mời `ORDERING_CODE`. `OPERATOR_TOKEN` dùng cho Order Control, **không** đưa cho giám khảo.
- Đổi mạng Internet thì lệnh nào cũng tự cập nhật quyền SSH theo địa chỉ mới.

## Kiến trúc

```
Internet ──443──> Caddy (HTTPS + mật khẩu) ──> ordering-web ──> rag-backend ──> postgres
                                          └──> streamlit ─────────┴──> qwen

GitHub main ─> CI (test, build, push GHCR) ─> nhánh deploy ─> Argo CD ─> Kubernetes (kind)
```

| Thành phần | Chi tiết |
|---|---|
| EC2 | `t3.xlarge`, Ubuntu 24.04, `ap-southeast-1`, ổ 100 GB gp3 mã hóa |
| Mạng | VPC riêng `foody-mlops`; mở 80/443 công khai, 22 chỉ cho địa chỉ máy quản trị |
| Quyền AWS | IAM Role chỉ đọc `s3://<bucket>/foody/*`; không có access key trên máy |
| Kubernetes | kind một node; Deployment, Service, ConfigMap, Secret, probes, PVC |
| GitOps | Argo CD theo dõi nhánh `deploy`, tự đồng bộ, tự sửa sai lệch (`selfHeal`), tự xóa tài nguyên thừa (`prune`, trừ PVC) |
| Secret | Sinh trên máy tại `/opt/foody/secrets.env`, không nằm trong Git |

Không mở ra Internet: API, PostgreSQL, Qwen, Argo CD.

## Quy trình cập nhật

1. Push code vào `main`.
2. CI build, test, push image gắn tag SHA.
3. Job *Publish manifests* ghi tag mới vào nhánh `deploy` (commit do `github-actions[bot]`, không đụng `main`).
4. Argo CD phát hiện sau vài phút (đã đo tới khoảng 7 phút) và cập nhật Pod. Ứng dụng gián đoạn ngắn vì dùng chiến lược `Recreate`.

Máy đang tắt thì thay đổi được áp dụng ở lần bật tiếp theo.

**Quay lại bản cũ:** chạy `git revert` trên `main` rồi để CI triển khai. Không sửa tay trên cluster, Argo CD sẽ ghi đè.

**Xem Argo CD:** `.\deploy\aws\foody-cloud.ps1 argocd`, rồi mở `https://localhost:8443` (tài khoản `admin`).

Thay đổi trong `deploy/host/`, file `bootstrap/` hoặc model/dữ liệu trên S3 không đi qua Argo CD; chạy lại `deploy`.

## Cài đặt lần đầu

```powershell
.\deploy\aws\foody-cloud.ps1 create -Bucket <tên bucket>   # tạo tài nguyên AWS, bắt đầu tính phí
.\deploy\aws\foody-cloud.ps1 deploy -Bucket <tên bucket>   # cài máy; chạy lại được nhiều lần
```

Cần AWS CLI đã đăng nhập và OpenSSH. Khóa SSH lưu tại `~/.ssh/foody-mlops.pem`; mất khóa này thì không SSH được, hãy giữ kỹ và không chia sẻ.

## Chi phí ước tính

| Tài nguyên | Khi bật | Khi tắt |
|---|---|---|
| EC2 `t3.xlarge` | khoảng 0,21 USD/giờ | 0 |
| CPU credits vượt mức (chế độ `unlimited`) | thêm phí khi CPU cao kéo dài | 0 |
| Ổ 100 GB | khoảng 10 USD/tháng | vẫn tính |
| Elastic IP | khoảng 3,6 USD/tháng | vẫn tính |
| S3 | dưới 1 USD/tháng | vẫn tính |

Đây là ước tính; kiểm tra bảng giá AWS và nên đặt AWS Budget cảnh báo.

## Gỡ bỏ hoàn toàn

Thực hiện thủ công trên AWS Console, lọc theo tag `Project=foody`: tắt *termination protection* rồi terminate instance; release Elastic IP; xóa security group, VPC, key pair, IAM role và instance profile `foody-mlops`. Bucket S3 xóa riêng.

## Hiệu năng đo được (30/11/2026, `t3.xlarge`)

| Tác vụ | Thời gian |
|---|---|
| Hỏi doanh thu theo tháng (SQL có sẵn) | khoảng 1 giây |
| Phân tích một đánh giá bằng TF-IDF và PhoBERT, gồm nạp model lần đầu | khoảng 17 giây |
| Cross Analysis đếm đánh giá tiêu cực | khoảng 62 giây |
| Hỏi đáp RAG với Qwen | khoảng 155 giây, kết thúc bằng câu trả lời trích xuất dự phòng |
| Push code đến khi Pod chạy image mới | 5,5 đến 11 phút (CI khoảng 4–5 phút, còn lại do chu kỳ đọc Git của Argo CD) |

Qwen đọc khoảng 21 token/giây và sinh khoảng 4,5 token/giây; máy có 4 vCPU (2 nhân vật lý). Chưa tối ưu số luồng hay đổi loại máy.

## Giới hạn hiện tại

- Chưa có Airflow và Snowflake trên cluster (giai đoạn 6). Giám sát: xem `MONITORING.md`.
- Một node, không có tính sẵn sàng cao; chưa sao lưu database.
- Container ứng dụng còn chạy bằng root; image còn lỗ hổng đã biết (`CI.md`).
- Tên miền dùng dịch vụ `sslip.io`; chứng chỉ do Let's Encrypt hoặc ZeroSSL cấp tự động.
- Đăng nhập kiểu Basic Auth; một số trình duyệt (đặc biệt Safari) có thể không giữ phiên cho kết nối WebSocket của Streamlit. Nên demo bằng Chrome hoặc Edge.
