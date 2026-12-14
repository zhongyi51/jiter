from pathlib import Path
import json
import random

out = Path("src/crates/jiter/benches")
rng = random.Random(348)


def fixture(name, data):
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (out / (name + ".json")).write_text(text, encoding="utf-8")


lengths = sorted(list(range(16)) * 1024)
fixture("grouped", ["x" * n for n in lengths])
rng.shuffle(lengths)
fixture("shuffled", ["x" * n for n in lengths])
fixture("esc", ['abc"de', "q\\z", "\nr\t", 'a\\b"', "\u0007xyz", "标题\n字段", "🙂\r"] * 2500)
fixture("ascii1k", ["x" * 1024] * 256)
fixture("shortascii", ["a", "abc", "AAAAAAA", "abcd", "ab", "12345", "xyz"] * 3000)
fixture("paired", [("x" * 24 + "\n\n") * 12] * 800)
fixture("spaced", [("x" * 12 + "\n") * 24] * 800)
fixture("variable", ["".join("x" * rng.randint(1, 32) + rng.choice(['"', "\n", "\\"]) for _ in range(15)) + "end" for _ in range(1024)])
fixture("keys", [{"k" + str(i) + "x" * rng.randint(0, 25): i for i in range(12)} for _ in range(1500)])
