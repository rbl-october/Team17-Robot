#pragma once
#define WL_CONNECTED 3
#define WIFI_STA 1
struct WiFiClient { void setTimeout(int){} };
struct WifiMock { int status(){return WL_CONNECTED;} void begin(const char*,const char*,int){} void mode(int){} };
inline WifiMock WiFi;
