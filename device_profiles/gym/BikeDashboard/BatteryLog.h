#pragma once
#include <HWCDC.h>
#include <Preferences.h>
#include <sys/time.h>
#include "BatteryHistory.h"
BatteryHistory batteryHistory;
bool batteryLogReady=false,batteryLogOK=true;
uint32_t batteryLogTick=0,batteryLogSample=0,batteryLogCheckpoint=0,batterySourceChangedAt=0;
int batteryPowerSource=3,batteryCandidateSource=3,batteryAnchorPct=-1;
uint64_t batteryAnchorAt=0;
const char* batterySourceName(int n){return n==1?"usb":n==2?"battery_confirmed":"battery_assumed";}
int batteryDetectSource(){
 if(batteryHistory.sourceOverride==1)return 1;
 if(batteryHistory.sourceOverride==2)return 2;
 return HWCDC::isPlugged()?1:3;
}
void batteryLogSave(){
 Preferences p;if(p.begin("battery-log",false)){
  if(p.putBytes("history",&batteryHistory,sizeof(batteryHistory))!=sizeof(batteryHistory))batteryLogOK=false;
  p.end();
 }else batteryLogOK=false;
 batteryLogCheckpoint=millis();
}
void batteryLogEvent(const char* event){
 if(!batteryLogReady||!storageOK)return;
 // Two bounded files; never remove pedal logs or format the filesystem.
 const char* path="/battery.csv";
 File check=LittleFS.open(path,"r");size_t bytes=check?check.size():0;check.close();
 if(bytes>=256*1024){
  if(LittleFS.exists("/battery-prev.csv")&&!LittleFS.remove("/battery-prev.csv")){batteryLogOK=false;return;}
  if(!LittleFS.rename(path,"/battery-prev.csv")){batteryLogOK=false;return;}
 }
 if(LittleFS.totalBytes()-LittleFS.usedBytes()<16384){batteryLogOK=false;return;}
 File f=LittleFS.open(path,"a");if(!f){batteryLogOK=false;return;}
 if(!f.size())f.println("seq,boot,event,uptime_s,awake_s,sleep_s,usb_s,battery_awake_s,battery_sleep_s,cycling_s,cycle,cycle_awake_s,cycle_sleep_s,mv,pct,source,brightness,wifi,watch,active_est_h,sleep_est_h");
 char row[384];
 snprintf(row,sizeof(row),"%lu,%lu,%s,%lu,%llu,%llu,%llu,%llu,%llu,%llu,%lu,%llu,%llu,%lu,%d,%s,%d,%d,%d,%.3f,%.3f\n",
  (unsigned long)++batteryHistory.sequence,(unsigned long)batteryHistory.boots,event,(unsigned long)(millis()/1000),
  (unsigned long long)(batteryHistory.awakeMs/1000),(unsigned long long)(batteryHistory.sleepMs/1000),
  (unsigned long long)(batteryHistory.usbMs/1000),(unsigned long long)(batteryHistory.batteryAwakeMs/1000),
  (unsigned long long)(batteryHistory.batterySleepMs/1000),(unsigned long long)(batteryHistory.cyclingMs/1000),
  (unsigned long)batteryHistory.cycle,(unsigned long long)(batteryHistory.cycleAwakeMs/1000),
  (unsigned long long)(batteryHistory.cycleSleepMs/1000),(unsigned long)batteryMillivolts,batteryLevel,
  batterySourceName(batteryPowerSource),screenBrightness,int(WiFi.status()==WL_CONNECTED),int(hostLink.watchStreaming()),
  batteryHistory.activeHours(),batteryHistory.sleepHours());
 if(f.print(row)!=strlen(row))batteryLogOK=false;
 f.flush();f.close();
}
void batteryLogBegin(bool resumed,uint64_t sleepUs){
 Preferences p;
 if(p.begin("battery-log",true)){
  BatteryHistory saved;
  if(p.getBytesLength("history")==sizeof(saved)&&p.getBytes("history",&saved,sizeof(saved))==sizeof(saved)&&saved.valid())batteryHistory=saved;
  p.end();
 }
 batteryPowerSource=batteryCandidateSource=batteryDetectSource();
 if(resumed&&batteryHistory.sleepPending)batteryHistory.sleep(sleepUs/1000,batteryHistory.sleepSource,batteryPowerSource,batteryHistory.sleepPercent,batteryLevel);
 batteryHistory.sleepPending=false;++batteryHistory.boots;
 batteryLogTick=batteryLogSample=batterySourceChangedAt=millis();batteryLogReady=true;
 batteryLogEvent(resumed?"WAKE":"BOOT");batteryLogSave();
}
void batteryLogService(){
 if(!batteryLogReady)return;
 uint32_t now=millis(),dt=now-batteryLogTick;if(dt<1000)return;batteryLogTick=now;
 batteryHistory.awake(dt,batteryPowerSource,hostLink.realCadence()>0);
 int next=batteryDetectSource();
 if(next!=batteryCandidateSource){batteryCandidateSource=next;batterySourceChangedAt=now;}
 if(next!=batteryPowerSource&&uint32_t(now-batterySourceChangedAt)>=3000){
  batteryPowerSource=next;batteryAnchorPct=-1;batteryLogEvent("POWER_CHANGE");batteryLogSave();
 }
 // Ignore the first two minutes after source changes: charging recovery/load sag.
 if(batteryPowerSource!=1&&uint32_t(now-batterySourceChangedAt)>=120000&&batteryLevel>=0){
  if(batteryAnchorPct<0||batteryLevel>batteryAnchorPct+5){batteryAnchorPct=batteryLevel;batteryAnchorAt=batteryHistory.batteryAwakeMs;}
  uint64_t span=batteryHistory.batteryAwakeMs-batteryAnchorAt;
  if(span>=1800000&&batteryAnchorPct-batteryLevel>=10){
   batteryHistory.observeActive(span,batteryAnchorPct,batteryLevel);
   batteryAnchorPct=batteryLevel;batteryAnchorAt=batteryHistory.batteryAwakeMs;
  }
 }else batteryAnchorPct=-1;
 if(uint32_t(now-batteryLogSample)>=60000){batteryLogSample=now;batteryLogEvent("SAMPLE");}
 if(uint32_t(now-batteryLogCheckpoint)>=300000)batteryLogSave();
}
void batteryLogSleep(){
 batteryLogService();batteryHistory.sleepPending=true;batteryHistory.sleepPercent=batteryLevel;
 batteryHistory.sleepSource=batteryPowerSource;batteryLogEvent("SLEEP");batteryLogSave();
}
void batteryHistoryStatus(){
 hostLink.printf("BATTERYLOG ready=%d ok=%d source=%s override=%u awake_s=%llu sleep_s=%llu usb_s=%llu battery_awake_s=%llu battery_sleep_s=%llu cycling_s=%llu cycle=%lu full_armed=%d cycle_awake_s=%llu cycle_sleep_s=%llu active_full_h=%.2f sleep_full_h=%.2f estimated=1\n",
  batteryLogReady,batteryLogOK,batterySourceName(batteryPowerSource),unsigned(batteryHistory.sourceOverride),
  (unsigned long long)(batteryHistory.awakeMs/1000),(unsigned long long)(batteryHistory.sleepMs/1000),
  (unsigned long long)(batteryHistory.usbMs/1000),(unsigned long long)(batteryHistory.batteryAwakeMs/1000),
  (unsigned long long)(batteryHistory.batterySleepMs/1000),(unsigned long long)(batteryHistory.cyclingMs/1000),
  (unsigned long)batteryHistory.cycle,batteryHistory.fullArmed,(unsigned long long)(batteryHistory.cycleAwakeMs/1000),
  (unsigned long long)(batteryHistory.cycleSleepMs/1000),batteryHistory.activeHours(),batteryHistory.sleepHours());
}
void batteryLogChunk(bool previous,uint32_t offset){
 File f=LittleFS.open(previous?"/battery-prev.csv":"/battery.csv","r");
 if(!f){hostLink.println("BLOG next=0 size=0 data=");return;}
 uint32_t size=f.size();if(offset>size)offset=size;f.seek(offset);
 uint8_t data[512];size_t n=f.read(data,sizeof(data));f.close();
 char hex[1025];for(size_t i=0;i<n;++i)sprintf(hex+i*2,"%02x",data[i]);hex[n*2]=0;
 hostLink.printf("BLOG next=%lu size=%lu data=%s\n",(unsigned long)(offset+n),(unsigned long)size,hex);
}
void batterySourceSet(uint8_t source){
 batteryLogService();batteryHistory.sourceOverride=source;
 batteryPowerSource=batteryCandidateSource=batteryDetectSource();batterySourceChangedAt=millis();batteryAnchorPct=-1;
 batteryLogEvent("SOURCE_SET");batteryLogSave();batteryHistoryStatus();
}
void batteryMarkFull(){
 batteryLogService();batteryHistory.markFull(batteryPowerSource);
 batteryLogEvent("USER_FULL");batteryLogSave();batteryHistoryStatus();
}

// Explicit wall-charger declaration: a charge-only USB source has no SOF signal.
bool batteryManualUsb(){return batteryHistory.sourceOverride==1;}
void batteryToggleManualUsb(){batterySourceSet(batteryManualUsb()?0:1);}
