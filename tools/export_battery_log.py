"""Export Gym battery CSVs and a runtime summary over the existing paired TLS link.
No firmware update, wake request, or charge-full claim is made by exporting.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'companion'))
from firmware_update import paired_host,maintenance
from wifi_transport import WifiSession

def reply(session,command,prefix):
    session.write((command+'\n').encode(),5)
    for _ in range(40):
        line=session.readline(5).decode('ascii',errors='strict').strip()
        if line.startswith(prefix):return line
        if not line:break
    raise OSError('No expected battery reply; keep the display awake and retry')

def fields(line):return dict(re.findall(r'([a-z_]+)=([^\s]*)',line))

def download(session,which):
    first=fields(reply(session,f'BATTERY LOG {which} 0','BLOG '));target=int(first['size'])
    if target>270000:raise ValueError('Unexpected battery log size')
    data=bytearray(bytes.fromhex(first['data']));offset=int(first['next'])
    while offset<target:
        chunk=fields(reply(session,f'BATTERY LOG {which} {offset}','BLOG '))
        next_offset=int(chunk['next']);raw=bytes.fromhex(chunk['data'])
        if int(chunk['size'])<target or next_offset<=offset or next_offset-offset!=len(raw):raise OSError('Battery log rotated during export; retry')
        data.extend(raw[:target-offset]);offset=next_offset
    if target:
        check=fields(reply(session,f'BATTERY LOG {which} 0','BLOG '))
        head=bytes.fromhex(check['data'])[:min(target,512)]
        if head!=data[:len(head)]:raise OSError('Battery log rotated during export; retry')
    return bytes(data[:target])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device',required=True,help='Verified usb: controller identity')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--root',type=Path,default=Path.home()/'Library/Application Support/XIAO Display Codex Helper')
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    with maintenance(a.root,a.device):
        session=WifiSession(paired_host(a.root,a.device),root=a.root)
        try:
            session.connect()
            stats=fields(reply(session,'BATTERY STATS','BATTERYLOG '))
            for which,name in [('PREV','battery-previous.csv'),('CURRENT','battery-current.csv')]:
                (a.output/name).write_bytes(download(session,which))
        finally:session.close()
    def hours(key):return round(float(stats.get(key,0))/3600,3)
    report={'captured_at':datetime.now(timezone.utc).isoformat(),'status':stats,
            'awake_hours':hours('awake_s'),'sleep_hours':hours('sleep_s'),'usb_hours':hours('usb_s'),
            'battery_awake_hours':hours('battery_awake_s'),'battery_sleep_hours':hours('battery_sleep_s'),
            'cycle_awake_hours':hours('cycle_awake_s'),'cycle_sleep_hours':hours('cycle_sleep_s'),
            'projected_full_charge_active_hours':float(stats.get('active_full_h',0)) or None,
            'projected_full_charge_sleep_hours':float(stats.get('sleep_full_h',0)) or None,
            'limitations':['Voltage-derived estimates, not a fuel gauge or current meter.',
             'No laptop USB link means battery assumed in AUTO. Wall chargers and suspended laptops may need BATTERY SOURCE USB.',
             'Power changes during sleep cannot be detected.',
             'Active projection needs at least 30 minutes and a 10-percentage-point drop in a continuous battery-only observation.',
             'Sleep projection needs at least 6 hours asleep and a 10-point drop without observed USB power at either end.',
             'Zero/null estimate means learning, never infinite battery life.',
             'Physical power-off duration is unknown; up to five minutes of aggregate counters can be lost after abrupt power loss.',
             'BATTERY FULL is a user-confirmed anchor; observing 100% does not automatically mark full.']}
    (a.output/'battery-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
