use jiter::serde::JiterDeserializer;
use serde::{
    Deserialize,
    de::{self, Deserializer, IgnoredAny, MapAccess, Visitor},
};
use std::{
    fmt,
    io::{self, Write},
};

#[derive(Debug)]
#[allow(dead_code)]
struct Keys<const LIMIT: u8>(usize);
impl<'de, const LIMIT: u8> Deserialize<'de> for Keys<LIMIT> {
    fn deserialize<D: Deserializer<'de>>(de: D) -> Result<Self, D::Error> {
        struct V<const N: u8>;
        impl<'de, const N: u8> Visitor<'de> for V<N> {
            type Value = Keys<N>;
            fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
                f.write_str("map")
            }
            fn visit_map<A: MapAccess<'de>>(self, mut a: A) -> Result<Self::Value, A::Error> {
                let mut n = 0;
                while let Some(k) = a.next_key::<String>()? {
                    n += k.len() + 1;
                    if N == 1 {
                        break;
                    }
                    if N == 2 && k == "a" {
                        a.next_value::<IgnoredAny>()?;
                    }
                }
                Ok(Keys(n))
            }
        }
        de.deserialize_map(V::<LIMIT>)
    }
}

#[derive(Debug)]
struct Reject;
impl<'de> Deserialize<'de> for Reject {
    fn deserialize<D: Deserializer<'de>>(de: D) -> Result<Self, D::Error> {
        struct V;
        impl Visitor<'_> for V {
            type Value = Reject;
            fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
                f.write_str("ignored value")
            }
            fn visit_unit<E: de::Error>(self) -> Result<Self::Value, E> {
                Err(E::custom("visitor was run"))
            }
        }
        de.deserialize_ignored_any(V)
    }
}

fn probe<'a, T: Deserialize<'a> + fmt::Debug>(w: &mut impl Write, d: &'a [u8], limit: usize, allow: bool) {
    let de = JiterDeserializer::new(d);
    let de = if allow { de.with_allow_inf_nan() } else { de };
    let mut de = if limit == usize::MAX {
        de.disable_recursion_limit()
    } else {
        de.with_recursion_limit(limit)
    };
    let v = T::deserialize(&mut de);
    writeln!(w, "{v:?} {:?}", de.finish()).unwrap();
}
fn main() {
    let mut w = io::BufWriter::new(io::stdout().lock());
    let mut values = 0;
    let mut run = |d: &[u8], limit: usize| {
        for allow in [false, true] {
            probe::<Keys<0>>(&mut w, d, limit, allow);
            probe::<Keys<1>>(&mut w, d, limit, allow);
            probe::<Keys<2>>(&mut w, d, limit, allow);
            probe::<IgnoredAny>(&mut w, d, limit, allow);
            probe::<Reject>(&mut w, d, limit, allow);
            values += 5;
        }
    };
    for value in [
        "true",
        "false",
        "42",
        "null",
        "NaN",
        "Infinity",
        "-Infinity",
        "1e400",
        "-0.00e+2",
        "[]",
        "{}",
        "[1,2]",
        "{\"b\":[true,null,4]}",
        r#""a\u1111😃\n""#,
        r#""\udcff""#,
        "7.",
        "[0,]",
        "\"x",
        "",
    ] {
        for gap in ["", " ", "\t", "\r\n\t\t"] {
            let v = format!("{{{gap}\"x\":{gap}{value},{gap}\"a\":0,\"b\":{value}}}");
            for l in [0, 1, 2, 4, 200, usize::MAX] {
                for n in 0..=v.len() {
                    run(&v.as_bytes()[..n], l)
                }
            }
        }
    }
    for n in [0, 1, 2, 3, 4, 127, 128, 199, 200, 201, 254, 255, 256, 257, 1024] {
        for l in [0, 1, 2, 127, 128, 199, 200, 201, 254, 255, 256, 257, 1024, usize::MAX] {
            for (open, close) in [("[", "]"), ("{\"a\":", "}")] {
                let v = format!("{{\"z\": {}false{},\"a\":1}}", open.repeat(n), close.repeat(n));
                run(v.as_bytes(), l);
            }
        }
    }
    for b in 0..=255 {
        for tail in [b"}".as_slice(), b",\"a\":2}", b"\",\"a\":true}", b"\n,\"a\":[{}]}"] {
            for start in [
                b"{\"z\":".as_slice(),
                b"{\"a\":false,\"z\":\"",
                b"{\"b\":{\"c\":",
                b"{\"e\\u0031\":\t",
            ] {
                run(&[start, &[b], tail].concat(), 200);
            }
        }
    }
    eprintln!("CORRECT {values} serde skip probes");
}
