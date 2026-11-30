# Đồng bộ đơn hàng lên Snowflake

```
Ordering Web ─> API ─> PostgreSQL (trigger ghi outbox)
                          └─> Airflow (2 phút/lần) ─> S3 ─> Snowflake RAW ─> dbt ─> STAGING / MART
Intelligence đọc PostgreSQL; Snowflake chỉ phục vụ SQL của Cross Analysis khi được bật.
```

**Trạng thái:** code đã sửa và kiểm thử không cần cloud. Chưa kết nối Snowflake, chưa triển khai Airflow trên Kubernetes, chưa đo độ trễ.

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

## Còn lại

Tạo secret trên EC2, triển khai Airflow trên Kubernetes, cấp quyền S3 cho prefix sự kiện, chạy dbt lần đầu, đối soát PostgreSQL với Snowflake và đo độ trễ thực tế. Dữ liệu lịch sử trong PostgreSQL **không** được nạp lên database mới; chỉ đơn mới từ web được đồng bộ.
