use compact_str::CompactString;
use serde::{Deserialize, Serialize};
use std::{
    borrow::Cow,
    collections::BTreeMap,
    hint::black_box,
    io::{self, BufRead},
    time::Instant,
};

#[derive(Serialize, Deserialize, PartialEq)]
struct Meta {
    version: String,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Tx<S> {
    amount: f64,
    currency: S,
    account_id: S,
    memo: S,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Doc<S> {
    meta: Meta,
    transactions: Vec<Tx<S>>,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Borrow<'a> {
    amount: f64,
    #[serde(borrow)]
    currency: Cow<'a, str>,
    #[serde(borrow)]
    account_id: Cow<'a, str>,
    #[serde(borrow)]
    memo: Cow<'a, str>,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct BDoc<'a> {
    meta: Meta,
    #[serde(borrow)]
    transactions: Vec<Borrow<'a>>,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Alias {
    #[serde(alias = "cost")]
    amount: f64,
    currency: String,
    #[serde(rename = "id")]
    account_id: String,
    memo: String,
    #[serde(default)]
    flag: bool,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct ADoc {
    meta: Meta,
    transactions: Vec<Alias>,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Address {
    city: String,
    zip: String,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Order {
    id: i64,
    paid: bool,
    shipping: Address,
    lines: Vec<Tx<String>>,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Quote {
    seq: i64,
    ts: i64,
    price: f64,
    bid: f64,
    ask: f64,
    vol: i64,
    active: bool,
    delta: f64,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Utf {
    #[serde(rename = "语言")]
    lang: String,
    #[serde(rename = "ação")]
    n: i64,
    city: String,
    #[serde(rename = "a/b")]
    ok: bool,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Point {
    x: i64,
    y: i64,
}
#[derive(Serialize, Deserialize, PartialEq)]
struct Wide {
    sensor_00: i64,
    sensor_01: i64,
    sensor_02: i64,
    sensor_03: i64,
    sensor_04: i64,
    sensor_05: i64,
    sensor_06: i64,
    sensor_07: i64,
    sensor_08: i64,
    sensor_09: i64,
    sensor_10: i64,
    sensor_11: i64,
    sensor_12: i64,
    sensor_13: i64,
    sensor_14: i64,
    sensor_15: i64,
    sensor_16: i64,
    sensor_17: i64,
    sensor_18: i64,
    sensor_19: i64,
    sensor_20: i64,
    sensor_21: i64,
    sensor_22: i64,
    sensor_23: i64,
    sensor_24: i64,
    sensor_25: i64,
    sensor_26: i64,
    sensor_27: i64,
    sensor_28: i64,
    sensor_29: i64,
    sensor_30: i64,
    sensor_31: i64,
}
fn run<T: Serialize + PartialEq>(
    ms: u128,
    b: &[u8],
    mut parse: impl FnMut() -> T,
    reference: impl FnOnce() -> T,
) {
    if ms == 0 {
        let value = parse();
        assert!(value == reference());
        let bytes = serde_json::to_vec(&value).unwrap();
        let sig = bytes
            .iter()
            .fold(0u64, |h, &c| h.wrapping_mul(1000003).wrapping_add(c as u64));
        println!("{sig} 0");
        return;
    }
    let step = if b.len() < 1000 { 512 } else { 1 };
    let mut n = 0;
    let t = Instant::now();
    loop {
        for _ in 0..step {
            black_box(parse());
        }
        n += step;
        let ns = t.elapsed().as_nanos();
        if ns >= ms * 1000000 {
            println!("{n} {ns}");
            break;
        }
    }
}
fn main() {
    let mut data = BTreeMap::new();
    for l in io::stdin().lock().lines() {
        let l = l.unwrap();
        let mut it = l.split_whitespace();
        let k = it.next().unwrap();
        let ms = it.next().unwrap().parse().unwrap();
        let file = match k {
            "compact" | "cow" => "batch",
            _ => k,
        };
        let b: &[u8] = data
            .entry(file.to_owned())
            .or_insert_with(|| std::fs::read(format!("data/{file}.json")).unwrap());
        macro_rules! go {
            ($t:ty) => {
                run(
                    ms,
                    b,
                    || jiter::serde::from_slice::<$t>(black_box(b)).unwrap(),
                    || serde_json::from_slice::<$t>(b).unwrap(),
                )
            };
        }
        match k {
            "num" => go!(Vec<Quote>),
            "rich" => go!(Vec<Order>),
            "cow" => go!(BDoc),
            "compact" => go!(Doc<CompactString>),
            "wide" | "rand32" => go!(Vec<Wide>),
            "map" => go!(Vec<BTreeMap<String, i64>>),
            "short" => go!(Vec<Point>),
            "unicode" => go!(Vec<Utf>),
            "alias" => go!(ADoc),
            _ => go!(Doc<String>),
        }
    }
}
