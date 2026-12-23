use jiter::{Jiter, JsonValue, JsonValueScratch, PartialMode, Peek};
use std::{
    hint::black_box as bb,
    io::{self, BufRead},
    time::Instant,
};

// Conditionally decode keys and/or string values while visiting the same containers.
fn scan<const KEYS: bool, const VALUES: bool>(j: &mut Jiter<'_>, p: Peek, total: &mut u64) {
    match p {
        Peek::Object => {
            if KEYS {
                let mut k = j.known_object().unwrap();
                while let Some(s) = k {
                    *total += bb(s).len() as u64;
                    let p = j.peek().unwrap();
                    scan::<KEYS, VALUES>(j, p, total);
                    k = j.next_key().unwrap();
                }
            } else {
                let mut k = j.next_object_bytes().unwrap();
                while let Some(s) = k {
                    *total += bb(s).len() as u64;
                    let p = j.peek().unwrap();
                    scan::<KEYS, VALUES>(j, p, total);
                    k = j.next_key_bytes().unwrap();
                }
            }
        }
        Peek::Array => {
            let mut next = j.known_array().unwrap();
            while let Some(p) = next {
                scan::<KEYS, VALUES>(j, p, total);
                next = j.array_step().unwrap();
            }
        }
        Peek::String if VALUES => *total += bb(j.known_str().unwrap()).len() as u64,
        Peek::String => *total += bb(j.known_bytes().unwrap()).len() as u64,
        _ => j.known_skip(p).unwrap(),
    }
}
fn walk<const KEYS: bool, const VALUES: bool>(d: &[u8]) -> u64 {
    let mut j = Jiter::new(d);
    let p = j.peek().unwrap();
    let mut total = 0;
    scan::<KEYS, VALUES>(&mut j, p, &mut total);
    j.finish().unwrap();
    total
}
fn check(d: &[u8]) -> u64 {
    let mut j = Jiter::new(d);
    j.next_skip().unwrap();
    j.finish().unwrap();
    j.current_index() as u64
}
fn main() {
    let mut input = vec![];
    let mut file = String::new();
    for l in io::stdin().lock().lines() {
        let line = l.unwrap();
        let mut pieces = line.split_whitespace();
        let m = pieces.next().unwrap();
        let k = pieces.next().unwrap();
        let it: usize = pieces.next().unwrap().parse().unwrap();
        if k != file {
            input = std::fs::read(format!("data/{k}.json")).unwrap();
            file = k.to_string();
        }
        let mut scratch = JsonValueScratch::default();
        let mut h = 0;
        let mut ns = 0;
        let mut z = 0u64;
        for _ in 0..it {
            let d = bb(&input[..]);
            let start = Instant::now();
            h = d.len() as u64;
            match m {
                "build" | "drop" => {
                    let v = bb(JsonValue::parse(d, false).unwrap());
                    let between = Instant::now();
                    drop(v);
                    let end = Instant::now();
                    ns += if m == "build" {
                        between.duration_since(start)
                    } else {
                        end.duration_since(between)
                    }
                    .as_nanos();
                    z = z.wrapping_add(bb(h));
                    continue;
                }
                "dom" => drop(bb(JsonValue::parse(d, false).unwrap())),
                "owned" => drop(bb(JsonValue::parse_owned(d, false, PartialMode::Off).unwrap())),
                "scratch" => drop(bb(scratch.parse(d, false, PartialMode::Off).unwrap())),
                "skip" => h = check(d),
                "keys" => h = walk::<true, false>(d),
                "values" => h = walk::<false, true>(d),
                "strings" => h = walk::<true, true>(d),
                "ranges" => h = walk::<false, false>(d),
                _ => unreachable!(),
            }
            z = z.wrapping_add(bb(h));
            ns += start.elapsed().as_nanos();
        }
        println!("{ns} 0 0 {h} {z}");
    }
}
