#pragma once
#include "BatteryLevel.h"
uint32_t batteryMillivolts=0,batterySampleAt=0;
int batteryLevel=-1;
bool batterySampled=false;
void batteryBegin() {
  // Round Display A0/D0: switched 470k/470k divider. Never drive this pin.
  pinMode(A0,INPUT);
  analogReadResolution(12);
  analogSetPinAttenuation(A0,ADC_11db);
}
void batteryService() {
  uint32_t now=millis();
  if(batterySampled&&uint32_t(now-batterySampleAt)<2000)return;
  batterySampleAt=now;
  uint32_t readings[16];
  analogReadMilliVolts(A0);
  for(int i=0;i<16;++i)readings[i]=analogReadMilliVolts(A0);
  for(int i=1;i<16;++i)for(int j=i;j>0&&readings[j]<readings[j-1];--j){uint32_t t=readings[j];readings[j]=readings[j-1];readings[j-1]=t;}
  uint32_t mv=readings[7]+readings[8]; // Median times divider ratio 2.
  if(batteryPercent(mv)<0){batteryMillivolts=mv;batteryLevel=-1;batterySampled=true;return;}
  batteryMillivolts=(!batterySampled||batteryLevel<0)?mv:(batteryMillivolts*3+mv)/4;
  batteryLevel=batteryPercent(batteryMillivolts);batterySampled=true;
}
void batteryStatus() {
  hostLink.printf("BATTERY millivolts=%lu percent=%d estimated=1 pin=A0 divider=2\n",(unsigned long)batteryMillivolts,batteryLevel);
}
