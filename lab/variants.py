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
assert v in ['base','short','ascii','both','first']
if v in ('short','both'):
    p.write_text(s[:a]+impl['short']+s[b:])
if v in ('ascii','both','first'):
    m=p.parent/'simd/mod.rs'
    s=m.read_text()
    i=s.index('#[inline(always)]\npub(crate) fn decode_string_chunk')
    code='''#[cfg(target_arch = "aarch64")]
#[inline(always)]
pub(crate) fn decode_string_start(
    data: &[u8],
    mut index: usize,
    allow_partial: bool,
) -> Result<(StringChunk, bool, usize), JsonError> {
    while let Some(chunk) = data.get(index..index + 16) {
        for (offset, &byte) in chunk.iter().enumerate() {
            if !fallback_string::JSON_ASCII[byte as usize] {
                index += offset;
                if byte == b'"' {
                    return Ok((StringChunk::StringEnd, true, index));
                }
                return decode_string_chunk(data, index, true, allow_partial);
            }
        }
        index += 16;
    }
    decode_string_chunk(data, index, true, allow_partial)
}

'''
    if v=='first':
        code=code.replace('while let','if let')
    m.write_text(s[:i]+code+s[i:])
    dec=p.with_name('string_decoder.rs')
    s=dec.read_text()
    old='        match decode_string_chunk(data, start, true, allow_partial)? {'
    assert s.count(old)==1
    dec.write_text(s.replace(old,'''        #[cfg(target_arch = "aarch64")]
        let chunk = crate::simd::decode_string_start(data, start, allow_partial)?;
        #[cfg(not(target_arch = "aarch64"))]
        let chunk = decode_string_chunk(data, start, true, allow_partial)?;
        match chunk {'''))
