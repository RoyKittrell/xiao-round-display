#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "RideStats.h"
#include "VirtualWheel.h"
struct RideSleepState {
  uint32_t magic=0;
  RideTotals totals;
  VirtualWheel wheel;
  uint64_t clockUs=0;
  int64_t wallUs=0;
  double bluetoothJoules=0;
  uint32_t closures=0,transitions=0;
  uint16_t cranks=0,crankTime=0;
  int wakeLevel=0;
  uint32_t checksum=0;
};
inline uint32_t sleepChecksum(const RideSleepState& state){
  const auto* bytes=reinterpret_cast<const uint8_t*>(&state);uint32_t hash=2166136261u;
  for(size_t i=0;i<offsetof(RideSleepState,checksum);++i)hash=(hash^bytes[i])*16777619u;
  return hash;
}
inline bool validSleepState(const RideSleepState& state,bool deepSleep,bool pedalWake){
  if(!deepSleep||!pedalWake||state.magic!=0x534c5031||state.checksum!=sleepChecksum(state))return false;
  RideStats check;return check.restore(state.totals)&&isfinite(state.bluetoothJoules)&&state.bluetoothJoules>=0;
}
inline bool sleepDue(uint32_t now,uint32_t lastActivity,bool demo,bool updating){
  return !demo&&!updating&&uint32_t(now-lastActivity)>=30UL*60UL*1000UL;
}
inline int pedalWakeLevel(int current){return current?0:1;}
