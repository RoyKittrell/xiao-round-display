#include <cassert>
#include <cstring>
#include "../device_profiles/gym/BikeDashboard/BatteryPowerUI.h"
int main(){
 char out[20];
 formatBatteryBadge(out,sizeof(out),65,false);assert(!strcmp(out,"~65%"));
 formatBatteryBadge(out,sizeof(out),65,true);assert(!strcmp(out,"~65% USB"));
 formatBatteryBadge(out,sizeof(out),100,true);assert(!strcmp(out,"~100% USB"));
 formatBatteryBadge(out,sizeof(out),-1,true);assert(!strcmp(out,"--% USB"));
 formatBatteryBadge(out,sizeof(out),-1,false);assert(!strcmp(out,"--%"));
 assert(usbKeepsAwake(true,3)); // Newly connected host, before debounce settles.
 assert(usbKeepsAwake(true,2)); // Physical host wins over a manual battery override.
 assert(usbKeepsAwake(false,1)); // Wall charger declaration / settled host.
 assert(!usbKeepsAwake(false,3)&&!usbKeepsAwake(false,2)); // Battery operation may sleep.
 // A workout/short pause wins over automatic charging display.
 assert(!batteryWorkoutPresent(0,0,0,false,false));
 assert(batteryWorkoutPresent(0,0,0,true,false));
 assert(batteryWorkoutPresent(0,0,0,false,true));
 assert(batteryWorkoutPresent(1799999,1,0,false,false));
 assert(!batteryWorkoutPresent(1800000,1,0,false,false));
 assert(batteryWorkoutPresent(0x100u,1,0xffffff00u,false,false));
 BatteryScreenPolicy screen;
 assert(!screen.update(false,false));
 assert(screen.update(true,false)); // USB idle: automatically show large battery screen.
 screen.close();assert(!screen.update(true,false)); // Explicit dismissal remains usable.
 assert(!screen.update(true,true)); // Workout start restores dashboard.
 assert(screen.update(true,false)); // Workout ends: charging screen returns.
 screen.open();assert(!screen.update(true,true)); // A new workout beats a pre-existing manual panel.
 screen.open();assert(screen.update(true,true)); // Explicit inspection during a paused ride is still possible.
 screen.close();assert(!screen.update(true,true));
 assert(!screen.update(false,false)); // Battery idle: normal dashboard, not charging screen.
 assert(screen.update(true,false));
 char shortOut[3];formatBatteryBadge(shortOut,sizeof(shortOut),100,true);assert(shortOut[2]==0);
}
