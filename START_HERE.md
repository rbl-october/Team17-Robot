# Chạy bản tích hợp Team17 — làm theo thứ tự này

Mở `TICH_HOP.md` để xem phần gốc Nhân được giữ và các việc còn lại. Không dán đè project gốc trước khi thử bản sao.

## 1. Chạy backend trên laptop

Trong WSL/Ubuntu, vào thư mục `Team17-IoT` đã giải nén:

```bash
bash start.sh
```

Mở Chrome: **http://localhost:8000**.

Nếu đã có Conda/Python và muốn tránh tạo venv khác:

```bash
python -m pip install -r backend/requirements.txt
python tools/configure.py
python backend/app.py
```

## 2. Chạy ESP32 trong Wokwi

Tạo bản sao project của Nhân (hoặc project ESP32 mới) để thử; chép đúng ba file từ thư mục **wokwi/**:

- `sketch.ino` — toàn bộ firmware, đã gộp header.
- `diagram.json` — sơ đồ đã sửa mass và thêm DHT22, relay.
- `libraries.txt` — các thư viện cần cài.

Bấm Run. Khi Serial có `[MQTT] Connected`, dashboard sẽ có dữ liệu sau vài giây.

- Bấm Bật/Tắt hút → relay phản ứng, web có xác nhận ESP.
- Đổi nhiệt độ DHT22 → web đổi nhiệt độ.
- Đổi HC-SR04 từ8cm xuống2,5cm → hộp báo đầy sau lọc dữ liệu.

**Chưa bật Firebase/Zalo thì chữ trên web ghi rõ thử cục bộ / Zalo tắt.** Đến đây bạn mới xác nhận đường truyền và điều khiển, chưa coi là xong ID6/8.

## 3. Bật Firebase và Zalo

Làm theo hai mục tương ứng trong **README.md**. Cần tài khoản thật của nhóm:

- Firebase: Realtime Database URL + JSON service account đặt ở backend.
- Zalo: Bot Token + chat_id. Không chép khóa vào Wokwi hoặc frontend.

Đổi `.env` rồi khởi động lại backend. ID6 phải thấy dữ liệu trong console Firebase. ID8 phải có tin nhắn trên điện thoại.

## 4. Lắp mạch thật

Đọc **docs/DAU_MACH.md**, thử cảm biến và relay trước khi nối động cơ. Firmware thật là **arduino/Team17Bao/Team17Bao.ino**; sửa WiFi trong config.h cùng thư mục.

Pin map: DHT GPIO21, relay GPIO23, HC TRIG2/ECHO4 qua cầu chia áp. **CMD không phải GND.**

Chưa có model relay/DHT11 thực tế nên phải kiểm tra mức điện áp/logic của đúng module. Không nối động cơ12V qua chân ESP hoặc buck5V–3A.

## 5. Ghép với Nhân

Gửi Nhân **docs/GIAO_THUC.md**. Nhân tích hợp tránh vật cản và gọi hook khi nghi kẹt; bản này không tự phát hiện kẹt, không điều khiển bánh hoặc buzzer.

## Có sự cố?

```bash
python tools/diagnose.py
```

Lệnh chỉ đọc trạng thái, không gửi lệnh điều khiển và không gửi Zalo. Xem kết quả cùng Serial Monitor để xác định đang lỗi WiFi, broker, topic, sensor hay cloud.
