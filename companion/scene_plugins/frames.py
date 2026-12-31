"""Bounded, acknowledged RGB565 patches; unchanged patches are omitted."""
import binascii,time
class Sender:
 def __init__(self):self.previous=None;self.selection=None;self.counter=0
 def send(self,image,selection,device,on_progress=None):
  from display_transport import open_port
  raw=image.convert('RGB').tobytes();pixels=bytearray()
  for i in range(0,len(raw),3):
   word=((raw[i]>>3)<<11)|((raw[i+1]>>2)<<5)|(raw[i+2]>>3);pixels.extend(word.to_bytes(2,'big'))
  self.counter=(self.counter+1)&0x7fffffff;frame=self.counter
  with open_port(device,115200,timeout=.2,write_timeout=3) as port:
   def request(body,ack):
    wire=b'@'+body+b'|'+f'{binascii.crc_hqx(body,0xffff):04x}'.encode()+b'\n';port.write(wire);port.flush()
    deadline=time.monotonic()+3
    while time.monotonic()<deadline:
     line=port.readline().decode(errors='replace').strip()
     if line==ack:return
     if line.startswith('ERR '):raise OSError(line)
    raise TimeoutError('Folder scene frame acknowledgement missing')
   if selection!=self.selection:
    request(f'H|S|{frame}'.encode(),f'ACK H S {frame}');self.previous=None
   changed=[]
   for row in range(240):
    for col in range(0,240,32):
     start=(row*240+col)*2;data=pixels[start:start+min(32,240-col)*2]
     if self.previous is None or self.previous[start:start+len(data)]!=data:changed.append((row,col,data))
   request(f'H|B|{frame}|{len(changed)}'.encode(),f'ACK H B {frame}')
   for i,(row,col,data) in enumerate(changed):
    request(f'H|P|{frame}|{row}|{col}|'.encode()+data.hex().encode(),f'ACK H P {frame} {row} {col}')
    if on_progress and i%16==15:on_progress(port)
   request(f'H|E|{frame}'.encode(),f'ACK H E {frame}')
  self.previous=pixels;self.selection=selection
