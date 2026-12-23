use jiter::{Jiter, JsonValue, NumberInt, Peek};
use std::{
    hint::black_box,
    io::{self, BufRead},
    time::Instant,
};
#[derive(Default)]
struct S {
    rows: u64,
    n: u64,
    h: u64,
}
impl S {
    #[inline]
    fn add(&mut self, c: u64) {
        self.rows += 1;
        self.h += c;
    }
    #[inline]
    fn string(&mut self, x: &str) {
        let b = x.as_bytes();
        self.n += 1;
        self.add(
            100 + if b.is_empty() {
                0
            } else {
                257 * u64::from(b[0].min(128)) + u64::from(b[b.len() - 1].min(128))
            },
        )
    }
}
fn walk(j: &mut Jiter, p: Peek, s: &mut S) {
    match p {
        Peek::Array => {
            s.add(5);
            let mut next = j.known_array().unwrap();
            while let Some(q) = next {
                walk(j, q, s);
                next = j.array_step().unwrap()
            }
        }
        Peek::Object => {
            s.add(6);
            let mut k = j.known_object().unwrap();
            while let Some(x) = k {
                s.string(x);
                let q = j.peek().unwrap();
                walk(j, q, s);
                k = j.next_key().unwrap()
            }
        }
        Peek::Null => {
            j.known_null().unwrap();
            s.add(1)
        }
        Peek::True | Peek::False => s.add(2 + j.known_bool(p).unwrap() as u64),
        Peek::String => s.string(j.known_str().unwrap()),
        _ => match j.known_number(p).unwrap() {
            jiter::NumberAny::Int(NumberInt::Int(i)) => s.add(10 + i as u64),
            jiter::NumberAny::Float(x) => s.add(10 + x.to_bits()),
            #[cfg(feature = "big")]
            _ => panic!(),
        },
    }
}

fn main() {
    for l in io::stdin().lock().lines() {
        let line = l.unwrap();
        let mut args = line.split_whitespace();
        let mode = args.next().unwrap();
        let doc = args.next().unwrap();
        let n: usize = args.next().unwrap().parse().unwrap();
        let data = std::fs::read(format!("data/{doc}.json")).unwrap();
        let mut total = 0u64;
        let mut result = S::default();
        let start = Instant::now();
        for _ in 0..n {
            let input = black_box(data.as_slice());
            let mut s = S::default();
            match mode {
                "jW" => {
                    let mut j = Jiter::new(input);
                    let p = j.peek().unwrap();
                    walk(&mut j, p, &mut s);
                    j.finish().unwrap();
                }
                "dom" => {
                    drop(black_box(JsonValue::parse(input, false).unwrap()));
                    s.h = input.len() as u64;
                }
                "skip" => {
                    let mut j = Jiter::new(input);
                    j.next_skip().unwrap();
                    j.finish().unwrap();
                    s.h = j.current_index() as u64;
                }
                _ => unreachable!(),
            }
            total = total.wrapping_add(black_box(s.h));
            result = s;
        }
        let ns = start.elapsed().as_nanos();
        println!("{ns} {} {} {} {total}", result.rows, result.n, result.h);
    }
}
