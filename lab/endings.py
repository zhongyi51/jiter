"""For explicit line-ending controls only. Originals are measured independently."""
from pathlib import Path
import json
for n in ['twitter','electron','go','citm_catalog']:
    p=Path('data',n+'.json')
    b=p.read_bytes().replace(b'\r\n',b'\n')
    c=b.replace(b'\n',b'\r\n')
    assert b != c and json.loads(c)==json.loads(p.read_bytes())
    p.with_name(n+'crlf.json').write_bytes(c)
