# Lab 06 — Quorum-Based Key-Value Store (Voting Rules)

## Thông tin bài nộp

- Sinh viên: **Lê Hồng Thái**
- Mã sinh viên: **N23DCCN054**
- Email trường: **n23dccn054@student.ptithcm.edu.vn**
- Đơn vị: Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông – Phân viện TP. Hồ Chí Minh
- Môn học: **INT1405 – Hệ thống Phân tán**

**Đề Lecture 06, tab Group 1 – Attendance Labs.** Triển khai bộ kiểm định quorum Gifford cho 5 replica với một phiếu mỗi node. Cấu hình hợp lệ khi **NR + NW > N** và **2 × NW > N**. Thử cấu hình thiên về đọc, cấu hình cân bằng và tình huống thiếu replica.

## Cài đặt và chạy

Từ thư mục chứa app.py, dùng Python 3.10 trở lên.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Mở **http://127.0.0.1:5106**. Trên Windows tạo môi trường bằng `py -m venv .venv` và thay `.venv/bin/python` bằng `.venv\Scripts\python.exe`. Dừng bằng Ctrl+C. Chạy ba kịch bản và in trace bằng CLI với `python3 engine.py`. CLI dùng thư viện chuẩn Python.

## Thử nghiệm

| Kịch bản | Thao tác | Kết quả mong đợi |
|---|---|---|
| Đọc nhiều | Chọn **Đọc nhiều · NR=1, NW=5** | Ban đầu ghi Alice vào cả năm bản. Khi S5 ngoại tuyến, chỉ còn 4/5 phiếu ghi nên ghi Bob bị từ chối. Đọc vẫn trả Alice vì chỉ cần 1 phiếu. |
| Cân bằng | Chọn **Cân bằng · NR=3, NW=3** | Sau khi S1, S2 ngoại tuyến, ba replica còn sống đủ phiếu để ghi Bob và đọc phiên bản mới nhất. |
| Cấu hình sai | Chọn **Cấu hình sai · NR=2, NW=2** | Cả hai bất đẳng thức đều không thỏa. Hệ thống từ chối cấu hình và không ghi. |

Có thể nhập NR/NW và bấm **Kiểm định NR/NW**, rồi tự tắt/bật một replica và dùng **Ghi** hoặc **Đọc**. Dùng **Reset** nếu muốn đổi cấu hình sau lần ghi đầu của một phiên.

## Thiết kế

`engine.py` chứa hàm kiểm định, dữ liệu của từng replica và thuật toán chọn phiếu. Một proxy mô phỏng cấp version tăng dần và ghi khi đủ NW phiếu. Khi đọc, proxy lấy NR phiếu rồi chọn bản mới nhất trong số các bản nhận được. Mỗi lượt thử dùng một cấu hình cố định sau lần ghi đầu tiên. Trạng thái của năm replica nằm trong RAM. `app.py` là Flask API, còn giao diện nằm trong `templates/` và `static/`.

## Minh chứng

- [Ảnh chụp thực nghiệm](evidence/demo.png)
- [Trace kiểm định và mô phỏng quorum](evidence/quorum-trace.json)
- [Nhật ký console](evidence/console.txt)
