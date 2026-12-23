"""Compile the real private functions in a separate driver. No production source files are edited."""
import os, pathlib, platform, subprocess as sp
from pathlib import Path
root=Path(os.getenv('EXACT_ROOT','exact'))/'crates/jiter/src'
work=Path('out/check')
work.mkdir(parents=True,exist_ok=True)
def body(path,name):
 s=path.read_text()
 start=s.index('fn '+name+'(')
 return s[start:s.index('\n}',start)+2]+'\n'
code=body(root/'parse.rs','skip_whitespace')+r'''
fn reference(data: &[u8], mut i:usize)->usize {
    while matches!(data.get(i),Some(0x20|0x09|0x0d|0x0a)) { i+=1; }
    i
}
fn test(data: &[u8], start:usize, count:&mut usize) {
    let i=reference(data,start);
    let j=skip_whitespace(data,start);
    assert_eq!(i,j,"input {data:?} starting at {start}");
    *count+=1;
}
fn main() {
    let mut count = 0;
    const WS: &[u8]=b" \n\t\r";
    let mut buf = [0u8;96];
    for i in 0..=65535usize {
        // Every order of 8 whitespace bytes, including mixed controls, with a short or full following word.
        for (j,b) in buf[1..9].iter_mut().enumerate(){*b=WS[(i>>(j*2))&3];}
        for lead in WS {
            buf[0]=*lead;
            for n in 0..=9 {test(&buf[..n],0,&mut count);}
            for &last in &[0,1,8,9,10,11,12,13,14,31,32,33,34,48,91,123,127,128,255]{
                buf[9]=last;
                test(&buf[..10],0,&mut count);
                test(&buf[..17],0,&mut count);
            }
        }
    }
    // Runs straddling the word boundary, every byte after them, both short and padded tails.
    for len in 0..=48 {
        for offset in 0..8 {
            for &pad in WS {
                buf.fill(b'0');
                buf[offset]=b'\n';
                buf[offset+1..offset+len+1].fill(pad);
                for n in 0..=255u8 {
                    buf[offset+len+1]=n;
                    test(&buf[..offset+len+2],offset,&mut count);
                    test(&buf,offset,&mut count);
                }
            }
        }
    }
    // All pairs of arbitrary bytes at all 8 positions and just beyond, with sentinel whitespace on both sides.
    for gap in 0..=9 {
        for &pad in WS {
            buf.fill(pad);
            for n in 0..=65535u16 {
                buf[gap..gap+2].copy_from_slice(&n.to_le_bytes());
                test(&buf[..gap+2],0,&mut count);
                test(&buf[..gap+10],0,&mut count);
            }
        }
    }
    println!("VERIFIED {count} byte offsets against scalar reference");
}
'''
def verify(name,code):
 f=work/(name+'.rs')
 f.write_text(code)
 for flags in [['-O'],['-C','opt-level=2','-C','debug-assertions=yes','-C','overflow-checks=yes']]:
  sp.run(['rustc','--edition=2024',*flags,str(f),'-o',str(work/name)],check=True)
  sp.run([str(work/name)],check=True,timeout=100)
verify('prefix',code)
if platform.machine()=='aarch64':
 arm=root/'simd/aarch64.rs'
 text=arm.read_text()
 # Keep exactly the intrinsic import aliases used by the module and the macros for its constants.
 code='#![allow(unused)]\n'+text[:text.index('use crate::errors')]
 code+=text[text.index('type SimdVecu8_16'):text.index('const ZERO_DIGIT_U8_8')]
 code+=text[text.index('const QUOTE_16:'):text.index('#[inline(always)]',text.index('const QUOTE_16:'))]
 for method in ('mask_to_u64','string_ascii_mask','string_stop_mask'):
  code+='#[target_feature(enable = "neon")]\n'+body(arm,method)
 code+=body(arm,'load_slice')
 code+=r'''
fn main(){
    let mut count=0;
    for lane in 0..16 {
        for b in 0..=255u8 {
            let mut buf=[b'a';16];
            buf[lane]=b;
            let nibble=15u64<<(lane*4);
            let stop=b<32 || b==b'"' || b==b'\\';
            let ascii=stop || b>127;
            // SAFETY: As in Jiter, the supported AArch64 target enables NEON.
            unsafe {
                let v=load_slice(&buf);
                assert_eq!(mask_to_u64(string_ascii_mask(v)), if ascii {nibble}else{0});
                assert_eq!(mask_to_u64(string_stop_mask(v)), if stop {nibble}else{0});
            }
            count+=1;
        }
    }
    println!("VERIFIED {count} native NEON lanes/bytes in both masks");
}
'''
 verify('lanes',code)
