"""Safe folder discovery. Python renderers execute only in explicit Mac mode."""
from pathlib import Path
import hashlib,json,re,types
from .program import compile_program,values
class SceneError(ValueError):pass

def manifest(folder):
    folder=Path(folder);p=folder/'scene.json'
    if p.resolve().parent!=folder.resolve() or p.stat().st_size>16384:raise SceneError('Manifest must be local and below 16KB')
    v=json.loads(p.read_text())
    if not isinstance(v,dict) or type(v.get('version')) is not int or v['version']!=1:raise SceneError('Unsupported scene version')
    identifier=v.get('id');name=v.get('name')
    if not isinstance(identifier,str) or not re.fullmatch('[a-z][a-z0-9_]{0,47}',identifier):raise SceneError('Invalid scene ID')
    if not isinstance(name,str) or not 1<=len(name)<=48 or any(ord(c)<32 for c in name):raise SceneError('Invalid scene name')
    renderer=v.get('renderer','mac')
    if renderer not in ('native','local','mac'):raise SceneError('Unsupported renderer')
    native=v.get('native_id')
    if renderer=='native' and (type(native) is not int or not 2<=native<=12):raise SceneError('Invalid native engine ID')
    options=v.get('options',[])
    if not isinstance(options,list) or len(options)>12:raise SceneError('At most 12 options are supported')
    keys=set()
    for o in options:
        if not isinstance(o,dict) or not isinstance(o.get('id'),str) or not re.fullmatch('[a-z][a-z0-9_]{0,31}',o['id']) or o['id'] in keys:raise SceneError('Invalid/duplicate option ID')
        keys.add(o['id']);kind=o.get('type');default=o.get('default')
        if kind not in ('bool','choice','range') or not isinstance(o.get('label'),str) or not 1<=len(o['label'])<=48 or any(ord(c)<32 for c in o['label']):raise SceneError('Invalid option type/label')
        if kind=='bool' and type(default) is not bool:raise SceneError('Boolean default required')
        if kind=='choice':
            choices=o.get('choices')
            if not isinstance(choices,list) or not 1<=len(choices)<=12 or any(not isinstance(c,str) or not 1<=len(c)<=40 or any(ord(ch)<32 for ch in c) for c in choices) or len(set(choices))!=len(choices) or default not in choices:raise SceneError('Invalid choices/default')
        if kind=='range':
            a=[o.get(k) for k in ('min','max','step','default')]
            if any(type(n) is not int for n in a) or not -3600000<=a[0]<a[1]<=3600000 or a[2]<=0 or (a[1]-a[0])//a[2]>100 or not a[0]<=default<=a[1] or (default-a[0])%a[2]:raise SceneError('Invalid range/default')
    entry=folder/'scene.py'
    if renderer=='mac' and (not entry.is_file() or entry.resolve().parent!=folder.resolve() or entry.stat().st_size>262144):raise SceneError('Mac scene needs a local scene.py below 256KB')
    item={'id':identifier,'name':name,'renderer':renderer,'native_id':native,'options':options,'folder':str(folder.resolve()),'entry':str(entry.resolve())}
    if renderer=='local':
        item['program']=v.get('program');compile_program(item)
    return item

class Catalog:
    def __init__(self,root):self.root=Path(root);self.scenes={};self.errors={};self.signature=None
    def scan(self):
        found={};errors={};native=set()
        if self.root.exists() and not self.root.is_dir():errors['scenes']='Scenes path must be a directory'
        if self.root.is_dir():
            for folder in sorted(self.root.iterdir())[:128]:
                if not folder.is_dir() or folder.is_symlink() or not (folder/'scene.json').is_file():continue
                try:
                    item=manifest(folder)
                    if item['id'] in found:raise SceneError('Duplicate scene ID')
                    if item['renderer']=='native':
                        if item['native_id'] in native:raise SceneError('Duplicate native engine ID')
                        native.add(item['native_id'])
                    found[item['id']]=item
                except (OSError,ValueError,TypeError,AttributeError,KeyError) as e:errors[folder.name]=str(e)
        self.scenes=found;self.errors=errors
        value={'version':1,'scenes':list(found.values()),'errors':errors};self.signature=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest();return value
    def render(self,identifier,settings,context):
        item=self.scenes.get(identifier)
        if item is None:raise SceneError('Scene is no longer available')
        if item['renderer']!='mac':raise SceneError('This scene renders on the display')
        module=types.ModuleType('xiao_scene_'+identifier);module.__file__=item['entry']
        exec(compile(Path(item['entry']).read_text(),item['entry'],'exec'),module.__dict__)
        image=module.render({**context,'width':240,'height':240,'options':values(item,settings)})
        from PIL import Image
        if not isinstance(image,Image.Image) or image.size!=(240,240):raise SceneError('render() must return a 240x240 Pillow Image')
        return image.convert('RGB')
