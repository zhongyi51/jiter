// An independent serde-only downstream executable. No Jiter cursor or native DOM.
use jiter::serde::from_slice;
use serde::{
    Deserialize,
    de::{Deserializer, IgnoredAny, MapAccess, Visitor},
};
use std::{
    collections::BTreeMap,
    fmt,
    hint::black_box,
    io::{self, BufRead},
    time::Instant,
};

#[path = "../../lab/shapes.rs"]
mod shapes;

#[derive(Deserialize)]
struct Versions {
    packages: BTreeMap<String, Version>,
}
#[derive(Deserialize)]
struct Version {
    version: Option<String>,
}

macro_rules! project {
    ($data:expr,$key:literal) => {{
        #[derive(Deserialize)]
        struct Row {
            #[serde(rename=$key)]
            name: String,
        }
        let v: Vec<Row> = from_slice($data).unwrap();
        black_box(&v).iter().map(|row| row.name.len() as u64).sum()
    }};
}

fn fields(doc: &str, data: &[u8]) -> u64 {
    match doc {
        "arm64" => project!(data, "Name"),
        "perfmon" => project!(data, "EventName"),
        "go" => project!(data, "ImportPath"),
        "emoji" => project!(data, "short_name"),
        "cars" => project!(data, "Origin"),
        "twitter" => {
            #[derive(Deserialize)]
            struct Body {
                statuses: Vec<Text>,
            }
            #[derive(Deserialize)]
            struct Text {
                text: String,
            }
            let v: Body = from_slice(data).unwrap();
            black_box(&v).statuses.iter().map(|t| t.text.len() as u64).sum()
        }
        "electron" | "vscode" | "bitwarden" => {
            let v: Versions = from_slice(data).unwrap();
            black_box(&v)
                .packages
                .values()
                .filter_map(|r| r.version.as_deref())
                .map(|s| s.len() as u64)
                .sum()
        }
        _ => unreachable!(),
    }
}

// Exercise the library's support for advancing over an unread map value.
struct KeyCount(u64);
impl<'d> Deserialize<'d> for KeyCount {
    fn deserialize<D: Deserializer<'d>>(de: D) -> Result<Self, D::Error> {
        struct Keys;
        impl<'d> Visitor<'d> for Keys {
            type Value = KeyCount;
            fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
                f.write_str("a JSON object")
            }
            fn visit_map<A: MapAccess<'d>>(self, mut m: A) -> Result<Self::Value, A::Error> {
                let mut count = 0;
                while m.next_key::<IgnoredAny>()?.is_some() {
                    count += 1;
                }
                Ok(KeyCount(count))
            }
        }
        de.deserialize_map(Keys)
    }
}

fn exec(doc: &str, api: &str, d: &[u8]) -> u64 {
    match api {
        "jT" => shapes::load(doc, d),
        "jP" => fields(doc, d),
        "jM" => {
            let v: serde_json::Value = from_slice(d).unwrap();
            match black_box(&v) {
                serde_json::Value::Object(m) => m.len() as u64,
                serde_json::Value::Array(a) => a.len() as u64,
                _ => unreachable!(),
            }
        }
        "jK" => from_slice::<KeyCount>(d).unwrap().0,
        "jI" => {
            black_box(from_slice::<IgnoredAny>(d).unwrap());
            d.len() as u64
        }
        _ => unreachable!(),
    }
}
fn main() {
    let mut data = BTreeMap::new();
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut fields = line.split_ascii_whitespace();
        let api = fields.next().unwrap();
        let doc = fields.next().unwrap();
        let n: usize = fields.next().unwrap().parse().unwrap();
        let d = data
            .entry(doc.to_owned())
            .or_insert_with(|| std::fs::read(format!("data/{doc}.json")).unwrap());
        let mut h = 0;
        let mut total = 0u64;
        let t = Instant::now();
        for _ in 0..n {
            h = black_box(exec(doc, api, black_box(d)));
            total = total.wrapping_add(h);
        }
        let ns = t.elapsed().as_nanos();
        println!("{ns} 0 0 {h} {total}");
    }
}
