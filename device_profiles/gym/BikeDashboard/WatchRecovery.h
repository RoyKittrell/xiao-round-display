#pragma once
#include <stdint.h>
// Non-blocking advertising watchdog. The Watch (central) initiates connections.
class WatchRecovery {
 uint32_t lostAt=0,checkedAt=0;
 bool lost=false,checked=false;
public:
 static constexpr uint32_t RetryMs=15UL*60UL*1000UL;
 void disconnected(uint32_t now){lost=true;lostAt=now;checked=false;}
 bool urgent(uint32_t now)const{return lost&&uint32_t(now-lostAt)<RetryMs;}
 uint32_t remainingSeconds(uint32_t now)const{return urgent(now)?(RetryMs-uint32_t(now-lostAt)+999)/1000:0;}
 bool checkDue(uint32_t now,bool connected){
  if(connected){lost=false;checked=false;return false;}
  uint32_t interval=urgent(now)?1000:30000;
  if(checked&&uint32_t(now-checkedAt)<interval)return false;
  checked=true;checkedAt=now;return true;
 }
};
