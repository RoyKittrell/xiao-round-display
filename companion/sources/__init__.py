"""One allowlisted registry for the display's independent data sources.

Future scenes add an adapter here plus their bounded firmware packet handler.
No external configuration can execute/import arbitrary modules.
"""
from .codex import create as codex
from .bambu import create as bambu
from .sun import create as sun
from .weather import create as weather
FACTORIES={'codex':codex,'bambu':bambu,'sun':sun,'weather':weather}
def build(root,device_root=None):
 from runtime_config import load
 import json
 from pathlib import Path
 enabled=load(root)['enabled_sources']
 if device_root is not None:
  policy=Path(device_root)/'source-policy.json'
  if policy.exists():
   value=json.loads(policy.read_text())
   if not isinstance(value,dict):raise ValueError('Invalid device source policy')
   names=value.get('enabled_sources')
   if (not isinstance(names,list) or any(type(n) is not str or n not in FACTORIES for n in names)
       or len(names)!=len(set(names))):raise ValueError('Invalid device source policy')
   # A device may narrow the owner's explicit source opt-ins, never add one.
   enabled=[name for name in enabled if name in names]
 return [FACTORIES[name](root) for name in enabled]
