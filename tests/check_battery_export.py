from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parents[1]/'tools/export_battery_log.py'
spec=importlib.util.spec_from_file_location('battery_export',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Session:
 def __init__(self,data,rotate=False):self.data=data;self.rotate=rotate;self.offset=0
 def write(self,command,timeout):self.offset=int(command.decode().split()[-1])
 def readline(self,timeout):
  if self.rotate and self.offset:return b'BLOG next=0 size=0 data=\n'
  chunk=self.data[self.offset:self.offset+512]
  return f'BLOG next={self.offset+len(chunk)} size={len(self.data)} data={chunk.hex()}\n'.encode()
for data in [b'',b'header\nrow\n',b'a,b,c\n'+b'1,2,3\n'*2000]:assert m.download(Session(data),'CURRENT')==data
try:m.download(Session(b'x'*1024,True),'CURRENT');raise AssertionError('rotation not detected')
except OSError:pass
print('PASS battery Wi-Fi export: empty/short/multi-chunk files, exact bytes, rotation rejection')
