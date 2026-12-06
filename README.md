# Hệ thống mượn trả sách KH&CNGD

Ứng dụng Streamlit dùng SQLite và tạo sẵn danh mục/sách mẫu. Độc giả đăng nhập bằng mã sinh viên/mã cán bộ cùng mật khẩu; mật khẩu được băm PBKDF2-SHA256 và trạng thái đăng nhập được giữ trong Streamlit session. Tài khoản đăng ký mới luôn có vai trò độc giả.

Trang thư viện có mục lục chuyên ngành kèm số lượng đầu sách, tìm kiếm theo tên/tác giả/mã, bộ lọc trạng thái kho và thẻ sách có thông tin chi tiết. Độc giả có thể chọn tối đa 3 đầu sách vào phiếu đăng ký mượn.

## Chạy cục bộ

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Mở URL được Streamlit hiển thị trong terminal.

Để tạo thủ thư lần đầu, đặt `LIBRARY_ADMIN_PASSWORD` trong biến môi trường trước khi chạy. Mã cán bộ mặc định là `CB-THU-THU`; có thể tùy chỉnh bằng `LIBRARY_ADMIN_CODE` và email bằng `LIBRARY_ADMIN_EMAIL`. Trên Streamlit Community Cloud, thêm các giá trị này trong **App settings → Secrets**, ví dụ:

```toml
LIBRARY_ADMIN_EMAIL = "thuthu@khcngd.edu.vn"
LIBRARY_ADMIN_CODE = "CB-THU-THU"
LIBRARY_ADMIN_PASSWORD = "thay-bang-mat-khau-manh-rieng"
```

Không đăng ký thủ thư qua biểu mẫu độc giả; hãy cấu hình mật khẩu quản trị trong Secrets trước khi khởi chạy ứng dụng lần đầu.

## Triển khai Streamlit Community Cloud

1. Tạo một repository GitHub công khai và đẩy mã nguồn dự án lên đó.
2. Vào [share.streamlit.io](https://share.streamlit.io), đăng nhập bằng GitHub và chọn **Create app**.
3. Chọn repository/branch và đặt `streamlit_app.py` làm Main file path.
4. Thêm secrets cho tài khoản thủ thư, rồi triển khai. Streamlit sẽ cấp URL dạng `https://<ten-ung-dung>.streamlit.app`.

**Lưu ý dữ liệu:** SQLite trên Streamlit Community Cloud lưu trên hệ thống tệp của ứng dụng, không phù hợp làm kho dữ liệu bền vững cho dịch vụ sản xuất; dữ liệu có thể mất khi ứng dụng được khởi tạo lại. Hãy cấu hình cơ sở dữ liệu lưu trữ bên ngoài trước khi dùng cho dữ liệu nghiệp vụ thật.
