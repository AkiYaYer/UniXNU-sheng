#!/usr/bin/env python3
"""Exercise production sleep handlers with a mock UART and sysctl transport."""
import subprocess
import tempfile
from pathlib import Path

pkg = Path(__file__).resolve().parents[1] / 'package'
worker = (pkg / 'BluetoothProbe.cpp').read_text()
diag = (pkg / 'BootDiagExport.c').read_text()
assert 'sheng_wifi_sleep_off_enabled = 0;' in (pkg / 'WifiNet.cpp').read_text()
assert 'sleepQuiesceOnWorker();\n            replyWhileParked(closeAt);' in worker
assert 'registerPrioritySleepWakeInterest(btSleepWake' in worker
assert 'sheng_bt_sleep_quiesce()' not in (pkg / 'ShengSleep.cpp').read_text()
src = r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
#include "BluetoothSleep.h"
struct ShengBtSleepStats sheng_bt_sleep_stats;
struct {
    bool gated, clocked, powered, sleep_quiesced, sleep_power_saved, sleep_gated_by_us;
    uint32_t sleep_mode, power_request, sleep_seq, sleep_acked;
    struct { int state; } geni;
} bt;
enum { QBT_GENI_RUN=1, QBT_GENI_STOPPED=2 };
unsigned on, off, result, ungates, queued;
uint64_t nowNs(void *){return 42000000ull;}
bool drained(void *){return true;}
unsigned qbt_transport_tx_pending(){return queued;}
''' + worker[worker.index('void traceHci('):worker.index('    if (!__atomic_load_n(&hci_trace')] + r'''
}

int gateError, wakeError, bootError, replyError;
unsigned sheng_wcn_power_owners(){return bt.powered ? 3 : 1;}
void irqMask(void *,bool){}
void uwr(void *,unsigned,unsigned){}
int quiesce(){bt.geni.state=QBT_GENI_STOPPED;return 0;}
bool serialClock(bool enable){bt.clocked=enable;return true;}
int qbt_geni_resume(decltype(bt.geni) *g){g->state=QBT_GENI_RUN;return 0;}
int clockVote(void *,bool enable){
    if(enable){ungates++;if(wakeError)return wakeError;}
    else if(gateError)return gateError;
    bt.gated=!enable;bt.clocked=enable;
    return enable?qbt_geni_resume(&bt.geni):quiesce();
}
int powerOff(bool=true){off++;bt.powered=false;return 0;}
int powerOn(){on++;bt.powered=!bootError;return bootError;}
void powerResult(bool,int e){result++;replyError=e;}
''' + worker[worker.index('void publishBtState()'):worker.index('#if defined',worker.index('void sleepResumeOnWorker()'))] + r'''
int main(){
    auto &s=sheng_bt_sleep_stats;
    uint64_t closeAt=0;
    bt.powered=bt.clocked=true;bt.geni.state=QBT_GENI_RUN;
    uint64_t deadline=0;
    const uint8_t tx[]={0x42,0x20,6,0,0,0,0,0,0}, rx[]={0x0e,4,1,0x42,0x20,0};
    traceHci(nullptr,true,1,tx,sizeof(tx));
    assert(!readyToPark(100,deadline) && !readyToPark(20000000,deadline));
    traceHci(nullptr,false,4,rx,4);
    assert(s.scan_pending && s.scan_sent==1 && !s.scan_done);
    traceHci(nullptr,false,4,rx,sizeof(rx));
    assert(!s.scan_pending && s.scan_done==1 && s.last_evt==0x2042);
    queued=1;assert(!readyToPark(30000000,deadline));
    queued=0;assert(readyToPark(30000000,deadline));
    traceHci(nullptr,true,1,tx,sizeof(tx));
    assert(readyToPark(120000100,deadline) && s.drain_timeouts==1 && s.scan_pending);
    traceHci(nullptr,false,4,rx,sizeof(rx));
    for(unsigned i=1;i<=10;i++){
        bt.sleep_seq=i;
        sleepQuiesceOnWorker();sleepQuiesceOnWorker();
        assert(bt.sleep_acked==i && s.sleeps==i && s.policy==BtBusy);
        assert(bt.gated && bt.powered && s.sleep_owners==3 && !off);
        bt.power_request=1;replyWhileParked(closeAt);
        assert(result==i && !bt.power_request && !replyError && s.park_ms==42);
        sleepResumeOnWorker();sleepResumeOnWorker();
        assert(!s.policy && !bt.gated && bt.clocked && s.wakes==i && !on);
    }
    result=0;s.sleep_replies=0;
    gateError=-EBUSY;sleepQuiesceOnWorker();assert(s.fallbacks==1 && bt.gated);
    sleepResumeOnWorker();gateError=0;
    bt.gated=true;unsigned n=ungates;sleepQuiesceOnWorker();sleepResumeOnWorker();
    assert(bt.gated && n==ungates);bt.gated=false;
    s.policy=BtKeepReply;
    sleepQuiesceOnWorker();bt.power_request=1;replyWhileParked(closeAt);
    assert(result==1 && !replyError && bt.gated && !on && !off);
    closeAt=42;bt.power_request=2;replyWhileParked(closeAt);
    assert(!closeAt && !bt.powered && off==1);
    bt.power_request=1;replyWhileParked(closeAt);
    assert(replyError==-EAGAIN && s.sleep_replies==3 && !bt.powered);
    sleepResumeOnWorker();assert(!on);
    for(unsigned mode=0;mode<3;mode++){
        s.policy=mode;sleepQuiesceOnWorker();sleepResumeOnWorker();
        assert(!on && !bt.powered);
    }
    bt.powered=true;bt.gated=false;s.policy=BtCold;
    sleepQuiesceOnWorker();assert(!bt.powered && off==2 && s.sleep_owners==1);
    sleepResumeOnWorker();assert(on==1 && bt.powered);
    bootError=-EIO;sleepQuiesceOnWorker();sleepResumeOnWorker();
    assert(!bt.powered && s.wake_error==-EIO && s.wake_failures==1);
    s.policy=BtKeep;bt.powered=true;wakeError=-EIO;
    sleepQuiesceOnWorker();sleepResumeOnWorker();
    assert(s.wake_failures==2 && s.wake_error==-EIO && !s.policy);
    puts("PASS Bluetooth retention, replies, explicit off, cold restart, repeat and error paths");
}
'''
c = r'''
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include "BluetoothSleep.h"
#define SYSCTL_HANDLER_ARGS (void *oidp, void *arg1, int arg2, struct req *req)
#define SYSCTL_PROC(...)
#define BDE_DC
#define SYSCTL_OUT(r,t,n) (memcpy((r)->buf,(t),(n)),0)
struct req {int *newptr; int root; char buf[768];};
uint32_t sheng_system_sleeping;
struct ShengBtSleepStats sheng_bt_sleep_stats;
int unixnu_require_root(struct req *r){return r->root?0:EPERM;}
int sysctl_handle_int(void *p,int *v,int x,struct req *r){if(r->newptr)*v=*r->newptr;return 0;}
''' + diag[diag.index('static int unixnu_bt_sleep_mode'):diag.index('static int unixnu_wifi_sleep_off')] + r'''
int main(void){
    int v=1;struct req r={&v,0,{0}};
    assert(unixnu_bt_sleep_mode(NULL,NULL,0,&r)==EPERM);r.root=1;
    for(v=-1;v<=3;v++)assert(unixnu_bt_sleep_mode(NULL,NULL,0,&r)==((v<0||v>2)?EINVAL:0));
    v=0;sheng_system_sleeping=1;assert(unixnu_bt_sleep_mode(NULL,NULL,0,&r)==EBUSY);
    sheng_system_sleeping=0;sheng_bt_sleep_stats.policy|=BtBusy;
    assert(unixnu_bt_sleep_mode(NULL,NULL,0,&r)==EBUSY);
    r.newptr=NULL;r.root=0;assert(!unixnu_bt_sleep_mode(NULL,NULL,0,&r));
    assert(!unixnu_bt_diag(NULL,NULL,0,&r) && strstr(r.buf,"mode=2 busy=1"));
    assert(strstr(r.buf,"scan_pending=0") && strstr(r.buf,"ack_timeouts=0"));
    puts("PASS sysctl permissions, value range, busy guard and diagnostic format");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    for compiler, ext, code in [('c++','cpp',src),('cc','c',c)]:
        f=Path(tmp)/('check.'+ext)
        f.write_text(code)
        out=Path(tmp)/('test-'+ext)
        subprocess.run([compiler,'-std=c++17' if ext=='cpp' else '-std=c11',
                        '-Wall','-Werror','-Wno-address','-Wno-unknown-pragmas',
                        '-Wno-unused-const-variable','-I'+str(pkg),str(f),'-o',str(out)],check=True)
        subprocess.run([out],check=True)
