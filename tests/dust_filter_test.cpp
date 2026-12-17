#include <cassert>
#include <limits>
#include "../firmware/dust_filter.h"
int main(){
  DustFilter d(3,4);
  for(int i=0;i<8;i++)d.add(8);
  assert(d.valid()&&!d.full());
  d.add(2.5);assert(!d.full()); // single noisy sample
  for(int i=0;i<10;i++)d.add(2.5);
  assert(d.full());
  for(int i=0;i<10;i++)d.add(3.5);
  assert(d.full()); // hysteresis
  for(int i=0;i<10;i++)d.add(5);
  assert(!d.full());
  d.invalid();assert(!d.valid());
  d.add(0);assert(!d.valid());
  d.add(std::numeric_limits<float>::quiet_NaN());assert(!d.valid());
}
