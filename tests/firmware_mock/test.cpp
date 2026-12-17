#include "../../wokwi/sketch.ino"
#include <cassert>
#include <iostream>
void command(const char* id,const char* action,bool enabled){
 JsonDocument d;d["command_id"]=id;d["target_boot_id"]=bootId;d["action"]=action;d["enabled"]=enabled;d["duration_ms"]=5000;
 std::string msg;serializeJson(d,msg); char topic[128];strcpy(topic,cmdTopic.c_str());
 onMqttMessage(topic,(byte*)msg.data(),msg.size());
}
int main(){
 setup();
 assert(modes[26]==INPUT&&modes[27]==INPUT&&modes[13]==OUTPUT);
 assert(!suctionEnabled&&!buzzerEnabled&&pins[23]==HIGH);
 for(int i=0;i<5;i++)sampleDust();assert(dustValid&&!dustFull);
 echoUs=145;for(int i=0;i<5;i++)sampleDust();assert(dustFull);
 echoUs=0;sampleDust();assert(!dustValid&&dustFull);
 echoUs=464;for(int i=0;i<7;i++)sampleDust();assert(dustValid&&!dustFull);
 command("1","set_suction",true);assert(suctionEnabled&&pins[23]==LOW);
 command("2","set_buzzer",true);assert(buzzerEnabled&&freq==3000);
 clockMs=200;serviceOutputs();assert(freq==2200);
 clockMs=2000;command("2","set_buzzer",true);assert(buzzerStarted==0);
 clockMs=5000;serviceOutputs();assert(!buzzerEnabled&&freq==0&&suctionEnabled);
 clockMs=6000;pins[FL]=HIGH;avoidObstacles();assert(motion==TURN_RIGHT);
 clockMs=6500;pins[LEFT_PIN]=pins[RIGHT_PIN]=pins[RL]=HIGH;avoidObstacles();assert(motion==STUCK&&stuckSent);
 auto prev=mqtt.messages.size();avoidObstacles();assert(mqtt.messages.size()==prev);
 pins[FL]=pins[LEFT_PIN]=pins[RIGHT_PIN]=pins[RL]=LOW;avoidObstacles();assert(motion==FORWARD);
 publishTelemetry();JsonDocument doc;deserializeJson(doc,mqtt.messages[mqtt.messages.size()-2].second);assert(doc["temperature_c"]==28&&doc["buzzer_enabled"]==false&&doc["motion_state"]=="forward");
 std::cout<<"PASS: firmware logic, real ArduinoJson, mocked ESP32 / MQTT / sensors"<<std::endl;
}
