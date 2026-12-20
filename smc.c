// Read-only AppleSMC float sensors on Apple silicon.
#include <IOKit/IOKitLib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
typedef struct {
    uint32_t key;
    uint8_t version[6];
    uint16_t padding;
    uint32_t limits[4];
    struct {uint32_t size, type; uint8_t attr;} info;
    uint8_t result, status, command;
    uint32_t index;
    uint8_t bytes[32];
} Message;

static float read_key(io_connect_t port, const char *key) {
    Message in = {0}, out = {0};
    for(int i=0;i<4;i++) in.key=(in.key<<8)|key[i];
    size_t size=sizeof(out);
    in.command=9;
    if(IOConnectCallStructMethod(port,2,&in,sizeof(in),&out,&size)||
       out.result||out.info.size!=4||out.info.type!=0x666c7420) return NAN;
    in.info=out.info;
    in.command=5;
    size=sizeof(out);
    if(IOConnectCallStructMethod(port,2,&in,sizeof(in),&out,&size)||out.result) return NAN;
    float v;
    memcpy(&v,out.bytes,4);
    return v;
}

void sensors(float *temp,float *power) {
    io_service_t svc=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("AppleSMC"));
    if(!svc)return;
    io_connect_t port;
    kern_return_t result=IOServiceOpen(svc,mach_task_self(),0,&port);
    IOObjectRelease(svc);
    if(result)return;
    *power=read_key(port,"PSTR");
    const char *keys[]={"Tp01","Tp05","Tp09","Tp0D","Tp0H","Tp0L","Tp0P","Tp0T","Tp0X","Tp0b","Tp0f","Tp0j","Tp0n","Tp0r","Tp0v","Tp0z","Te05","Te0L","Te0P","Te0S","TC0P"};
    for(unsigned i=0;i<sizeof(keys)/sizeof(*keys);i++) {
        float v=read_key(port,keys[i]);
        if(v>0 && v<140 && (isnan(*temp)||v>*temp))*temp=v;
    }
    IOServiceClose(port);
}

#include <CoreFoundation/CoreFoundation.h>
int gpu_usage(void) {
    io_service_t svc=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("AGXAccelerator"));
    if(!svc)return -1;
    CFTypeRef stats=IORegistryEntryCreateCFProperty(svc, CFSTR("PerformanceStatistics"),kCFAllocatorDefault,0);
    IOObjectRelease(svc);
    int value=-1;
    if(stats && CFGetTypeID(stats)==CFDictionaryGetTypeID()) {
        CFTypeRef gpu=CFDictionaryGetValue(stats,CFSTR("Device Utilization %"));
        if(gpu && CFGetTypeID(gpu)==CFNumberGetTypeID())
            CFNumberGetValue(gpu,kCFNumberIntType,&value);
    }
    if(stats)CFRelease(stats);
    return value;
}
