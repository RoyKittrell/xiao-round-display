#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#if defined(ARDUINO_ARCH_ESP32)
#include <LittleFS.h>
#include <esp_partition.h>
// A dedicated atomic file, never NVS or the Sun/SD files. Format only an
// entirely erased filesystem partition; an existing damaged volume is retained.
class SceneCache {
 File pending;bool mounted=false;
public:
 static constexpr size_t Capacity=32768;
 bool begin(){
  mounted=LittleFS.begin(false);if(mounted)return true;
  const esp_partition_t* part=esp_partition_find_first(ESP_PARTITION_TYPE_DATA,ESP_PARTITION_SUBTYPE_DATA_SPIFFS,nullptr);if(!part)return false;
  uint8_t block[128];for(size_t offset=0;offset<part->size;offset+=sizeof(block)){
   size_t n=part->size-offset<sizeof(block)?part->size-offset:sizeof(block);
   if(esp_partition_read(part,offset,block,n)!=ESP_OK)return false;for(size_t i=0;i<n;i++)if(block[i]!=0xff)return false;
  }
  return mounted=LittleFS.format()&&LittleFS.begin(false);
 }
 size_t size(bool incoming=false){if(!mounted)return 0;if(incoming&&pending)return pending.size();File f=LittleFS.open(incoming?"/scene-library.pending":"/scene-library.bin","r");return f?f.size():0;}
 bool read(bool incoming,size_t offset,uint8_t* out,size_t n){
  if(!mounted)return false;if(incoming&&pending){pending.flush();if(!pending.seek(offset))return false;return pending.read(out,n)==n;}
  File f=LittleFS.open(incoming?"/scene-library.pending":"/scene-library.bin","r");return f&&f.seek(offset)&&f.read(out,n)==n;
 }
 bool start(){if(!mounted)return false;if(pending)pending.close();pending=LittleFS.open("/scene-library.pending","w+");return bool(pending);}
 bool write(size_t offset,const uint8_t* data,size_t n){return pending&&pending.seek(offset)&&pending.write(data,n)==n;}
 bool commit(){if(!pending)return false;pending.flush();pending.close();LittleFS.remove("/scene-library.previous");if(LittleFS.exists("/scene-library.bin")&&!LittleFS.rename("/scene-library.bin","/scene-library.previous"))return false;
  if(!LittleFS.rename("/scene-library.pending","/scene-library.bin")){LittleFS.rename("/scene-library.previous","/scene-library.bin");return false;}return true;
 }
 bool restore(){if(!mounted||!LittleFS.exists("/scene-library.previous"))return false;LittleFS.remove("/scene-library.bin");return LittleFS.rename("/scene-library.previous","/scene-library.bin");}
 void cancel(){if(pending)pending.close();}
 bool persistent()const{return mounted;}
 uint32_t selection(){uint8_t b[4];File f=LittleFS.open("/scene-library.choice","r");if(!f||f.read(b,4)!=4)return 0;return uint32_t(b[0])|(uint32_t(b[1])<<8)|(uint32_t(b[2])<<16)|(uint32_t(b[3])<<24);}
 void selection(uint32_t key){if(!mounted||selection()==key)return;uint8_t b[4]={uint8_t(key),uint8_t(key>>8),uint8_t(key>>16),uint8_t(key>>24)};File f=LittleFS.open("/scene-library.choice.pending","w");if(!f||f.write(b,4)!=4)return;f.flush();f.close();LittleFS.rename("/scene-library.choice.pending","/scene-library.choice");}
};
#else
#include <stdlib.h>
// Nordic has no matching filesystem API here. Cache in bounded RAM for the
// session; capability diagnostics explicitly report persistent=0.
class SceneCache {
 uint8_t* current=nullptr;uint8_t* pending=nullptr;size_t currentSize=0,pendingSize=0;uint32_t selected=0;
public:
 static constexpr size_t Capacity=32768;
 ~SceneCache(){free(current);free(pending);}
 bool begin(){if(!current)current=static_cast<uint8_t*>(malloc(Capacity));if(!pending)pending=static_cast<uint8_t*>(malloc(Capacity));return current&&pending;}
 size_t size(bool incoming=false){return incoming?pendingSize:currentSize;}
 bool read(bool incoming,size_t offset,uint8_t* out,size_t n){auto p=incoming?pending:current;if(!p||offset+n>size(incoming))return false;memcpy(out,p+offset,n);return true;}
 bool start(){pendingSize=0;return pending!=nullptr;}
 bool write(size_t offset,const uint8_t* data,size_t n){if(!pending||offset+n>Capacity)return false;memcpy(pending+offset,data,n);if(offset+n>pendingSize)pendingSize=offset+n;return true;}
 bool commit(){auto old=current;current=pending;pending=old;currentSize=pendingSize;pendingSize=0;return true;}
 bool restore(){return false;}
 void cancel(){pendingSize=0;}
 bool persistent()const{return false;}
 uint32_t selection(){return selected;}
 void selection(uint32_t key){selected=key;}
};
#endif
