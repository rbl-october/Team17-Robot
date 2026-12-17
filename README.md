# Team 17 — Tích hợp bản Nhân và phần Bảo (ID 2, 4, 6, 8)

## Đọc trước khi chạy

Bộ này lấy bản IoT_Project-Team17(1).zip của Nhân làm nền, lưu nguyên bản trong original/. KHÔNG phải toàn bộ robot đã hoàn thành. Xem TICH_HOP.md để biết thay đổi và phân công.
- ID 2: web → backend → MQTT → ESP32 → relay, có xác nhận `command_id`.
- ID 4: DHT11 trên mạch thật; Wokwi dùng DHT22, ghi rõ trên dashboard và bản ghi.
- ID 6: backend lưu lịch sử nhiệt độ + trạng thái hộp bụi vào Firebase Realtime Database.
- ID 8: backend gửi cảnh báo Zalo khi hộp bụi chuyển sang đầy; tiếp nhận sự kiện nghi kẹt từ thuật toán của Nhân.
- HC-SR04, breadboard, TRIG2/ECHO4 và giao diện hai hàm gốc của Nhân được giữ; sửa xử lý và nguồn để cung cấp đầu vào hộp bụi. Không thay thế phần tránh vật cản của Nhân.
- API truy vấn lịch sử và biểu đồ nhỏ là chỗ tích hợp cho ID 7 của Nhân.

**Chưa có khóa Firebase hoặc Zalo:** mặc định chạy thử cục bộ, không gửi Zalo. Giao diện nói rõ; SQLite cục bộ KHÔNG được tính là hoàn thành lưu cloud.

**Quan trọng về giới hạn giả lập:** DHT22 là một cảm biến thay thế DHT11. LED trong diagram chỉ là đồng hồ kiểm tra tiếp điểm relay, không được tự nhận là đã mô phỏng động cơ hút. Quy định môn học giới hạn số thiết bị thay thế; cần chốt với giảng viên nếu dùng LED như một thiết bị thay động cơ để nghiệm thu. Có thể bỏ LED kiểm tra và trình diễn relay, nhưng động cơ thật vẫn cần kiểm chứng riêng.

## Chạy nhanh trong WSL / Ubuntu

```bash
cd /duong/dan/Team17-IoT
bash start.sh
```

Mở **http://localhost:8000** trên Chrome Windows. Không chạy `python -m http.server`: cần backend MQTT thật của dự án.

Nếu dùng Python đã cài trong Conda:

```bash
python -m pip install -r backend/requirements.txt
python tools/configure.py --topic team17/robot01-bao-2412019
python backend/app.py
```

Chọn topic riêng, chạy `configure.py` TRƯỚC khi chép firmware sang Wokwi. Backend và ESP phải cùng topic và cùng broker. Script không thay broker; nếu đổi broker, sửa cả `backend/.env` và `firmware/config.h`, rồi chạy script để cập nhật các bản sao.

## Chạy trên Windows PowerShell

Cần Python 3.10 trở lên (khuyên 3.11 hoặc 3.12). Tại thư mục gốc:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Nếu chưa có lệnh `py`, dùng Python đã cài/Conda và ba lệnh thủ công ở trên.

## Wokwi — cách ít thao tác nhất

1. Tạo bản sao project hiện tại của Nhân trên Wokwi hoặc một project ESP32 Arduino mới. Không ghi đè project gốc trước khi thử thành công.
2. Chép toàn bộ `wokwi/sketch.ino` vào tab sketch. Đây là bản tự chứa, không cần tạo tab header.
3. Thay `diagram.json` bằng `wokwi/diagram.json`.
4. Thêm các thư viện trong `wokwi/libraries.txt` qua Library Manager hoặc tab libraries.txt.
5. Bấm Run. Serial Monitor ở 115200 phải lần lượt có `[BOOT]`, `[MQTT] Connected`, `[SAMPLE] ... MQTT=sent`.
6. Backend chạy trên máy tính cùng lúc. Dashboard phải chuyển sang **Robot trực tuyến**.
7. Bấm **Bật hút**: trạng thái phải qua chờ xác nhận rồi ESP xác nhận. Quan sát relay/LED kiểm tra tiếp điểm. Bấm **Tắt hút** để kiểm tra chiều còn lại.
8. Bấm DHT22 trên Wokwi, đổi nhiệt độ; sau khoảng 2,5 giây dashboard phải đổi.
9. Bấm HC-SR04, đổi khoảng cách xuống 2–2,5 cm; chờ khoảng 2 giây lọc ổn định. Sau bản tin tiếp theo, hộp báo đầy và có sự kiện cảnh báo. Đổi lên 8 cm để xóa trạng thái đầy. Không đặt 1 cm: dưới dải đo hợp lệ.

Wokwi public gateway truy cập được broker công khai nhưng không truy cập `localhost` của bạn. Vì ESP và backend đều kết nối ra cùng broker, không cần mở cổng máy tính hoặc gateway trả phí.

**Relay mặc định cấu hình active-low, dùng COM–NO.** Wokwi docs hiện có mô tả thuộc tính và operation chưa hoàn toàn nhất quán: nếu quan sát tải kiểm tra đảo ngược, đổi `RELAY_ACTIVE_LOW`, chạy lại `python tools/configure.py`, rồi chép sketch mới. Mạch thật cũng phải xác định active-low/high trước khi nối động cơ.

## Bật Firebase thật — ID 6

1. Tạo Firebase project của nhóm; tạo **Realtime Database**, không phải Firestore.
2. Lấy Database URL dạng `https://...firebasedatabase.app` hoặc `https://...firebaseio.com` từ console, không đoán tên URL.
3. Trong Project settings → Service accounts, tạo private key cho backend. Lưu JSON thành `backend/service-account.json`. Không đưa file này vào Wokwi, frontend hoặc Git.
4. Trong `backend/.env`:

```dotenv
STORAGE_MODE=firebase
FIREBASE_DATABASE_URL=https://DATABASE_THAT_CUA_NHOM.firebasedatabase.app
FIREBASE_SERVICE_ACCOUNT=./service-account.json
FIREBASE_ROOT=team17/robot01-bao-2412019
```

5. `backend/firebase.rules.json` là mẫu rules chặn client trực tiếp và thêm index. Nếu đổi root/robot ID, chỉnh đường dẫn index tương ứng. Backend dùng service account nên không cần mở `.read`/`.write` công khai.
6. Khởi động lại backend. Chờ dashboard có **Đã đồng bộ cloud > 0**.
7. Kiểm tra console tại `team17/.../history`: phải có NHIỀU bản ghi khác nhau, mỗi bản ghi có thời gian và giá trị.
8. Bấm **Tải lịch sử**: nhãn phải ghi nguồn Firebase. Khi Firebase lỗi, dashboard báo lỗi, không lén dùng dữ liệu local để vẽ như cloud.

Backend giữ một outbox SQLite để thử đồng bộ lại nếu Firebase tạm lỗi. Mỗi bản ghi có khóa từ boot_id + seq, retry ghi đúng khóa đó để không nhân đôi lịch sử. `received_at_ms` là giờ backend nhận dữ liệu (UTC epoch ms), KHÔNG phải giờ đo chính xác đã đồng bộ của ESP.

## Bật Zalo thật — ID 8

1. Tạo Zalo Bot theo tài liệu chính thức: https://docs.zaloplatforms.com/docs/BOT/create_bot
2. Điền `ZALO_BOT_TOKEN` vào `backend/.env` (giữ `ZALO_ENABLED=false` trong bước cấu hình).
3. Nhắn tin cho bot của bạn bằng tài khoản sẽ nhận cảnh báo, rồi chạy:

```bash
python tools/zalo_setup.py --get-chat-id
```

Lệnh này đọc cập nhật, không tự gửi tin. Nếu bot đã có webhook thì getUpdates không hoạt động; đừng xóa webhook của hệ thống khác để chạy thử.

4. Chép ID trả về vào `ZALO_CHAT_ID`. Chủ động kiểm tra bằng một tin nhắn:

```bash
python tools/zalo_setup.py --send-test
```

Lệnh này **gửi một tin nhắn thật** tới người nhận đã cấu hình. Không gửi token vào chat hay đưa lên Git.

5. Đổi `ZALO_ENABLED=true`, khởi động lại backend. Đưa HC-SR04 từ 8 cm xuống 2,5 cm. Tin nhắn mới phải đến điện thoại, và nhật ký báo `sent`.
6. Không mong hệ thống gửi lại các cảnh báo cũ đã ghi khi Zalo đang tắt. Để thử lại: đưa hộp về chưa đầy, chờ cooldown ít nhất 60 giây rồi làm đầy lại.

`sent` nghĩa API Zalo chấp nhận yêu cầu, không chứng minh người nhận đã đọc hoặc điện thoại đã hiện thông báo nổi. Cần trực tiếp kiểm tra điện thoại. Nếu gửi lỗi/timeout, nhật ký ghi `failed_or_unknown`; không tự retry để tránh gửi trùng khi dịch vụ đã nhận nhưng phản hồi bị mất.

## Mạch thật

Dùng `arduino/Team17Bao/Team17Bao.ino`, mở đúng thư mục Team17Bao trong Arduino IDE. Cài ESP32 board package; chọn đúng board và cổng. Cài PubSubClient, ArduinoJson 7, DHT sensor library for ESPx. Sửa WiFi trong `arduino/Team17Bao/config.h`. Bản này đã đặt `WOKWI_SIMULATION=0` để đọc DHT11.

Đọc **docs/DAU_MACH.md** trước khi cấp nguồn động cơ. Bộ này chỉ hỗ trợ ESP32-WROOM/DevKit theo pin map, không mặc định đúng cho ESP32-C3/S3 hay Arduino Uno.

## Điểm tích hợp với Nhân

- Không tự nối sáu IR/L298N vào bản này khi chưa thống nhất chân.
- Nhân có thể đưa state machine tránh vật cản vào `loop()`, dùng `millis()`, không delay dài.
- Khi logic thật kết luận nghi kẹt, gọi `publishRobotEvent("suspected_stuck", "avoidance_timeout")` một lần ở thời điểm chuyển trạng thái. Chỉ gọi lại sau khi đã thoát và kẹt lần mới.
- Hook trả `false` khi không gửi được; Nhân cần giữ sự kiện để retry có kiểm soát. Bản này không khẳng định đã có thuật toán kẹt hay phản hồi encoder.
- Đừng dùng `PIN_RELAY=23`, `PIN_DHT=21`, `PIN_TRIG=2`, `PIN_ECHO=4` cho L298N/IR.
- Chi tiết topic/payload: **docs/GIAO_THUC.md**.

## Hành vi cần biết

- Khởi động luôn TẮT hút; khi firmware phát hiện WiFi/MQTT mất, TẮT hút. Phát hiện đứt mạng có độ trễ theo socket/keepalive, không bảo đảm tức thì.
- Mỗi lần bật giới hạn 120 giây để tránh chạy vô hạn; cấu hình `MAX_SUCTION_ON_MS` nếu nhóm có chính sách khác.
- Lệnh có command_id, target_boot_id; backend chỉ xác nhận khi ESP trả cùng ID và cùng trạng thái. Không xác nhận được tốc độ động cơ hay lực hút.
- Cảm biến lỗi → `null`, không biến thành 0. Dữ liệu cũ trên web có nhãn; không xem là phép đo mới.
- Broker mặc định công khai, MQTT không mã hóa: chỉ phù hợp demo Wokwi/relay không tải. Không điều khiển động cơ thật với cấu hình broker công khai không xác thực; topic riêng không phải cơ chế bảo mật. Để triển khai cần broker có xác thực/TLS và bảo vệ web. Không public backend hiện tại ra Internet.
- ESP gửi QoS 0 do PubSubClient; subscribe command QoS 1. Khi mất mạng, mẫu chưa gửi không được lưu trên ESP. Outbox chỉ bảo vệ bản tin BACKEND ĐÃ NHẬN.

## Kiểm thử lại

```bash
python -m pip install -r backend/requirements.txt
python -m pip install -r tests/requirements.txt
python -m unittest discover -s tests -v
node --check backend/static/app.js
```

Kiểm tra trình duyệt tùy chọn: `python -m playwright install chromium`, sau đó `TEST_BROWSER=1 python -m unittest discover -s tests -v` (WSL).

Kiểm tra compile ESP: `pio run -d firmware` sau khi cài PlatformIO. Không cần cài PlatformIO nếu chỉ dùng Wokwi/Arduino IDE.

Xem **docs/KIEM_THU.md** để biết chính xác đã chạy kiểm tra nào, phần nào cần nhóm xác nhận với tài khoản/mạch thật.
