from pathlib import Path
import subprocess as sp, re, sys
binary=Path(sys.argv[1])
def cmd(*args):return sp.check_output([*args,str(binary)],text=True)
asm=cmd("objdump","-Cd","--no-show-raw-insn")
chunks=[x for x in asm.split('\n\n') if x.strip() and 'JiterMapAccess' in x.splitlines()[0] and '::step>:' in x.splitlines()[0]]
sizes=cmd('nm','-SC').splitlines()
step=[int(s.split()[1],16) for s in sizes if 'JiterMapAccess' in s and s.endswith('::step')]
first=[int(s.split()[1],16) for s in sizes if '::object_first::' in s and s.endswith('::StringDecoder>')]
print('CODE',binary.name,cmd('size').splitlines()[-1].split()[0],sum(step),sum(first),len(chunks),sum('::object_first::' in x for x in chunks),sum('::object_key::' in x for x in chunks))
for part in chunks:
 for line in part.splitlines():
  if '::object_first::' in line or '::object_key::' in line: print('CALL',binary.name,line.strip())
