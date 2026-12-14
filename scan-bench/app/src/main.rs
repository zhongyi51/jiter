use jiter::{Jiter, Peek};
use std::{
    fs,
    hint::black_box,
    io::{self, BufRead},
    time::Instant,
};

fn visit(p: &mut Jiter<'_>, peek: Peek) -> usize {
    let mut n = 1;
    match peek {
        Peek::Object => {
            let mut key = p.known_object().unwrap();
            while let Some(k) = key {
                n += black_box(k).len();
                let v = p.peek().unwrap();
                n += visit(p, v);
                key = p.next_key().unwrap();
            }
        }
        Peek::Array => {
            let mut elem = p.known_array().unwrap();
            while let Some(v) = elem {
                n += visit(p, v);
                elem = p.array_step().unwrap();
            }
        }
        Peek::String => n += black_box(p.known_str().unwrap()).len(),
        Peek::Null => p.known_null().unwrap(),
        Peek::True | Peek::False => n += black_box(p.known_bool(peek).unwrap()) as usize,
        _ => n += black_box(p.known_number_bytes(peek).unwrap()).len(),
    }
    n
}
fn parse(data: &[u8]) -> usize {
    let mut p = Jiter::new(data);
    let peek = p.peek().unwrap();
    let n = visit(&mut p, peek);
    p.finish().unwrap();
    n
}
fn visit_bytes(p: &mut Jiter<'_>, peek: Peek) -> usize {
    let mut n = 1;
    match peek {
        Peek::Object => {
            let mut key = p.next_object_bytes().unwrap();
            while let Some(k) = key {
                n += black_box(k).len();
                let v = p.peek().unwrap();
                n += visit_bytes(p, v);
                key = p.next_key_bytes().unwrap();
            }
        }
        Peek::Array => {
            let mut elem = p.known_array().unwrap();
            while let Some(v) = elem {
                n += visit_bytes(p, v);
                elem = p.array_step().unwrap();
            }
        }
        Peek::String => n += black_box(p.known_bytes().unwrap()).len(),
        Peek::Null => p.known_null().unwrap(),
        Peek::True | Peek::False => n += black_box(p.known_bool(peek).unwrap()) as usize,
        _ => n += black_box(p.known_number_bytes(peek).unwrap()).len(),
    }
    n
}
fn parse_bytes(data: &[u8]) -> usize {
    let mut p = Jiter::new(data);
    let peek = p.peek().unwrap();
    let n = visit_bytes(&mut p, peek);
    p.finish().unwrap();
    n
}
fn skip(data: &[u8]) -> usize {
    let mut p = Jiter::new(data);
    p.next_skip().unwrap();
    p.finish().unwrap();
    p.current_index()
}
fn main() {
    let mode = std::env::var("MODE").unwrap_or_default();
    let run: fn(&[u8]) -> usize = match mode.as_str() {
        "skip" => skip,
        "bytes" => parse_bytes,
        _ => parse,
    };
    let inputs: Vec<_> = std::env::args()
        .skip(1)
        .map(|path| fs::read(path).unwrap())
        .collect();
    for line in io::stdin().lock().lines() {
        let index = line.unwrap().parse::<usize>().unwrap();
        let data = &inputs[index];
        let reps = 4_000_000usize.div_ceil(data.len());
        let mut sum = 0;
        let t = Instant::now();
        for _ in 0..reps {
            sum += black_box(run(black_box(data)));
        }
        let ns = t.elapsed().as_nanos();
        println!("{ns} {reps} {sum}");
    }
}
