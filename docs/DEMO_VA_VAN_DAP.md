# Demo nhanh và giải thích phần Bảo

## ID 2

1. Backend và ESP online cùng MQTT namespace.
2. Bấm Bật trên web; UI pending; ESP nhận cmd, đóng relay, publish state cùng command_id; UI applied.
3. Bấm Tắt; làm lại chiều ngược.
4. Dừng Wokwi: UI sau timeout báo mất kết nối, nút điều khiển vô hiệu.
5. Chứng cứ: Serial [RELAY], ACK cùng ID, quan sát tiếp điểm/động cơ đúng tải. LED mô phỏng không chứng minh motor hay lực hút.

Vấn đáp: vì sao backend? Nó xử lí web, lưu dữ liệu, gọi Zalo; broker chỉ chuyển bản tin. Vì sao ACK? Publish thành công không chứng minh ESP thực thi. Tại sao NO? Chọn trạng thái mặc định tải tắt khi tiếp điểm không kích, nhưng phải kiểm tra điện áp/logic module thực tế.

## ID 4

Đổi DHT22 trên Wokwi; giá trị mới qua MQTT xuất hiện web. Nói rõ DHT22 thay DHT11 ở mô phỏng, hardware code dùng DHT11. Dữ liệu lỗi=null, không phải0. Đây là nhiệt độ môi trường, không tự coi là nhiệt độ bên trong motor.

## ID 6

Bật Firebase; thấy synced tăng; mở database có nhiều key lịch sử; khởi động lại backend vẫn truy vấn được Firebase. SQLite chỉ là outbox, không phải cloud. Mất mạng ESP không gửi được thì không có bảo đảm lấy lại mọi mẫu vì không có bộ nhớ hàng đợi trên ESP.

## ID 8

Cấu hình Zalo; thử 1 tin; cho HC từ8cm xuống2,5cm; cảnh báo đến điện thoại. Giữ đầy liên tục không spam. Tắt Zalo thì log disabled, không được nói đã gửi.

Nghi kẹt chỉ nghiệm thu sau khi Nhân tích hợp logic phát hiện và gửi event. Nếu mới bơm payload bằng MQTT client để thử tích hợp, nói đây là sự kiện thử, không phải robot đã tự phát hiện.

## Thứ tự chốt trước khi nộp

- [ ] Đúng chân board, không CMD làm mass.
- [ ] Relay active-low/high đúng; OFF lúc boot và tự tắt theo chính sách.
- [ ] Nhiệt độ thay đổi thật → web thay đổi.
- [ ] Cloud console có lịch sử; source lịch sử trên web=firebase.
- [ ] Cảnh báo Zalo đến đúng tài khoản và không gửi liên tục.
- [ ] Nhân biết pin map, topic và event contract; không ghi đè chân của Bảo.
- [ ] Chứng cứ rõ đâu là mô phỏng, đâu là tải/mạch thật.
