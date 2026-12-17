#pragma once
// 1: Wokwi DHT22 (mot cam bien thay the). 0: mach that DHT11.
#ifndef WOKWI_SIMULATION
#define WOKWI_SIMULATION 0
#endif
#if WOKWI_SIMULATION
constexpr const char* WIFI_SSID = "Wokwi-GUEST";
constexpr const char* WIFI_PASSWORD = "";
#else
constexpr const char* WIFI_SSID = "DIEN_TEN_WIFI";
constexpr const char* WIFI_PASSWORD = "DIEN_MAT_KHAU_WIFI";
#endif
constexpr const char* MQTT_HOST = "broker.hivemq.com";
constexpr uint16_t MQTT_PORT = 1883;
constexpr const char* MQTT_USER = "";
constexpr const char* MQTT_PASSWORD = "";
// Phai giong MQTT_BASE_TOPIC trong backend/.env.
constexpr const char* MQTT_BASE_TOPIC = "team17/robot01-bao-a7f3";
// Broker mac dinh de demo cong khai. Neu dung TLS, doi ca cong, CA va backend.
#define MQTT_USE_TLS 0
constexpr const char* MQTT_ROOT_CA = "";
constexpr uint8_t PIN_RELAY = 23;
constexpr uint8_t PIN_DHT = 21;
constexpr uint8_t PIN_TRIG = 2;
constexpr uint8_t PIN_ECHO = 4;
// Wokwi default npn theo operation cua simulator: LOW dong COM-NO.
// Mach that: THU BANG LED/TAI NHO, doi false neu module kich HIGH.
constexpr bool RELAY_ACTIVE_LOW = true;
constexpr uint32_t TELEMETRY_INTERVAL_MS = 2500;
constexpr uint32_t MQTT_RETRY_MS = 5000;
constexpr uint32_t WIFI_RETRY_MS = 10000;
constexpr uint32_t MAX_SUCTION_ON_MS = 120000;  // tu tat sau 2 phut, can bam bat lai
constexpr float DUST_BOX_HEIGHT_CM = 10.0f; // Nhan: chieu cao tham chieu ban dau, can do lai
constexpr float DUST_FULL_CM = 3.0f;           // can hieu chuan voi hop that
constexpr float DUST_CLEAR_CM = 4.0f;
