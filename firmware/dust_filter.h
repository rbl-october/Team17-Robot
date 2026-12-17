#pragma once
#include <stddef.h>
// Standalone logic, also tested natively without ESP hardware.
class DustFilter {
  float readings[5] = {};
  size_t count = 0, cursor = 0;
  unsigned int confirmations = 0;
  bool fullValue = false, validValue = false;
  float distanceValue = 0;
  const float fullThreshold, clearThreshold;
public:
  DustFilter(float fullCm, float clearCm): fullThreshold(fullCm), clearThreshold(clearCm) {}
  void invalid() { validValue = false; count = cursor = confirmations = 0; }
  void add(float cm) {
    if (!(cm >= 2 && cm <= 400)) { invalid(); return; }
    readings[cursor] = cm; cursor = (cursor+1)%5;
    if (count < 5) ++count;
    if (count < 5) { validValue = false; return; }
    float sorted[5];
    for (size_t i=0;i<5;++i) sorted[i]=readings[i];
    for (size_t i=1;i<5;++i) for(size_t j=i;j>0 && sorted[j]<sorted[j-1];--j) {
      float t=sorted[j]; sorted[j]=sorted[j-1]; sorted[j-1]=t;
    }
    distanceValue = sorted[2]; validValue = true;
    bool candidate = fullValue ? distanceValue < clearThreshold : distanceValue <= fullThreshold;
    if (candidate != fullValue) {
      if (++confirmations >= 3) { fullValue=candidate; confirmations=0; }
    } else confirmations=0;
  }
  bool valid() const { return validValue; }
  bool full() const { return fullValue; }
  float distance() const { return distanceValue; }
};
