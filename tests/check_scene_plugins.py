from pathlib import Path
import sys,tempfile,json,shutil,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'companion'))
from scene_plugins import Catalog
def mac(folder):
 p=folder/'scene.json';value=json.loads(p.read_text());value['renderer']='mac';value.pop('program',None);p.write_text(json.dumps(value))
class Plugins(unittest.TestCase):
 def test_discovery_never_executes_code_and_reload_removal(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);folder=root/'one';shutil.copytree(ROOT/'scenes/soft_orbits',folder);mac(folder)
   entry=folder/'scene.py';entry.write_text("raise RuntimeError('must not execute on discovery')")
   c=Catalog(root);self.assertEqual(len(c.scan()['scenes']),1)
   entry.write_text((ROOT/'scenes/soft_orbits/scene.py').read_text())
   im=c.render('soft_orbits',{}, {'elapsed':1});self.assertEqual(im.size,(240,240))
   shutil.rmtree(folder);self.assertEqual(c.scan()['scenes'],[])
 def test_bad_manifest_is_isolated(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);shutil.copytree(ROOT/'scenes/soft_orbits',root/'good');(root/'bad').mkdir();(root/'bad/scene.json').write_text('{}')
   v=Catalog(root).scan();self.assertEqual(len(v['scenes']),1);self.assertIn('bad',v['errors'])
 def test_options_fallback_and_frame_contract(self):
  with tempfile.TemporaryDirectory() as tmp:
   folder=Path(tmp)/'soft_orbits';shutil.copytree(ROOT/'scenes/soft_orbits',folder);mac(folder);c=Catalog(Path(tmp));c.scan();im=c.render('soft_orbits',{'speed':'bad','palette':'bad'}, {'elapsed':0});self.assertEqual(im.size,(240,240))
 def test_runtime_subprocess_and_removed_folder(self):
  from scene_plugins.runtime import create
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);folder=root/'scenes/soft_orbits';shutil.copytree(ROOT/'scenes/soft_orbits',folder);mac(folder)
   device=root/'devices'/'7573623a616162626363646465656666';device.mkdir(parents=True)
   settings=device/'scene-plugin-settings.json';settings.write_text(json.dumps({'device_id':'usb:aabbccddeeff','active':'soft_orbits','token':'one','options':{}}))
   source=create(root,device);image,token=source.fetch();self.assertEqual(image.size,(240,240));self.assertEqual(token,'one')
   shutil.rmtree(folder)
   with self.assertRaises(ValueError):source.fetch()
   self.assertIsNone(json.loads(settings.read_text())['active'])
 def test_infinite_renderer_is_bounded(self):
  import subprocess
  from scene_plugins.runtime import create
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);folder=root/'scenes/soft_orbits';shutil.copytree(ROOT/'scenes/soft_orbits',folder);mac(folder)
   (folder/'scene.py').write_text('while True: pass')
   device=root/'devices'/'7573623a616162626363646465656666';device.mkdir(parents=True)
   (device/'scene-plugin-settings.json').write_text(json.dumps({'device_id':'usb:aabbccddeeff','active':'soft_orbits','token':'one'}))
   with self.assertRaises(subprocess.TimeoutExpired):create(root,device).fetch()
if __name__=='__main__':unittest.main()
