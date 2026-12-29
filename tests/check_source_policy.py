"""Per-device restrictions cannot enable accounts or sources on another board."""
from pathlib import Path
from unittest.mock import Mock,patch
import json,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'companion'))
import sources,runtime_config
class SourcePolicy(unittest.TestCase):
 def test_blank_install_stays_blank_even_with_device_allowlist(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);device=root/'device';device.mkdir()
   (device/'source-policy.json').write_text(json.dumps({'enabled_sources':['codex','bambu','sun','weather']}))
   factories={name:Mock() for name in sources.FACTORIES}
   with patch.object(sources,'FACTORIES',factories):self.assertEqual(sources.build(root,device),[])
   for factory in factories.values():factory.assert_not_called()
 def test_policy_restricts_only_one_devices_explicit_optins(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);gift=root/'gift';own=root/'own';gift.mkdir();own.mkdir()
   runtime_config.save({'enabled_sources':['codex','bambu','sun','weather']},root)
   (gift/'source-policy.json').write_text(json.dumps({'enabled_sources':['sun']}))
   factories={name:Mock(return_value=name) for name in sources.FACTORIES}
   with patch.object(sources,'FACTORIES',factories):
    self.assertEqual(sources.build(root,gift),['sun'])
    for name in ('codex','bambu','weather'):factories[name].assert_not_called()
    self.assertEqual(sources.build(root,own),['codex','bambu','sun','weather'])
 def test_unconfigured_source_cannot_be_added_by_device_policy(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);device=root/'device';device.mkdir();runtime_config.save({'enabled_sources':['sun']},root)
   (device/'source-policy.json').write_text(json.dumps({'enabled_sources':['codex','sun']}))
   factories={name:Mock(return_value=name) for name in sources.FACTORIES}
   with patch.object(sources,'FACTORIES',factories):self.assertEqual(sources.build(root,device),['sun'])
   factories['codex'].assert_not_called()
 def test_invalid_policy_fails_before_constructing_adapters(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);runtime_config.save({'enabled_sources':['sun']},root);policy=root/'source-policy.json'
   factories={name:Mock() for name in sources.FACTORIES}
   with patch.object(sources,'FACTORIES',factories):
    for value in ([],{}, {'enabled_sources':['unknown']},{'enabled_sources':['sun','sun']},{'enabled_sources':[1]}):
     policy.write_text(json.dumps(value))
     with self.assertRaises(ValueError):sources.build(root,root)
    policy.write_text('not json')
    with self.assertRaises(ValueError):sources.build(root,root)
   for factory in factories.values():factory.assert_not_called()
if __name__=='__main__':unittest.main()
