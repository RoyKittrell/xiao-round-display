#pragma once
#include <stdint.h>
// Approximate single-cell LiPo charge. Load, temperature and charging affect it.
inline int batteryPercent(uint32_t mv) {
  if(mv<2800 || mv>4500)return -1;
  const uint16_t volts[]={3300,3500,3600,3700,3750,3800,3850,3900,3950,4000,4100,4200};
  const uint8_t percent[]={0,5,10,20,30,40,50,60,70,80,90,100};
  if(mv<=volts[0])return 0;
  for(unsigned i=1;i<sizeof(volts)/sizeof(volts[0]);++i) {
    if(mv<=volts[i]) {
      int p=percent[i-1]+(mv-volts[i-1])*(percent[i]-percent[i-1])/(volts[i]-volts[i-1]);
      return ((p+2)/5)*5;
    }
  }
  return 100;
}
