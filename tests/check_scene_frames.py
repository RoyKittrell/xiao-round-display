"""Actual Python sender packets replayed by the C++ receiver under sanitizers."""
from pathlib import Path
import sys,tempfile,subprocess,unittest,types
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'companion'))
from scene_plugins.frames import Sender
from PIL import Image
class Frames(unittest.TestCase):
 def test_sender_receiver_and_dirty_frames(self):
  class Port:
   def __init__(self):self.wire=bytearray();self.ack=b''
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def flush(self):pass
   def write(self,data):
    self.wire.extend(data);f=data[1:].split(b'|');body=b'ACK H '+f[1]+b' '+f[2]
    if f[1]==b'P':body+=b' '+f[3]+b' '+f[4]
    self.ack=body+b'\n'
   def readline(self):result=self.ack;self.ack=b'';return result
  port=Port();sender=Sender();im=Image.new('RGB',(240,240),(10,20,30))
  with patch('display_transport.open_port',return_value=port):
   sender.send(im,'first','mock');full=len(port.wire)
   im.putpixel((239,239),(255,0,0));sender.send(im,'first','mock');dirty=len(port.wire)-full;self.assertLess(dirty,500)
   before=len(port.wire);sender.send(im,'first','mock');self.assertLess(len(port.wire)-before,80)
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);wire=tmp/'wire';wire.write_bytes(port.wire);expected=tmp/'raw';expected.write_bytes(sender.previous)
   exe=tmp/'test';subprocess.run(['clang++','-std=c++17','-O1','-fsanitize=address,undefined',str(ROOT/'tests/check_host_frames.cpp'),'-o',str(exe)],check=True)
   subprocess.run([str(exe),str(wire),str(expected)],check=True)
if __name__=='__main__':unittest.main()
