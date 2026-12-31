"""Folder playback preempts bulk imagery without discarding the Sun cache."""
import sys,tempfile,json,unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import nullcontext
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'companion'))
import display_bridge as bridge
from helper_runtime import Source,Registry
class Scheduling(unittest.TestCase):
 def test_folder_priority_and_sun_resume(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);settings=root/'scene-plugin-settings.json';settings.write_text(json.dumps({'active':'sample'}));calls=[]
   sources=[Source('sun','Sun',lambda:None,1,transfer=lambda *a,**kw:calls.append('sun')),Source('scene_plugins','Scenes',lambda:None,1,transfer=lambda *a,**kw:calls.append('scene'))]
   registry=Registry(sources)
   for state in registry.states:state.publish(('frame','meta'))
   with patch.object(bridge,'state_root',return_value=root),patch.object(bridge,'usb_lock',side_effect=lambda:nullcontext()):
    d=bridge.Dispatcher(registry,'mock');d.hardware.value={'role':'desktop','host_scenes':True}
    with patch.object(d.scene_library,'mac_active',side_effect=lambda:bool(json.loads(settings.read_text()).get('active'))):d.images()
    self.assertEqual(calls,['scene']);self.assertEqual(registry.states[0].last_sent_version,-1)
    settings.write_text('{}');d.images();self.assertEqual(calls,['scene','sun'])
 def test_inflight_sun_yields_and_remains_retryable(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);settings=root/'scene-plugin-settings.json';settings.write_text('{}')
   def transfer(*args,on_progress):settings.write_text(json.dumps({'active':'sample'}));on_progress(None)
   registry=Registry([Source('sun','Sun',lambda:None,1,transfer=transfer)]);registry.states[0].publish(('frame','meta'))
   with patch.object(bridge,'state_root',return_value=root),patch.object(bridge,'usb_lock',side_effect=lambda:nullcontext()):
    d=bridge.Dispatcher(registry,'mock');d.hardware.value={'role':'desktop','host_scenes':True}
    with patch.object(d.scene_library,'mac_active',side_effect=lambda:bool(json.loads(settings.read_text()).get('active'))):d.images()
   self.assertEqual(registry.states[0].last_sent_version,-1);self.assertIsNone(registry.states[0].usb_error)
if __name__=='__main__':unittest.main()
