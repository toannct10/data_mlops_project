"""Build Cross_Analysis_Test_Report.docx from stored runs and manual grades.

    python scripts/ai_eval/build_report.py --final outputs/ai_eval/final \
        --final-paraphrase outputs/ai_eval/final_paraphrase --baseline outputs/ai_eval/baseline \
        --baseline-paraphrase outputs/ai_eval/baseline_paraphrase

Needs python-docx. Pass rate = PASSED / all questions; PARTIAL is not a pass.
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
NAMES = {"P": "PASSED", "PA": "PARTIAL", "F": "FAILED"}
FILL = {"P": "D9EAD3", "PA": "FFF2CC", "F": "F4CCCC"}
ANSWER_LIMIT = 700


def load(folder):
    cases = {}
    for path in Path(folder).glob("*.json"):
        cases[path.stem] = json.loads(path.read_text("utf-8"))
    return cases


def order(identifier):
    return (len(identifier) > 3, identifier[0] != "S", int(identifier[1:]))


def shade(cell, color):
    element = OxmlElement("w:shd")
    element.set(qn("w:val"), "clear")
    element.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(element)


def repeat_header(row):
    element = OxmlElement("w:tblHeader")
    element.set(qn("w:val"), "true")
    row._tr.get_or_add_trPr().append(element)


def table(document, headers, rows, widths, fills=None, size=8):
    result = document.add_table(rows=1, cols=len(headers))
    result.style = "Table Grid"
    result.alignment = WD_TABLE_ALIGNMENT.CENTER
    result.autofit = False
    repeat_header(result.rows[0])
    for index, text in enumerate(headers):
        cell = result.rows[0].cells[index]
        cell.text = ""
        run = cell.paragraphs[0].add_run(text)
        run.bold = True
        run.font.size = Pt(size)
        shade(cell, "D9D9D9")
    for number, values in enumerate(rows):
        cells = result.add_row().cells
        for index, value in enumerate(values):
            cells[index].text = ""
            run = cells[index].paragraphs[0].add_run(str(value))
            run.font.size = Pt(size)
        for index, color in (fills[number] if fills else {}).items():
            shade(cells[index], color)
    for row in result.rows:
        for index, width in enumerate(widths):
            row.cells[index].width = Cm(width)
    return result


def tally(grades, ids, column):
    count = Counter(grades[i][column] for i in ids)
    total = len(ids)
    return [count["P"], count["PA"], count["F"], total, f"{count['P'] / total * 100:.1f}%".replace(".", ",")]


def actual_text(case):
    parts = []
    for number, turn in enumerate(case["turns"], 1):
        answer = " ".join(turn["answer"].split()) or f"(HTTP {turn['http']})"
        if len(answer) > ANSWER_LIMIT:
            answer = answer[:ANSWER_LIMIT] + " … [rút gọn]"
        prefix = f"Lượt {number}: " if len(case["turns"]) > 1 else ""
        parts.append(prefix + answer)
    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("final", "final-paraphrase", "baseline", "baseline-paraphrase"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--out", default=str(ROOT / "docs" / "testing" / "Cross_Analysis_Test_Report.docx"))
    parser.add_argument("--date", default="30/11/2026")
    args = parser.parse_args()
    grades = json.loads((ROOT / "scripts/ai_eval/grades.json").read_text("utf-8"))
    final = {**load(args.final), **load(args.final_paraphrase)}
    baseline = {**load(args.baseline), **load(args.baseline_paraphrase)}
    missing = set(grades) - set(final) | set(grades) - set(baseline)
    if missing or set(final) - set(grades):
        raise SystemExit(f"Runs and grades differ: {sorted(missing | (set(final) - set(grades)))}")
    original = sorted((i for i in grades if len(i) == 3), key=order)
    rephrased = sorted((i for i in grades if len(i) == 4), key=order)
    sales = [i for i in original if i[0] == "S"]
    cross = [i for i in original if i[0] == "C"]

    failed_file = (ROOT / "AI_FAILED_QUESTIONS.md").read_text("utf-8-sig")
    earlier = sorted(set(re.findall(r"^## ([SC]\d{2})\b", failed_file, re.M)), key=order)
    if not set(earlier) <= set(original):
        raise SystemExit("AI_FAILED_QUESTIONS.md has questions outside the 50-question set")

    document = Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = Cm(29.7), Cm(21)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Cm(1.6))
    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    for level in ("Title", "Heading 1", "Heading 2"):
        document.styles[level].font.name = "Calibri"
        document.styles[level].font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)

    document.add_heading("Cross Analysis Test Report — Foody Intelligence", 0)
    document.add_paragraph(
        f"Ngày kiểm thử: {args.date}. Hệ thống: Sales AI và Cross Analysis, model Qwen2.5-3B-Instruct "
        "(Q4_K_M, CPU, không đổi model), dữ liệu seed 405.412 đơn hàng và 20.865 đánh giá.")

    document.add_heading("1. Kết quả tổng hợp", level=1)
    rows = []
    for label, ids in (("50 câu gốc", original), ("— Sales AI (25)", sales),
                       ("— Cross Analysis (25)", cross),
                       (f"— {len(earlier)} câu trong AI_FAILED_QUESTIONS.md", earlier),
                       ("15 câu diễn đạt lại", rephrased)):
        rows.append([label, "Trước khi sửa", *tally(grades, ids, 1)])
        rows.append([label, "Sau khi sửa", *tally(grades, ids, 3)])
    table(document, ["Bộ câu hỏi", "Lượt", "PASSED", "PARTIAL", "FAILED", "Tổng", "Tỷ lệ Pass"],
          rows, [5.5, 3.5, 2.2, 2.2, 2.2, 1.8, 2.5], size=9.5)
    document.add_paragraph()
    document.add_paragraph(
        "Cách đọc: 50 câu gốc đã được dùng để tìm lỗi và sửa, nên điểm sau khi sửa của bộ này không chứng minh "
        "khả năng trả lời câu hỏi mới. 15 câu diễn đạt lại được viết trước khi sửa và không dùng để chỉnh code; "
        "đây là chỉ báo sát thực tế hơn. Tác giả bộ câu này cũng là người sửa lỗi, và mẫu nhỏ, nên chỉ số vẫn "
        "có thể lạc quan.")

    document.add_heading("2. Phương pháp", level=1)
    for text in (
        f"Bộ câu hỏi: 50 câu của ALL_50_AI_QUESTIONS.md. {len(earlier)} câu của AI_FAILED_QUESTIONS.md đều "
        "nằm trong 50 câu này nên không chạy lặp; chi tiết ở mục 6, theo cùng mã. Thêm 15 câu diễn đạt lại "
        "(scripts/ai_eval/paraphrases.json).",
        "Câu hỏi gửi qua API đúng như giao diện: nhà hàng đang chọn là Starbucks (mã 145); Cross Analysis dùng "
        "khoảng 01/01/2025 đến 30/11/2026 và giữ ngữ cảnh cho câu hỏi hai lượt.",
        "Đáp án chuẩn tính bằng SQL viết riêng trên bảng gốc (scripts/ai_eval/reference.sql), không dùng code "
        "của ứng dụng. Nhãn cảm xúc và khía cạnh là kết quả của model PhoBERT/ABSA đã lưu, không phải nhãn "
        "do con người xác nhận.",
        "Chấm thủ công. PASSED: đúng số, đúng đối tượng và kỳ, trả lời đúng điều được hỏi, phạm vi rõ. "
        "PARTIAL: phần chính đúng nhưng thiếu một ý, thiếu phạm vi, bỏ đồng hạng hoặc tiêu chí yếu. "
        "FAILED: sai hoặc không trả lời điều được hỏi. Câu mơ hồ về phạm vi được chấp nhận nếu câu trả lời "
        "nói rõ đã chọn phạm vi nào.",
        "Tỷ lệ Pass = số PASSED chia tổng số câu; PARTIAL không tính là Pass.",
        f"Cột 'Kết quả thực tế' chép nguyên văn câu trả lời; câu dài hơn {ANSWER_LIMIT} ký tự được cắt và "
        "đánh dấu [rút gọn]. Câu từ chối hợp lệ trả về mã HTTP 422.",
        "Kết quả 49/50 trong tài liệu cũ không dùng làm mốc: chạy lại trên code hiện tại trước khi sửa cho kết "
        "quả ở dòng 'Trước khi sửa'.",
    ):
        document.add_paragraph(text, style="List Bullet")

    document.add_heading("3. Nguyên nhân sai và cách sửa", level=1)
    table(document, ["Nguyên nhân", "Cách sửa", "Câu liên quan"], [
        ["Bộ tra cứu đơn giản nhận cả câu so sánh, xếp hạng, tỷ trọng rồi trả một con số",
         "Chỉ nhận câu hỏi đơn; nhận diện đơn giao thành công và toàn hệ thống", "S01, S06, S14, S17, S19–S21"],
        ["Chỉ lấy một kết quả khi có đồng hạng", "Trả đủ các kết quả đồng hạng", "S12, C01, C03"],
        ["Câu hỏi 'phàn nàn nhiều nhất' dựa trên vài đánh giá truy xuất", "Đếm khía cạnh trên mọi đánh giá đủ điều kiện, kèm trích dẫn", "C06, C14, C23"],
        ["Model gắn nhãn món ăn cho đánh giá chỉ nói về hủy đơn", "Loại khỏi xếp hạng và bằng chứng, công bố số theo nhãn gốc; không sửa nhãn trong database", "C06, C10, C19, C23"],
        ["So khớp chuỗi con: 'khuyến' chứa 'huy', 'thời điểm' chứa 'điểm'", "So khớp theo nguyên từ", "Phát hiện khi đọc code"],
        ["Câu nối tiếp rơi vào đường xử lý cũ", "Giữ phạm vi lượt trước khi câu hỏi nêu rõ chủ đề", "C22"],
        ["Ràng buộc độ dài trong JSON schema làm Qwen sinh chữ rất chậm (đo được khoảng 0,5 token/giây)",
         "Bỏ ràng buộc khỏi grammar, vẫn kiểm tra ở code (đo được khoảng 10 token/giây)", "Các câu dùng Text-to-SQL"],
    ], [9, 11, 5.5], size=9)

    document.add_heading("4. Vì sao không đổi model", level=1)
    document.add_paragraph(
        "Các lỗi tìm được nằm ở định tuyến câu hỏi, phạm vi dữ liệu, tổng hợp số liệu, nhãn đã lưu và cấu hình "
        "sinh JSON. Chưa có bằng chứng model là nguyên nhân chính. Đổi lại, nhiều câu hỏi nay được trả lời bằng "
        "SQL cố định và mẫu câu, không phải văn bản do Qwen viết; khi câu hỏi nằm ngoài các mẫu này, chất lượng "
        "vẫn phụ thuộc vào Qwen và truy xuất.")

    document.add_heading("5. Hạn chế còn lại", level=1)
    remaining = [f"{i} ({NAMES[grades[i][3]]}): {grades[i][4]}"
                 for i in original + rephrased if grades[i][3] != "P"]
    for text in remaining + [
        "Phạm vi không thống nhất giữa hai module: Sales AI tính mọi bản ghi đang lưu (đến 31/12/2026), Cross "
        "Analysis tính đến ngày hiện tại.",
        "Nhiều câu trả lời còn dài do liệt kê đủ mọi chỉ số.",
        "Luật nhận diện đánh giá hủy đơn dựa trên từ khóa; cần gắn nhãn lại dữ liệu để sửa tận gốc.",
        "Thời gian trả lời của các câu dùng Qwen trên CPU vẫn tính bằng chục giây.",
    ]:
        document.add_paragraph(text, style="List Bullet")

    for title, ids in (("6. Chi tiết 50 câu gốc", original), ("7. Chi tiết 15 câu diễn đạt lại", rephrased)):
        document.add_page_break()
        document.add_heading(title, level=1)
        rows, fills = [], []
        for identifier in ids:
            expected, before, before_note, after, after_note = grades[identifier]
            question = " → ".join(t["question"] for t in final[identifier]["turns"])
            seconds = sum(t["seconds"] for t in final[identifier]["turns"])
            remark = f"Trước: {before_note}\nSau: {after_note}\nThời gian: {seconds:.1f}s".replace(
                f"{seconds:.1f}s", f"{seconds:.1f}".replace(".", ",") + " giây")
            rows.append([identifier, question, expected, actual_text(final[identifier]),
                         NAMES[before], NAMES[after], remark])
            fills.append({4: FILL[before], 5: FILL[after]})
        table(document, ["Mã", "Câu hỏi", "Kết quả mong đợi", "Kết quả thực tế (sau khi sửa)",
                         "Trước", "Sau", "Nhận xét"], rows,
              [1.0, 3.6, 4.0, 9.2, 1.6, 1.6, 5.4], fills, size=7.5)

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    document.save(args.out)
    for label, ids in (("original", original), ("rephrased", rephrased)):
        print(label, "before", tally(grades, ids, 1), "after", tally(grades, ids, 3))
    print("saved", args.out)


if __name__ == "__main__":
    main()
