#include <cassert>
#include <cmath>
#include "../device_profiles/gym/BikeDashboard/BatteryHistory.h"
int main(){
 BatteryHistory h;assert(h.valid());assert(h.activeHours()==0&&h.sleepHours()==0);
 h.markFull(1);assert(h.fullArmed&&!h.cycleStarted);
 h.awake(3600000,1,false);assert(h.usbMs==3600000&&h.batteryAwakeMs==0&&h.cycle==0);
 h.awake(3600000,3,true);assert(h.cycle==1&&h.cycleAwakeMs==3600000&&h.cyclingMs==3600000);
 h.sleep(7200000,3,3,90,85);assert(h.cycleSleepMs==7200000&&h.sleepHours()==0);
 h.sleep(3600000,1,3,90,70);assert(h.batterySleepMs==7200000); // USB makes the gap unqualified.
 h.observeActive(3600000,90,80);assert(fabs(h.activeHours()-10)<1e-9);
 h.observeActive(120000,80,60);assert(fabs(h.activeHours()-10)<1e-9); // Too short.
 h.observeActive(3600000,70,80);assert(fabs(h.activeHours()-10)<1e-9); // Charging/recovery rejected.
 h.sleep(36000000,2,2,80,70);assert(fabs(h.sleepHours()-100)<1e-9);
 h.sleep(36000000,1,1,70,50);assert(fabs(h.sleepHours()-100)<1e-9); // Exclude USB sleep.
 h.sleep(36000000,3,3,-1,50);assert(fabs(h.sleepHours()-100)<1e-9);
 auto saved=h;assert(saved.valid()&&saved.cycle==1&&saved.activeHours()==10&&saved.sleepHours()==100);
 saved.activeObservedHours=NAN;assert(!saved.valid());
 h.markFull(2);assert(h.cycle==2&&h.cycleAwakeMs==0&&h.cycleSleepMs==0&&h.activeHours()==10);
}
