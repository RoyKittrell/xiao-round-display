#include "../XiaoPlayground/HostFrames.h"
#include <assert.h>
#include <fstream>
#include <string>
#include <vector>
int main(int argc,char**argv){
 assert(argc==3);HostFrames h;std::vector<uint16_t> pixels(240*240,0);std::ifstream wire(argv[1]);std::string line;uint32_t now=0,seq;int row,col,commits=0;
 while(std::getline(wire,line)){assert(line[0]=='@');line.erase(0,1);std::vector<char> text(line.begin(),line.end());text.push_back(0);int result=h.accept(text.data(),pixels.data(),now++,seq,row,col);assert(result>0);if(result==4)commits++;}
 assert(commits==3&&h.ready&&!h.receiving);std::ifstream raw(argv[2],std::ios::binary);for(auto pixel:pixels){int a=raw.get(),b=raw.get();assert(a>=0&&b>=0&&pixel==uint16_t((a<<8)|b));}
 // CRC failure leaves the completed image/state intact.
 char corrupt[]="H|S|1|0000";assert(h.accept(corrupt,pixels.data(),now,seq,row,col)<0);assert(h.ready);
 auto command=[&](std::string body,uint32_t clock){uint16_t crc=0xffff;for(auto c:body){crc^=uint16_t(uint8_t(c))<<8;for(int b=0;b<8;b++)crc=(crc&0x8000)?uint16_t((crc<<1)^0x1021):uint16_t(crc<<1);}char suffix[8];snprintf(suffix,sizeof(suffix),"|%04x",crc);body+=suffix;return h.accept(body.data(),pixels.data(),clock,seq,row,col);};
 assert(command("H|B|100|1",now)==2);
 assert(command("H|E|100",now)<0); // incomplete frame
 assert(command("H|P|100|240|0|"+std::string(128,'0'),now)<0);
 assert(command("H|P|100|0|1|"+std::string(128,'0'),now)<0);
 assert(command("H|P|101|0|0|"+std::string(128,'0'),now)<0); // wrong sequence
 assert(command("H|P|100|0|0|"+std::string(128,'z'),now)<0);
 assert(command("H|P|100|0|0|"+std::string(128,'0'),now)==3);
 assert(command("H|P|100|0|0|"+std::string(128,'0'),now)==3&&h.received==1); // duplicate patch
 assert(command("H|E|100",now)==4);
 assert(command("H|B|101|1",now)==2);
 assert(command("H|P|101|0|0|"+std::string(128,'0'),now+5001)<0);
 assert(command("H|B|102|1921",now)<0);
 h.cancel();assert(!h.ready&&!h.receiving);
}
