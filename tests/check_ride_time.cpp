#include <cassert>
#include <cstring>
#include "../device_profiles/gym/BikeDashboard/RideTime.h"
int main(){
 char time[32];
 formatRideTime(time,sizeof(time),0);assert(!strcmp(time,"00:00"));
 formatRideTime(time,sizeof(time),59999999);assert(!strcmp(time,"00:00"));
 formatRideTime(time,sizeof(time),60000000);assert(!strcmp(time,"00:01"));
 formatRideTime(time,sizeof(time),3599999999ULL);assert(!strcmp(time,"00:59"));
 formatRideTime(time,sizeof(time),3600000000ULL);assert(!strcmp(time,"01:00"));
 formatRideTime(time,sizeof(time),25ULL*3600000000);assert(!strcmp(time,"25:00"));
 formatRideTime(time,sizeof(time),204ULL*60000000);assert(!strcmp(time,"03:24"));
 char small[3];formatRideTime(small,sizeof(small),0);assert(small[2]==0);
}
