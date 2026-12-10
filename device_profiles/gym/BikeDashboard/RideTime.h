#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
inline void formatRideTime(char* out,size_t size,uint64_t elapsedUs){
 uint64_t minutes=elapsedUs/60000000ULL;
 snprintf(out,size,"%02llu:%02llu",(unsigned long long)(minutes/60),(unsigned long long)(minutes%60));
}
