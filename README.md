# Sổ lớp học – Toán Thành Tihm

App quản lý lớp học thêm: lớp, học sinh, tự đếm buổi, báo nghỉ / học bù, học phí theo kỳ, tin nhắn soạn sẵn, mã QR chuyển khoản, điểm số, báo cáo thu nhập.

- Mở app: https://tihmtihm2004-sudo.github.io/so-lop-hoc/
- Dữ liệu lưu trên Firebase (Firestore), mỗi tài khoản chỉ đọc/ghi được dữ liệu của chính mình. Mã nguồn ở đây **không** chứa dữ liệu học sinh.
- Cài như app: iPhone (Safari → Chia sẻ → Thêm vào MH chính), Android (Chrome → ⋮ → Cài đặt ứng dụng), máy tính (Chrome/Edge → biểu tượng Cài đặt trên thanh địa chỉ).

## Cập nhật app
`tools/build_app.py` tạo `index.html` từ bản gốc. Mỗi lần cập nhật, đổi `VER` trong `sw.js` để máy tải bản mới.
