# Đấu mạch — thực hiện lần lượt, chưa nối động cơ ngay

## 1. Những lỗi đã sửa từ ZIP

- Mass breadboard trước đây nối `esp:CMD`: CMD là tín hiệu flash, **không phải GND**.
- `echoPin=3` trong code khác dây ECHO nối GPIO4; GPIO3 còn dùng UART. Bản này giữ nguyên chân TRIG2/ECHO4 theo diagram của Nhân và sửa code.
- `loop()` cũ chưa gọi đo; chưa có WiFi/MQTT; phép đo chưa có timeout.
- Ngưỡng cũ emptiness ≤0,1 với hộp cao 10 cm tương đương 1 cm, dưới khoảng đo tối thiểu 2 cm của HC-SR04.

## 2. Bảng nối tín hiệu ESP32-WROOM/DevKit

| Thiết bị | Chân thiết bị | Nối tới |
|---|---|---|
| Relay module tương thích logic 3,3 V | IN | GPIO23 |
| Relay module 5 V | VCC | Nguồn 5 V đúng định mức module |
| Relay module | GND | GND của mạch điều khiển, theo cấu hình module |
| DHT11 | DATA/S | GPIO21 |
| DHT11 | VCC/+ | 3V3 **chỉ nếu đúng module hỗ trợ 3,3 V**, xem lưu ý dưới |
| DHT11 | GND/− | GND |
| HC-SR04 | VCC | 5V |
| HC-SR04 | GND | GND |
| HC-SR04 | TRIG | GPIO2 |
| HC-SR04 | ECHO | Qua điện trở 1 kΩ tới nút GPIO4; từ nút đó qua 2 kΩ xuống GND |

Cầu chia áp ECHO: 5V × 2/(1+2) ≈ 3,33 V. Đầu vào ESP32 không chịu 5 V. Không nối ECHO trực tiếp như một số sơ đồ Arduino Uno.

DHT11 có bản chân trần và module 3 chân; thứ tự chân phụ thuộc module, đọc chữ VCC/DATA/GND trên bo, không đoán trái/phải. Nếu chân trần, thêm pull-up DATA tới **3V3** khoảng 4,7–10 kΩ khi dùng cấu hình điện áp tương thích. Nếu module buộc dùng nguồn 5V và có pull-up DATA lên 5V, cần mạch chuyển mức phù hợp; không đưa DATA 5V thẳng vào ESP. Chưa biết module của bạn nên không mặc định mọi DHT11 cấp 3,3V đều chạy ổn.

Relay: điện áp cuộn/module 5V **khác** mức kích IN. Chỉ nối IN trực tiếp nếu nhà sản xuất xác nhận nhận được 3,3V. Có module cần tầng transistor/chuyển mức. Nếu cần quyết định cho module cụ thể, kiểm tra mã bo và ảnh chân trước.

Chân relay active-low cần trạng thái OFF khi boot. Firmware có thiết lập OFF sớm; điện trở kéo và cách ly đầu vào thực tế phải đúng module. Điện trở pull-up 10 kΩ lên 3V3 trong Wokwi không thay việc kiểm tra module thật có pull-up nội lên 5V hay không.

GPIO2 là chân strapping liên quan chế độ khởi động/nạp chương trình: chỉ dùng TRIG khi đầu vào HC-SR04 không kéo GPIO2 lên cao trong lúc reset. Nếu gặp lỗi nạp, ngắt dây TRIG khi nạp hoặc chuyển TRIG sang chân trống GPIO22, đổi đồng thời config và diagram (thống nhất với Nhân trước).

## 3. Thứ tự thử thật

1. Chỉ nối ESP bằng USB, DHT và HC; nạp firmware hardware, xem số đo hợp lệ ở Serial Monitor.
2. Nối module relay nhưng **chưa nối nguồn động cơ**. Gửi Bật/Tắt từ web; kiểm tra tiếng đóng relay/đồng hồ ở COM–NO. Có thể dùng LED + điện trở và nguồn nhỏ để kiểm tra tiếp điểm.
3. Xác nhận đúng active-low/high; điều chỉnh RELAY_ACTIVE_LOW nếu cần.
4. Chỉ sau đó, khi đã dùng broker có xác thực, nối nhánh tải động cơ qua tiếp điểm đúng định mức DC và dòng khởi động. Không vận hành động cơ thật với broker demo công khai không xác thực.

## 4. Nhánh tải hút 12 V (khác nhánh GPIO)

- Nguồn động cơ (+) → bảo vệ/cầu chì chọn theo tải thực tế → COM relay.
- NO relay → cực (+) động cơ hút.
- Cực (−) động cơ hút → nguồn động cơ (−).
- Mạch dập xung phù hợp với loại động cơ/driver và tải cảm: chọn theo datasheet, không mặc định mọi blower có mạch điện tử bên trong dùng cùng một diode.
- NC không dùng cho phương án mặc định OFF này.

Không đưa 12 V vào chân 5V/3V3/GPIO của ESP. Không đưa dòng động cơ 60 W qua breadboard hoặc qua mạch giảm áp 5V–3A. Dây, tiếp điểm, nguồn và cầu chì phải phù hợp cả dòng hoạt động lẫn khởi động. 60W/12V ≈5A chỉ là phép tính định mức, không phải dòng khởi động tối đa.

Nếu dùng pin để nuôi cả robot: pin → hai nhánh (tải 12V phù hợp và buck 5V cho điện tử). Dùng đúng bộ sạc/bảo vệ pin. Khi ESP đang cắm USB, tránh đồng thời cấp một nguồn 5V khác vào board nếu chưa có phương án chọn nguồn/cách ly; nên thử USB cho điều khiển, nguồn tải riêng trước. Phía tiếp điểm relay có thể là mạch tải cách ly, không tự nối chung mass tải nếu không cần theo sơ đồ module.

## 5. Mô phỏng và mạch thật không tương đương hoàn toàn

- Wokwi dùng DHT22 thay DHT11; hardware code đã chuyển đúng loại.
- LED trên tiếp điểm chỉ kiểm tra đóng/ngắt, không chứng minh hút bụi.
- Không có thử tải 60W, pin, dòng khởi động hay độ kín cơ khí trong mô phỏng này.
- Tự tắt hút khi mất mạng/chạy quá 120s là chính sách firmware bản này; cần hiểu và giữ nhất quán khi demo.
