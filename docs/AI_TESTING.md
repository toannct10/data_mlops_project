# Kiểm thử Sales AI và Cross Analysis

Báo cáo: [Cross_Analysis_Test_Report.docx](testing/Cross_Analysis_Test_Report.docx) (câu hỏi, kết quả mong đợi, kết quả thực tế, trạng thái trước và sau khi sửa, nhận xét).

## Kết quả (30/11/2026)

| Bộ câu hỏi | Trước khi sửa | Sau khi sửa |
|---|---|---|
| 50 câu gốc | 30 đạt (60%) | 49 đạt (98%) |
| 15 câu diễn đạt lại | 0 đạt (0%) | 9 đạt (60%) |

PARTIAL không tính là đạt. Bộ 50 câu đã dùng để sửa lỗi; bộ diễn đạt lại sát thực tế hơn khi gặp câu hỏi mới, nhưng mẫu nhỏ và do chính người sửa lỗi viết.

## Chạy lại

Cần hệ thống đang chạy (API và Qwen). `--end` là ngày hiện tại, giống giao diện.

```bash
python scripts/ai_eval/run_questions.py --api http://127.0.0.1:8000 --out outputs/ai_eval/run --end 2026-11-30
python scripts/ai_eval/run_questions.py --api http://127.0.0.1:8000 --out outputs/ai_eval/run_paraphrase \
    --end 2026-11-30 --questions scripts/ai_eval/paraphrases.json
```

- `reference.sql`: truy vấn tính đáp án chuẩn trên bảng gốc.
- `grades.json`: bảng chấm thủ công. Chạy lại thì phải đọc câu trả lời và chấm lại; script không tự chấm.
- `build_report.py`: tạo file Word từ bốn thư mục kết quả và bảng chấm (cần `python-docx`).

Đáp án chuẩn phụ thuộc dữ liệu seed và ngày chạy.
