#pragma once
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
#include <deque>
#include <utility>
using std::string;
constexpr int LOW=0,HIGH=1,INPUT=2,OUTPUT=3,SERIAL_8N1=4;
static uint32_t now=0;
static uint32_t millis(){return now;}
static void delay(unsigned d){now+=d;}
static std::vector<std::pair<int,int>> changes;
static void digitalWrite(int p,int v){assert(p==4 || p==8);if(p==4) changes.emplace_back(now,v);}
static void pinMode(int p,int mode){assert((p==5 && mode==INPUT) || ((p==4 || p==8)&&mode==OUTPUT));}
struct FakeUsb{
  string in,out;
  void begin(int n){assert(n==115200);}
  void println(const char *s){out+=string(s)+"\n";}
  template<class... A>void printf(const char *fmt,A...a){
    char s[400];int n=snprintf(s,sizeof(s),fmt,a...);assert(n>=0 && n<int(sizeof(s)));out+=s;
  }
  int available(){return int(in.size());}
  int read(){assert(!in.empty());int c=in[0];in.erase(0,1);return c;}
} Serial;
struct HardwareSerial{
  std::deque<int> in,writes;
  bool active=false, badEcho=false;
  unsigned emitted=0;
  explicit HardwareSerial(int n){assert(n==1);}
  void begin(int speed,int cfg,int rx,int tx){
    assert(!active && speed==9600 && cfg==SERIAL_8N1 && rx==5 && tx==4);
    active=true;
  }
  void end(){active=false;}
  int available(){assert(active);return int(in.size());}
  int read(){int b=in.front();in.pop_front();return b;}
  int write(uint8_t b){
    assert(active && !writes.empty() && writes.front()==b);
    ++emitted;writes.pop_front(); in.push_front(badEcho?(b^1):b);return 1;
  }
  void flush(){}
};
