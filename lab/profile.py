import os,re,sys,subprocess as sp,collections
from pathlib import Path
def short(s):
 if 'object_key' in s:return 'obj'
 if 'decode_key' in s:return 'dkey'
 if 'StringDecoderRange' in s and 'decode' in s:return 'range'
 if 'StringDecoder' in s and '::decode' in s:return 'string'
 if 'take_value_recursive' in s:return 'tree'
 if 'object_key' in s:return 'obj'
 if 'take_value_skip' in s:return 'skip'
 if 'object_step' in s:return 'step'
 if 'skip_whitespace' in s:return 'space'
 if 'next_key' in s and 'jiter' in s:return 'next'
 if 'object_first' in s:return 'first'
 if 'decode_to_tape' in s:return 'tape'
 if ('jsolo::walk' in s or 'observer::walk' in s):return 'walk'
 if '::known_object' in s:return 'known'
 if 'json' in s and 'peek' in s:return 'peek'
 if 'jsolo' in s and 'visit_map' in s:return 'vis'
 if 'parse_object' in s:return 'parseobj'
 if 'jiter::' in s and 'python' in s and 'take' in s:return 'pytake'
 return '-'
def process(path):
 dump=sp.check_output(['objdump','-dC','--no-show-raw-insn',path],text=True)
 parts=re.split(r'(?m)^([a-f0-9]+) <(.+)>:\n',dump)[1:]
 for addr,name,body in zip(*([iter(parts)]*3)):
  fn=short(name)
  if fn=='-' or '@plt' in name or '+0x' in name:continue
  ix=re.findall(r'(?m)^\s*[0-9a-f]+:[ \t]*(\S+)[ \t]*(.*)$',body)
  hist=collections.Counter(i[0] for i in ix)
  outs=collections.Counter()
  for k,arg in ix:
   if k not in ('call','callq','bl','b','jmp','blr'):continue
   if '<' in arg and '>' in arg:
    dest=arg.split('<',1)[1].rsplit('>',1)[0]
    if '+' in dest or dest==name:continue
    out=short(dest)
    if out!='-':outs[out]+=1
  print('ASM',path.name,fn,hex(int(addr,16)),len(ix),' '.join(f'{x}={hist[x]}' for x in 'umov cmeq cmgt shrn fmov ldrb rbit clz tzcnt pmovmskb call bl'.split() if hist[x]),'to',','.join(f'{x}*{n}' for x,n in sorted(outs.items())))
for p in sys.argv[1:]:process(Path(p))
