#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <math.h>
#include <stdio.h>
namespace LocalDrawing {
constexpr size_t MaxProgram=1024;
struct Reader {
 const uint8_t* data;size_t length,pos=0;bool ok=true;
 uint8_t u8(){if(pos>=length){ok=false;return 0;}return data[pos++];}
 uint16_t u16(){uint16_t a=u8();return a|uint16_t(u8())<<8;}
 int16_t i16(){return int16_t(u16());}
 uint32_t u32(){uint32_t a=u16();return a|uint32_t(u16())<<16;}
 bool coordinate(){int n=i16();return n>=-240&&n<=480;}
};
inline bool valid(const uint8_t* data,size_t size){
 if(!data||size<4||size>MaxProgram)return false;
 Reader r{data,size};if(r.u8()!=1)return false;r.u16();int count=r.u8();if(count<1||count>24)return false;
 for(int i=0;i<count&&r.ok;i++){
  switch(r.u8()){
   case 1:if(!r.coordinate()||!r.coordinate()||r.u8()>120)return false;r.u16();if(r.u8()>1)return false;break;
   case 2:for(int j=0;j<4;j++)if(!r.coordinate())return false;r.u16();break;
   case 3:if(!r.coordinate()||!r.coordinate())return false;for(int j=0;j<2;j++){int n=r.u8();if(n<1||n>240)return false;}r.u16();if(r.u8()>1)return false;break;
   case 4:{if(!r.coordinate()||!r.coordinate())return false;r.u16();int scale=r.u8(),length=r.u8();if(scale<1||scale>4||length>32)return false;for(int j=0;j<length;j++){int c=r.u8();if(c<32||c>126)return false;}break;}
   case 5:{if(!r.coordinate()||!r.coordinate())return false;int rx=r.u8(),ry=r.u8(),rad=r.u8();r.u16();uint32_t period=r.u32();int phase=r.u16();r.u16();int trail=r.u8();if(rx<1||rx>110||ry<1||ry>110||rad<1||rad>16||period<500||period>3600000||phase>359||trail>1)return false;break;}
   case 6:{if(!r.coordinate()||!r.coordinate())return false;r.u16();int scale=r.u8(),format=r.u8();if(scale<1||scale>4||format>1)return false;break;}
   default:return false;
  }
 }
 return r.ok&&r.pos==size;
}
inline uint16_t dim(uint16_t c){return uint16_t((((c>>11)&31)/4)<<11)|uint16_t((((c>>5)&63)/4)<<5)|uint16_t((c&31)/4);}
template<class Canvas>void render(Canvas& cv,const uint8_t* data,size_t size,uint32_t elapsed,uint32_t civilSeconds){
 Reader r{data,size};if(r.u8()!=1)return;cv.fillScreen(r.u16());int count=r.u8();
 cv.setFont(nullptr);cv.setTextWrap(false);
 for(int i=0;i<count&&r.ok;i++){
  switch(r.u8()){
   case 1:{int x=r.i16(),y=r.i16(),radius=r.u8();auto c=r.u16();bool fill=r.u8();if(fill)cv.fillCircle(x,y,radius,c);else cv.drawCircle(x,y,radius,c);break;}
   case 2:{int x1=r.i16(),y1=r.i16(),x2=r.i16(),y2=r.i16();cv.drawLine(x1,y1,x2,y2,r.u16());break;}
   case 3:{int x=r.i16(),y=r.i16(),w=r.u8(),h=r.u8();auto c=r.u16();bool fill=r.u8();if(fill)cv.fillRect(x,y,w,h,c);else cv.drawRect(x,y,w,h,c);break;}
   case 4:{int x=r.i16(),y=r.i16();auto c=r.u16();int scale=r.u8(),length=r.u8();char text[33]={};for(int j=0;j<length;j++)text[j]=char(r.u8());cv.setTextColor(c);cv.setTextSize(scale);cv.setCursor(x,y);cv.print(text);break;}
   case 5:{int cx=r.i16(),cy=r.i16(),rx=r.u8(),ry=r.u8(),radius=r.u8();auto c=r.u16();uint32_t period=r.u32();int phase=r.u16();auto trail=r.u16();bool show=r.u8();constexpr float Tau=6.28318530718f;
    if(show){int px=cx+rx,py=cy;for(int j=1;j<=48;j++){float a=Tau*j/48.f;int x=cx+int(rx*cosf(a)),y=cy+int(ry*sinf(a));cv.drawLine(px,py,x,y,trail);px=x;py=y;}}
    float a=Tau*(float(elapsed%period)/period+phase/360.f);int x=cx+int(rx*cosf(a)),y=cy+int(ry*sinf(a));cv.fillCircle(x,y,radius+3,dim(c));cv.fillCircle(x,y,radius,c);cv.drawPixel(x,y,0xffff);break;}
   case 6:{int x=r.i16(),y=r.i16();auto c=r.u16();int scale=r.u8(),format=r.u8();unsigned h=civilSeconds%86400/3600,m=civilSeconds%3600/60,s=civilSeconds%60;char text[16];if(format)snprintf(text,sizeof(text),"%02u:%02u",(h%12)?h%12:12,m);else snprintf(text,sizeof(text),"%02u:%02u:%02u",h,m,s);cv.setTextColor(c);cv.setTextSize(scale);cv.setCursor(x,y);cv.print(text);break;}
   default:return;
  }
 }
 cv.setTextSize(1);cv.setTextWrap(true);
}
}
