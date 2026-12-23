"""Parse one or multiple inputs per worker, with imports and validation outside the timed loop."""
import gc
import json
import sys
import time
from pathlib import Path
install=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(install))
import jiter
assert Path(jiter.__file__).resolve().is_relative_to(install),jiter.__file__
assert jiter.__version__=='0.21.0',jiter.__version__
gc.disable()
def measure(data,mode,reps):
    parse=jiter.from_json
    start=time.perf_counter_ns()
    for _ in range(reps):
        parse(data,cache_mode=mode)
    return time.perf_counter_ns()-start
cases={}
for line in sys.stdin:
    mode,doc,n,_,_=line.split()
    case=doc,mode
    if case not in cases:
        data=Path('data',doc+'.json').read_bytes()
        expected=json.loads(data)
        obj=jiter.from_json(data,cache_mode=mode)
        assert obj==expected,(doc,mode)
        size=len(obj)
        del obj,expected
        gc.collect()
        cases[case]=data,size
    data,size=cases[case]
    n=int(n)
    elapsed=measure(data,mode,n)
    print(elapsed,size,0,len(data),n*len(data),flush=True)
