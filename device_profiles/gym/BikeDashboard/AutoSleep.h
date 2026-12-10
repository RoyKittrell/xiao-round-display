#pragma once
#include <esp_sleep.h>
#include <esp_system.h>
#include <esp_wifi.h>
#include <esp_bt.h>
#include <driver/rtc_io.h>
#include <driver/gpio.h>
#include <sys/time.h>
#include "RideSleepState.h"
// Raw retained bytes have no C++ constructor that could overwrite them on wake.
RTC_NOINIT_ATTR alignas(8) uint8_t retainedRide[sizeof(RideSleepState)];
uint32_t lastPedalActivity=0,sleepTestAt=0;
uint64_t lastSleepDurationUs=0;
bool sleepRestored=false;
int wakeTarget=-1;
int64_t wallMicros(){timeval t;gettimeofday(&t,nullptr);return int64_t(t.tv_sec)*1000000+t.tv_usec;}
void restoreSleepingRide(){
  RideSleepState state;memcpy(&state,retainedRide,sizeof(state));
  bool valid=validSleepState(state,esp_reset_reason()==ESP_RST_DEEPSLEEP,esp_sleep_get_wakeup_cause()==ESP_SLEEP_WAKEUP_EXT0);
  memset(retainedRide,0,sizeof(retainedRide)); // Consume once; cold boots never restore it.
  if(valid){
    int64_t gap=wallMicros()-state.wallUs;uint64_t slept=gap>0?uint64_t(gap):0;
    lastSleepDurationUs=slept;sleepRestored=hostLink.resumeSleep(state,slept);
    if(sleepRestored)wakeTarget=state.wakeLevel;
  }
  if(!sleepRestored)hostLink.newRide();
  lastPedalActivity=millis();
}
void sleepStatus(){hostLink.printf("SLEEP idle_limit_s=1800 idle_s=%lu restored=%d ride_reset_on_wake=1 wake=pedal_change\n",(unsigned long)(uint32_t(millis()-lastPedalActivity)/1000),sleepRestored);}
void autoSleepService(){
  bool requested=sleepTestAt&&int32_t(millis()-sleepTestAt)>=0;
  if(WifiOta::active()||(!requested&&(usbKeepsAwake(HWCDC::isPlugged(),batteryPowerSource)||hostLink.watchReconnectActive()||!sleepDue(millis(),lastPedalActivity,demoMode,false))))return;
  if(!WifiOta::reserveSleep())return;
  // Freeze acquisition, then refuse to sleep over an event awaiting processing.
  if(sensorTaskHandle)vTaskSuspend(sensorTaskHandle);
  int level=digitalRead(SENSOR_PIN);
  if((sensorQueue&&uxQueueMessagesWaiting(sensorQueue))||level!=stableState){
    if(sensorTaskHandle)vTaskResume(sensorTaskHandle);WifiOta::cancelSleep();return;
  }
  gpio_num_t pin=gpio_num_t(SENSOR_PIN);int target=pedalWakeLevel(level);
  esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_ALL);
  if(esp_sleep_enable_ext0_wakeup(pin,target)!=ESP_OK){
    if(sensorTaskHandle)vTaskResume(sensorTaskHandle);WifiOta::cancelSleep();lastPedalActivity=millis();return;
  }
  rtc_gpio_pullup_en(pin);rtc_gpio_pulldown_dis(pin);
  record("SLEEP",micros(),level,0);
  hostLink.saveRide();if(logFile)logFile.flush();
  if(settingsDirty||brightnessDirty){Preferences p;if(p.begin("bike-ui",false)){p.putUChar("resistance",resistance);p.putUChar("backlight",screenBrightness);p.end();}}
  batteryLogSleep();
  // Stop the radios before blanking the panel. No Wi-Fi/Watch connection during sleep.
  esp_wifi_stop();esp_bt_controller_disable();
  if(displayReady){lcd.sendCommand(0x28);lcd.sendCommand(0x10);analogWrite(D6,0);ledcDetach(D6);}
  pinMode(D6,OUTPUT);digitalWrite(D6,LOW);digitalWrite(LED_BUILTIN,HIGH);
  gpio_hold_en(gpio_num_t(D6));gpio_deep_sleep_hold_en();
  RideSleepState state={};state.magic=0x534c5031;hostLink.captureSleep(state);
  state.wallUs=wallMicros();state.closures=closures;state.transitions=transitions;state.wakeLevel=target;
  state.checksum=sleepChecksum(state);memcpy(retainedRide,&state,sizeof(state));
  esp_deep_sleep_start();
}
