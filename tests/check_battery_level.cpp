#include <cassert>
#include "../device_profiles/gym/BikeDashboard/BatteryLevel.h"
int main(){
 assert(batteryPercent(0)==-1);assert(batteryPercent(2799)==-1);assert(batteryPercent(4501)==-1);
 assert(batteryPercent(3300)==0);assert(batteryPercent(3850)==50);assert(batteryPercent(4200)==100);
 int last=0;for(unsigned v=2800;v<=4500;v++){int p=batteryPercent(v);assert(p>=last&&p<=100&&p%5==0);last=p;}
}
