// A consumer with only jiter's default features. Compare next_skip with peek + known_skip.
use jiter::Jiter;
use std::{
    hint::black_box,
    io::{self, BufRead},
    time::Instant,
};

#[derive(Default)]
struct Output {
    rows: u64,
    bytes: u64,
    hash: u64,
}

fn skip<const KNOWN: bool>(j: &mut Jiter) {
    if KNOWN {
        let peek = j.peek().unwrap();
        j.known_skip(peek).unwrap();
    } else {
        j.next_skip().unwrap();
    }
}

fn record<const KNOWN: bool>(j: &mut Jiter, field: &str, out: &mut Output) {
    out.rows += 1;
    let mut key = j.next_object().unwrap();
    while let Some(k) = key {
        if k == field {
            let s = j.next_str().unwrap();
            out.bytes += s.len() as u64;
            let mut h = 2166136261u64;
            for &b in s.as_bytes() {
                h = (h ^ u64::from(b)).wrapping_mul(16777619);
            }
            out.hash = out.hash.wrapping_add(h);
        } else {
            skip::<KNOWN>(j);
        }
        key = j.next_key().unwrap();
    }
}

fn records<const KNOWN: bool>(j: &mut Jiter, field: &str, map: bool, out: &mut Output) {
    if map {
        let mut key = j.next_object().unwrap();
        while key.is_some() {
            record::<KNOWN>(j, field, out);
            key = j.next_key().unwrap();
        }
    } else {
        let mut next = j.next_array().unwrap();
        while next.is_some() {
            record::<KNOWN>(j, field, out);
            next = j.array_step().unwrap();
        }
    }
}

fn project<const KNOWN: bool>(input: &[u8], (root, field, map): (&str, &str, bool)) -> Output {
    let mut out = Output::default();
    let mut j = Jiter::new(input);
    if root.is_empty() {
        records::<KNOWN>(&mut j, field, map, &mut out);
    } else {
        let mut key = j.next_object().unwrap();
        while let Some(k) = key {
            if k == root {
                records::<KNOWN>(&mut j, field, map, &mut out);
            } else {
                skip::<KNOWN>(&mut j);
            }
            key = j.next_key().unwrap();
        }
    }
    j.finish().unwrap();
    out
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut p = line.split_whitespace();
        let mode = p.next().unwrap();
        let doc = p.next().unwrap();
        let n: usize = p.next().unwrap().parse().unwrap();
        let spec = match doc {
            "twitter" => ("statuses", "text", false),
            "go" => ("", "ImportPath", false),
            "electron" | "bitwarden" | "vscode" | "npm" => ("packages", "version", true),
            "mime" => ("", "source", true),
            "cars" => ("", "Origin", false),
            "perfmon" => ("", "EventName", false),
            "arm64" => ("", "Name", false),
            "emoji" => ("", "short_name", false),
            _ => panic!("unknown input"),
        };
        let input = std::fs::read(format!("data/{doc}.json")).unwrap();
        let mut out = Output::default();
        let mut total = 0u64;
        let start = Instant::now();
        for _ in 0..n {
            out = match mode {
                "jN" => project::<false>(black_box(&input), spec),
                "jB" => project::<true>(black_box(&input), spec),
                _ => panic!("unknown entry"),
            };
            total = total.wrapping_add(black_box(out.hash));
        }
        let ns = start.elapsed().as_nanos();
        println!("{ns} {} {} {} {total}", out.rows, out.bytes, out.hash);
    }
}
