# Giao thức tích hợp Bảo ↔ Nhân

## Chân đang dùng

ESP32-WROOM DevKit: relay GPIO23, DHT GPIO21, HC-SR04 TRIG2/ECHO4.
Không dùng CMD/CLK/D0/D1/D2/D3 của flash. Không dùng lại các GPIO trên cho IR/L298N.

## MQTT

Mặc định broker.hivemq.com:1883, không TLS; chỉ demo công khai. ESP/backend phải cùng host, port, auth, TLS và namespace. Namespace mặc định `team17/robot01-bao-a7f3`; đổi bằng `tools/configure.py --topic ...` để tránh nhóm khác.

| Suffix | Publisher → subscriber | Retain | Ý nghĩa |
|---|---|---|---|
| `/telemetry` | ESP → backend | false | Mẫu cảm biến mới, khoảng 2,5 giây/mẫu |
| `/state` | ESP → backend | false | Xác nhận điều khiển relay; không phải feedback motor |
| `/cmd` | backend → ESP | false | Lệnh đặt trạng thái hút |
| `/event` | ESP → backend | false | Sự kiện nghi kẹt do thuật toán Nhân xác định |
| `/availability` | ESP/broker → backend | true | `online` / LWT `offline`; online retained không đủ để xác nhận dữ liệu mới |

### Telemetry (JSON)

```json
{
  "boot_id": "a7bc11223344",
  "seq": 7,
  "uptime_ms": 17500,
  "simulation": false,
  "sensor_model": "DHT11",
  "temperature_valid": true,
  "temperature_c": 28.0,
  "dust_valid": true,
  "dust_distance_cm": 8.0,
  "dust_full": false,
  "suction_enabled": false
}
```

`seq` tăng mỗi lần lấy mẫu trong một boot; `boot_id` mới sau mỗi reset. Backend dùng cặp này để khử mẫu lặp và tạo key lịch sử. Cảm biến lỗi thì valid=false, giá trị=null, không gửi NaN/Infinity. Không đổi false/thật thành chuỗi "false"/"true".

### Command

```json
{
  "command_id": "unique-command-id",
  "action": "set_suction",
  "enabled": true,
  "target_boot_id": "a7bc11223344"
}
```

Không dùng lệnh toggle: nhận lặp không được đảo relay. ESP ghi nhớ tám command_id gần nhất, không reset thời hạn chạy khi nhận lại ID cũ. Lệnh khác boot bị bỏ qua. Không retain lệnh.

### State / ACK

```json
{
  "boot_id": "a7bc11223344",
  "uptime_ms": 18000,
  "suction_enabled": true,
  "command_id": "unique-command-id",
  "result": "applied"
}
```

Không có lệnh: command_id rỗng, result=heartbeat/auto_off_timeout. Backend chỉ kết luận applied khi command_id, target_boot_id và enabled khớp. Timeout 8 giây nghĩa chưa xác nhận; không có nghĩa chắc chắn relay chưa đổi. Online dựa dữ liệu mới tối đa 15 giây và kết nối broker backend.

### Hook nghi kẹt — Nhân bổ sung

```cpp
// Gọi tại thời điểm chuyển từ chưa kẹt sang nghi kẹt trong state machine thật.
bool sent = publishRobotEvent("suspected_stuck", "avoidance_timeout");
```

Payload hook:

```json
{
  "boot_id": "a7bc11223344",
  "event_id": "a7bc11223344-1",
  "kind": "suspected_stuck",
  "detail": "avoidance_timeout"
}
```

Backend khử event_id trùng và giới hạn cảnh báo cùng loại theo cooldown 60 giây. Hook firmware dùng publish QoS0, khi false phải giữ sự kiện để retry; khi true chỉ có nghĩa gửi được qua client, không bảo đảm người dùng đã nhận tin.

Để retry bảo đảm không trùng, Nhân có thể giữ nguyên một event_id và publish lại payload event đó, không tạo ID mới mỗi vòng loop. Nếu mất kết nối, thời gian phục hồi phụ thuộc WiFi/broker; không ghi nhận kiểu sự kiện này là đo encoder.

### Firebase ID 6 ↔ ID 7

Backend ghi tại `${FIREBASE_ROOT}/history/${record_id}`. Mỗi sample có một record_id riêng, không ghi đè một `latest` duy nhất rồi gọi là lịch sử. `set()` dùng trên mỗi key riêng để retry không nhân đôi, không dùng cùng key cho tất cả sample.

Nhân dùng GET `/api/history?limit=120` từ frontend cùng backend:

```json
{"source":"firebase","records":[{"id":"sample-key","received_at_ms":1797460000000,"temperature_c":28.0,"temperature_valid":true,"dust_full":false,"dust_valid":true}]}
```

API trả source=local khi đang thử SQLite. Với STORAGE_MODE=firebase mà cloud đọc lỗi, API trả503; frontend phải hiện lỗi, không đổi nhãn local thành cloud. Biểu đồ lấy `received_at_ms` làm trụcX và temperature_c làm trụcY, bỏ/để ngắt mẫu invalid. Backend không cung cấp secret Firebase cho browser.

## HTTP frontend ↔ backend

- GET `/api/state`: trạng thái kết nối, telemetry, command, cloud counter, alert log.
- POST `/api/suction`: JSON `{"enabled":true}`/`{"enabled":false}` →202 pending.
- GET `/api/history?limit=120`: truy vấn tối đa500 mẫu.
- Dashboard tự poll state1,5s; không có WebSocket trong bản này.

## Các thông số phải hiểu

- DHT2,5s/mẫu; HC250ms, median5 + xác nhận3 lần.
- Ngưỡng đầy≤3cm, bỏ đầy≥4cm. Chỉ là giá trị để demo, phải hiệu chuẩn hộp thật.
- `null` không có nghĩa0 hoặc chưa đầy.
- Mất WiFi/MQTT theo phát hiện của firmware → tắt hút; tối đa bật120s/lần.
- Không có logic sáu IR/L298N, buzzer ID5 hoặc định vị. Bản này phục vụ phần Bảo và điểm tích hợp; không tự nhận đã hoàn thành toàn bộ tám mục.
