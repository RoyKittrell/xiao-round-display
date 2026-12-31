#include <array>
#include <vector>
#include <string>
#include <iostream>
#include <cassert>
#include <algorithm>
#include "../XiaoPlayground/SceneLibrary.h"
struct TestStore {
 static constexpr size_t Capacity=32768;
 struct Image{std::vector<uint8_t> current,pending,previous;uint32_t choice=0;};static Image state;
 bool begin(){return true;}bool persistent()const{return true;}
 size_t size(bool incoming=false){return incoming?state.pending.size():state.current.size();}
 bool read(bool incoming,size_t offset,uint8_t* out,size_t n){auto& a=incoming?state.pending:state.current;if(offset+n>a.size())return false;memcpy(out,a.data()+offset,n);return true;}
 bool start(){state.pending.clear();return true;}
 bool write(size_t offset,const uint8_t* data,size_t n){if(offset+n>Capacity)return false;state.pending.resize(std::max(state.pending.size(),offset+n));memcpy(state.pending.data()+offset,data,n);return true;}
 bool commit(){state.previous=state.current;state.current=state.pending;return true;}
 bool restore(){if(state.previous.empty())return false;state.current=state.previous;return true;}
 void cancel(){}uint32_t selection(){return state.choice;}void selection(uint32_t key){state.choice=key;}
};TestStore::Image TestStore::state;
struct Canvas {
 std::array<uint16_t,240*240> pixels{};
 void setFont(void*){}void setTextWrap(bool){}void setTextColor(uint16_t){}void setTextSize(int){}void setCursor(int,int){}void print(const char*){}
 void drawPixel(int x,int y,uint16_t c){if(x>=0&&x<240&&y>=0&&y<240)pixels[y*240+x]=c;}
 void fillScreen(uint16_t c){pixels.fill(c);}
 void drawLine(int x,int y,int x2,int y2,uint16_t c){int dx=abs(x2-x),dy=-abs(y2-y),sx=x<x2?1:-1,sy=y<y2?1:-1,e=dx+dy;while(true){drawPixel(x,y,c);if(x==x2&&y==y2)break;int v=e*2;if(v>=dy){e+=dy;x+=sx;}if(v<=dx){e+=dx;y+=sy;}}}
 void fillCircle(int x,int y,int r,uint16_t c){for(int yy=-r;yy<=r;yy++)for(int xx=-r;xx<=r;xx++)if(xx*xx+yy*yy<=r*r)drawPixel(x+xx,y+yy,c);}
 void drawCircle(int x,int y,int r,uint16_t c){for(int i=0;i<360;i++){float a=i*0.0174532925f;drawPixel(x+int(r*cosf(a)),y+int(r*sinf(a)),c);}}
 void fillRect(int x,int y,int w,int h,uint16_t c){for(int yy=0;yy<h;yy++)for(int xx=0;xx<w;xx++)drawPixel(x+xx,y+yy,c);}
 void drawRect(int x,int y,int w,int h,uint16_t c){drawLine(x,y,x+w-1,y,c);drawLine(x,y,x,y+h-1,c);drawLine(x+w-1,y,x+w-1,y+h-1,c);drawLine(x,y+h-1,x+w-1,y+h-1,c);}
};
int main(){using Library=SceneLibrary<TestStore>;Library library;library.begin(12);uint32_t now=100;int mode=2;Canvas canvas;std::string line;
 while(std::getline(std::cin,line)){
  if(line=="!reboot"){library.~Library();new(&library)Library();library.begin(12);mode=library.savedMode();if(mode>=0)library.select(mode,now);else mode=2;std::cout<<"REBOOT "<<mode<<" "<<int(library.count)<<std::endl;continue;}
  if(line=="!next"){mode=library.next(mode,0x7ff,1023,2);if(library.localMode(mode))library.select(mode,now);else library.rememberNative();std::cout<<"NEXT "<<mode<<std::endl;continue;}
  if(line.rfind("!time ",0)==0){now=std::stoul(line.substr(6));std::cout<<"TIME"<<std::endl;continue;}
  if(line.rfind("!render ",0)==0){uint32_t elapsed=std::stoul(line.substr(8));library.render(canvas,library.started+elapsed,36000);uint32_t sum=0;for(auto p:canvas.pixels)sum=sum*33+p;std::cout<<"RENDER "<<sum<<std::endl;continue;}
  if(line.empty()||line[0]!='@'){std::cout<<"ERR test input"<<std::endl;continue;}
  auto active=library.keyForMode(mode);bool wasLocal=library.localMode(mode);line.erase(0,1);std::vector<char> bytes(line.begin(),line.end());bytes.push_back(0);int result=library.accept(bytes.data(),now++);
  if(result<0){std::cout<<"ERR scene library"<<std::endl;continue;}
  if(result==3&&wasLocal){mode=library.modeForKey(active);if(mode<0)mode=2;if(library.localMode(mode))library.select(mode,now);}
  if(result==4){mode=library.modeForKey(library.requestedKey);if(library.localMode(mode))library.select(mode,now);else library.rememberNative();}
  std::cout<<"ACK J "<<(result==1?'B':result==2?'P':result==3?'E':result==4?'S':'Q');
  if(result==2)std::cout<<" "<<library.receivedBytes();if(result==4)std::cout<<" "<<library.requestedKey;
  if(result==3||result==5)std::cout<<" "<<library.checksum<<" "<<library.bytes<<" "<<int(library.count)<<" "<<library.keyForMode(mode);
  std::cout<<std::endl;
 }
}
