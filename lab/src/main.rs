use jiter::{Jiter, JsonValue as J};
use serde::{
    Deserialize, Deserializer,
    de::{IgnoredAny, MapAccess, SeqAccess, Visitor},
};
use std::{
    collections::HashMap,
    fmt,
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
fn obj<'a, 'b>(v: &'a J<'b>) -> &'a [(std::borrow::Cow<'b, str>, J<'b>)] {
    if let J::Object(x) = v { x } else { panic!() }
}
fn lookup<'a, 'b>(v: &'a J<'b>, k: &str) -> Option<&'a J<'b>> {
    obj(v).iter().find(|(n, _)| n == k).map(|x| &x.1)
}
fn jfull(d: &[u8], dep: bool) -> Sum {
    let v = J::parse(bb(d), false).unwrap();
    let mut s = Sum::default();
    if dep {
        let J::Array(a) = &v else { panic!() };
        for r in a.iter() {
            let Some(J::Str(x)) = lookup(r, "ImportPath") else {
                panic!()
            };
            s.add(x)
        }
    } else {
        for (_, r) in obj(lookup(&v, "packages").unwrap()) {
            if let Some(J::Str(x)) = lookup(r, "version") {
                s.add(x)
            } else {
                s.add("")
            }
        }
    }
    bb(&v);
    s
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
#[derive(Deserialize)]
struct Pkg<'a> {
    #[serde(rename = "ImportPath", borrow)]
    path: std::borrow::Cow<'a, str>,
}
#[derive(Deserialize)]
struct Row<'a> {
    #[serde(default, borrow)]
    version: std::borrow::Cow<'a, str>,
}
#[derive(Deserialize)]
struct Lock {
    packages: Sum,
}
struct Project;
impl<'de> Visitor<'de> for Project {
    type Value = Sum;
    fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str("packages")
    }
    fn visit_seq<A: SeqAccess<'de>>(self, mut a: A) -> Result<Sum, A::Error> {
        let mut s = Sum::default();
        while let Some(p) = a.next_element::<Pkg>()? {
            s.add(&p.path)
        }
        Ok(s)
    }
    fn visit_map<A: MapAccess<'de>>(self, mut m: A) -> Result<Sum, A::Error> {
        let mut s = Sum::default();
        while m.next_key::<IgnoredAny>()?.is_some() {
            s.add(&m.next_value::<Row>()?.version)
        }
        Ok(s)
    }
}
impl<'de> Deserialize<'de> for Sum {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
        d.deserialize_any(Project)
    }
}
use jiter::{NumberInt, Peek};
use serde::de::DeserializeSeed;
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
        _ => {
            match j.known_number(p).unwrap(){jiter::NumberAny::Int(NumberInt::Int(i))=>s.add(10+i as u64),jiter::NumberAny::Float(x)=>s.add(10+x.to_bits()),_=>panic!()}
        }
    }
}
struct Seed<'a>(&'a mut S);
impl<'de> DeserializeSeed<'de> for Seed<'_> {
    type Value = ();
    fn deserialize<D: Deserializer<'de>>(self, d: D) -> Result<(), D::Error> {
        d.deserialize_any(self)
    }
}
impl<'de> Visitor<'de> for Seed<'_> {
    type Value = ();
    fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str("JSON token")
    }
    fn visit_seq<A: SeqAccess<'de>>(self, mut a: A) -> Result<(), A::Error> {
        self.0.add(5);
        while a.next_element_seed(Seed(self.0))?.is_some() {}
        Ok(())
    }
    fn visit_map<A: MapAccess<'de>>(self, mut a: A) -> Result<(), A::Error> {
        self.0.add(6);
        while a.next_key_seed(Seed(self.0))?.is_some() {
            a.next_value_seed(Seed(self.0))?;
        }
        Ok(())
    }
    fn visit_str<E>(self, x: &str) -> Result<(), E> {
        self.0.string(x);
        Ok(())
    }
    fn visit_bool<E>(self, x: bool) -> Result<(), E> {
        self.0.add(2 + x as u64);
        Ok(())
    }
    fn visit_unit<E>(self) -> Result<(), E> {
        self.0.add(1);
        Ok(())
    }
    fn visit_f64<E>(self, x: f64) -> Result<(), E> {
        self.0.add(10 + x.to_bits());
        Ok(())
    }
    fn visit_u64<E>(self, x: u64) -> Result<(), E> {
        self.0.add(10 + x);
        Ok(())
    }
    fn visit_i64<E>(self, x: i64) -> Result<(), E> {
        self.0.add(10 + x as u64);
        Ok(())
    }
}
fn hash(v: &str) -> u64 {
    v.bytes()
        .fold(2166136261u64, |x, b| (x ^ b as u64).wrapping_mul(16777619))
}
fn jp(d: &[u8], idx: usize, key: &str, go: bool) -> u64 {
    let mut j = Jiter::new(d);
    if go {
        j.next_array().unwrap();
        for _ in 0..idx {
            j.next_skip().unwrap();
            j.array_step().unwrap();
        }
    } else {
        let mut k = j.next_object().unwrap();
        while k != Some("packages") {
            j.next_skip().unwrap();
            k = j.next_key().unwrap();
        }
        let mut k = j.next_object().unwrap();
        while k != Some(key) {
            j.next_skip().unwrap();
            k = j.next_key().unwrap();
        }
    }
    let field = if go { "ImportPath" } else { "version" };
    let mut k = j.next_object().unwrap();
    while k != Some(field) {
        j.next_skip().unwrap();
        k = j.next_key().unwrap();
    }
    hash(j.next_str().unwrap())
}

fn read_records(j:&mut Jiter<'_>,field:&str,s:&mut Sum) {
    let mut row=j.next_array().unwrap();
    while row.is_some() {
        jrow(j,field,s);
        row=j.array_step().unwrap();
    }
}
fn proj(d:&[u8],root:&str,field:&str)->Sum {
    let mut s=Sum::default();
    let mut j=Jiter::new(d);
    if root.is_empty(){read_records(&mut j,field,&mut s);}
    else{
        let mut key=j.next_object().unwrap();
        while let Some(k)=key {
            if k==root {read_records(&mut j,field,&mut s)}
            else {j.next_skip().unwrap()}
            key=j.next_key().unwrap();
        }
    }
    j.finish().unwrap();
    s
}
mod case_twitter {
    use super::*;
    #[derive(Deserialize)]
    struct Record<'a> {
        #[serde(rename="text",borrow)]
        entry: std::borrow::Cow<'a,str>,
    }
    struct Batch(Sum);
    struct Records;
    impl<'de> Visitor<'de> for Records {
        type Value=Batch;
        fn expecting(&self,f:&mut fmt::Formatter)->fmt::Result { f.write_str("records") }
        fn visit_seq<A: SeqAccess<'de>>(self, mut a:A)->Result<Batch,A::Error> {
            let mut s=Sum::default();
            while let Some(r)=a.next_element::<Record<'de>>()? {s.add(&r.entry);}
            Ok(Batch(s))
        }
    }
    impl<'de> Deserialize<'de> for Batch {
        fn deserialize<D: Deserializer<'de>>(d:D)->Result<Self,D::Error>{ d.deserialize_seq(Records) }
    }
    #[derive(Deserialize)]
    struct Doc{ #[serde(rename="statuses")] batch:Batch }
    pub fn run(d:&[u8])->Sum{jiter::serde::from_slice::<Doc>(d).unwrap().batch.0}
}
mod case_metadata {
    use super::*;
    #[derive(Deserialize)]
    struct Record<'a> {
        #[serde(rename="name",borrow)]
        entry: std::borrow::Cow<'a,str>,
    }
    struct Batch(Sum);
    struct Records;
    impl<'de> Visitor<'de> for Records {
        type Value=Batch;
        fn expecting(&self,f:&mut fmt::Formatter)->fmt::Result { f.write_str("records") }
        fn visit_seq<A: SeqAccess<'de>>(self, mut a:A)->Result<Batch,A::Error> {
            let mut s=Sum::default();
            while let Some(r)=a.next_element::<Record<'de>>()? {s.add(&r.entry);}
            Ok(Batch(s))
        }
    }
    impl<'de> Deserialize<'de> for Batch {
        fn deserialize<D: Deserializer<'de>>(d:D)->Result<Self,D::Error>{ d.deserialize_seq(Records) }
    }
    #[derive(Deserialize)]
    struct Doc{ #[serde(rename="packages")] batch:Batch }
    pub fn run(d:&[u8])->Sum{jiter::serde::from_slice::<Doc>(d).unwrap().batch.0}
}
mod case_iso {
    use super::*;
    #[derive(Deserialize)]
    struct Record<'a> {
        #[serde(rename="name",borrow)]
        entry: std::borrow::Cow<'a,str>,
    }
    struct Batch(Sum);
    struct Records;
    impl<'de> Visitor<'de> for Records {
        type Value=Batch;
        fn expecting(&self,f:&mut fmt::Formatter)->fmt::Result { f.write_str("records") }
        fn visit_seq<A: SeqAccess<'de>>(self, mut a:A)->Result<Batch,A::Error> {
            let mut s=Sum::default();
            while let Some(r)=a.next_element::<Record<'de>>()? {s.add(&r.entry);}
            Ok(Batch(s))
        }
    }
    impl<'de> Deserialize<'de> for Batch {
        fn deserialize<D: Deserializer<'de>>(d:D)->Result<Self,D::Error>{ d.deserialize_seq(Records) }
    }
    #[derive(Deserialize)]
    struct Doc{ #[serde(rename="639-3")] batch:Batch }
    pub fn run(d:&[u8])->Sum{jiter::serde::from_slice::<Doc>(d).unwrap().batch.0}
}
mod case_perfmon {
    use super::*;
    #[derive(Deserialize)]
    struct Record<'a> {
        #[serde(rename="EventName",borrow)]
        entry: std::borrow::Cow<'a,str>,
    }
    struct Batch(Sum);
    struct Records;
    impl<'de> Visitor<'de> for Records {
        type Value=Batch;
        fn expecting(&self,f:&mut fmt::Formatter)->fmt::Result { f.write_str("records") }
        fn visit_seq<A: SeqAccess<'de>>(self, mut a:A)->Result<Batch,A::Error> {
            let mut s=Sum::default();
            while let Some(r)=a.next_element::<Record<'de>>()? {s.add(&r.entry);}
            Ok(Batch(s))
        }
    }
    impl<'de> Deserialize<'de> for Batch {
        fn deserialize<D: Deserializer<'de>>(d:D)->Result<Self,D::Error>{ d.deserialize_seq(Records) }
    }
    pub fn run(d:&[u8])->Sum{jiter::serde::from_slice::<Batch>(d).unwrap().0}
}
mod case_qgis {
    use super::*;
    #[derive(Deserialize)]
    struct Record<'a> {
        #[serde(rename="name",borrow)]
        entry: std::borrow::Cow<'a,str>,
    }
    struct Batch(Sum);
    struct Records;
    impl<'de> Visitor<'de> for Records {
        type Value=Batch;
        fn expecting(&self,f:&mut fmt::Formatter)->fmt::Result { f.write_str("records") }
        fn visit_seq<A: SeqAccess<'de>>(self, mut a:A)->Result<Batch,A::Error> {
            let mut s=Sum::default();
            while let Some(r)=a.next_element::<Record<'de>>()? {s.add(&r.entry);}
            Ok(Batch(s))
        }
    }
    impl<'de> Deserialize<'de> for Batch {
        fn deserialize<D: Deserializer<'de>>(d:D)->Result<Self,D::Error>{ d.deserialize_seq(Records) }
    }
    pub fn run(d:&[u8])->Sum{jiter::serde::from_slice::<Batch>(d).unwrap().0}
}
mod case_arm64 {
    use super::*;
    #[derive(Deserialize)]
    struct Record<'a> {
        #[serde(rename="Name",borrow)]
        entry: std::borrow::Cow<'a,str>,
    }
    struct Batch(Sum);
    struct Records;
    impl<'de> Visitor<'de> for Records {
        type Value=Batch;
        fn expecting(&self,f:&mut fmt::Formatter)->fmt::Result { f.write_str("records") }
        fn visit_seq<A: SeqAccess<'de>>(self, mut a:A)->Result<Batch,A::Error> {
            let mut s=Sum::default();
            while let Some(r)=a.next_element::<Record<'de>>()? {s.add(&r.entry);}
            Ok(Batch(s))
        }
    }
    impl<'de> Deserialize<'de> for Batch {
        fn deserialize<D: Deserializer<'de>>(d:D)->Result<Self,D::Error>{ d.deserialize_seq(Records) }
    }
    pub fn run(d:&[u8])->Sum{jiter::serde::from_slice::<Batch>(d).unwrap().0}
}
mod case_subdivision {
    use super::*;
    #[derive(Deserialize)]
    struct Record<'a> {
        #[serde(rename="name",borrow)]
        entry: std::borrow::Cow<'a,str>,
    }
    struct Batch(Sum);
    struct Records;
    impl<'de> Visitor<'de> for Records {
        type Value=Batch;
        fn expecting(&self,f:&mut fmt::Formatter)->fmt::Result { f.write_str("records") }
        fn visit_seq<A: SeqAccess<'de>>(self, mut a:A)->Result<Batch,A::Error> {
            let mut s=Sum::default();
            while let Some(r)=a.next_element::<Record<'de>>()? {s.add(&r.entry);}
            Ok(Batch(s))
        }
    }
    impl<'de> Deserialize<'de> for Batch {
        fn deserialize<D: Deserializer<'de>>(d:D)->Result<Self,D::Error>{ d.deserialize_seq(Records) }
    }
    #[derive(Deserialize)]
    struct Doc{ #[serde(rename="3166-2")] batch:Batch }
    pub fn run(d:&[u8])->Sum{jiter::serde::from_slice::<Doc>(d).unwrap().batch.0}
}
fn projected(d:&[u8],label:&str,mode:&str)->Sum{ match label {
    "twitter" => if mode=="jD" {proj(d,"statuses","text")}else{case_twitter::run(d)},
    "metadata" => if mode=="jD" {proj(d,"packages","name")}else{case_metadata::run(d)},
    "iso" => if mode=="jD" {proj(d,"639-3","name")}else{case_iso::run(d)},
    "perfmon" => if mode=="jD" {proj(d,"","EventName")}else{case_perfmon::run(d)},
    "qgis" => if mode=="jD" {proj(d,"","name")}else{case_qgis::run(d)},
    "arm64" => if mode=="jD" {proj(d,"","Name")}else{case_arm64::run(d)},
    "subdivision" => if mode=="jD" {proj(d,"3166-2","name")}else{case_subdivision::run(d)},
    _=>unreachable!(),
}}
fn main() {
    let mut docs = HashMap::new();
    for l in io::stdin().lock().lines() {
        let line = l.unwrap();
        let mut w = line.split_whitespace();
        let m = w.next().unwrap();
        let k = w.next().unwrap();
        let it: usize = w.next().unwrap().parse().unwrap();
        let idx: usize = w.next().unwrap().parse().unwrap();
        let key = w.next().unwrap();
        let dep = k == "go";
        let data = docs
            .entry(k.to_owned())
            .or_insert_with(|| std::fs::read(format!("data/{k}.json")).unwrap());
        let mut ns = 0;
        let mut z = 0u64;
        let mut s = S::default();
        for _ in 0..it {
            let start = Instant::now();
            let d = bb(data.as_slice());
            s = S::default();
            match m {
                "jD" | "jF" | "jS" => {
                    let r = if !matches!(k, "vscode"|"electron"|"go"|"bitwarden") {projected(d,k,m)} else {match m {
                        "jD" => jd(d, dep),
                        "jF" => jfull(d, dep),
                        "jS" => {
                            if dep {
                                jiter::serde::from_slice::<Sum>(d).unwrap()
                            } else {
                                jiter::serde::from_slice::<Lock>(d).unwrap().packages
                            }
                        }
                        _ => unreachable!(),
                    }};
                    s = S {
                        rows: r.rows,
                        n: r.n,
                        h: r.h,
                    };
                }
                "jQ" => {
                    s = S {
                        rows: 1,
                        n: 1,
                        h: jp(d, idx, key, dep),
                    }
                }
                "skip" => {
                    let mut j = Jiter::new(d);
                    j.next_skip().unwrap();
                    j.finish().unwrap();
                    s.h=bb(j.current_index()) as u64;
                }
                "dom" => {
                    drop(bb(J::parse(d,false).unwrap()));
                    s.h=d.len() as u64;
                }
                "jW" => {
                    let mut j = Jiter::new(d);
                    let q = j.peek().unwrap();
                    walk(&mut j, q, &mut s);
                    j.finish().unwrap();
                }
                "jV" => {
                    let mut de = jiter::serde::JiterDeserializer::new(d);
                    Seed(&mut s).deserialize(&mut de).unwrap();
                    de.finish().unwrap();
                }
                _ => unreachable!(),
            }
            z = z.wrapping_add(bb(s.h));
            ns += start.elapsed().as_nanos();
        }
        println!("{ns} {} {} {} {z}", s.rows, s.n, s.h);
    }
}
