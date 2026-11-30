# Đồng bộ đơn hàng lên Snowflake

```
Ordering Web ─> API ─> PostgreSQL (trigger ghi outbox)
                          └─> Airflow (2 phút/lần) ─> S3 ─> Snowflake RAW ─> dbt ─> STAGING / MART
Intelligence đọc PostgreSQL; Snowflake chỉ phục vụ SQL của Cross Analysis khi được bật.
```

**Trạng thái (30/11/2026):** đang chạy trên EC2, đã đối soát PostgreSQL với Snowflake. Airflow chạy trong Kubernetes, ghi sự kiện vào S3 bằng IAM Role và đăng nhập Snowflake bằng khóa.

## Các task trong DAG `foody_cloud_incremental`

| Nhánh | Thứ tự |
|---|---|
| Đơn hàng | `publish_sales_events` → `ingest_sales_events` → `dbt_sales_refresh` |
| Đánh giá | `publish_committed_events` → `load_snowflake_incremental` → `dbt_review_refresh` |
| Kiểm tra | `quality_gate` |

- Đánh giá chờ đơn hàng nạp xong nhưng vẫn chạy khi nhánh đơn hàng lỗi; bộ nạp vẫn từ chối đánh giá thiếu đơn đã giao.
- Hai lần chạy dbt nối tiếp nhau vì cùng dựng lại bảng tổng hợp.
- Sự kiện chỉ được đánh dấu `SYNCED` sau khi dbt thành công; lỗi thì lần sau làm lại.
- Không có sự kiện mới thì không truy vấn Snowflake, để warehouse được tạm dừng.
- Mỗi lượt xử lý tối đa 100 sự kiện mỗi nhánh.

## Chống trùng và trạng thái đơn

S3 dùng object bất biến theo `event_id`. Snowflake `MERGE` theo `ORDER_ID` và chỉ nhận sự kiện có `event_sequence` mới hơn. `EVENT_INGEST_AUDIT` ghi sự kiện đã nạp. Đơn hủy và đơn giao thành công giữ trạng thái cuối; mart tách `delivered_revenue` khỏi `total_sales` (gồm cả đơn hủy).

## Đã kiểm thử trên máy local (30/11/2026)

| Kiểm tra | Kết quả |
|---|---|
| Gửi lại cùng khóa chống trùng | trả về cùng đơn |
| Hủy đơn đang chờ; chuyển trạng thái đơn đã hủy | hủy được; bị từ chối |
| Sự kiện của đơn giao | `ORDER_CREATED`, `STATUS_CHANGED` ×2, `ORDER_DELIVERED` |
| Sự kiện của đơn hủy | `ORDER_CREATED`, `ORDER_CANCELLED` |
| Sự kiện đủ điều kiện đồng bộ | đủ |
| Nạp trùng sự kiện | còn đúng 2 đơn, trạng thái `DELIVERED` và `CANCELLED` |
| Số tiền trong sự kiện so với database | khớp |
| Đánh giá của đơn đã giao | lưu được và đủ điều kiện đồng bộ |

## Thiết lập Snowflake

1. Chạy trong Git Bash: `bash deploy/snowflake/prepare-setup.sh`. Script tạo khóa RSA và file SQL trong `~/.snowflake/`.
2. Mở `~/.snowflake/foody_portable_setup.sql`, đọc kỹ, dán vào Snowsight và chọn *Run all* bằng tài khoản dùng được `ACCOUNTADMIN`.

SQL gốc: `sql/snowflake/portable_setup.sql`. Chỉ tạo đối tượng tên `FOODY_PORTABLE*`:

- Database `FOODY_PORTABLE`, warehouse XSMALL tự tạm dừng sau 60 giây.
- Resource monitor giới hạn **10 credit mỗi tháng**, đạt mức này thì warehouse bị tạm dừng.
- Ba role quyền tối thiểu và user dịch vụ `FOODY_PORTABLE_APP` chỉ đăng nhập bằng khóa.

Ứng dụng không dùng mật khẩu và không dùng tài khoản quản trị.

## Cấu hình dùng chung tài khoản

Preflight vẫn chặn database `FOODY` và bucket gốc. Dùng tài khoản Snowflake đang có của dự án cần đặt rõ `PORTABLE_ALLOW_SHARED_ACCOUNT=true`.

## Bật đồng bộ trên EC2

```powershell
.\deploy\aws\foody-cloud.ps1 deploy -Bucket <tên bucket>
.\deploy\aws\foody-cloud.ps1 sync -Bucket <tên bucket> -SnowflakeAccount <tổ chức-tài khoản>
```

Lệnh `sync` cấp quyền S3 chỉ cho prefix `foody-portable/events/`, chép khóa lên máy, tạo Secret, dựng bảng dbt lần đầu (`--full-refresh`), chạy preflight và bật DAG. Chỉ Pod Airflow truy cập được metadata của EC2 (hop limit 3 kèm NetworkPolicy; đã kiểm tra các Pod web và API bị chặn).

## Độ trễ đo được (30/11/2026, lịch chạy 2 phút)

Tính từ lúc đơn đạt trạng thái cuối. Đo bằng cách hỏi mỗi 10 giây nên sai số khoảng 10 giây; mẫu nhỏ gồm 6 đơn trong 3 lượt.

| Lượt | Trạng thái | Vào Snowflake RAW | dbt xong, đánh dấu `SYNCED` |
|---|---|---|---|
| 1 | DELIVERED | 41s | 72s |
| 1 | CANCELLED | 94s | 124s |
| 2 | DELIVERED | 93s | 124s |
| 2 | CANCELLED | 31s | 52s |
| 3 | DELIVERED | 124s | 145s |
| 3 | CANCELLED | 52s | 83s |
| **Trung bình** | | **khoảng 73s** | **khoảng 100s** |
| **Khoảng** | | 31–124s | 52–145s |

- Đánh giá của đơn đã giao: đồng bộ trong tối đa 93 giây.
- Một đơn đo từ lúc tạo (gồm khoảng 45 giây tự giao hàng): đồng bộ đủ 4 sự kiện sau 120 giây.
- Độ trễ này áp dụng khi pipeline không có lỗi. Trang Intelligence đọc PostgreSQL nên thấy đơn ngay, không phụ thuộc độ trễ trên.

## Đối soát

| Kiểm tra | Kết quả |
|---|---|
| Đơn PostgreSQL so với `RAW.ORDERS` (trạng thái, số tiền) | 10/10 giống hệt |
| Trùng `ORDER_ID`, trùng sự kiện trong audit | 0 |
| `STG_ORDERS`; đánh giá RAW/STAGING | 10; 2/2 |
| Bốn bảng mart sau khi sửa lỗi nhân bản (11 đơn, 6 giao, 1.014.000 đ) | khớp cả bốn |

## Lỗi phát hiện khi chạy thật (đã sửa)

1. Image Airflow thiếu `prometheus_client`: không đẩy được sự kiện lên S3.
2. Sự kiện đơn hàng không có tên nhà hàng; mart gộp theo khóa chứa cột `NULL` nên nhân bản dòng (bảng tháng đếm 46 thay vì 10). Mart nay gộp theo mã nhà hàng, tên được bổ sung từ PostgreSQL, thêm 4 test dbt chống trùng.

## Hủy đơn ở các trạng thái khác (30/11/2026, trên EC2)

| Kiểm tra | Kết quả |
|---|---|
| Hủy đơn đang chuẩn bị (`PREPARING`) | hủy được (HTTP 200) |
| Hủy đơn đang giao (`DELIVERING`) | hủy được (HTTP 200) |
| Hủy đơn đã giao (`DELIVERED`) | bị từ chối (HTTP 400) |
| Hủy đơn đã hủy | bị từ chối (HTTP 400) |
| Đồng bộ sự kiện | 11/11 sự kiện `SYNCED`, kiểm tra sau 130 giây |
| Đối soát PostgreSQL và Snowflake | khớp: 14 đơn, 7 giao, 7 hủy, 1.183.000 đ; mart khớp; không trùng |

## Giới hạn

- Khi một bước thiếu kết quả của bước trước, task nay dừng ngay, không thử lại. Lỗi khác vẫn thử lại 2 lần.
- Dữ liệu lịch sử không được nạp lên `FOODY_PORTABLE`; chỉ đơn mới từ web.
- Cross Analysis vẫn đọc PostgreSQL (chưa bật backend Snowflake).
- Trang System Monitor chưa hiển thị trạng thái đồng bộ cloud trên EC2 (giai đoạn 8).
