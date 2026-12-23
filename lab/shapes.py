"""Generate a separate consumer from the unchanged visitor/projection client."""
from pathlib import Path
import shutil
d = Path('shapes')
(d/'src').mkdir(parents=True, exist_ok=True)
for filename in ['Cargo.toml','Cargo.lock']:
    shutil.copy('lab/'+filename,d/filename)
shutil.copy('lab/shapes.rs', d/'src/shapes.rs')
s = Path('lab/src/main.rs').read_text()
k = '                "jW" => {'
assert s.count(k) == 1
(d/'src/main.rs').write_text('mod shapes;\n'+s.replace(k,'                "jT" => { s.h = shapes::load(k, d); }\n'+k))
