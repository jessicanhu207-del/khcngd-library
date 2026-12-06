# Hệ thống mượn trả sách KH&CNGD

Ứng dụng Streamlit dùng SQLite. Độc giả đăng nhập chỉ bằng MSSV/MCB đã có trong bảng `users`; không có trang đăng ký và không yêu cầu mật khẩu. Phiên đăng nhập được giữ bằng Streamlit session, sau đó ứng dụng phân quyền theo vai trò trong cơ sở dữ liệu.

## Mã mẫu

Hai mã độc giả mẫu được tự tạo khi ứng dụng khởi động:

| Mã | Vai trò |
| --- | --- |
| `20210001` | Sinh viên |
| `GV001` | Giảng viên |

Mã thủ thư `ADMIN01` chỉ có trong chế độ demo cục bộ. Chạy `python seed.py` để khởi tạo SQLite và tạo cả ba mã mẫu; sau đó chạy:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Trên Streamlit Cloud, không bật `LIBRARY_DEMO_MODE` và không đưa `ADMIN01` vào dữ liệu công khai. Để cấp quyền thủ thư, thêm `LIBRARY_ADMIN_CODE` trong **Manage app → Settings → Secrets** với một mã bí mật, khó đoán; mã này cấp quyền quản trị ngay khi đăng nhập nên không dùng MSSV/MCB thông thường. Không gửi mã bí mật qua chat.

Đăng nhập chỉ bằng mã là phù hợp với bản demo dùng dữ liệu mẫu. Trước khi dùng với danh sách nhà trường hoặc dữ liệu cá nhân thật, cần kết nối nguồn roster tin cậy và bảo vệ mã đăng nhập, đặc biệt quyền thủ thư. Ứng dụng hiện chưa tích hợp đồng bộ dữ liệu trực tiếp từ hệ thống nhà trường.

## Thư viện và giao diện

Trang thư viện có mục lục chuyên ngành kèm số lượng đầu sách, tìm kiếm theo tên/tác giả/mã, bộ lọc tình trạng kho, thông tin chi tiết sách và đăng ký mượn tối đa 3 cuốn. Giao diện dùng vàng nắng/hồng dâu tương phản rõ, Nunito hỗ trợ tiếng Việt, icon tiết chế, thẻ sách nền trắng và hiệu ứng di chuột. Cấu hình Streamlit luôn dùng Light Mode qua `.streamlit/config.toml`.

## Triển khai Streamlit Community Cloud

1. Đẩy mã lên repository GitHub công khai đã kết nối với Streamlit Cloud.
2. Chọn `streamlit_app.py` làm tệp khởi chạy.
3. Nếu cần thủ thư, cấu hình `LIBRARY_ADMIN_CODE` trong Secrets bằng mã bí mật riêng; không bật chế độ demo admin trên ứng dụng công khai.
4. Mỗi lần cập nhật nhánh triển khai, Streamlit Cloud sẽ tự khởi động lại ứng dụng.

**Lưu ý dữ liệu:** SQLite trên Streamlit Community Cloud có thể mất dữ liệu khi ứng dụng được khởi tạo lại; không dùng làm kho dữ liệu bền vững cho vận hành thật. Hãy chuyển sang cơ sở dữ liệu lưu trữ bền vững trước khi nhập danh sách thành viên hoặc dữ liệu mượn trả thực tế.
