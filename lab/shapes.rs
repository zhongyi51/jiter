// Models for a separate consumer. Deserialize the selected schema, skip undeclared fields.
#![allow(dead_code, non_snake_case)]
use serde::Deserialize;
use std::{collections::BTreeMap, hint::black_box};

#[derive(Deserialize)]
struct Package {
    name: Option<String>,
    version: Option<String>,
    integrity: Option<String>,
    resolved: Option<String>,
    dev: Option<bool>,
    dependencies: Option<BTreeMap<String, String>>,
}
#[derive(Deserialize)]
struct Lock {
    packages: BTreeMap<String, Package>,
}

#[derive(Deserialize)]
struct Dependency {
    Dir: String,
    ImportPath: String,
    Name: String,
    Doc: Option<String>,
    Standard: bool,
    GoFiles: Option<Vec<String>>,
    Imports: Option<Vec<String>>,
    Deps: Option<Vec<String>>,
}
#[derive(Deserialize)]
struct User {
    id: u64,
    name: String,
    screen_name: String,
    description: Option<String>,
    followers_count: u64,
}
#[derive(Deserialize)]
struct Status {
    created_at: String,
    id: u64,
    text: String,
    source: String,
    truncated: bool,
    in_reply_to_status_id: Option<u64>,
    user: User,
    retweet_count: u32,
    favorite_count: u32,
}
#[derive(Deserialize)]
struct Feed {
    statuses: Vec<Status>,
}
#[derive(Deserialize)]
struct Instruction {
    Name: String,
    Bits: String,
    Arch: String,
    Syntax: String,
    Code: String,
    Alias: String,
}
#[derive(Deserialize)]
struct Counter {
    EventCode: String,
    UMask: String,
    EventName: String,
    BriefDescription: String,
    PublicDescription: String,
    Counter: String,
    CounterHTOff: String,
    SampleAfterValue: String,
}
#[derive(Deserialize)]
struct Car {
    Name: String,
    Miles_per_Gallon: Option<f64>,
    Cylinders: u32,
    Displacement: f64,
    Horsepower: Option<u32>,
    Weight_in_lbs: u32,
    Acceleration: f64,
    Year: String,
    Origin: String,
}
#[derive(Deserialize)]
struct Emoji {
    name: String,
    unified: String,
    short_name: String,
    short_names: Vec<String>,
    image: String,
    category: String,
    subcategory: String,
    sheet_x: usize,
    sheet_y: usize,
    sort_order: usize,
}
#[derive(Deserialize)]
struct Message {
    message: String,
}

pub(super) fn load(doc: &str, data: &[u8]) -> u64 {
    fn parse<'d, T: Deserialize<'d>>(d: &'d [u8]) -> T {
        black_box(jiter::serde::from_slice(d).unwrap())
    }
    let len = match doc {
        "twitter" => parse::<Feed>(data).statuses.len(),
        "electron" | "vscode" | "bitwarden" => parse::<Lock>(data).packages.len(),
        "go" => parse::<Vec<Dependency>>(data).len(),
        "arm64" => parse::<Vec<Instruction>>(data).len(),
        "perfmon" => parse::<Vec<Counter>>(data).len(),
        "cars" => parse::<Vec<Car>>(data).len(),
        "emoji" => parse::<Vec<Emoji>>(data).len(),
        "ctzn" => parse::<BTreeMap<String, Message>>(data).len(),
        _ => unreachable!(),
    };
    len as u64
}
