"""Time-bounded renderer process; owner-authored code still has user privileges."""
import json,sys
from pathlib import Path
from catalog import Catalog
if __name__=='__main__':
 value=json.loads(Path(sys.argv[1]).read_text());catalog=Catalog(value['root']);catalog.scan()
 catalog.render(value['id'],value['options'],value['context']).save(sys.argv[2],format='PNG')
