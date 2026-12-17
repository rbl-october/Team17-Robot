#pragma once
#include <string>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <cstdio>
#include <algorithm>
using String=std::string;
using byte=uint8_t;
using std::isnan;
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define constrain(x,a,b) ((x)<(a)?(a):((x)>(b)?(b):(x)))
inline unsigned long clockMs=0, echoUs=464;
inline int pins[40]={}, modes[40]={}, freq=0;
inline unsigned long millis(){return clockMs;}
inline void delay(unsigned long n){clockMs+=n;}
inline void delayMicroseconds(unsigned long){}
inline void pinMode(int pin,int mode){modes[pin]=mode;}
inline int digitalRead(int pin){return pins[pin];}
inline void digitalWrite(int pin,int v){pins[pin]=v;}
inline unsigned long pulseIn(int,int,unsigned long){return echoUs;}
inline void tone(int,unsigned f,unsigned long d=0){freq=f;}
inline void noTone(int){freq=0;}
struct SerialMock { void begin(int){} void println(const char*){} template <typename... A> void printf(const char*, A...){} };
inline SerialMock Serial;
