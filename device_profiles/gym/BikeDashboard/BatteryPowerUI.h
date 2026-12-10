#pragma once
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
inline void formatBatteryBadge(char* out,size_t size,int percent,bool usb){
 if(percent<0)snprintf(out,size,usb?"--%% USB":"--%%");
 else snprintf(out,size,usb?"~%d%% USB":"~%d%%",percent);
}

inline bool usbKeepsAwake(bool hostDetected,int settledSource){return hostDetected||settledSource==1;}

inline bool batteryWorkoutPresent(uint32_t now,uint64_t turns,uint32_t lastPedal,bool watchStreaming,bool demo){
 return watchStreaming||demo||(turns>0&&uint32_t(now-lastPedal)<30UL*60UL*1000UL);
}
// Automatic idle charging screen, with explicit tap-to-open/dismiss overrides.
class BatteryScreenPolicy {
 bool usb=false,workout=false,manual=false,dismissed=false;
public:
 bool update(bool powered,bool active){
  if(powered!=usb||active!=workout)dismissed=false;
  if(active&&!workout)manual=false; // Workout start always restores its dashboard.
  usb=powered;workout=active;return visible();
 }
 bool visible()const{return manual||(usb&&!workout&&!dismissed);}
 void open(){manual=true;}
 void close(){manual=false;dismissed=true;}
};
