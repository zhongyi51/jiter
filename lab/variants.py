from pathlib import Path
import sys
p=Path('../source/crates/jiter/src/parse.rs')
s=p.read_text()
v=sys.argv[1]
a=s.index("    // mutants-timeout",s.index('fn skip_whitespace('))
b=s.index('\n    index\n}',a)
orig=s[a:b]
loop=orig[orig.index('    while let Some'):orig.index('        while let Some(chunk)')]
scan=orig[orig.index('        while let Some(chunk)'):-6]
def guarded(n):
    return orig[:orig.index('        while let Some(chunk)')]+('        if data.get(index) == Some(&b\' \') {' if n==1 else '        if data[index..].starts_with(b"  ") {')+'\n'+'\n'.join('    '+l for l in scan.splitlines())+'\n        }\n    }'
pair=loop+'''        while data[index..].starts_with(b"  ") {
            index += 2;
        }
    }'''
wide=loop+'''        while data[index..].starts_with(b"        ") {
            index += 8;
        }
    }'''
hybrid=loop+'''        while data[index..].starts_with(b"        ") {
            index += 8;
        }
        while data[index..].starts_with(b"  ") {
            index += 2;
        }
    }'''
tabs=orig.replace('        while let Some(chunk)',r"""        if data.get(index) == Some(&b'\t') {
            while data.get(index) == Some(&b'\t') {
                index += 1;
            }
            continue;
        }
        while let Some(chunk)""")
impl=dict(base=orig,tabs=tabs,scalar=loop+'    }',gate=guarded(1),gate2=guarded(2),pair=pair,wide=wide,hybrid=hybrid,line=orig,combo=pair)

impl['current']=orig.replace("while let Some(b' '", "while let Some(c @ (b' '").replace("b'\\n') =", "b'\\n')) =").replace("        while let Some(chunk)", '''        if *c == b'\\t' {
            continue;
        }
        while let Some(chunk)''')
impl['short']=orig.replace('            // mutants-equivalent:', '''            if chunk[0] != b' ' {
                break;
            }
            // mutants-equivalent:''')
impl['tabbyte']=orig.replace('            // mutants-equivalent:', '''            if chunk[0] == b'\\t' {
                index += 1;
                break;
            }
            // mutants-equivalent:''')
impl['tabrun']=orig.replace('            // mutants-equivalent:', '''            if chunk[0] == b'\\t' {
                index += 1;
                while data.get(index) == Some(&b'\\t') {
                    index += 1;
                }
                break;
            }
            // mutants-equivalent:''')
impl['mask']=orig.replace(' ^ SPACES;', ''' ^ if chunk[0] == b'\\t' {
                    u64::from_le_bytes([b'\\t'; 8])
                } else {
                    SPACES
                };''')
impl['match']=orig[:orig.index('    while let Some')]+'''    while let Some(&c) = data.get(index) {
        match c {
            b' ' | b'\\n' | b'\\r' => index += 1,
            b'\\t' => {
                index += 1;
                continue;
            }
            _ => break,
        }
'''+scan+'\n    }'
s=s[:a]+impl[v]+s[b:]
if v in ('line','combo'):
    for fn in ('array_step','object_step'):
        pos=s.index('self.index += 1;',s.index("b',' => {",s.index('pub fn '+fn)))+len('self.index += 1;')
        s=s[:pos]+r"""
                    if self.data.get(self.index) == Some(&b'\n') {
                        self.index += 1;
                    }"""+s[pos:]
p.write_text(s)
