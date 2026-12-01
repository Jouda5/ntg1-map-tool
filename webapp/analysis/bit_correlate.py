"""Search expandedDictionaryWord for bit fields that correlate with the OSM
road-class ordinal (1=motorway ... 5=service/track) established by
correlate_osm.py, to locate a NAVTEQ-style Functional Class field."""
import json
from collections import Counter, defaultdict

matched = json.load(open("/tmp/matched.json"))
print(f"{len(matched)} matched edges")


def spearman(xs, ys):
    n = len(xs)
    if n < 5:
        return 0.0

    def rank(vals):
        order = sorted(range(len(vals)), key=lambda i: vals[i])
        ranks = [0.0] * len(vals)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                ranks[order[k]] = avg
            i = j + 1
        return ranks

    rx, ry = rank(xs), rank(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    denx = sum((a - mx) ** 2 for a in rx) ** 0.5
    deny = sum((b - my) ** 2 for b in ry) ** 0.5
    return num / (denx * deny) if denx and deny else 0.0


ordinals = [m["ordinal"] for m in matched]
words = [m["expandedDictionaryWord"] for m in matched]

print("\n=== single-bit correlation with OSM class ordinal (|r| > 0.15) ===")
results = []
for bit in range(32):
    vals = [(w >> bit) & 1 for w in words]
    if len(set(vals)) < 2:
        continue
    r = spearman(vals, ordinals)
    results.append((abs(r), bit, r))
results.sort(reverse=True)
for absr, bit, r in results[:15]:
    print(f"bit {bit:2d}: r={r:+.3f}  (1-count={sum((w>>bit)&1 for w in words)}/{len(words)})")

print("\n=== multi-bit field correlation (width 2-5, any offset) with OSM class ordinal ===")
field_results = []
for width in range(2, 6):
    for offset in range(0, 32 - width + 1):
        mask = (1 << width) - 1
        vals = [(w >> offset) & mask for w in words]
        if len(set(vals)) < 2:
            continue
        r = spearman(vals, ordinals)
        field_results.append((abs(r), width, offset, r))
field_results.sort(reverse=True)
for absr, width, offset, r in field_results[:20]:
    print(f"width {width} @ bit {offset:2d}: r={r:+.3f}")

print("\n=== dictionaryIndex -> dominant OSM class (indices seen >= 8 times) ===")
by_index = defaultdict(list)
for m in matched:
    by_index[m["dictionaryIndex"]].append(m["cls"])
rows = []
for idx, classes in by_index.items():
    if len(classes) < 8:
        continue
    c = Counter(classes)
    top_cls, top_n = c.most_common(1)[0]
    purity = top_n / len(classes)
    rows.append((purity, idx, len(classes), top_cls, c.most_common(4)))
rows.sort(reverse=True)
for purity, idx, n, top_cls, breakdown in rows[:25]:
    print(f"dict[{idx:4d}] n={n:3d} purity={purity:.2f} dominant={top_cls:12s} {breakdown}")

print("\n=== best single field, detailed breakdown ===")
if field_results:
    _, width, offset, r = field_results[0]
    mask = (1 << width) - 1
    by_val = defaultdict(list)
    for m in matched:
        v = (m["expandedDictionaryWord"] >> offset) & mask
        by_val[v].append(m["cls"])
    for v in sorted(by_val):
        c = Counter(by_val[v])
        print(f"value {v:3d} (0b{v:0{width}b}) n={len(by_val[v]):4d}: {c.most_common(5)}")
