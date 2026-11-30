# Giám sát trên Kubernetes (Prometheus và Grafana)

## Truy cập

Máy phải đang bật (`foody-cloud.ps1 start`):

```powershell
.\deploy\aws\foody-cloud.ps1 monitoring
```

Lệnh in mật khẩu Grafana và mở đường hầm SSH. Giữ cửa sổ đó mở, rồi vào:

- Grafana: http://localhost:3300 (tài khoản `admin`)
- Cảnh báo Prometheus: http://localhost:9390/alerts

Nhấn Ctrl+C để đóng. Grafana và Prometheus **không** mở ra Internet.

## Nguồn số liệu

| Nội dung | Nguồn |
|---|---|
| CPU, RAM, ổ đĩa EC2 | node-exporter |
| CPU, RAM từng container | cAdvisor của kubelet |
| Deployment, Pod, số lần khởi động lại | kube-state-metrics |
| Tình trạng backend, hai trang web, Qwen, PostgreSQL, HTTPS proxy, Grafana | blackbox-exporter (health check) |
| API, RAG, Qwen, Text-to-SQL, đặt món | `/metrics` của backend và Intelligence |

Dashboard:

- **Foody Infrastructure & Kubernetes** (trang chủ): tài nguyên, container, health check, cảnh báo.
- **Foody DevOps & LLMOps**: chỉ số ứng dụng. Ô trống là bình thường khi chức năng đó chưa được dùng; các ô Airflow và cloud trống vì chưa triển khai (giai đoạn 6).

Số liệu được giữ 7 ngày hoặc tối đa 2 GB. Thời gian máy tắt không có số liệu.

## Cảnh báo

Luật hạ tầng ở `deploy/k8s/monitoring/k8s-alerts.yml`, luật ứng dụng ở `devops/prometheus/alerts.yml`.

| Cảnh báo | Điều kiện | Mức |
|---|---|---|
| ServiceHealthCheckFailed | health check lỗi 2 phút | critical |
| TargetDown | không lấy được số liệu 3 phút | critical |
| DeploymentUnavailable | thiếu bản chạy 5 phút | critical |
| HostMemoryLow | RAM trống dưới 10% trong 5 phút | critical |
| DiskSpaceWarning / Critical | đĩa trống dưới 20% (10 phút) / 10% (5 phút) | warning / critical |
| DiskMetricMissing | mất số liệu ổ đĩa 10 phút | warning |
| HostHighCpu | CPU trên 90% trong 10 phút | warning |
| ContainerRestarting, ContainerOOMKilled | khởi động lại liên tục, hết bộ nhớ | warning |

Cảnh báo **chỉ hiển thị** trong Prometheus và Grafana; chưa gửi email hay tin nhắn (chưa có Alertmanager).

Ngay sau khi bật máy, một số cảnh báo có thể ở trạng thái `pending` vài phút trong lúc dịch vụ khởi động.

## Thay đổi cấu hình

Sửa file trong repository rồi push; CI và Argo CD tự áp dụng. File dùng chung với Docker Compose nằm trong `devops/` và được `deploy/prepare-manifests.sh` chép vào manifest.

## Đã kiểm tra (30/11/2026)

Target và health check đều đạt; datasource Grafana `OK`; hai dashboard được nạp. Thử tắt `ordering-web`: cảnh báo `ServiceHealthCheckFailed` chuyển sang `firing` sau khoảng 151 giây và hết sau khi khôi phục. Các cảnh báo khác chưa được thử bằng sự cố thật.
