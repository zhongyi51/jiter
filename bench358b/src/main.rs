use serde::Deserialize;
use std::{
    collections::HashMap,
    fs,
    hint::black_box,
    io::{self, BufRead},
    time::Instant,
};

#[allow(dead_code)]
#[derive(Deserialize)]
struct Row {
    id: u64,
    name: String,
    payload: String,
    ok: bool,
}

fn time<'a, T>(data: &'a [u8], ms: u64, mut f: impl FnMut(&'a [u8]) -> T) -> f64 {
    let batch = (64000 / data.len()).clamp(1, 1000);
    let mut n = 0;
    drop(black_box(f(black_box(data))));
    let start = Instant::now();
    loop {
        for _ in 0..batch {
            drop(black_box(f(black_box(data))));
        }
        n += batch;
        let elapsed = start.elapsed();
        if elapsed.as_millis() >= ms as u128 {
            return elapsed.as_nanos() as f64 / n as f64;
        }
    }
}

fn main() {
    let mut data = HashMap::new();
    for line in io::stdin().lock().lines() {
        let s = line.unwrap();
        let mut a = s.split_whitespace();
        let mode = a.next().unwrap();
        let k = a.next().unwrap();
        let ms = a.next().unwrap().parse().unwrap();
        let b = data
            .entry(k.to_owned())
            .or_insert_with(|| fs::read(format!("data/{k}.json")).unwrap());
        let t = match mode {
            "value" => time(b, ms, |x| jiter::JsonValue::parse(x, false).unwrap()),
            "strings" => time(b, ms, |x| jiter::serde::from_slice::<Vec<String>>(x).unwrap()),
            "typed" => time(b, ms, |x| jiter::serde::from_slice::<Vec<Row>>(x).unwrap()),
            "dom" => time(b, ms, |x| jiter::serde::from_slice::<serde_json::Value>(x).unwrap()),
            _ => panic!(),
        };
        println!("{t}");
    }
}
