// g++ host-only test. Stub does not open a real port.
#include "../esp32/FeliciaLogC3/FeliciaRead.h"
#include <iostream>
using namespace fel;
using Bytes=std::vector<uint8_t>;
void expectRaw(uint8_t v){kline.writes.push_back(v);}
void fromEcu(uint8_t counter,uint8_t type,Bytes data={}){
  Bytes wire={uint8_t(data.size()+3),counter,type};
  wire.insert(wire.end(),data.begin(),data.end());
  for(uint8_t v:wire){kline.in.push_back(v);expectRaw(~v);}
  kline.in.push_back(3);
}
void tx(uint8_t counter,uint8_t type,uint8_t group=0){
  Bytes wire={uint8_t(group?4:3),counter,type};
  if(group) wire.push_back(group);
  for(uint8_t v:wire){expectRaw(v);kline.in.push_back(uint8_t(~v));}
  expectRaw(3);
}
void start(string id="047 906 030 N"){
  kline.in={0x55,0x01,0x8A};expectRaw(0x75);
  fromEcu(1,0xF6,Bytes(id.begin(),id.end()));tx(2,ACK);
  fromEcu(3,0xF6,{'S','I','M','O','S',' ','2','P'});tx(4,ACK);fromEcu(5,ACK);
}
void check(string input,string result){
  Serial.out="";Serial.in=input+"\n";poll();
  if(Serial.out.find(result)==string::npos) std::cerr<<Serial.out<<"\n";
  assert(Serial.out.find(result)!=string::npos);
  assert(!kline.active && kline.writes.empty() && kline.in.empty() && !running);
}
int main(){
  initBridge();
  check("?","FL1|READY|1.0|4|5|9600");
  assert(!kline.emitted);
  for(string s:{"f","a","c","t","l","0","R13:30","R1:0","R3:900","R-1:15","R2:15:4","R3:1x"})
    check(s,"FL1|WARN|COMMAND");
  assert(!kline.emitted);
  link=true;
  for(unsigned t=0;t<256;t++) for(unsigned g=0;g<256;g++){
    if((t==MEASURE && allowedGroup(g))||(!g &&(t==ACK||t==FAULTS||t==END_SESSION))) continue;
    assert(!request(t,g));
  }
  link=false;
  assert(!kline.emitted);
  start("OTHER");tx(6,END_SESSION);check("R3:10","END|OTHER_ECU");
  start();tx(6,END_SESSION);check("R0:5","ID|MATCH");
  start();tx(6,FAULTS);fromEcu(7,0xFC,{0x02,0x01,0x03});
  tx(8,ACK);fromEcu(9,ACK);tx(10,END_SESSION);check("R1:5","DTC|DONE");
  start();tx(6,MEASURE,4);
  fromEcu(7,2,{0x80,32,0,0x98,217,0,0x89,10,0,0x96,0,0});
  tx(8,MEASURE,4);fromEcu(9,0xF4,{25,74,21,0});
  tx(10,MEASURE,4);fromEcu(11,0xF4,{26,80,22,0});
  tx(12,MEASURE,4);fromEcu(13,0xE7,{1,20,200,2,1,1,15,10,22,0,0,0});
  tx(14,MEASURE,4);fromEcu(15,REFUSED);tx(16,END_SESSION);
  check("R8:30","END|OK");
  std::cout<<Serial.out;
  start();tx(6,MEASURE,4);fromEcu(7,REFUSED);
  tx(8,MEASURE,7);fromEcu(9,ACK);tx(10,END_SESSION);check("R3:10","WARN|EMPTY");
  start();tx(6,FAULTS);fromEcu(7,0xFC,{255,255,136});tx(8,ACK);fromEcu(9,ACK);
  uint8_t s=10;
  for(uint8_t g:{5,4,7,11,12}) {tx(s++,MEASURE,g); fromEcu(s++,REFUSED);}
  tx(s,END_SESSION);check("R2:30","DTC|DONE");
  start();tx(6,MEASURE,4);fromEcu(7,2,{0x80,32,0});
  tx(8,MEASURE,4);fromEcu(9,2,{0x80,32,0});check("R8:5","END|HEADER_REPEAT");
  start();tx(6,MEASURE,4);fromEcu(7,0xF4,{1,2,3,4});
  kline.in.back()=0; check("R8:5","END|TRAILER");
  start();tx(6,MEASURE,4);fromEcu(8,0xF4,{1,2,3,4});check("R8:5","END|COUNTER");
  kline.in={0x55,0x02,0x8A};check("R0:5","END|NOT_KW1281");
  kline.in={0x55,1,0x8A,0xFE};expectRaw(0x75);check("R0:5","END|LENGTH");
  kline.in={0x55,1,0x8A};expectRaw(0x75);kline.badEcho=true;check("R0:5","END|ECHO_MISMATCH");kline.badEcho=false;
  check("R0:5","END|RX_TIMEOUT");
  check("R3:30\n!","END|STOP");
  lastPing=0xfffffff0;now=lastPing+4501;cancelled=false;failure=nullptr;host();
  assert(cancelled && string(failure)=="USB_TIMEOUT");
  std::cerr<<"Firmware tests OK\n";
}
