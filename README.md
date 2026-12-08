# Thư viện KH&CNGD

Ứng dụng quản lý mượn trả sách cho Khoa Khoa học và Công nghệ Giáo dục, Đại học Bách khoa Hà Nội. Giao diện Streamlit, xử lý dữ liệu bằng Pandas và SQLite.

## Chạy cục bộ

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Ứng dụng tự tạo `library.db` và nạp dữ liệu mẫu khi khởi chạy lần đầu.

## Đăng nhập và bảo mật

- Độc giả dùng email có đuôi `@sis.hust.edu.vn`; không cần mật khẩu.
- Email `nhu.bk2511929@sis.hust.edu.vn` cần `ADMIN_ACCESS_CODE` trong biến môi trường hoặc Streamlit Secrets để vào trang thủ thư.
- Không đưa `.streamlit/secrets.toml`, `library.db` hay dữ liệu người dùng thật lên GitHub. Mẫu cấu hình secrets nằm tại `.streamlit/secrets.toml.example`.
- Để bật QR thanh toán, cấu hình `BANK_BIN`, `BANK_ACCOUNT`, `BANK_ACCOUNT_NAME` trong Streamlit Secrets.

## Chức năng

- Danh mục sách theo bốn chuyên ngành; tìm kiếm, chi tiết/đọc thử, đánh giá và gợi ý sách.
- Đăng ký mượn tối đa ba cuốn; thời hạn 14 ngày, nhắc trước hạn và tính phí quá hạn.
- Quản lý duyệt mượn/trả, kho sách, độc giả, tin tức, thanh toán và báo cáo.

## Streamlit Community Cloud

Ứng dụng demo: [khcngd-library.streamlit.app](https://khcngd-library.streamlit.app/). SQLite trên Community Cloud có thể mất dữ liệu khi app khởi động lại; không dùng cho vận hành thật. Hãy chuyển sang cơ sở dữ liệu có lưu trữ bền vững trước khi lưu dữ liệu thư viện thật.
