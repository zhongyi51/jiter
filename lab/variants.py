from pathlib import Path
import sys
p=Path('../source/crates/jiter/src/parse.rs')
s=p.read_text()
v=sys.argv[1]
a=s.index("    // mutants-timeout",s.index('fn skip_whitespace('))
b=s.index('\n    index\n}',a)
orig=s[a:b]
impl={'base': orig}
impl['short']=orig.replace('            // mutants-equivalent:', """            if chunk[0] != b' ' {
                break;
            }
            // mutants-equivalent:""")
impl['low']=orig.replace('            if not_spaces != 0 {', """            if not_spaces as u8 != 0 {
                break;
            }
            if not_spaces != 0 {""")
impl['after']=orig.replace('            if not_spaces != 0 {', """            if not_spaces != 0 {
                if chunk[0] != b' ' {
                    break;
                }""")
p.write_text(s[:a]+impl[v]+s[b:])
