#pragma once
struct TempAndHumidity{float temperature,humidity;};
struct DHTesp{enum{DHT22};void setup(int,int){} TempAndHumidity getTempAndHumidity(){return {28,50};}};
