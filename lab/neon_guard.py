"""Check dense high-bit patterns in addition to sparse single and adjacent pairs."""
from pathlib import Path
s = Path('lab/neon_test.py').read_text()
k = '    println!("VERIFIED {n} NEON inputs");'
assert s.count(k) == 1
exec(s.replace(k, '''
    for set in 0u32..=65535 {
        for high in [0x80u8,0x81,0xff,b'"',b'\\\\',0x1f] {
            let mut buf=[b'a';16];
            for (i,b) in buf.iter_mut().enumerate() {
                if set & (1<<i)!=0 {*b=high;}
            }
            check(&buf);n+=1;
        }
    }
'''+k))
