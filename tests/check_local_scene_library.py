"""Production Python compiler/sync -> production C++ parser/cache/rendering."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import binascii,copy,json,os,shutil,struct,subprocess,sys,tempfile,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'companion'))
from scene_plugins.catalog import Catalog
from scene_plugins.program import compile_program,library,key
from scene_plugins.device import DeviceLibrary
from scene_plugins.runtime import publish_catalog
from scene_plugins.install import seed

class Port:
 def __init__(self,exe):self.child=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1);self.writes=[]
 def write(self,data):self.writes.append(data);self.child.stdin.write(data.decode());self.child.stdin.flush()
 def flush(self):pass
 def readline(self):return self.child.stdout.readline().encode()
 def raw(self,text):self.child.stdin.write(text+'\n');self.child.stdin.flush();return self.child.stdout.readline().strip()
 def close(self):self.child.stdin.close();self.child.wait(timeout=3);self.child.stdout.close();assert self.child.returncode==0
 def command(self,text):
  b=text.encode();return self.raw('@'+text+'|'+f'{binascii.crc_hqx(b,0xffff):04x}')

class LocalScenes(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory(prefix='xiao-local-tests-');cls.exe=Path(cls.tmp.name)/'oracle'
  subprocess.run(['clang++','-std=c++17','-O1','-fsanitize=address,undefined',str(ROOT/'tests/scene_library_oracle.cpp'),'-o',str(cls.exe)],check=True)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def setUp(self):self.port=Port(self.exe)
 def tearDown(self):self.port.close()
 def upload(self,data):
  self.assertEqual(self.port.command(f'J|B|{len(data)}|{binascii.crc32(data)&0xffffffff}'),'ACK J B')
  for offset in range(0,len(data),64):self.assertEqual(self.port.command(f'J|P|{offset}|{data[offset:offset+64].hex()}'),'ACK J P '+str(min(offset+64,len(data))))
  return self.port.command('J|E')
 def test_compile_transfer_motion_cache_and_navigation(self):
  catalog=Catalog(ROOT/'scenes').scan();self.assertFalse(catalog['errors']);settings={'included':{'soft_orbits':True}}
  data=library(catalog,settings,10);self.assertTrue(self.upload(data).startswith('ACK J E '));k=key('soft_orbits')
  self.assertEqual(self.port.command(f'J|S|{k}'),'ACK J S '+str(k))
  self.assertNotEqual(self.port.raw('!render 0'),self.port.raw('!render 1000'))
  reboot=self.port.raw('!reboot').split();self.assertGreaterEqual(int(reboot[1]),64);self.assertEqual(int(reboot[2]),11)
  self.assertEqual(self.port.command('J|Q').split()[-1],str(k))
  self.assertTrue(self.port.raw('!next').startswith('NEXT '))
  # Complete edit of the selected scene takes effect without firmware.
  edited=copy.deepcopy(catalog);item=next(s for s in edited['scenes'] if s['id']=='soft_orbits');item['program']['background']=0
  before=self.port.raw('!render 0');self.upload(library(edited,settings,10));self.port.command(f'J|S|{k}');self.assertNotEqual(before,self.port.raw('!render 0'))
 def test_all_drawing_commands_and_atomic_invalid_programs(self):
  item={'options':[],'program':{'background':'#010203','commands':[
   {'type':'circle','x':120,'y':120,'radius':20,'color':'#ffffff','fill':False},
   {'type':'line','x1':0,'y1':0,'x2':239,'y2':239,'color':65535},
   {'type':'rect','x':80,'y':80,'width':30,'height':20,'color':1},
   {'type':'text','x':70,'y':100,'text':'TEST','color':65535},
   {'type':'clock_text','x':60,'y':120,'color':65535},
   {'type':'orbit','rx':80,'ry':40,'period_ms':1000,'color':65535}
  ]}}
  code=compile_program(item);entry={**item,'id':'test','name':'Test','renderer':'local'};cat={'scenes':[entry]};data=library(cat,{},10);self.assertTrue(self.upload(data).startswith('ACK J E'))
  old=self.port.command('J|Q');bad=bytearray(data);bad[-1]=255;self.assertEqual(self.upload(bytes(bad)),'ERR scene library');self.assertEqual(self.port.command('J|Q'),old)
  bad=copy.deepcopy(item);bad['program']['commands'][0]['radius']=1000
  with self.assertRaises(ValueError):compile_program(bad)
  with self.assertRaises(ValueError):compile_program({'options':[],'program':{'commands':[{'type':'execute','code':'bad'}]}})
 def test_incomplete_corrupt_out_of_order_duplicate_and_timeout(self):
  good=library(Catalog(ROOT/'scenes').scan(),{},10);self.upload(good);old=self.port.command('J|Q')
  self.assertEqual(self.port.command(f'J|B|{len(good)}|{binascii.crc32(good)&0xffffffff}'),'ACK J B')
  self.assertEqual(self.port.command('J|E'),'ERR scene library')
  self.assertEqual(self.port.command('J|P|99|00'),'ERR scene library')
  chunk=good[:64].hex();self.assertEqual(self.port.command('J|P|0|'+chunk),'ACK J P 64');self.assertEqual(self.port.command('J|P|0|'+chunk),'ACK J P 64')
  self.assertEqual(self.port.command('J|P|0|'+('00'*64)),'ERR scene library')
  self.port.raw('!time 6000');self.assertEqual(self.port.command('J|P|64|00'),'ERR scene library')
  self.assertEqual(self.port.command('J|Q'),old)
  self.assertEqual(self.port.raw('@J|Q|0000'),'ERR scene library')
  self.assertEqual(self.port.command('J|B|40000|0'),'ERR scene library')
 def test_real_helper_sync_hot_add_reconnect_and_touch_exit(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);shutil.copytree(ROOT/'scenes',root/'scenes');device=root/'devices'/'7573623a616162626363646465656666';device.mkdir(parents=True)
   settings=device/'scene-plugin-settings.json';settings.write_text(json.dumps({'device_id':'usb:aabbccddeeff','active':'soft_orbits','token':'one'}));publish_catalog(root)
   sync=DeviceLibrary(root,device);binding=SimpleNamespace(check=lambda:None);hardware={'local_scenes':True,'scene_count':10,'local_scenes_persistent':True}
   sync.service(self.port,binding,hardware);self.assertIsNone(sync.value['error']);self.assertEqual(sync.value['active_id'],'soft_orbits')
   sends=len(self.port.writes);sync.service(self.port,binding,hardware);self.assertEqual(len(self.port.writes)-sends,1) # query only, no per-frame data
   sync=DeviceLibrary(root,device);sync.service(self.port,binding,hardware);self.assertEqual(sync.value['active_id'],'soft_orbits')
   folder=root/'scenes/another';shutil.copytree(ROOT/'scenes/soft_orbits',folder);p=folder/'scene.json';v=json.loads(p.read_text());v.update(id='another',name='Another');p.write_text(json.dumps(v));publish_catalog(root)
   sync.service(self.port,binding,hardware);self.assertEqual(sync.value['count'],12);self.assertEqual(sync.value['active_id'],'soft_orbits')
   native=next(s for s in Catalog(root/'scenes').scan()['scenes'] if s['renderer']=='native');self.port.command('J|S|'+str(key(native['id'])));sync.service(self.port,binding,hardware)
   self.assertIsNone(json.loads(settings.read_text())['active']);self.assertIsNone(sync.value['error'])
 def test_new_selection_during_upload_cannot_restore_old_scene(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);shutil.copytree(ROOT/'scenes',root/'scenes');device=root/'devices'/'7573623a616162626363646465656666';device.mkdir(parents=True);settings=device/'scene-plugin-settings.json'
   settings.write_text(json.dumps({'device_id':'usb:aabbccddeeff','active':'soft_orbits','token':'old'}));publish_catalog(root)
   original=self.port.write
   def write(data):
    original(data)
    if data.startswith(b'@J|E|'):settings.write_text(json.dumps({'device_id':'usb:aabbccddeeff','active':None,'token':'new'}))
   with patch.object(self.port,'write',side_effect=write):
    sync=DeviceLibrary(root,device);sync.service(self.port,SimpleNamespace(check=lambda:None),{'local_scenes':True,'scene_count':10})
   self.assertIsNone(sync.value['error']);self.assertFalse(any(b'@J|S|' in p for p in self.port.writes));self.assertEqual(json.loads(settings.read_text())['token'],'new')
 def test_source_identity_and_renderer_limits(self):
  cat=Catalog(ROOT/'scenes').scan();self.assertEqual(sum(s['renderer']=='native' for s in cat['scenes']),10)
  wrong=copy.deepcopy(cat);wrong['scenes'].append(wrong['scenes'][0])
  with self.assertRaises(ValueError):library(wrong,{},10)
  too_many={'scenes':[{**next(s for s in cat['scenes'] if s['renderer']=='local'),'id':'scene_'+str(i)} for i in range(33)]}
  with self.assertRaises(ValueError):library(too_many,{},10)
  with tempfile.TemporaryDirectory() as tmp:
   target=Path(tmp)/'7573623a616162626363646465656666';target.mkdir();(target/'scene-plugin-settings.json').write_text(json.dumps({'device_id':'usb:001122334455','active':'soft_orbits'}))
   with self.assertRaises(ValueError):DeviceLibrary(Path(tmp),target).settings()
 def test_installer_preserves_custom_files_and_migrates_stock_example(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);folder=root/'scenes/soft_orbits';shutil.copytree(ROOT/'scenes/soft_orbits',folder)
   current=json.loads((folder/'scene.json').read_text());old={k:v for k,v in current.items() if k not in ('renderer','program')};(folder/'scene.json').write_text(json.dumps(old))
   self.assertEqual(seed(ROOT/'scenes',root),['soft_orbits']);self.assertEqual(json.loads((folder/'scene.json').read_text())['renderer'],'local');self.assertTrue(list((root/'scene-migrations').rglob('scene.json')))
   (folder/'scene.json').write_text(json.dumps(old));(folder/'scene.py').write_text('custom code')
   self.assertEqual(seed(ROOT/'scenes',root),[]);self.assertEqual((folder/'scene.py').read_text(),'custom code');self.assertNotIn('renderer',json.loads((folder/'scene.json').read_text()))
if __name__=='__main__':unittest.main()
