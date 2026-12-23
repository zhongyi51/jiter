"""Compile private NEON predicates from each source variant outside the workspace."""
from pathlib import Path
import subprocess as sp, os, tempfile
f=Path('crates/jiter/src/simd/aarch64.rs')
def body(s,name):
 a=s.index('fn '+name+'(')
 return '#[target_feature(enable = "neon")]\n'+s[a:s.index('\n}',a)+2]+'\n'
def build(text):
 code='#![allow(unused)]\n'+text[:text.index('use crate::errors')]
 code+=text[text.index('type SimdVecu8_16'):text.index('const ZERO_DIGIT_U8_8')]
 code+=text[text.index('const QUOTE_16:'):text.index('#[inline(always)]',text.index('const QUOTE_16:'))]
 for method in ('mask_to_u64','string_ascii_mask','string_stop_mask','scan_ascii','needs_scalar_scan'):
  if 'fn '+method+'(' in text:code+=body(text,method)
 code+=text[text.index('fn load_slice('):text.index('\n}',text.index('fn load_slice('))+2]
 code+=r'''
fn check(buf:&[u8;16]) {
    let mut special = 0;
    let mut stop = 0;
    for (pos,&b) in buf.iter().enumerate(){
        let bits=15u64<<(pos*4);
        if b<32 || b==b'"' || b==b'\\' {stop |= bits;}
        if b>=128 {special |= bits;}
    }
    special|=stop;
    unsafe {
        let v=load_slice(buf);
        @ASCII@
        assert_eq!(mask_to_u64(@STOP@), stop);
    }
}
fn main(){
    let mut n=0;
    for b in 0..=255u8 {
        for lane in 0..16{
            let mut buf=[b'a';16];buf[lane]=b;
            check(&buf);n+=1;
        }
        for c in 0..=255u8 {
            for pos in 0..15 {
                let mut buf=[b'x';16];
                buf[pos]=b;
                buf[pos+1]=c;
                check(&buf);n+=1;
            }
        }
    }
    println!("VERIFIED {n} NEON inputs");
}
'''
 pred='needs_scalar_scan'if 'fn needs_scalar_scan(' in text else 'scan_ascii'
 fast='fn '+pred+'(' in text
 needs='fn string_stop_mask(byte_vec: SimdVecu8_16, special:' in text
 return code.replace('@ASCII@','assert_eq!('+pred+'(v),special!=0);' if fast else 'let mask=string_ascii_mask(v);assert_eq!(mask_to_u64(mask),special);').replace('@STOP@','string_stop_mask(v, mask)'if needs else 'string_stop_mask(v)')
for v in os.environ['VARS'].split():
 if '+' in v or v=='wsfinal':continue
 with tempfile.TemporaryDirectory()as d:
    dst=Path(d)
    (dst/f.parent).mkdir(parents=True)
    (dst/f).write_bytes(f.read_bytes())
    if v!='base':sp.run(['patch','--fuzz=0','-p1','-d',d],input=Path(f'lab/edits/{v}.patch').read_bytes(),check=True)
    src=dst/'check.rs'
    src.write_text(build((dst/f).read_text()))
    print('NEON checking',v,flush=True)
    if os.environ.get('CHECK_CROSS'):
        sp.run(['rustc','--edition=2024','--emit=metadata','--target=aarch64-unknown-linux-gnu',src,'-o',dst/'r.rmeta'],check=True)
    else:
        sp.run(['rustc','--edition=2024','-O',src,'-o',dst/'check'],check=True)
        sp.run([dst/'check'],check=True)
