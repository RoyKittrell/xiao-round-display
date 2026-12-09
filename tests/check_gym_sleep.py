"""Exercise real sleep policy, retained snapshot validation and HostLink restore."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
gym=root/'device_profiles/gym/BikeDashboard'
s=(gym/'GymLink.h').read_text()
methods=s[s.index('  void captureSleep('):s.index('  void newRide()')]
code='''
#include <cassert>
#include "RideSleepState.h"
#include "CyclingCadence.h"
uint64_t localClock=0;
class HostLink {
public:
 RideStats rideTotals;VirtualWheel wheel;CyclingCadence cadence;
 double bluetoothJoules=0;uint64_t clockOffsetUs=0;int saves=0;
 uint64_t clockUs()const{return clockOffsetUs+localClock;}
 void saveRide(){++saves;}
 void newRide(){rideTotals.reset();saveRide();}
'''+methods+'''
};
int main(){
 assert(!sleepDue(1799999,0,false,false));assert(sleepDue(1800000,0,false,false));
 assert(!sleepDue(1800000,0,true,false));assert(!sleepDue(1800000,0,false,true));
 assert(sleepDue(1800000u-100,0xffffffffu-99,false,false));
 assert(pedalWakeLevel(0)==1&&pedalWakeLevel(1)==0);
 HostLink h;
 h.rideTotals.pulse(1000000,0,0,6);h.rideTotals.pulse(2000000,60,28,6);
 h.wheel.pulse(1000000,0,6);h.wheel.pulse(2000000,60,6);
 h.cadence.pulse(1000000);h.cadence.pulse(2000000);h.bluetoothJoules=28;
 localClock=1802000000;RideSleepState state={};state.magic=0x534c5031;
 h.captureSleep(state);state.wallUs=1000000;state.wakeLevel=0;state.checksum=sleepChecksum(state);
 assert(validSleepState(state,true,true));
 assert(!validSleepState(state,false,true)); // Physical power-on must start fresh.
 assert(!validSleepState(state,true,false));
 auto corrupt=state;corrupt.totals.metres+=1;assert(!validSleepState(corrupt,true,true));
 HostLink resumed;localClock=100000;assert(resumed.resumeSleep(state,600000000));
 auto data=resumed.rideTotals.data();
 assert(data.metres==0&&data.revolutions==0&&data.joules==0);
 assert(data.movingUs==0&&data.elapsedUs==0&&data.maxRpm==0&&data.maxWatts==0&&data.maxKph==0);
 assert(resumed.rideTotals.averageRpm()==0&&resumed.rideTotals.averageWatts()==0&&resumed.rideTotals.averageKph()==0);
 assert(resumed.wheel.count()==h.wheel.count()&&resumed.cadence.count()==h.cadence.count());
 assert(resumed.cadence.rpm(resumed.clockUs())==0&&resumed.bluetoothJoules==28);
 auto before=resumed.rideTotals.data();
 auto now=resumed.clockUs();resumed.cadence.pulse(now);
 resumed.rideTotals.pulse(now,resumed.cadence.rpm(now),0,6);
 assert(resumed.rideTotals.data().movingUs==before.movingUs); // Never integrate the sleep gap as work.
 assert(resumed.rideTotals.data().joules==before.joules);
 assert(resumed.rideTotals.data().metres==6);
 // A credited wake closure has uncertain timing. Forget its interval so a
 // closure immediately after startup cannot produce a peak or extra work.
 resumed.cadence.resumeCounters(resumed.cadence.count(),resumed.cadence.time());
 resumed.cadence.pulse(now+10000);assert(resumed.cadence.rpm(now+10000)==0);
 resumed.cadence.pulse(now+1010000);assert(resumed.cadence.rpm(now+1010000)==60);
}
'''
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/'sleep.cpp').write_text(code)
 subprocess.run(['clang++','-std=c++17','-fsanitize=address,undefined','-I',str(gym),str(p/'sleep.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('PASS actual sleep timeout, both switch levels, cold-boot refusal, corruption rejection, fresh ride after wake, BLE counter continuity and no idle work')
