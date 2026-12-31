"""Synchronise a data-only scene library over the worker's existing guarded link."""
from pathlib import Path
import binascii,json,time
from .program import library,key

class DeviceLibrary:
    def __init__(self,shared,target):
        self.shared=Path(shared);self.target=Path(target);self.next_poll=0;self.status_path=self.target/'scene-library-status.json'
        self.value=self.read(self.status_path);self.initial=True
    @staticmethod
    def read(path):
        try:v=json.loads(Path(path).read_text());return v if isinstance(v,dict) else {}
        except (OSError,ValueError):return {}
    def reconnect(self):self.next_poll=0;self.initial=True
    def due(self):return time.monotonic()>=self.next_poll
    def catalog(self):return self.read(self.shared/'scene-plugin-catalog.json')
    def settings(self):
        value=self.read(self.target/'scene-plugin-settings.json')
        if value and value.get('device_id')!=bytes.fromhex(self.target.name).decode():raise ValueError('Scene selection belongs to another display')
        return value
    def mac_active(self):
        settings=self.settings();active=settings.get('active')
        if not active:return False
        item=next((s for s in self.catalog().get('scenes',[]) if s['id']==active),None)
        return item is not None and item.get('renderer','mac')=='mac'
    def owns_selection(self):return bool(self.settings().get('active'))
    @staticmethod
    def exchange(port,body,expected,timeout=3):
        data=body.encode();wire=b'@'+data+b'|'+f'{binascii.crc_hqx(data,0xffff):04x}'.encode()+b'\n';port.write(wire);port.flush();deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            line=port.readline().decode('ascii',errors='replace').strip()
            if line==expected or line.startswith(expected+' '):return line.split()
            if line.startswith('ERR scene library'):raise OSError(line)
        raise TimeoutError('Scene library acknowledgement missing')
    def publish(self,**fields):
        from device_registry import atomic
        self.value.update(fields,updated_at=int(time.time()));atomic(self.status_path,self.value)
    def service(self,port,binding,hardware):
        self.next_poll=time.monotonic()+2
        if not hardware.get('local_scenes'):return
        try:
            binding.check();catalog=self.catalog();settings=self.settings()
            if not catalog.get('version'):return
            data=library(catalog,settings,hardware.get('scene_count',10));crc=binascii.crc32(data)&0xffffffff
            reply=self.exchange(port,'J|Q','ACK J Q');remote=self.remote(reply)
            changed=remote['checksum']!=crc or remote['bytes']!=len(data)
            if changed:
                self.exchange(port,f'J|B|{len(data)}|{crc}','ACK J B')
                for offset in range(0,len(data),64):
                    binding.check();chunk=data[offset:offset+64]
                    self.exchange(port,f'J|P|{offset}|{chunk.hex()}','ACK J P '+str(offset+len(chunk)))
                remote=self.remote(self.exchange(port,'J|E','ACK J E'))
                if remote['checksum']!=crc or remote['bytes']!=len(data):raise ValueError('Scene catalogue commit differs')
            token=settings.get('token');active=settings.get('active');item=next((s for s in catalog['scenes'] if s['id']==active),None)
            active_key=key(active) if active and item and item['renderer']!='mac' else None
            # A delivered selection is never continuously forced back after a
            # touch gesture or carousel advance. New tokens are explicit intent.
            latest=self.settings()
            same_intent=latest.get('token')==token and latest.get('active')==active
            if active_key is not None and same_intent:
                fresh=token!=self.value.get('selection_token')
                if fresh or (changed and remote['active_key']==active_key):
                    binding.check();self.exchange(port,f'J|S|{active_key}','ACK J S '+str(active_key));remote['active_key']=active_key
                elif remote['active_key']!=active_key:
                    from device_registry import atomic
                    latest=self.settings()
                    if latest.get('token')==token and latest.get('active')==active:
                        latest['active']=None;atomic(self.target/'scene-plugin-settings.json',latest)
                self.value['selection_token']=token
            active_id=next((s['id'] for s in catalog['scenes'] if s['renderer']!='mac' and key(s['id'])==remote['active_key']),None)
            self.publish(**remote,active_id=active_id,error=None,persistent=bool(hardware.get('local_scenes_persistent')),catalog_revision=catalog.get('revision'))
            self.initial=False
        except Exception as error:
            self.publish(error=type(error).__name__+': '+str(error));self.next_poll=time.monotonic()+5
    @staticmethod
    def remote(reply):
        if len(reply)!=7:raise ValueError('Invalid scene library acknowledgement')
        checksum,size,count,active=map(int,reply[3:]);
        if not 0<=checksum<=0xffffffff or not 0<=size<=32768 or not 0<=count<=32 or not 0<=active<=0xffffffff:raise ValueError('Invalid scene library status')
        return {'checksum':checksum,'bytes':size,'count':count,'active_key':active}
