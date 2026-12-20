#pragma once
#include <Arduino.h>
#include <cstring>
#include <cstdio>

// Derived from lukasbertonecz007-gif/Diagnostika-Felicia-1.3MPI-arduino-
// arduino/Diagnostika_Felicia_KLine_ESP32 at 77783b7e7a4066c4b408a469ce9657bc96559828.
// Same pin polarity, UART1, 5-baud wake, 9600 8N1 with local echo.
namespace fel {
constexpr uint8_t RX_PIN = 5, TX_PIN = 4, LED_IO = 8, ENGINE = 0x01;
constexpr uint8_t ACK = 0x09, REFUSED = 0x0A, END_SESSION = 0x06,
                  FAULTS = 0x07, MEASURE = 0x29;
constexpr uint8_t MAX_DATA=96;
constexpr uint32_t USB_SPEED=115200, ECU_SPEED=9600;
constexpr uint8_t groups[][5] = {
  {}, {}, {5,4,7,11,12}, {4,7}, {15,16}, {11,12}, {18}, {5}, {4}, {7}, {17}, {3}, {1}
};
constexpr unsigned PROFILES = sizeof(groups)/sizeof(groups[0]);
HardwareSerial kline(1);
uint8_t seq=0;
uint32_t lastPing=0;
bool cancelled=false, running=false, link=false, uart=false;
const char* failure=nullptr;
char cmd[22];
size_t len=0;
bool discard=false;
struct Block { uint8_t type, n, data[MAX_DATA]; };
inline uint32_t since(uint32_t t) { return uint32_t(millis()-t); }
inline void led(bool on) { digitalWrite(LED_IO, on?LOW:HIGH); }
bool fail(const char* why) { if (!failure) failure=why; return false; }
void resetLine() { discard=false; len=0; }
void idle() {
  if(uart) { kline.end(); uart=false; delay(20); }
  pinMode(RX_PIN,INPUT);
  digitalWrite(TX_PIN,HIGH);
  pinMode(TX_PIN,OUTPUT);
  digitalWrite(TX_PIN,HIGH);
  led(false);
}
void ready() { Serial.println("FL1|READY|1.0|4|5|9600"); }
void initBridge() {
  pinMode(LED_IO,OUTPUT);
  idle();
  Serial.begin(USB_SPEED);
  resetLine(); // No scanning, no ECU requests, no unsolicited USB commands.
}
// The host sends only '?', 'R<profile>:<seconds>', '+', '!' and LF.
// No arbitrary data or pass-through commands are accepted.
void host() {
  while(Serial.available()) {
    int c=Serial.read();
    if(c=='!') cancelled=true;
    if(c=='+') lastPing=millis();
  }
  if(since(lastPing)>4500) { cancelled=true; fail("USB_TIMEOUT"); }
}
int readByte(uint16_t timeout) {
  uint32_t start=millis();
  do {
    if(kline.available()>0) return kline.read();
    delay(1);
  } while(since(start)<timeout);
  return -1;
}
bool raw(uint8_t b) {
  led(true);
  if(kline.write(b)!=1) return fail("UART_TX");
  kline.flush();
  delay(2);
  int echo=readByte(35);
  led(false);
  return echo==int(b) || fail(echo<0?"ECHO_TIMEOUT":"ECHO_MISMATCH");
}
bool put(uint8_t b) {
  if(!raw(b)) return false;
  int reply=readByte(90);
  return reply==int(uint8_t(~b)) || fail(reply<0?"ACK_TIMEOUT":"ACK_MISMATCH");
}
bool get(uint8_t& b,bool ack=true,uint16_t timeout=120) {
  int value=readByte(timeout);
  if(value<0) return fail("RX_TIMEOUT");
  b=uint8_t(value);
  return !ack || raw(uint8_t(~b));
}
bool allowedGroup(uint8_t group) {
  if(!group) return false;
  for(const auto& list:groups) for(uint8_t g:list) if(g==group) return true;
  return false;
}
bool request(uint8_t type,uint8_t group=0) {
  if(!link) return fail("NO_LINK");
  if(type==MEASURE ? !allowedGroup(group) :
     (group!=0 || (type!=ACK && type!=FAULTS && type!=END_SESSION))) return fail("DENIED");
  delay(12);
  uint8_t next=uint8_t(seq+1);
  if(!put(group?4:3) || !put(next) || !put(type) || (group && !put(group)) || !raw(0x03))
    return false;
  seq=next; return true;
}
bool keys() {
  uint8_t a,b;
  if(!get(a,false)||!get(b,false)) return false;
  if((a&127)!=1 || (b&127)!=10) return fail("NOT_KW1281");
  delay(40);
  return raw(uint8_t(~b));
}
bool wake() {
  idle(); seq=0;
  delay(300);
  host(); if(cancelled) return false;
  digitalWrite(TX_PIN,LOW); delay(200);
  for(unsigned bit=0;bit<8;bit++) {
    digitalWrite(TX_PIN,(ENGINE&(1u<<bit))?HIGH:LOW);
    delay(200);
  }
  digitalWrite(TX_PIN,HIGH); delay(200);
  kline.begin(ECU_SPEED,SERIAL_8N1,RX_PIN,TX_PIN);
  uart=true; delay(5);
  uint8_t sync;
  if(!get(sync,false,3000)) return false;
  if(sync!=0x55) return fail("NO_SYNC");
  if(!keys()) return false;
  link=true; return true;
}
void logFrame(uint8_t group,const Block& b,uint32_t stamp) {
  static const char hex[]="0123456789ABCDEF";
  char out[2*MAX_DATA+1];
  for(uint8_t i=0;i<b.n;i++) {out[i*2]=hex[b.data[i]>>4];out[i*2+1]=hex[b.data[i]&15];}
  out[2*b.n]=0;
  Serial.printf("FL1|RX|%lu|%u|%u|%02X|%s\n",(unsigned long)stamp,group,seq,b.type,out);
}
bool receive(Block& b,uint8_t group=0,bool first=false) {
  uint8_t size,number,end;
  if(!get(size,false,2000)) return false;
  if(first && size==0x55) { if(!keys() || !get(size,false,2000)) return false; }
  const uint32_t stamp=millis();
  if(size<3 || size>MAX_DATA+3) return fail("LENGTH");
  if(!raw(uint8_t(~size)) || !get(number) || !get(b.type)) return false;
  b.n=size-3;
  for(uint8_t i=0;i<b.n;i++) if(!get(b.data[i])) return false;
  if(!get(end,false)) return false;
  if(end!=3) return fail("TRAILER");
  if(!first && number!=uint8_t(seq+1)) return fail("COUNTER");
  seq=number;
  logFrame(group,b,stamp);
  return true;
}
bool identify(bool& matched) {
  char tag[10]={}; unsigned count=0;
  matched=false;
  for(unsigned j=0;j<16;j++) {
    Block b;
    if(!receive(b,0,j==0)) return false;
    if(b.type==ACK) {
      if(!count) return fail("NO_ID");
      Serial.printf("FL1|ID|%s\n",matched?"MATCH":"OTHER");
      return true;
    }
    if(b.type!=0xF6) return fail("ID_TYPE");
    for(unsigned i=0;i<b.n;i++) {
      char c=b.data[i]&0x7f;
      if(c>='a'&&c<='z') c-=32;
      if((c>='0'&&c<='9')||(c>='A'&&c<='Z')) {
        memmove(tag,tag+1,9); tag[9]=c; ++count;
        if(!memcmp(tag,"047906030N",10)) matched=true;
      }
    }
    if(!request(ACK)) return false;
  }
  return fail("ID_LIMIT");
}

bool readFaults() {
  if(!request(FAULTS)) return false;
  for(unsigned j=0;j<20;j++) {
    Block b;
    if(!receive(b)) return false;
    if(b.type==ACK) {Serial.println("FL1|DTC|DONE");return true;}
    if(b.type==REFUSED) {Serial.println("FL1|DTC|REFUSED");return true;}
    if(b.type!=0xFC || b.n%3) return fail("DTC_FORMAT");
    if(!request(ACK)) return false;
  }
  return fail("DTC_LIMIT");
}

bool readGroup(uint8_t group, bool& skipped) {
  // Some controllers answer with E7. SIMOS can send 02 (descriptors),
  // followed by F4 when the same group is requested a second time.
  skipped=false;
  for(unsigned n=0;n<2;n++) {
    Block b;
    if(!request(MEASURE,group) || !receive(b,group)) return false;
    if(b.type==REFUSED || b.type==ACK) {skipped=true;return true;}
    if(b.type==0x02 && n==0) continue;
    if(b.type==0xF4 || b.type==0xE7) return true;
    return fail(b.type==0x02?"HEADER_REPEAT":"GROUP_TYPE");
  }
  return fail("GROUP_FORMAT");
}

void collect(unsigned profile,unsigned seconds) {
  const bool initial=profile==2;
  bool skip[5]={};
  uint32_t started=millis();
  for(;;) {
    bool used=false;
    for(unsigned i=0;i<5 && groups[profile][i];i++) {
      if(skip[i]) continue;
      if(initial) started=millis();
      const uint8_t g=groups[profile][i];
      do {
        host();
        if(cancelled || since(started)>=seconds*1000u) return;
        if(!readGroup(g,skip[i])) return;
        if(skip[i]) {Serial.printf("FL1|SKIP|%u\n",g);break;}
        used=true;
        delay(35);
      } while(initial && since(started)<seconds*1000u);
    }
    if(!used) {Serial.println("FL1|WARN|EMPTY"); return;}
    if(initial) return;
  }
}

void run(unsigned profile,unsigned seconds) {
  running=true; cancelled=false; link=false; failure=nullptr; lastPing=millis();
  Serial.printf("FL1|BEGIN|%u|%u\n",profile,seconds);
  bool matched=false;
  if(wake() && identify(matched)) {
    host();
    if(!cancelled && profile>0) {
      if(!matched) Serial.println("FL1|WARN|OTHER_ECU");
      else if((profile>2 || readFaults()) && profile>1) collect(profile,seconds);
    }
    // Send end of communication only while the link is still in sync.
    if(link && (!failure || cancelled)) request(END_SESSION);
  }
  link=false;idle();
  Serial.printf("FL1|END|%s\n",failure?failure:(cancelled?"STOP":(!matched&&profile?"OTHER_ECU":"OK")));
  resetLine();running=false;
}

bool parseRun(const char* line,unsigned& profile,unsigned& seconds) {
  if(*line++!='R' || *line<'0' || *line>'9') return false;
  profile=seconds=0;
  while(*line>='0' && *line<='9') {
    profile=profile*10+(*line++-'0');
    if(profile>=PROFILES) return false;
  }
  if(*line++!=':') return false;
  while(*line>='0' && *line<='9') {
    seconds=seconds*10+(*line++-'0');
    if(seconds>600) return false;
  }
  return *line==0 && seconds>=5;
}

void poll() {
  while(Serial.available()) {
    int c=Serial.read();
    if(c=='\r') continue;
    if(c=='\n') {
      cmd[len]=0;
      if(!discard && len) {
        unsigned profile=0,seconds=0;
        if(!strcmp(cmd,"?")) ready();
        else if(parseRun(cmd,profile,seconds)) run(profile,seconds);
        else if(strcmp(cmd,"+") && strcmp(cmd,"!")) Serial.println("FL1|WARN|COMMAND");
      }
      resetLine();
    } else if(c<32 || c>126 || len>=sizeof(cmd)-1) discard=true;
    else if(!discard) cmd[len++]=char(c);
  }
  delay(2);
}
} // namespace fel
