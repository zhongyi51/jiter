import hashlib
import json
import random
from pathlib import Path

root = Path(__file__).resolve().parent / "typed"
data = root / "data"
data.mkdir(exist_ok=True)
cases = json.loads((root / "cases.json").read_text())

def encode(value):
    return json.dumps(value, separators=(",", ":")).encode()

def save(key, raw):
    assert hashlib.sha256(raw).hexdigest() == cases[key]["sha256"], key
    (data / (key + ".json")).write_bytes(raw)

def shuffled(value, rng):
    items = list(value.items())
    rng.shuffle(items)
    return dict(items)

rows = [dict(amount=(i % 1287 - 27) * 0.125, currency=["USD", "EUR", "CNY"][i % 3],
             account_id=f"ACC-{i:08}", memo=f"order {i} delivery scheduled today")
        for i in range(16384)]
batch = encode(dict(meta={"version": "2.0"}, transactions=rows))
save("batch", batch)
save("escape", batch.replace(b'"amount"', br'"a\u006dount"').replace(b'"memo"', br'"me\u006do"'))
rng = random.Random(327)
save("shuffle", encode(dict(meta={"version": "2.0"}, transactions=[shuffled(t, rng) for t in rows])))
rng = random.Random(27549)
save("rand32", encode([shuffled({f"sensor_{j:02d}": i + j for j in range(32)}, rng) for i in range(3072)]))
