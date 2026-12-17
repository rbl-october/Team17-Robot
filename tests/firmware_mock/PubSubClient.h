#pragma once
#include <vector>
#include <utility>
#include "Arduino.h"
class PubSubClient {
public:
 bool online=true;
 std::vector<std::pair<String,String>> messages;
 PubSubClient(WiFiClient&){}
 bool connected(){return online;}
 bool publish(const char* t,const char* s,bool retained=false){if(!online)return false;messages.emplace_back(t,s);return true;}
 bool connect(const char*,const char*,int,bool,const char*){return online=true;}
 void disconnect(){online=false;}
 void subscribe(const char*,int){}
 void loop(){}
 int state(){return 0;}
 void setServer(const char*,int){}
 void setCallback(void(*)(char*,byte*,unsigned int)){}
 void setBufferSize(int){}
 void setKeepAlive(int){}
 void setSocketTimeout(int){}
};
