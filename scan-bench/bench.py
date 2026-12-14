import os, sys, csv, random, subprocess as sp, statistics as st
from pathlib import Path

os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
tag, n, *modes = sys.argv[1:]
names = os.getenv(
    "CASES",
    "true_object medium_response twitter citm_catalog canada true_array string_array unicode_dense short_numbers H-4 U-4",
).split()
files = [
    Path("src/crates/jiter/benches", x + ".json")
    if not x.endswith("-4")
    else Path(x + ".bin")
    for x in names
]
rng = random.Random(123)
ps = {
    m: sp.Popen(["bin/" + m, *files], stdin=sp.PIPE, stdout=sp.PIPE, text=True)
    for m in modes
}


def run(m, j):
    p = ps[m]
    print(j, file=p.stdin, flush=True)
    t, r, c = map(int, p.stdout.readline().split())
    return t / r, (r, c)


data = {m: {x: [] for x in names} for m in modes}
try:
    with open("results/" + tag + ".csv", "w") as f:
        w = csv.writer(f)
        w.writerow(["round", "model", "case", "ns", "reps", "checksum", "bytes"])
        for i in range(-2, int(n)):
            for j, x in enumerate(names):
                order = modes.copy()
                if len(order) > 2:
                    rng.shuffle(order)
                elif (i + j) % 2:
                    order.reverse()
                check = set()
                for m in order:
                    t, s = run(m, j)
                    check.add(s)
                    if i >= 0:
                        w.writerow([i, m, x, t, *s, files[j].stat().st_size])
                        data[m][x].append(t)
                assert len(check) == 1
            f.flush()
finally:
    for p in ps.values():
        p.stdin.close()
        p.wait()


def size(m):
    return int(
        next(
            x
            for x in sp.check_output(["size", "-A", "bin/" + m], text=True).splitlines()
            if x.startswith(".text ")
        ).split()[1]
    )


print("name .text_diff", *names)
for m in modes:
    diff = [
        (st.median(a / b for a, b in zip(data[modes[0]][x], data[m][x])) - 1) * 100
        for x in names
    ]
    print(
        f"{m:11} {size(m) - size(modes[0]):+5}",
        *[f"{x:+5.1f}" for x in diff],
        flush=True,
    )
