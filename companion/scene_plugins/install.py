"""Seed missing definitions; migrate only the unchanged shipped Mac example."""
from pathlib import Path
import json,shutil,time

def seed(examples,data):
    examples=Path(examples);data=Path(data);target=data/'scenes';target.mkdir(parents=True,exist_ok=True);migrated=[]
    for source in sorted(examples.iterdir()):
        if not source.is_dir() or source.is_symlink():continue
        destination=target/source.name
        if not destination.exists():
            shutil.copytree(source,destination,ignore=shutil.ignore_patterns('__pycache__','*.pyc'));continue
        if source.name!='soft_orbits' or destination.is_symlink():continue
        try:
            old=json.loads((destination/'scene.json').read_text());new=json.loads((source/'scene.json').read_text())
            expected={k:v for k,v in new.items() if k not in ('renderer','program')}
            # v2.19 shipped exactly these fields and this renderer. Any owner
            # edits/assets leave the folder untouched in explicit Mac mode.
            same=(old==expected or old=={**expected,'renderer':'mac'}) and (destination/'scene.py').read_bytes()==(source/'scene.py').read_bytes()
            extra={p.name for p in destination.iterdir()}-{'scene.json','scene.py','__pycache__'}
            if same and not extra:
                backup=data/'scene-migrations'/str(time.time_ns())/'soft_orbits';backup.mkdir(parents=True,exist_ok=True)
                shutil.copy2(destination/'scene.json',backup/'scene.json');shutil.copy2(destination/'scene.py',backup/'scene.py')
                temporary=destination/'scene.json.pending';temporary.write_bytes((source/'scene.json').read_bytes());temporary.replace(destination/'scene.json');migrated.append(source.name)
        except (OSError,ValueError,TypeError):continue
    return migrated
