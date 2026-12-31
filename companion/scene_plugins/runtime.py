from pathlib import Path
import json,time,hashlib,subprocess,sys,tempfile,os
from .catalog import Catalog
from .frames import Sender

def publish_catalog(root):
 from device_registry import atomic
 root=Path(root);value=Catalog(root/'scenes').scan();path=root/'scene-plugin-catalog.json'
 try:old=json.loads(path.read_text())
 except (OSError,ValueError):old=None
 value['revision']=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
 if old!=value:atomic(path,value)

def create(root,target):
 from helper_runtime import Source
 root=Path(root);target=Path(target);catalog=Catalog(root/'scenes');sender=Sender();began=time.monotonic();last_token=None
 def fetch():
  nonlocal began,last_token
  path=target/'scene-plugin-settings.json'
  try:value=json.loads(path.read_text())
  except FileNotFoundError:return None
  if value.get('device_id')!=bytes.fromhex(target.name).decode():raise ValueError('Plug-in selection belongs to another device')
  identifier=value.get('active');token=value.get('token')
  if not identifier:return None
  if token!=last_token:began=time.monotonic();last_token=token
  catalog.scan()
  if identifier not in catalog.scenes:
   from device_registry import atomic
   value['active']=None;atomic(path,value);raise ValueError('Selected scene folder was removed or is invalid')
  if catalog.scenes[identifier]['renderer']!='mac':return None
  with tempfile.TemporaryDirectory(prefix='xiao-scene-') as tmp:
   request=Path(tmp)/'request.json';output=Path(tmp)/'frame.png'
   request.write_text(json.dumps({'root':str(root/'scenes'),'id':identifier,'options':value.get('options',{}).get(identifier,{}),'context':{'elapsed':time.monotonic()-began,'unix_time':time.time()}}))
   subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('worker.py')),str(request),str(output)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=2,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
   from PIL import Image
   with Image.open(output) as result:image=result.convert('RGB').copy()
  return image,token
 def transfer(image,token,device,on_progress=None):
  def progress(port):
   value=json.loads((target/'scene-plugin-settings.json').read_text())
   if not value.get('active') or value.get('token')!=token:raise OSError('Folder scene selection changed')
   if on_progress:on_progress(port)
  current=json.loads((target/'scene-plugin-settings.json').read_text())
  if not current.get('active') or current.get('token')!=token:return
  try:sender.send(image,token,device,progress)
  except Exception as error:
   sender.previous=None
   if 'host scene inactive' in str(error):
    from device_registry import atomic
    path=target/'scene-plugin-settings.json';value=json.loads(path.read_text());value['active']=None;atomic(path,value)
   raise
 return Source('scene_plugins','Folder scenes',fetch,1,transfer=transfer)
