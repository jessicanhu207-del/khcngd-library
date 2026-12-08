# Thư viện KH&CNGD

Ứng dụng quản lý mượn trả sách cho Khoa Khoa học và Công nghệ Giáo dục, Đại học Bách khoa Hà Nội. Dữ liệu được lưu cục bộ trong `library.db`; ứng dụng tự tạo cơ sở dữ liệu và nạp danh mục mẫu khi chạy lần đầu.

## Chạy ứng dụng

Yêu cầu Python 3.9 trở lên.

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

## Đăng nhập

- Sinh viên đăng nhập bằng email có đuôi `@sis.hust.edu.vn`.
- Đăng nhập sinh viên hiện chỉ kiểm tra định dạng email, không xác minh quyền sở hữu địa chỉ đó.
- Thủ thư đăng nhập qua Google OpenID Connect; chỉ email đã được Google xác minh và khớp chính xác với `nhu.bk2511929@sis.hust.edu.vn` mới được cấp quyền Admin.
- Tạo OAuth client trong Google Cloud và đăng ký redirect URI cho môi trường sử dụng. Với Streamlit Community Cloud, redirect URI là `https://khcngd-library.streamlit.app/oauth2callback`; khi chạy cục bộ mặc định là `http://localhost:8501/oauth2callback`.
- Thêm các giá trị `[auth]` trong `.streamlit/secrets.toml` (tham khảo `.streamlit/secrets.toml.example`). Trên Community Cloud, cấu hình các giá trị này tại **App settings → Secrets**. Không đưa secrets thật hoặc `library.db` lên GitHub.
- Nếu chưa cấu hình Google OpenID Connect, đăng nhập sinh viên vẫn dùng được nhưng chức năng thủ thư sẽ hiển thị hướng dẫn cấu hình.

## Thời hạn mượn và nhắc trả

- Mỗi phiếu mượn có thời hạn tối đa 14 ngày kể từ ngày thủ thư duyệt cho mượn (ngày lấy sách).
- Khi còn 3 ngày hoặc ít hơn đến hạn, lời nhắc trả sách hiển thị trong trang của độc giả khi đăng nhập.
- Phí quá hạn tạm tính là 5.000 VNĐ/ngày/cuốn; thủ thư xác nhận phiếu trả để chốt khoản phạt.
- QR VietQR được tạo cục bộ từ cấu hình ngân hàng; độc giả xác nhận chuyển khoản, thủ thư đối soát rồi mới ghi nhận đã thanh toán.

## Tính năng sách, độc giả và thủ thư

- Mỗi đầu sách có bìa minh họa tạo cục bộ, mục lục và nội dung đọc thử minh họa do ứng dụng biên soạn; phần đọc thử không trích nguyên văn sách.
- Độc giả gửi đánh giá 1–5 sao, xem nhận xét, nhận gợi ý sách, theo dõi sách đang mượn/lịch sử và xem tin tức/sự kiện.
- Thủ thư quản lý tin tức, đối soát khoản phạt, xem biểu đồ mượn trả/top sách/quá hạn và cập nhật số lượng hư hỏng, thất lạc.
- Các bảng/cột mới được tạo hoặc bổ sung idempotent khi ứng dụng khởi động; dữ liệu bảng cũ được giữ lại.

## Triển khai Streamlit Community Cloud

Streamlit Community Cloud cần một repository GitHub đã kết nối với tài khoản Cloud. Để dữ liệu mượn trả không mất khi ứng dụng khởi động lại, cần chuyển SQLite cục bộ sang một cơ sở dữ liệu được lưu trữ bền vững trước khi dùng ứng dụng cho dữ liệu thật.

Để bật QR, điền `BANK_BIN`, `BANK_ACCOUNT` và `BANK_ACCOUNT_NAME` trong `.streamlit/secrets.toml` hoặc phần **App settings → Secrets** trên Streamlit Cloud. Giá trị trong file mẫu chỉ để minh họa, không phải tài khoản nhận tiền thật.
