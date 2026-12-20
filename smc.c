// Read-only AppleSMC float sensors on Apple silicon.
#include <IOKit/IOKitLib.h>
#include <stdint.h>
#include <sys/sysctl.h>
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

void sensors_v2(float *temp,float *power,float *mean) {
    io_service_t svc=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("AppleSMC"));
    if(!svc)return;
    io_connect_t port;
    kern_return_t result=IOServiceOpen(svc,mach_task_self(),0,&port);
    IOObjectRelease(svc);
    if(result)return;
    *power=read_key(port,"PSTR");
    const char *legacy[]={"Tp01","Tp05","Tp09","Tp0D","Tp0H","Tp0L","Tp0P","Tp0T","Tp0X","Tp0b","Tp0f","Tp0j","Tp0n","Tp0r","Tp0v","Tp0z","Te05","Te0L","Te0P","Te0S","TC0P"};
    // E/P sensor groups observed on this model. No extrapolation to other models.
    const char *cpu[]={
        "Te04","Te05","Te06","Te08","Te09","Te0A","Te0G","Te0H",
        "Te0I","Te0R","Te0S","Te0T","Te0U","Te0V","Te0W","Te0X",
        "TfC0","TfC1","Tp00","Tp01","Tp02","Tp04","Tp05","Tp06",
        "Tp08","Tp09","Tp0A","Tp0C","Tp0D","Tp0E","Tp0U","Tp0V",
        "Tp0W","Tp0X","Tp0Y","Tp0Z","Tp0a","Tp0b","Tp0c","Tp0d",
        "Tp0e","Tp0f","Tp1A","Tp1B","Tp1C","Tp1E","Tp1F","Tp1G",
        "Tp1Q","Tp1R","Tp1S","Tp3O","Tp3P","Tp3S","Tp3T","Tp3W",
        "Tp3X",
    };
    char model[64]={0};
    size_t size=sizeof(model);
    int known=sysctlbyname("hw.model",model,&size,NULL,0)==0 && !strcmp(model,"Mac16,10");
    const char **keys=known ? cpu : legacy;
    unsigned count=(known ? sizeof(cpu) : sizeof(legacy))/sizeof(*keys);
    float sum=0;
    unsigned valid=0;
    for(unsigned i=0;i<count;i++) {
        float v=read_key(port,keys[i]);
        if(v>0 && v<140) {
            if(isnan(*temp)||v>*temp)*temp=v;
            sum+=v;
            valid++;
        }
    }
    if(known && valid)*mean=sum/valid;
    IOServiceClose(port);
}

void sensors(float *temp,float *power) {
    float ignored=NAN;
    sensors_v2(temp,power,&ignored);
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
