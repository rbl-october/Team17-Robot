# Team17 — bàn giao Nhân → Bảo

Nguồn: IoT_Project-Team17(1).zip, xuất từ https://wokwi.com/projects/483560008551217153.
Bốn file gốc lưu nguyên từng byte trong `original/`. Không sửa trực tiếp project online của Nhân.

## Đối chiếu

| Mục | Bản Nhân gửi | Bản tích hợp |
|---|---|---|
| ESP32, breadboard, HC-SR04 | Đã có | Giữ cả ba part, ID và vị trí |
| Trig | GPIO2 trong code và mạch | Giữ GPIO2 |
| Echo | GPIO3 trong code, GPIO4 trong mạch | Thống nhất GPIO4, thêm chia áp |
| Mass breadboard | Nối CMD | Sửa sang GND |
| getEmptiness() | Đo xung siêu âm, chia chiều cao 10 cm | Giữ tên và ý nghĩa tỷ lệ chiều cao trống, phép đo float có timeout và kiểm tra hợp lệ |
| checkEmptiness() | if rỗng, ngưỡng 0,1 | Cập nhật lọc khoảng cách và trạng thái đầy |
| setup()/loop() | Khởi tạo chân, delay | Mở rộng đọc cảm biến, MQTT và relay |
| libraries.txt | WiFi, PubSubClient | Giữ PubSubClient; WiFi là thư viện tích hợp trong ESP32; thêm ArduinoJson và DHTesp |

Giữ nguyên phần đo khoảng cách của Nhân về nguyên lý; không tuyên bố giữ nguyên từng dòng code hoạt động. Hàm cũ được sửa để phù hợp với luồng dữ liệu chung. Giá trị khoảng cách / 10 là **tỷ lệ chiều cao trống tham chiếu**, không phải phần trăm thể tích bụi. Ngưỡng đầy 3 cm, hết đầy 4 cm do bản tích hợp chọn để trình diễn, cần hiệu chuẩn hộp thật.

## Phân công sau khi ghép

| ID | Người phụ trách | Trạng thái mã nguồn |
|---|---|---|
| 1 | Nhân | Đã nối hàm đo HC vào telemetry; Nhân kiểm tra ngưỡng và kết quả |
| 2 | Bảo | Có điều khiển web/MQTT/relay và ACK |
| 3 | Nhân | Chưa có IR/L298N/thuật toán tránh vật cản |
| 4 | Bảo | Có đọc nhiệt độ và hiển thị web; Wokwi DHT22, hardware DHT11 |
| 5 | Nhân | Chưa có buzzer và lệnh tìm thiết bị |
| 6 | Bảo | Có lưu Firebase RTDB và outbox; cần account thật |
| 7 | Nhân | Có API lịch sử và biểu đồ cơ sở để phát triển |
| 8 | Bảo | Có tích hợp Zalo cho hộp đầy, nhận event nghi kẹt; còn cần token/chat ID và logic ID3 |

Các mục có code không đồng nghĩa đã nghiệm thu trên thiết bị thật.

## Làm ngay

1. Giải nén bộ tích hợp. Đọc START_HERE.md.
2. Chạy backend trên laptop (WSL: `bash start.sh`; Windows: `powershell -ExecutionPolicy Bypass -File .\start.ps1`).
3. Mở http://localhost:8000.
4. Tạo bản sao project Nhân hoặc project ESP32 mới trên Wokwi. Chép lần lượt **ba file trong wokwi/**. Chúng là bộ đồng nhất, không trộn với sketch/diagram cũ.
5. Run và thử lần lượt nhiệt độ, hộp bụi, nút bật/tắt hút. LED chỉ kiểm tra relay; không phải mô phỏng động cơ.
6. Chỉ khi đã chạy được, thống nhất với Nhân dùng bản mới làm project chung.

Không chạy song song hai bản firmware có cùng MQTT_BASE_TOPIC. Nếu đổi topic bằng tools/configure.py, dùng ba file wokwi sau khi chạy script, không dùng file rời tải trước đó. Dừng backend cũ trước khi chạy bản mới.

## Chân giữ cho Nhân phát triển

Đã dùng: GPIO2 (TRIG), GPIO4 (ECHO), GPIO21 (DHT), GPIO23 (relay).
GPIO2 là chân strapping, xem docs/DAU_MACH.md về nạp firmware thật.
Không dùng lại các chân trên và chân TX/RX nếu còn Serial Monitor.
Trước khi thêm IR, L298N, buzzer: Nhân và Bảo thống nhất pin map mới. GPIO34/35/36/39 chỉ dùng đầu vào, cần cấp mức logic an toàn và pull-up ngoài nếu cần. Không tự nối các cảm biến xuất tín hiệu 5V vào GPIO ESP32.

Lưu ý cho ID3: serviceNetwork() có thể chờ kết nối MQTT vài giây; không coi vòng loop là bộ điều khiển thời gian thực. Nhân cần đảm bảo ngắt bánh khi mất kết nối/không được cập nhật điều khiển đúng hạn, hoặc tách điều khiển an toàn tại chỗ khỏi việc kết nối mạng.

Điểm ghép tiếp trong code: setup() để khởi tạo, loop() để chạy máy trạng thái tránh vật cản và còi, onMqttMessage() để mở rộng lệnh. Chia sẻ một bộ telemetry, một MQTT client, một backend. Xem docs/GIAO_THUC.md cho hợp đồng dữ liệu và sự kiện nghi kẹt.

## Mạch thật

Không sử dụng cấu hình broker MQTT công khai không xác thực để điều khiển động cơ thật. Chỉ dùng như demo mô phỏng/relay không tải. Khi cấp nguồn động cơ, cần broker có xác thực, kiểm tra logic module relay, nguồn 12V, bảo vệ và dòng khởi động theo datasheet. Đọc docs/DAU_MACH.md. Không nối động cơ hút 60W qua breadboard hoặc nguồn buck 5V-3A.
