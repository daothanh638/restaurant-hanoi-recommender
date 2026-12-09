# Gợi ý lịch ăn tại Hà Nội — bản dữ liệu mới

Đây là bản sao mới của ứng dụng CSP gợi ý lịch ăn, dùng 1.000 dòng dữ liệu mô phỏng thay cho bộ dữ liệu nhà hàng Mexico cũ. Bản ứng dụng cũ được giữ nguyên.

## Chạy trên Windows

1. Cài Python 3.10 trở lên có Tkinter.
2. Mở thư mục này trong File Explorer.
3. Nhấp đúp `run_app.bat`, hoặc mở terminal tại đây và chạy `python app.py`.

Ứng dụng chỉ dùng thư viện chuẩn của Python.

## Ứng dụng làm gì?

Ứng dụng gợi ý một lịch gồm bữa trưa, bữa phụ và bữa tối. Nó lọc theo giờ mở cửa mô phỏng, loại món, ngân sách tổng bằng VND, phương thức thanh toán mô phỏng và điều kiện chỗ đỗ xe. CSP dùng Backtracking, loại các lựa chọn vượt ngân sách hoặc trùng quán, rồi xếp hạng lịch theo rating và sở thích.

## Dữ liệu

- `data/restaurants_hanoi.csv` chứa 1.000 quán mô phỏng cùng tên, món ăn, giờ mở cửa, tầm giá, rating, địa chỉ, khu vực, phương thức thanh toán, chỗ đỗ xe, vector tiện ích 24-bit và `one_count`.
- Giá đại diện dùng cho ngân sách là trung điểm của tầm giá.
- `slot_type` được gán từ loại món: bánh mì và cà phê/bánh ngọt dùng làm lựa chọn bữa phụ; các loại còn lại dùng cho bữa chính.
- Tính năng chỗ đỗ xe và phương thức thanh toán được suy ra từ các bit tiện ích mô phỏng.

**Quan trọng:** dữ liệu này không được thu thập hoặc xác minh từ nhà hàng thật. Tên, địa chỉ, giờ, giá, rating và thuộc tính chỉ để minh họa cách ứng dụng hoạt động. Đừng dùng các gợi ý này để quyết định đi quán thật. Muốn dùng trong đời sống, hãy thay CSV bằng thông tin đã xác minh và cập nhật thường xuyên.

## Cấu trúc CSP

- Biến: `Bữa trưa`, `Bữa phụ`, `Bữa tối`.
- Miền: quán chính đang mở lúc 12:00/19:00 và quán phụ đang mở lúc 15:00.
- Ràng buộc cứng: tổng giá đại diện không vượt ngân sách, không chọn trùng quán, quán phù hợp loại bữa và đang mở tại thời điểm giả định; có thể bật điều kiện chỗ đỗ xe.
- Sở thích mềm: loại món và phương thức thanh toán; rating tham gia xếp hạng.

Ứng dụng giữ tối đa 100 ứng viên có điểm ưu tiên cao nhất cho mỗi bữa để tránh tìm toàn bộ tổ hợp 1.000 × 1.000 × 1.000 trên máy cá nhân.

