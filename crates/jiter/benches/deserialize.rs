mod documents;
mod payloads;

use std::hint::black_box;

use codspeed_criterion_compat::{Criterion, criterion_group, criterion_main};
use serde::de::DeserializeOwned;

fn document<T: DeserializeOwned + PartialEq>(c: &mut Criterion, name: &str) {
    let data = std::fs::read(format!("./benches/{name}.json")).unwrap();
    let expected = serde_json::from_slice::<T>(&data).unwrap();
    assert!(jiter::serde::from_slice::<T>(&data).unwrap() == expected);
    drop(expected);

    c.bench_function(&format!("deserialize_{name}_jiter_serde"), |b| {
        b.iter(|| jiter::serde::from_slice::<T>(black_box(&data)).unwrap());
    });
}

fn deserialize(c: &mut Criterion) {
    documents::prepare();
    document::<payloads::twitter::Twitter>(c, "twitter");
    document::<payloads::citm_catalog::CitmCatalog>(c, "citm_catalog");
    document::<payloads::canada::Canada>(c, "canada");
}

criterion_group!(benches, deserialize);
criterion_main!(benches);
