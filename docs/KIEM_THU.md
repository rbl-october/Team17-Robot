# Phạm vi kiểm thử và giới hạn

## Đã thực hiện

- 22 kiểm thử Python thành công (suite có23 mục; một mục trình duyệt tùy chọn được bỏ qua):
  - Phép đo → backend → lịch sử; khử boot_id/seq trùng.
  - Command ID / trạng thái / boot khớp mới xác nhận lệnh.
  - Timeout, thiết bị reset, mất kết nối, stale và retained data.
  - Dữ liệu cảm biến lỗi không biến thành0 hoặc tự xóa cảnh báo đầy.
  - Cảnh báo chỉ theo chuyển trạng thái và cooldown; event ID không gửi lặp.
  - Outbox Firebase; test adapter ghi đúng record key bằng mock, KHÔNG gọi tài khoản cloud.
  - Zalo đúng method/payload và xử lí lỗi bằng HTTP mock, KHÔNG gửi tin thật.
  - Một MQTT broker chạy thật ở localhost + backend HTTP thật + client giả lập ESP: bấm lệnh qua HTTP, bản tin qua MQTT, ACK về web; cảm biến vào lịch sử và tạo cảnh báo disabled.
- C++ native test DustFilter: median, xác nhận, hysteresis, invalid/NaN.
- `node --check` với JavaScript dashboard.
- Python compileall; import dependency Firebase/Paho.
- Hai test hồi quy bản ghép: giữ part/vị trí gốc, sơ đồ và pin code nhất quán, giữ hai hàm của Nhân, một setup/loop, đồng bộ ba bản sao.
- JSON diagram: ID part hợp lệ, bỏ nối CMD làm mass.
- PlatformIO ESP32-WROOM (`espressif32@6.12.0`, Arduino core2.0.17): biên dịch thành công cả nhánh Wokwi/DHT22 và nhánh hardware/DHT11 của bản ghép. RAM 45.168 byte cho mỗi nhánh; flash 765.937 / 765.957 byte tương ứng.

Bản self-contained wokwi/sketch.ino cũng đã được biên dịch riêng thành công.

Các phiên bản thư viện ESP đã compile: PubSubClient2.8.0, ArduinoJson7.4.3, DHT sensor library for ESPx1.19.0.

## Chưa thực hiện / không được suy diễn

- Chưa chạy trực tiếp project trong Wokwi web; compile không chứng minh mọi pin simulator đã đúng hành vi, đặc biệt chiều relay. Cần bước test tiếp điểm trong README.
- Chưa có Firebase service account / Database URL của nhóm: chưa chứng minh ghi/đọc trên cloud thật.
- Chưa có Zalo token/chat_id: chưa gửi hoặc nhận tin thật. Không tự bịa khóa.
- Chưa có board/sensor/relay/tải12V thật: chưa xác nhận dòng, mức logic, cực tính, tương thích driver hay lực hút.
- Trình duyệt headless không chạy được trong môi trường kiểm thử: bản Chromium cài sẵn thiếu executable, tải bổ sung bị chặn. Có test browser tùy chọn trong suite để chạy trên laptop, nhưng không ghi là đã pass browser.
- Chưa có thuật toán tránh vật cản của Nhân: hook nghi kẹt là điểm tích hợp, không phải phát hiện kẹt đã hoàn thành.

## Lệnh chạy lại

```bash
python -m pip install -r backend/requirements.txt -r tests/requirements.txt
python -m unittest discover -s tests -v
node --check backend/static/app.js
g++ -std=c++11 -Wall -Wextra -pedantic tests/dust_filter_test.cpp -o /tmp/dust-test
/tmp/dust-test
pio run -d firmware
```

Nếu có Chromium phù hợp:

```bash
TEST_BROWSER=1 CHROMIUM_PATH=/duong/dan/chrome python -m unittest discover -s tests -v
```

Broker localhost, client ESP giả lập và HTTP tests là test tích hợp hợp đồng phần mềm; không phải test firmware đang chạy trên chip.
