// Team17: Nhan ID 1 baseline + Bao IDs 2, 4, 6, 8.
// ID 3 / ID 5 await Nhan; ID 7 can use backend history API.
#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHTesp.h>
#include <esp_system.h>
#include "config.h"
#include "dust_filter.h"
#if MQTT_USE_TLS
#include <WiFiClientSecure.h>
WiFiClientSecure transport;
#else
WiFiClient transport;
#endif
PubSubClient mqtt(transport);
DHTesp dht;
DustFilter dust(DUST_FULL_CM, DUST_CLEAR_CM);
String bootId, clientId, topicTelemetry, topicCommand, topicState, topicEvent, topicAvailability;
String recentCommands[8];
uint8_t recentCursor=0;
uint32_t sequence=0, eventSequence=0;
uint32_t lastTelemetry=0, lastDust=0, lastMqttAttempt=0, lastWifiAttempt=0, suctionStarted=0;
bool suctionEnabled=false, temperatureValid=false;
float temperatureC=0;

void setSuction(bool enabled) {
  digitalWrite(PIN_RELAY, enabled == RELAY_ACTIVE_LOW ? LOW : HIGH);
  suctionEnabled=enabled;
  if (enabled) suctionStarted=millis();
  Serial.printf("[RELAY] command state=%s (not motor feedback)\n", enabled?"ON":"OFF");
}

bool publishDocument(const String& topic, const JsonDocument& doc) {
  if (!mqtt.connected()) return false;
  char output[900];
  if (measureJson(doc) >= sizeof(output)) return false;
  size_t len=serializeJson(doc,output,sizeof(output));
  return mqtt.publish(topic.c_str(), reinterpret_cast<const uint8_t*>(output), len, false);
}

void publishState(const char* commandId="", const char* result="heartbeat") {
  JsonDocument doc;
  doc["boot_id"]=bootId; doc["uptime_ms"]=millis();
  doc["suction_enabled"]=suctionEnabled;
  doc["command_id"]=commandId; doc["result"]=result;
  publishDocument(topicState,doc);
}

// NHAN: call once when your actual avoidance state machine detects suspected stuck.
// Return value must be handled by caller; false means event was NOT delivered to broker.
// No automatic jam detection is claimed in this Bao-only firmware.
bool publishRobotEvent(const char* kind, const char* detail) {
  JsonDocument doc;
  doc["boot_id"]=bootId;
  doc["event_id"]=bootId+"-"+String(++eventSequence);
  doc["kind"]=kind; doc["detail"]=detail;
  return publishDocument(topicEvent,doc);
}

void onMqttMessage(char* topic, byte* payload, unsigned int length) {
  if (String(topic)!=topicCommand || length>700) return;
  JsonDocument doc;
  if (deserializeJson(doc,payload,length)) { Serial.println("[CMD] Invalid JSON"); return; }
  if (!doc["command_id"].is<const char*>() || !doc["target_boot_id"].is<const char*>()) return;
  String id=doc["command_id"].as<String>();
  if (id.length()==0 || id.length()>64 || doc["target_boot_id"].as<String>()!=bootId) return;
  if (doc["action"].as<String>()!="set_suction" || !doc["enabled"].is<bool>()) {
    publishState(id.c_str(),"rejected"); return;
  }
  for (const String& seen: recentCommands) if (seen==id) {
    publishState(id.c_str(),"applied"); return; // never toggle or extend run timeout on duplicate
  }
  bool enabled=doc["enabled"].as<bool>();
  setSuction(enabled);
  recentCommands[recentCursor]=id; recentCursor=(recentCursor+1)%8;
  publishState(id.c_str(),"applied");
}

void serviceNetwork() {
  uint32_t now=millis();
  if (WiFi.status()!=WL_CONNECTED) {
    if (suctionEnabled) setSuction(false);
    if (mqtt.connected()) mqtt.disconnect();
    if (now-lastWifiAttempt>=WIFI_RETRY_MS) {
      lastWifiAttempt=now;
      Serial.println("[WiFi] Reconnecting");
#if WOKWI_SIMULATION
      WiFi.begin(WIFI_SSID,WIFI_PASSWORD,6);
#else
      WiFi.begin(WIFI_SSID,WIFI_PASSWORD);
#endif
    }
    return;
  }
  if (!mqtt.connected()) {
    if (suctionEnabled) setSuction(false);
    if (now-lastMqttAttempt<MQTT_RETRY_MS) return;
    lastMqttAttempt=now;
    Serial.println("[MQTT] Connecting");
    bool ok;
    if (strlen(MQTT_USER)) ok=mqtt.connect(clientId.c_str(),MQTT_USER,MQTT_PASSWORD,topicAvailability.c_str(),1,true,"offline");
    else ok=mqtt.connect(clientId.c_str(),topicAvailability.c_str(),1,true,"offline");
    if (ok) {
      mqtt.subscribe(topicCommand.c_str(),1);
      mqtt.publish(topicAvailability.c_str(),"online",true);
      publishState();
      Serial.println("[MQTT] Connected");
    } else Serial.printf("[MQTT] Failed, state=%d\n",mqtt.state());
  } else mqtt.loop();
}

// NHAN - ID 1: keep the original getEmptiness/checkEmptiness interface.
// Ratio = measured free height / reference box height; NOT measured dust volume.
// NAN means invalid: never turn a failed reading into a full-box alert.
double getEmptiness() {
  digitalWrite(PIN_TRIG,LOW); delayMicroseconds(2);
  digitalWrite(PIN_TRIG,HIGH); delayMicroseconds(10); digitalWrite(PIN_TRIG,LOW);
  unsigned long duration=pulseIn(PIN_ECHO,HIGH,25000UL);
  if (!duration) return NAN;
  const double distanceCm=duration/58.0;
  if (distanceCm<2.0 || distanceCm>400.0) return NAN;
  return distanceCm / DUST_BOX_HEIGHT_CM;
}

// Feed Nhan's measurement to the shared debounced dust state.
// Replaces the unfinished if(emptiness <= .1) in the submitted sketch.
// Full / clear thresholds are calibrated in centimetres in config.h.
void checkEmptiness(double emptiness) {
  if (isnan(emptiness)) dust.invalid();
  else dust.add(static_cast<float>(emptiness * DUST_BOX_HEIGHT_CM));
}

void sampleDust() {
  checkEmptiness(getEmptiness());
}

void publishTelemetry() {
  TempAndHumidity reading=dht.getTempAndHumidity();
  temperatureValid=!isnan(reading.temperature) && reading.temperature>=-40 && reading.temperature<=80;
  if (temperatureValid) temperatureC=reading.temperature;
  JsonDocument doc;
  doc["boot_id"]=bootId; doc["seq"]=++sequence; doc["uptime_ms"]=millis();
  doc["simulation"]=bool(WOKWI_SIMULATION);
#if WOKWI_SIMULATION
  doc["sensor_model"]="DHT22 (Wokwi)";
#else
  doc["sensor_model"]="DHT11";
#endif
  doc["temperature_valid"]=temperatureValid;
  if (temperatureValid) doc["temperature_c"]=temperatureC; else doc["temperature_c"]=nullptr;
  doc["dust_valid"]=dust.valid();
  if (dust.valid()) { doc["dust_distance_cm"]=dust.distance(); doc["dust_full"]=dust.full(); }
  else { doc["dust_distance_cm"]=nullptr; doc["dust_full"]=nullptr; }
  doc["suction_enabled"]=suctionEnabled;
  bool sent=publishDocument(topicTelemetry,doc);
  Serial.printf("[SAMPLE] temp=%s dust=%s relay=%s MQTT=%s\n",temperatureValid?String(temperatureC,1).c_str():"INVALID",
    dust.valid()?String(dust.distance(),1).c_str():"INVALID",suctionEnabled?"ON":"OFF",sent?"sent":"not sent");
}

// NHAN: initialise IR/L298N/buzzer here after agreeing pin map.
void setup() {
  Serial.begin(115200);
  // Initialise relay OFF before network or sensor work.
  digitalWrite(PIN_RELAY,RELAY_ACTIVE_LOW?HIGH:LOW);
  pinMode(PIN_RELAY,OUTPUT); setSuction(false);
  pinMode(PIN_TRIG,OUTPUT); digitalWrite(PIN_TRIG,LOW); pinMode(PIN_ECHO,INPUT);
#if WOKWI_SIMULATION
  dht.setup(PIN_DHT,DHTesp::DHT22);
#else
  dht.setup(PIN_DHT,DHTesp::DHT11);
#endif
  char boot[32]; snprintf(boot,sizeof(boot),"%08lx%08lx",(unsigned long)esp_random(),(unsigned long)esp_random());
  bootId=boot; clientId="team17-esp-"+bootId;
  topicTelemetry=String(MQTT_BASE_TOPIC)+"/telemetry";
  topicCommand=String(MQTT_BASE_TOPIC)+"/cmd";
  topicState=String(MQTT_BASE_TOPIC)+"/state";
  topicEvent=String(MQTT_BASE_TOPIC)+"/event";
  topicAvailability=String(MQTT_BASE_TOPIC)+"/availability";
#if MQTT_USE_TLS
  if (!strlen(MQTT_ROOT_CA)) { Serial.println("TLS requires a CA certificate; refusing insecure connection."); while(true) delay(1000); }
  transport.setCACert(MQTT_ROOT_CA);
  configTime(0,0,"pool.ntp.org","time.nist.gov");
#endif
  transport.setTimeout(2);  // WiFiClient uses seconds on this ESP32 core
  mqtt.setServer(MQTT_HOST,MQTT_PORT); mqtt.setCallback(onMqttMessage);
  mqtt.setBufferSize(1024); mqtt.setKeepAlive(15); mqtt.setSocketTimeout(2);
  WiFi.mode(WIFI_STA);
#if WOKWI_SIMULATION
  WiFi.begin(WIFI_SSID,WIFI_PASSWORD,6);
#else
  WiFi.begin(WIFI_SSID,WIFI_PASSWORD);
#endif
  lastMqttAttempt=millis()-MQTT_RETRY_MS;
  Serial.printf("[BOOT] %s topic=%s\n",bootId.c_str(),MQTT_BASE_TOPIC);
}

void loop() {
  serviceNetwork();
  uint32_t now=millis();
  if (now-lastDust>=250) { lastDust=now; sampleDust(); }
  if (suctionEnabled && now-suctionStarted>=MAX_SUCTION_ON_MS) {
    setSuction(false); publishState("","auto_off_timeout");
  }
  if (now-lastTelemetry>=TELEMETRY_INTERVAL_MS) { lastTelemetry=now; publishTelemetry(); }
  // NHAN: service obstacle avoidance and buzzer here, without long delays.
  delay(2);
}
