#pragma once
#include "LocalProgram.h"
#include <stdint.h>
#include <stddef.h>
#include <string.h>
// The filesystem stores immutable programs; only the selected program is in RAM.
// Store is injected so exactly the same parser can be tested on the host.
template<class Store>class SceneLibrary {
public:
 static constexpr int First=64,MaxEntries=32;
 struct Entry {uint32_t key=0;uint16_t offset=0,length=0;uint8_t native=0,enabled=0;};
 Store storage;Entry entries[MaxEntries],candidate[MaxEntries];
 uint8_t program[LocalDrawing::MaxProgram]={},scratch[LocalDrawing::MaxProgram]={};
 size_t programSize=0;uint32_t started=0,checksum=0,bytes=0,requestedKey=0;
 uint8_t count=0;bool available=false;
private:
 uint32_t expected=0,expectedCRC=0,received=0,packetAt=0;bool receiving=false;int nativeLast=11;
 static int hex(char c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:c>='A'&&c<='F'?c-'A'+10:-1;}
 static bool number(const char* p,uint32_t& n){if(!p||!*p)return false;uint64_t a=0;for(;*p;p++){if(*p<'0'||*p>'9')return false;a=a*10+*p-'0';if(a>0xffffffffu)return false;}n=uint32_t(a);return true;}
 uint32_t crc(bool incoming,size_t length){
  uint8_t block[128];uint32_t value=0xffffffffu;
  for(size_t offset=0;offset<length;offset+=sizeof(block)){size_t n=length-offset<sizeof(block)?length-offset:sizeof(block);if(!storage.read(incoming,offset,block,n))return 0;
   for(size_t i=0;i<n;i++){value^=block[i];for(int b=0;b<8;b++)value=(value>>1)^(0xedb88320u&uint32_t(-int32_t(value&1)));}
  }return value^0xffffffffu;
 }
 bool index(bool incoming,uint8_t& outCount){
  const size_t length=storage.size(incoming);uint8_t header[9];if(length<5||length>Store::Capacity||!storage.read(incoming,0,header,5)||memcmp(header,"XSC1",4)||header[4]>MaxEntries)return false;
  outCount=header[4];size_t position=5;
  for(int i=0;i<outCount;i++){
   if(position+9>length||!storage.read(incoming,position,header,9))return false;position+=9;
   Entry e;e.key=uint32_t(header[0])|(uint32_t(header[1])<<8)|(uint32_t(header[2])<<16)|(uint32_t(header[3])<<24);e.native=header[4];e.enabled=header[5];int label=header[6];e.length=header[7]|(uint16_t(header[8])<<8);
   if(!e.key||e.enabled>1||label<1||label>96||position+label+e.length>length)return false;
   if(e.native&&(e.native<2||e.native>nativeLast||e.length))return false;
   if(!e.native&&(e.length<4||e.length>LocalDrawing::MaxProgram))return false;
   for(int j=0;j<i;j++)if(candidate[j].key==e.key||(e.native&&candidate[j].native==e.native))return false;
   if(!storage.read(incoming,position,scratch,label))return false;for(int j=0;j<label;j++)if(scratch[j]<32||scratch[j]==127)return false;position+=label;e.offset=uint16_t(position);
   if(e.length&&(!storage.read(incoming,position,scratch,e.length)||!LocalDrawing::valid(scratch,e.length)))return false;
   position+=e.length;candidate[i]=e;
  }return position==length;
 }
 bool load(){uint8_t n=0;if(!index(false,n))return false;count=n;for(int i=0;i<n;i++)entries[i]=candidate[i];bytes=storage.size();checksum=crc(false,bytes);return true;}
public:
 static bool localMode(int mode){return mode>=First&&mode<First+MaxEntries;}
 bool begin(int last){nativeLast=last;available=storage.begin();if(!available)return false;if(!load()&&storage.restore())load();return true;}
 uint32_t receivedBytes()const{return received;}
 bool persistent()const{return available&&storage.persistent();}
 uint32_t keyForMode(int mode)const{if(localMode(mode)){int i=mode-First;return i<count&&!entries[i].native?entries[i].key:0;}for(int i=0;i<count;i++)if(entries[i].native==mode)return entries[i].key;return 0;}
 int modeForKey(uint32_t key)const{if(!key)return -1;for(int i=0;i<count;i++)if(entries[i].key==key)return entries[i].native?entries[i].native:First+i;return -1;}
 int savedMode(){int mode=modeForKey(storage.selection());return localMode(mode)?mode:-1;}
 bool select(int mode,uint32_t now){
  if(!localMode(mode))return true;int i=mode-First;if(i>=count||entries[i].native||!storage.read(false,entries[i].offset,program,entries[i].length))return false;
  programSize=entries[i].length;started=now;storage.selection(entries[i].key);return true;
 }
 void rememberNative(){if(available)storage.selection(0);}
 bool anyEnabledLocal()const{for(int i=0;i<count;i++)if(!entries[i].native&&entries[i].enabled)return true;return false;}
 int next(int mode,uint32_t mask,uint16_t clocks,int fallback)const{
  if(!count)return fallback;int position=-1;for(int i=0;i<count;i++)if((entries[i].native&&entries[i].native==mode)||(!entries[i].native&&First+i==mode)){position=i;break;}
  for(int step=1;step<=count;step++){int i=(position+step)%count;const auto& e=entries[i];if(e.native){if((e.native!=2||clocks)&&(mask&(1u<<(e.native-2))))return e.native;}else if(e.enabled)return First+i;}
  return mode;
 }
 template<class Canvas>void render(Canvas& cv,uint32_t now,uint32_t civil){if(programSize)LocalDrawing::render(cv,program,programSize,uint32_t(now-started),civil);}
 // CRC16 packet framing + bounded sequential catalogue transfer. Invalid or
 // interrupted input never replaces the last complete cached catalogue.
 // Results: 1 begin, 2 piece, 3 committed, 4 select, 5 query; negative = reject.
 int accept(char* text,uint32_t now){
  if(!available||!text||strlen(text)>220)return -1;
  char* tail=strrchr(text,'|');if(!tail||strlen(tail+1)!=4)return -1;uint16_t wanted=0,value=0xffff;
  for(char* p=text;p<tail;p++){value^=uint16_t(uint8_t(*p))<<8;for(int b=0;b<8;b++)value=(value&0x8000)?uint16_t((value<<1)^0x1021):uint16_t(value<<1);}
  for(int j=1;j<=4;j++){int d=hex(tail[j]);if(d<0)return -1;wanted=(wanted<<4)|d;}if(value!=wanted)return -1;*tail=0;
  char* f[5];int n=1;f[0]=text;for(char* p=text;*p;p++)if(*p=='|'){*p=0;if(n==5)return -1;f[n++]=p+1;}
  if(n<2||strcmp(f[0],"J"))return -1;
  if(!strcmp(f[1],"Q")&&n==2)return 5;
  if(!strcmp(f[1],"S")&&n==3){uint32_t key;if(!number(f[2],key)||modeForKey(key)<0)return -1;requestedKey=key;return 4;}
  if(!strcmp(f[1],"B")&&n==4){uint32_t size,sum;if(!number(f[2],size)||size<5||size>Store::Capacity||!number(f[3],sum)||!storage.start())return -1;expected=size;expectedCRC=sum;received=0;packetAt=now;receiving=true;return 1;}
  if(!receiving||uint32_t(now-packetAt)>5000)return -1;
  if(!strcmp(f[1],"P")&&n==4){uint32_t offset;if(!number(f[2],offset))return -1;size_t chars=strlen(f[3]);if(!chars||chars>128||chars%2)return -1;size_t size=chars/2;if(offset>received||offset+size>expected)return -1;
   uint8_t data[64];for(size_t j=0;j<size;j++){int a=hex(f[3][j*2]),b=hex(f[3][j*2+1]);if(a<0||b<0)return -1;data[j]=uint8_t(a*16+b);}
   if(offset<received){if(offset+size>received||!storage.read(true,offset,scratch,size)||memcmp(scratch,data,size))return -1;}
   else {if(!storage.write(offset,data,size))return -1;received+=size;}packetAt=now;return 2;
  }
  if(!strcmp(f[1],"E")&&n==2){uint8_t total=0;if(received!=expected||crc(true,expected)!=expectedCRC||!index(true,total))return -1;
   if(!storage.commit())return -1;count=total;for(int i=0;i<count;i++)entries[i]=candidate[i];bytes=expected;checksum=expectedCRC;receiving=false;return 3;
  }return -1;
 }
};
