from pathlib import Path
import hashlib,importlib.util,json,re,time
class SceneError(ValueError):pass
TYPES={'bool','choice','range'}
def manifest(folder):
 folder=Path(folder);p=folder/'scene.json'
 if p.resolve().parent!=folder.resolve():raise SceneError('Manifest must be local to scene folder')
 if p.stat().st_size>16384:raise SceneError('Manifest exceeds 16KB')
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise SceneError('Manifest must be an object')
 identifier=v.get('id','');name=v.get('name','')
 if not isinstance(v,dict) or type(v.get('version')) is not int or v['version']!=1 or not re.fullmatch('[a-z][a-z0-9_]{0,47}',identifier):raise SceneError('Invalid scene version or ID')
 if not isinstance(name,str) or not 1<=len(name)<=48 or any(ord(c)<32 for c in name):raise SceneError('Invalid scene name')
 entry=folder/'scene.py'
 if not entry.is_file() or entry.resolve().parent!=folder.resolve() or entry.stat().st_size>262144:raise SceneError('Scene needs a local scene.py below 256KB')
 options=v.get('options',[])
 if not isinstance(options,list) or len(options)>12:raise SceneError('At most 12 options are supported')
 keys=set()
 for o in options:
  if not isinstance(o,dict) or not re.fullmatch('[a-z][a-z0-9_]{0,31}',o.get('id','')) or o['id'] in keys:raise SceneError('Invalid/duplicate option ID')
  keys.add(o['id'])
  if o.get('type') not in TYPES or not isinstance(o.get('label'),str) or not 1<=len(o['label'])<=48:raise SceneError('Invalid option type or label')
  default=o.get('default')
  if o['type']=='bool' and type(default) is not bool:raise SceneError('Boolean default required')
  if o['type']=='choice':
   choices=o.get('choices');
   if not isinstance(choices,list) or not 1<=len(choices)<=12 or any(not isinstance(c,str) or not 1<=len(c)<=40 for c in choices) or len(set(choices))!=len(choices) or default not in choices:raise SceneError('Invalid choices/default')
  if o['type']=='range':
   vals=[o.get(k) for k in ('min','max','step','default')]
   if any(type(x) is not int for x in vals) or not -10000<=vals[0]<vals[1]<=10000 or vals[2]<=0 or (vals[1]-vals[0])//vals[2]>100 or not vals[0]<=default<=vals[1] or (default-vals[0])%vals[2]:raise SceneError('Invalid range/default')
 return {'id':identifier,'name':name,'options':options,'folder':str(folder.resolve()),'entry':str(entry.resolve())}
class Catalog:
 def __init__(self,root):self.root=Path(root);self.scenes={};self.errors={};self.signature=None
 def scan(self):
  found={};errors={}
  if self.root.exists() and not self.root.is_dir():errors['scenes']='Scenes path must be a directory'
  if self.root.is_dir():
   for folder in sorted(self.root.iterdir())[:128]:
    if not folder.is_dir() or folder.is_symlink() or not (folder/'scene.json').is_file():continue
    try:
     item=manifest(folder)
     if item['id'] in found:raise SceneError('Duplicate scene ID')
     found[item['id']]=item
    except (OSError,ValueError,TypeError,AttributeError) as e:errors[folder.name]=str(e)
  self.scenes=found;self.errors=errors
  value={'version':1,'scenes':list(found.values()),'errors':errors};self.signature=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest();return value
 def render(self,identifier,settings,context):
  item=self.scenes.get(identifier)
  if item is None:raise SceneError('Scene is no longer available')
  options={}
  for o in item['options']:
   value=settings.get(o['id'],o['default'])
   if o['type']=='bool':valid=type(value) is bool
   elif o['type']=='choice':valid=value in o['choices'] and isinstance(value,str)
   else:valid=type(value) is int and o['min']<=value<=o['max'] and (value-o['min'])%o['step']==0
   options[o['id']]=value if valid else o['default']
  # Render code is trusted owner-authored local Python, not a security sandbox.
  spec=importlib.util.spec_from_file_location('xiao_scene_'+identifier,item['entry']);module=importlib.util.module_from_spec(spec);exec(compile(Path(item['entry']).read_text(),item['entry'],'exec'),module.__dict__)
  image=module.render({**context,'width':240,'height':240,'options':options})
  from PIL import Image
  if not isinstance(image,Image.Image) or image.size!=(240,240):raise SceneError('render() must return a 240x240 Pillow Image')
  return image.convert('RGB')
