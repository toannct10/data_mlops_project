# CI — GitHub Actions

Hai workflow, chạy khi push hoặc mở pull request vào `main`, hoặc chạy tay:

- `.github/workflows/ci.yml`: lint, kiểm tra thư viện, build/test/push image. **Không chạy khi chỉ sửa file `.md` hoặc thư mục `docs/`**; commit đó không có image riêng, hãy dùng image của commit code gần nhất.
- `.github/workflows/secret-scan.yml`: quét secret, chạy cho **mọi** thay đổi, kể cả tài liệu.

| Job | Nội dung | Chặn pipeline? |
|---|---|---|
| Lint and configuration | Ruff, kiểm tra file Compose, kiểm tra cấu hình và luật cảnh báo Prometheus | Có |
| Secret scan | Gitleaks toàn bộ lịch sử; từ chối model, dữ liệu, `.env`, khóa nếu bị commit | Có |
| Dependency audit | `pip-audit` trên 3 lockfile | Chỉ khi công cụ lỗi; lỗ hổng được **báo cáo** |
| Image app / airflow | Build, test, Trivy, push GHCR | Build và test: có. Lỗ hổng: chỉ **báo cáo** |

Job image chạy sau khi lint đạt. Secret scan chạy song song ở workflow riêng nên không chặn việc push image; kiểm tra cả hai trước khi triển khai.

- Image app: `pip check`, pytest, import module API.
- Image Airflow: `pip check` hai môi trường, import toàn bộ DAG.

## Triển khai

Sau khi cả hai image đạt, job *Publish manifests for Argo CD* cập nhật nhánh `deploy` (xem `DEPLOY.md`). CI cũng kiểm tra manifest Kubernetes (kubeconform) và script shell (shellcheck).

## Image và phiên bản

Chỉ push khi chạy trên nhánh `main` (không push từ pull request). Tag là SHA đầy đủ của commit, không dùng `latest`:

```
ghcr.io/toannct10/data_mlops_project-app:<commit-sha>
ghcr.io/toannct10/data_mlops_project-airflow:<commit-sha>
```

Image được push chính là image đã qua test trong cùng job. Image chỉ chứa code và thư viện; model và dữ liệu cấp riêng từ S3.

Package mới trên GHCR có thể ở chế độ private. Đổi sang public tại trang package → *Package settings* → *Change visibility*.

## Lỗ hổng đã biết (mốc 30/11/2026, quét trên image build local)

| Image | Debian (HIGH/CRITICAL đã có bản vá) | Python |
|---|---|---|
| app | 2 / 0 | 58 / 10 |
| airflow | 170 / 29 | 71 / 15 |

`pip-audit` báo lỗ hổng ở `pillow`, `starlette`, `transformers`, `pyjwt`, `python-multipart`, `sqlparse`, `werkzeug` và một số thư viện khác. `torch==2.9.1+cpu` không được `pip-audit` kiểm tra.

Chưa nâng cấp vì có thể làm hỏng chức năng đang chạy; cần một đợt nâng cấp riêng kèm kiểm thử. Khi đã xử lý, nên chuyển hai bước quét sang chế độ chặn.

## Chưa có trong CI

Test tích hợp với PostgreSQL, test model và dbt. Lint chưa áp giới hạn độ dài dòng.
