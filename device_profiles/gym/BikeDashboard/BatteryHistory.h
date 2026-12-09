#pragma once
#include <stdint.h>
#include <math.h>
// Runtime projections are voltage-derived observations, never a current meter.
struct BatteryHistory {
 uint32_t magic=0x42415432,sequence=0,boots=0,cycle=0;
 uint64_t awakeMs=0,sleepMs=0,usbMs=0,batteryAwakeMs=0,batterySleepMs=0,cyclingMs=0;
 uint64_t cycleAwakeMs=0,cycleSleepMs=0;
 double activeObservedHours=0,activeObservedDrop=0,sleepObservedHours=0,sleepObservedDrop=0;
 uint8_t sourceOverride=0,sleepSource=0;
 int16_t sleepPercent=-1;
 bool sleepPending=false,fullArmed=false,cycleStarted=false;
 void awake(uint32_t ms,int source,bool cycling){
  awakeMs+=ms;if(source==1)usbMs+=ms;
  else {
   batteryAwakeMs+=ms;
   if(fullArmed){++cycle;cycleAwakeMs=cycleSleepMs=0;fullArmed=false;cycleStarted=true;}
   if(cycleStarted)cycleAwakeMs+=ms;
  }
  if(cycling)cyclingMs+=ms;
 }
 void sleep(uint64_t ms,int before,int after,int startPct,int endPct){
  sleepMs+=ms;
  // Source before AND after sleep must agree. Power changes during sleep are
  // unobservable: AUTO means battery-assumed, not confirmed battery current.
  if(before!=1&&after!=1){
   batterySleepMs+=ms;if(cycleStarted)cycleSleepMs+=ms;
   if(ms>=6ULL*3600000&&startPct>=0&&endPct>=0&&startPct-endPct>=10){
    sleepObservedHours+=ms/3600000.0;sleepObservedDrop+=startPct-endPct;
   }
  }
 }
 void observeActive(uint64_t ms,int startPct,int endPct){
  if(ms>=1800000&&startPct>=0&&endPct>=0&&startPct-endPct>=10){activeObservedHours+=ms/3600000.0;activeObservedDrop+=startPct-endPct;}
 }
 void markFull(int source){
  fullArmed=true;cycleStarted=false;
  if(source!=1){++cycle;cycleAwakeMs=cycleSleepMs=0;fullArmed=false;cycleStarted=true;}
 }
 double activeHours()const{return activeObservedDrop>=10?100*activeObservedHours/activeObservedDrop:0;}
 double sleepHours()const{return sleepObservedDrop>=10?100*sleepObservedHours/sleepObservedDrop:0;}
 bool valid()const{return magic==0x42415432&&sourceOverride<=2&&isfinite(activeObservedHours)&&isfinite(activeObservedDrop)&&isfinite(sleepObservedHours)&&isfinite(sleepObservedDrop)&&activeObservedHours>=0&&activeObservedDrop>=0&&sleepObservedHours>=0&&sleepObservedDrop>=0;}
};
