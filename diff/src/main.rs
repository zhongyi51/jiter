use jiter::{Jiter, JsonValue as J, JsonValueScratch, PartialMode};
use serde::{Deserialize, de::IgnoredAny};
use std::io::{BufWriter, Write};
#[derive(Debug, Deserialize)]
#[allow(dead_code)]
struct Project {
    a: Option<String>,
    b: Option<i64>,
}
#[derive(Debug, Deserialize)]
#[allow(dead_code)]
#[serde(deny_unknown_fields)]
struct Reject {
    a: Option<String>,
}

fn emit(w: &mut impl Write, d: &[u8]) {
    let mut j = Jiter::new(d);
    let r = j.next_skip().and_then(|_| j.finish());
    writeln!(w, "{:?} {}", r, j.current_index()).unwrap();
    for raw in [true, false] {
        let mut j = Jiter::new(d);
        for i in 0..12 {
            let key = if raw {
                (if i == 0 {
                    j.next_object_bytes()
                } else {
                    j.next_key_bytes()
                })
                .map(|v| v.map(<[u8]>::to_vec))
            } else {
                (if i == 0 { j.next_object() } else { j.next_key() }).map(|v| v.map(|x| x.as_bytes().to_vec()))
            };
            write!(w, "{:?} {} {:?} ", key, j.current_index(), j.current_position()).unwrap();
            if !matches!(key, Ok(Some(_))) {
                break;
            }
            let mut other = j.clone();
            let peek = j.peek();
            write!(w, "{:?} {} {:?} ", peek, j.current_index(), j.peek()).unwrap();
            let r = other.next_skip();
            write!(w, "{:?} {} ", r, other.current_index()).unwrap();
            if j.next_skip().is_err() {
                break;
            }
        }
        writeln!(w, "{:?} {}", j.finish(), j.current_index()).unwrap();
    }
    for partial in [PartialMode::Off, PartialMode::On, PartialMode::TrailingStrings] {
        let mut scratch = JsonValueScratch::new();
        let res = J::parse_with_config(d, false, partial);
        writeln!(
            w,
            "{:?} {:?} {:?}",
            res,
            J::parse_owned(d, false, partial),
            scratch.parse(d, false, partial)
        )
        .unwrap();
    }
    writeln!(
        w,
        "{:?} {:?} {:?}",
        jiter::serde::from_slice::<Project>(d),
        jiter::serde::from_slice::<Reject>(d),
        jiter::serde::from_slice::<IgnoredAny>(d)
    )
    .unwrap();
}
fn main() {
    let mut w = BufWriter::new(std::io::stdout().lock());
    let mut n = 0;
    for start in [
        br#"{"a""#.as_slice(),
        br#"{"x":1,"b""#,
        br#"{"\u0061""#,
        br#"{"x":{"a""#,
        br#"[{"x":false,"c""#,
    ] {
        for before in [b"".as_slice(), b" ", b"\t\r\n"] {
            for after in [b"".as_slice(), b" ", b"  ", b"\r\n\t"] {
                let mut x = [start, before, b":", after].concat();
                for ch in 0..=255 {
                    x.push(ch);
                    for suffix in [b"".as_slice(), br#"null}"#, br#""abc","a":true}}"#, br#"[1,2]}]"#] {
                        emit(&mut w, &[&x[..], suffix].concat());
                        n += 1;
                    }
                    x.pop();
                }
            }
        }
    }
    for s in [
        br#"{"a":"xyz","x":{"x":[1,{"a":"q\n"}]},"b":12}"#.as_slice(),
        br#"{"a" : "\uD834\uDD1E","a":{}}"#,
        br#"{"x":1,"a"   ,"b":2}"#,
    ] {
        for end in 0..=s.len() {
            emit(&mut w, &s[..end]);
            n += 1;
        }
    }
    for count in 0..=33 {
        for &ch in b" \t\r\n" {
            let ws = vec![ch; count];
            for lead in [b"".as_slice(), b"\n", b"\r\n", b" \n\t"] {
                for last in [
                    b"".as_slice(),
                    b"\0",
                    b"\x0b",
                    b"\x0c",
                    b"\x1f",
                    b"\xff",
                    b" ",
                    b"\t\r\n",
                ] {
                    let x = [lead, &ws[..], last].concat();
                    for (a, b) in [
                        (b"[1,".as_slice(), b"2]".as_slice()),
                        (b"[1,", b"]"),
                        (br#"{"a":true,"#, br#""b":1}"#),
                        (br#"{"a":true,"#, b"}"),
                        (br#"{"a":true,"#, b""),
                        (b"", b"null"),
                        (b"false", b""),
                    ] {
                        emit(&mut w, &[a, &x[..], b].concat());
                        n += 1;
                    }
                }
            }
        }
    }
    for len in 0..=65 {
        let key = vec![b'A'; len];
        for prefix in [br#" {""#.as_slice(), br#"{"x":null,""#, br#"{"\u0078":"\n",""#] {
            for i in 0u8..=255 {
                let b = [prefix, &key, &[i], br#"" : true, "b": 7}"#].concat();
                emit(&mut w, &b);
                n += 1;
            }
            for mid in [
                br#""#.as_slice(),
                br#"\n"#,
                br#"\u0000"#,
                br#"\u0041"#,
                br#"\uD801\uDC37"#,
                br#"\""#,
                br#"\\"#,
                br#"\uD801"#,
                br#"\uDC37"#,
                br#"\uD801\u00g1"#,
                br#"\uDC"#,
                br#"\q"#,
                "🧪".as_bytes(),
                "汉字".as_bytes(),
                b"\xe2\x84",
                b"\xff\xfe",
                b"\xed\xa0\x80",
                b"\xc0\x80",
                b"\x7f",
            ] {
                for tail in [
                    b"".as_slice(),
                    br#"""#,
                    br#"":"#,
                    br#"":false}"#,
                    br#"" :null, "b":42}"#,
                    br#"" , "c":false}"#,
                    br#"" :"foo","a":"\u0061","z":[{},[]]}"#,
                ] {
                    let b = [prefix, &key, mid, tail].concat();
                    emit(&mut w, &b);
                    n += 1;
                }
            }
        }
    }
    for len in [67, 127, 128, 129, 253, 256, 1024, 8193] {
        let key = vec![b'k'; len];
        for mid in [b"".as_slice(), br#"\u0061"#, b"\xf0\x9f\x90\x8d", b"\x80", br#"\q"#] {
            emit(
                &mut w,
                &[br#"{"first":1,""#.as_slice(), &key, mid, br#"":0,"after":true}"#].concat(),
            );
            n += 1;
        }
    }
    for width in 0..=66 {
        let lead = vec![b'\t'; width];
        for c in 0..=255 {
            let b = [b"{\r\n".as_slice(), &lead, &[c], b"    \"a\": \"test\", \"b\":1}"].concat();
            emit(&mut w, &b);
            n += 1;
        }
    }
    let transitions = n;
    // Exercise every byte offset in the first vector and all positions in a later
    // vector. Include normal terminators, escaped quotes, surrogate pairs, invalid
    // UTF-8, controls and truncated sequences for both values and keys.
    for pre in 0..16 {
        for gap in 0..32 {
            let prefix = vec![b'A'; pre];
            let spaces = vec![b'x'; 16 + gap];
            for first in ["文".as_bytes(), "🙂".as_bytes(), b"\xf0\x90\x80", b"\xff"] {
                for last in [
                    b"".as_slice(),
                    b"\n",
                    b"\x1f",
                    b"\x80",
                    b"\xc2",
                    b"\xe2\x84",
                    br#"\n"#,
                    br#"\u0041"#,
                    br#"\uDD1E"#,
                    br#"\uD83D\uDE42"#,
                    br#"\q"#,
                    "ü".as_bytes(),
                    b"\\",
                    b"\\\"",
                ] {
                    let s = [&prefix[..], first, &spaces[..], last].concat();
                    for x in [
                        [br#"{"a":""#.as_slice(), &s, br#""}"#].concat(),
                        [br#"{"a":""#.as_slice(), &s].concat(),
                        [br#"{"key":"abc",""#.as_slice(), &s, br#"":true}"#].concat(),
                    ] {
                        emit(&mut w, &x);
                        n += 1;
                    }
                }
            }
        }
    }
    eprintln!("CORRECT {} multibyte transitions", n - transitions);
    for k in std::env::args().skip(1) {
        let d = std::fs::read(k).unwrap();
        for i in [1, 5, 11, 17, 25, 30, 31] {
            let b = &d[..d.len() * i / 31];
            let mut j = Jiter::new(b);
            writeln!(w, "{:?} {}", j.next_skip(), j.current_index()).unwrap();
            for partial in [PartialMode::Off, PartialMode::On, PartialMode::TrailingStrings] {
                let r = J::parse_with_config(b, false, partial).map(|j| j.to_json());
                match r {
                    Ok(v) => w.write_all(&v).unwrap(),
                    Err(e) => writeln!(w, "{:?}", e).unwrap(),
                }
            }
            n += 1;
        }
    }
    eprintln!("CORRECT {} inputs", n);
}
