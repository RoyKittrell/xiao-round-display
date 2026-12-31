#pragma once
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
struct HostFrames {
 static constexpr int Mode=250;
 uint32_t frame=0,last=0;uint16_t expected=0,received=0;uint8_t touched[240]={};bool receiving=false,ready=false;
 void cancel(){receiving=false;ready=false;}
 static int hex(char c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:c>='A'&&c<='F'?c-'A'+10:-1;}
 static bool num(const char* p,uint32_t& n){if(!p||!*p)return false;uint64_t v=0;for(;*p;p++){if(*p<'0'||*p>'9')return false;v=v*10+(*p-'0');if(v>0x7fffffffu)return false;}n=v;return true;}
 // Caller dispatches S explicitly. Other requests only write the host scene cache.
 int accept(char* text,uint16_t* pixels,uint32_t now,uint32_t& seq,int& row,int& col){
  char* tail=strrchr(text,'|');if(!tail||strlen(tail+1)!=4)return -1;uint16_t crc=0xffff,sent=0;
  for(auto p=text;p<tail;p++){crc^=uint16_t(uint8_t(*p))<<8;for(int b=0;b<8;b++)crc=(crc&0x8000)?uint16_t((crc<<1)^0x1021):uint16_t(crc<<1);}
  for(int i=1;i<=4;i++){int v=hex(tail[i]);if(v<0)return -1;sent=(sent<<4)|v;}if(sent!=crc)return -1;*tail=0;
  char* f[6];int count=1;f[0]=text;for(char* p=text;*p;p++)if(*p=='|'){*p=0;if(count>=6)return -1;f[count++]=p+1;}
  if(count<3||strcmp(f[0],"H")||!num(f[2],seq))return -1;
  if(!strcmp(f[1],"S")&&count==3){cancel();return 1;}
  if(!strcmp(f[1],"B")&&count==4){uint32_t n;if(!num(f[3],n)||n>1920)return -1;frame=seq;expected=n;received=0;memset(touched,0,sizeof(touched));receiving=true;last=now;return 2;}
  if(!receiving||seq!=frame||now-last>5000)return -1;
  if(!strcmp(f[1],"P")&&count==6){uint32_t r,c;if(!num(f[3],r)||!num(f[4],c)||r>=240||c>=240||c%32)return -1;int n=c+32<=240?32:240-c;if(strlen(f[5])!=size_t(n*4))return -1;
   uint16_t words[32];for(int i=0;i<n;i++){uint16_t w=0;for(int j=0;j<4;j++){int v=hex(f[5][i*4+j]);if(v<0)return -1;w=(w<<4)|v;}words[i]=w;}
   for(int i=0;i<n;i++)pixels[r*240+c+i]=words[i];uint8_t bit=1u<<(c/32);if(!(touched[r]&bit)){touched[r]|=bit;received++;}row=r;col=c;last=now;return 3;
  }
  if(!strcmp(f[1],"E")&&count==3&&received==expected){receiving=false;ready=true;last=now;return 4;}return -1;
 }
};
