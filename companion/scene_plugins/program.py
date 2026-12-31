"""A bounded drawing language compiled to MCU data, never executable code."""
import binascii,math,struct
MAX_PROGRAM=1024
MAX_COMMANDS=24

def integer(value,lo,hi):
    if type(value) is not int or not lo<=value<=hi:raise ValueError(f'Expected integer in {lo}..{hi}')
    return value

def color(value):
    if isinstance(value,str) and len(value)==7 and value.startswith('#'):
        try:n=int(value[1:],16)
        except ValueError:raise ValueError('Invalid RGB colour') from None
        return ((n>>19)<<11)|(((n>>10)&63)<<5)|((n>>3)&31)
    return integer(value,0,65535)

def resolved(value,options):
    if isinstance(value,dict):
        if set(value)-{'option','map'} or not isinstance(value.get('option'),str):raise ValueError('Invalid option binding')
        result=options[value['option']]
        if 'map' in value:
            mapping=value['map']
            if not isinstance(mapping,dict) or str(result) not in mapping:raise ValueError('Option mapping is incomplete')
            result=mapping[str(result)]
        return result
    return value

def values(item,settings):
    if not isinstance(settings,dict):settings={}
    result={}
    for option in item['options']:
        value=settings.get(option['id'],option['default'])
        kind=option['type']
        valid=(type(value) is bool) if kind=='bool' else (isinstance(value,str) and value in option['choices']) if kind=='choice' else (type(value) is int and option['min']<=value<=option['max'] and (value-option['min'])%option['step']==0)
        result[option['id']]=value if valid else option['default']
    return result

def compile_program(item,settings=None):
    options=values(item,settings or {});program=item.get('program')
    if not isinstance(program,dict) or set(program)-{'background','commands'}:raise ValueError('Expected background and commands')
    commands=program.get('commands')
    if not isinstance(commands,list) or not 1<=len(commands)<=MAX_COMMANDS:raise ValueError('Use 1..24 drawing commands')
    read=lambda v:resolved(v,options)
    coord=lambda v:integer(read(v),-240,480)
    col=lambda v:color(read(v))
    boolean=lambda v:integer(int(v) if type(v) is bool else v,0,1)
    out=bytearray(struct.pack('<BHB',1,col(program.get('background',0)),len(commands)))
    for command in commands:
        if not isinstance(command,dict):raise ValueError('Invalid drawing command')
        kind=command.get('type');c=command
        if kind=='circle':
            out.extend(struct.pack('<BhhBHB',1,coord(c['x']),coord(c['y']),integer(read(c['radius']),0,120),col(c['color']),boolean(read(c.get('fill',True)))))
        elif kind=='line':
            out.extend(struct.pack('<BhhhhH',2,coord(c['x1']),coord(c['y1']),coord(c['x2']),coord(c['y2']),col(c['color'])))
        elif kind=='rect':
            out.extend(struct.pack('<BhhBBHB',3,coord(c['x']),coord(c['y']),integer(read(c['width']),1,240),integer(read(c['height']),1,240),col(c['color']),boolean(read(c.get('fill',True)))))
        elif kind=='text':
            text=read(c['text'])
            if not isinstance(text,str) or len(text)>32 or any(not 32<=ord(ch)<=126 for ch in text):raise ValueError('Text uses up to 32 printable ASCII characters')
            data=text.encode('ascii');out.extend(struct.pack('<BhhHBB',4,coord(c['x']),coord(c['y']),col(c['color']),integer(read(c.get('size',1)),1,4),len(data))+data)
        elif kind=='orbit':
            out.extend(struct.pack('<BhhBBBH IHHB',5,coord(c.get('x',120)),coord(c.get('y',120)),integer(read(c['rx']),1,110),integer(read(c.get('ry',c['rx'])),1,110),integer(read(c.get('radius',3)),1,16),col(c['color']),integer(read(c['period_ms']),500,3600000),integer(read(c.get('phase',0)),0,359),col(c.get('trail_color',0x2187)),boolean(read(c.get('trail',True)))))
        elif kind=='clock_text':
            out.extend(struct.pack('<BhhHBB',6,coord(c['x']),coord(c['y']),col(c['color']),integer(read(c.get('size',2)),1,4),integer(read(c.get('format',0)),0,1)))
        else:raise ValueError('Unsupported drawing command: '+str(kind))
    if len(out)>MAX_PROGRAM:raise ValueError('Drawing program exceeds 1024 bytes')
    return bytes(out)

def key(identifier):
    value=binascii.crc32(identifier.encode())&0xffffffff
    if not value:raise ValueError('Reserved scene ID hash')
    return value

def library(catalog,settings,scene_count):
    """Stable keys + native IDs preserve old masks; only data programs cross USB."""
    entries=[];keys=set();native_ids=set();options=settings.get('options',{});included=settings.get('included',{})
    if not isinstance(options,dict) or not isinstance(included,dict):raise ValueError('Invalid folder settings')
    for item in sorted(catalog['scenes'],key=lambda s:(0,s.get('native_id',0)) if s['renderer']=='native' else (1,s['id'])):
        kind=item['renderer']
        if kind=='mac':continue
        native=item.get('native_id',0) or 0
        if native and native>=2+scene_count:continue
        k=key(item['id'])
        if k in keys:raise ValueError('Scene ID hash collision')
        keys.add(k)
        if native in native_ids:raise ValueError('Duplicate native renderer ID')
        if native:native_ids.add(native)
        label=item['name'].encode('utf-8')
        if len(label)>96:raise ValueError('Scene name exceeds 96 UTF-8 bytes')
        code=compile_program(item,options.get(item['id'],{})) if kind=='local' else b''
        enabled=True if native else included.get(item['id'],False)
        if type(enabled) is not bool:raise ValueError('Invalid scene inclusion')
        entries.append(struct.pack('<IBBBH',k,native,int(enabled),len(label),len(code))+label+code)
    if len(entries)>32:raise ValueError('The display cache holds at most 32 local/native scenes')
    data=b'XSC1'+bytes([len(entries)])+b''.join(entries)
    if len(data)>32768:raise ValueError('Scene catalogue exceeds 32KB')
    return data
