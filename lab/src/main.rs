use jiter::{Jiter, JsonValue as J};
use serde::Deserialize;
use std::{
    collections::HashMap,
    hint::black_box as bb,
    io::{self, BufRead},
    time::Instant,
};

#[derive(Default, Copy, Clone)]
struct Sum {
    rows: u64,
    n: u64,
    h: u64,
}
impl Sum {
    fn add(&mut self, v: &str) {
        self.rows += 1;
        if !v.is_empty() {
            self.n += 1;
            let mut x = 2166136261u64;
            for b in v.bytes() {
                x = (x ^ b as u64).wrapping_mul(16777619)
            }
            self.h = self.h.wrapping_add(x)
        }
    }
}
fn jrow(j: &mut Jiter<'_>, key: &str, s: &mut Sum) {
    let mut k = j.next_object().unwrap();
    let mut found = false;
    while let Some(f) = k {
        if f == key {
            s.add(j.next_str().unwrap());
            found = true
        } else {
            j.next_skip().unwrap()
        }
        k = j.next_key().unwrap()
    }
    if !found {
        s.add("")
    }
}
fn jd(d: &[u8], dep: bool) -> Sum {
    let mut j = Jiter::new(d);
    let mut s = Sum::default();
    if dep {
        let mut a = j.next_array().unwrap();
        while a.is_some() {
            jrow(&mut j, "ImportPath", &mut s);
            a = j.array_step().unwrap()
        }
    } else {
        let mut k = j.next_object().unwrap();
        while let Some(f) = k {
            if f == "packages" {
                let mut a = j.next_object().unwrap();
                while a.is_some() {
                    jrow(&mut j, "version", &mut s);
                    a = j.next_key().unwrap()
                }
            } else {
                j.next_skip().unwrap()
            }
            k = j.next_key().unwrap()
        }
    }
    j.finish().unwrap();
    s
}
fn read_records(j: &mut Jiter<'_>, field: &str, s: &mut Sum) {
    let mut row = j.next_array().unwrap();
    while row.is_some() {
        jrow(j, field, s);
        row = j.array_step().unwrap();
    }
}
fn proj(d: &[u8], root: &str, field: &str) -> Sum {
    let mut s = Sum::default();
    let mut j = Jiter::new(d);
    if root.is_empty() {
        read_records(&mut j, field, &mut s);
    } else {
        let mut key = j.next_object().unwrap();
        while let Some(k) = key {
            if k == root {
                read_records(&mut j, field, &mut s)
            } else {
                j.next_skip().unwrap()
            }
            key = j.next_key().unwrap();
        }
    }
    j.finish().unwrap();
    s
}

#[derive(Deserialize)]
struct Package {
    #[serde(default)]
    version: String,
}
#[derive(Deserialize)]
struct Lock {
    packages: std::collections::BTreeMap<String, Package>,
}
#[derive(Deserialize)]
struct Tweet {
    text: String,
}
#[derive(Deserialize)]
struct Page {
    statuses: Vec<Tweet>,
}
#[derive(Deserialize)]
struct Instruction {
    #[serde(rename = "Name")]
    name: String,
}
#[derive(Deserialize)]
struct Event {
    #[serde(rename = "EventName")]
    name: String,
}
fn owned(d: &[u8], k: &str) -> Sum {
    use jiter::serde::from_slice;
    let mut s = Sum::default();
    match k {
        "twitter" => {
            for t in from_slice::<Page>(d).unwrap().statuses {
                s.add(&t.text)
            }
        }
        "arm64" => {
            for t in from_slice::<Vec<Instruction>>(d).unwrap() {
                s.add(&t.name)
            }
        }
        "perfmon" => {
            for t in from_slice::<Vec<Event>>(d).unwrap() {
                s.add(&t.name)
            }
        }
        _ => {
            for t in from_slice::<Lock>(d).unwrap().packages.values() {
                s.add(&t.version)
            }
        }
    }
    s
}
fn main() {
    let mut docs = HashMap::new();
    for l in io::stdin().lock().lines() {
        let line = l.unwrap();
        let mut w = line.split_whitespace();
        let m = w.next().unwrap();
        let k = w.next().unwrap();
        let it: usize = w.next().unwrap().parse().unwrap();
        let _idx: usize = w.next().unwrap().parse().unwrap();
        let _key = w.next().unwrap();

        let data = docs
            .entry(k.to_owned())
            .or_insert_with(|| std::fs::read(format!("data/{k}.json")).unwrap());
        let mut ns = 0;
        let mut z = 0u64;
        let mut s = Sum::default();
        for _ in 0..it {
            let start = Instant::now();
            let d = bb(data.as_slice());
            s = Sum::default();
            match m {
                "jD" => {
                    s = match k {
                        "twitter" => proj(d, "statuses", "text"),
                        "arm64" => proj(d, "", "Name"),
                        "perfmon" => proj(d, "", "EventName"),
                        _ => jd(d, false),
                    }
                }
                "jS" => s = owned(d, k),
                "skip" => {
                    let mut j = Jiter::new(d);
                    j.next_skip().unwrap();
                    j.finish().unwrap();
                    s.h = bb(j.current_index()) as u64;
                }
                "dom" => {
                    drop(bb(J::parse(d, false).unwrap()));
                    s.h = d.len() as u64;
                }
                _ => unreachable!(),
            }
            z = z.wrapping_add(bb(s.h));
            ns += start.elapsed().as_nanos();
        }
        println!("{ns} {} {} {} {z}", s.rows, s.n, s.h);
    }
}
