"""Compile the actual Watch reconnect policy and advertising watchdog with stubs."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1];gym=root/'device_profiles/gym/BikeDashboard'
s=(gym/'GymLink.h').read_text();methods=s[s.index('  void serviceWatchRecovery()'):s.index('  void serviceBluetooth()')]
code='''
#include <cassert>
#include <atomic>
#include "WatchRecovery.h"
uint32_t ticks=0;uint32_t millis(){return ticks;}
struct Advertising {bool active=false,succeed=true;int attempts=0;
 bool isAdvertising(){return active;}bool start(){++attempts;active=succeed;return succeed;}
} adv;
struct BLEDevice {static Advertising* getAdvertising(){return &adv;}};
class HostLink {public:
 bool started=true,connected=false;std::atomic<bool> reconnectPending{false};
 WatchRecovery watchRecovery;uint32_t advertisingAttempts=0,advertisingFailures=0;
'''+methods+'''
};
int main(){
 HostLink h;h.reconnectPending=true;h.serviceWatchRecovery();
 assert(h.watchReconnectActive()&&h.watchRecovery.remainingSeconds(0)==900);
 assert(adv.attempts==1&&adv.active);
 ticks=1000;h.serviceWatchRecovery();assert(adv.attempts==1); // No churn on healthy advertising.
 adv.active=false;adv.succeed=false;ticks=2000;h.serviceWatchRecovery();assert(adv.attempts==2&&h.advertisingFailures==1);
 ticks=2999;h.serviceWatchRecovery();assert(adv.attempts==2);
 adv.succeed=true;ticks=3000;h.serviceWatchRecovery();assert(adv.attempts==3&&adv.active);
 // Reconnect cancels the retry state and never restarts a live connection.
 h.connected=true;adv.active=false;ticks=4000;h.serviceWatchRecovery();
 assert(!h.watchReconnectActive()&&adv.attempts==3);
 h.connected=false;h.reconnectPending=true;ticks=5000;h.serviceWatchRecovery();assert(h.watchRecovery.remainingSeconds(ticks)==900);
 ticks=904999;h.serviceWatchRecovery();assert(h.watchReconnectActive());
 ticks=905000;h.serviceWatchRecovery();assert(!h.watchReconnectActive()); // Exactly 15 min.
 adv.active=false;ticks=935000;h.serviceWatchRecovery();assert(adv.active); // Ordinary advertising remains available.
 WatchRecovery wrap;wrap.disconnected(0xffffff00u);assert(wrap.urgent(0x100u));assert(wrap.remainingSeconds(0x100u)==900);
 HostLink off;off.started=false;off.reconnectPending=true;adv.active=false;int before=adv.attempts;
 off.serviceWatchRecovery();assert(adv.attempts==before);
}
'''
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/'test.cpp').write_text(code)
 subprocess.run(['clang++','-std=c++17','-fsanitize=address,undefined','-I',str(gym),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('PASS actual Watch watchdog: immediate retry, failures, no advertising/connection churn, 15-minute boundary, normal fallback and clock wrap')
