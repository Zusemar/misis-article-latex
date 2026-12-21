"""Direct validation via forbidden stops, independently of study.py."""
from collections import Counter, defaultdict
from itertools import product, combinations
from pathlib import Path
import csv

sites = {s: {s+str(i) for i in (1,2,3)} for s in "ABC"}
nodes = set.union(*sites.values())
choices = []
for single in sites.values():
    others = [s for s in sites.values() if s != single]
    for v, a, b in product(single, combinations(others[0],2), combinations(others[1],2)):
        g = {v,*a,*b}
        forbidden = {(s,n) for s,site in sites.items() if site != single for n in g-site}
        choices.append((g, forbidden))
assert len(choices) == 81
counts = [Counter(), Counter()]
profiles = Counter()
slow = Counter()
batches = Counter()
vectors = defaultdict(set)
frequency = Counter()
for (a,x),(b,y),(c,z) in product(choices,repeat=3):
    k = 18-len(x|y|z)
    counts[0][k] += 1
    if a | b | c == nodes:
        # Check each stopped subset against the per-group loss budget.
        peak = 3 if a & b & c else 2
        forbidden = x | y | z
        signature, maxima = [], []
        for s,site in sites.items():
            candidates = [v for v in nodes-site if (s,v) not in forbidden]
            # A group has at most one spare vote after a site outage.
            # Candidates are compatible iff their group memberships are disjoint.
            signatures = [sum(1<<j for j,g in enumerate((a,b,c)) if v in g)
                          for v in candidates]
            best = {0:0}
            for mask in signatures:
                for used,n in list(best.items()):
                    if not mask & used:
                        best[used|mask] = max(best.get(used|mask,0), n+1)
            size = max(best.values())
            batches[peak,len(candidates),size] += 1
            signature.append(frozenset(candidates))
            maxima.append(size)
        if peak == 3:
            vectors[tuple(signature)].add(tuple(maxima))
            frequency[tuple(signature)] += 1
    if all((v in a)+(v in b)+(v in c) <= 2 for v in nodes):
        counts[1][k] += 1
        forbidden = x | y | z
        sizes = sorted(6-sum(s == site for s,_ in forbidden) for site in sites)
        profiles[len(a | b | c),k,*sizes] += 1
        if a | b | c == nodes:
            # With one late node, just four nodes can provide timely votes.
            assert 4*2 < 3*3
            slow[k,sizes[0],0] += 1
summary = Counter()
for sig, values in vectors.items():
    key = min(map(len,sig)), int(len(values)>1)
    summary[key,0] += 1
    summary[key,1] += frequency[sig]
assert len(vectors) == 2667 and sum(frequency.values()) == 156816
assert sum(len(v)>1 for v in vectors.values()) == 810
assert all(not all(sig) for sig,v in vectors.items() if len(v)>1)
with Path(__file__).with_name('ambiguity.csv').open() as f:
    rows = [list(map(int,r)) for r in list(csv.reader(f))[1:]]
    assert sorted(rows) == [[*key, summary[key,0], summary[key,1]]
                            for key in sorted({k for k,_ in summary})]
with Path(__file__).with_name('maintenance_batches.csv').open() as f:
    rows = [list(map(int,r)) for r in list(csv.reader(f))[1:]]
    assert len(rows) == len(batches)
    assert batches == {tuple(row[:-1]): row[-1] for row in rows}
with Path(__file__).with_name('slow.csv').open() as f:
    rows = [list(map(int,r)) for r in list(csv.reader(f))[1:]]
    assert len(rows) == len(slow)
    assert slow == {tuple(row[:-1]): row[-1] for row in rows}
assert sum(slow.values()) * 90 == 4067820
with Path(__file__).with_name('profiles.csv').open() as f:
    rows = [list(map(int,r)) for r in list(csv.reader(f))[1:]]
    assert len(rows) == len(profiles)
    assert profiles == {tuple(row[:-1]): row[-1] for row in rows}
assert sum(n for key,n in profiles.items() if key[0]==9) == 45198
assert profiles[9,6,0,0,6] == 648 and profiles[9,3,1,1,1] == 2592
examples = {
    'max_total': ['A3 B2 B3 C2 C3','A2 B1 B3 C1 C3','A1 B1 B2 C1 C2'],
    'balanced': ['A3 B2 B3 C2 C3','A2 A3 B1 C1 C3','A1 A2 B1 B3 C2'],
}
with Path(__file__).with_name('stops.csv').open() as f:
    seen = set()
    for row in csv.DictReader(f):
        site, node = sites[row['site']], row['node']
        assert node in nodes-site
        seen.add((row['layout'], row['site'], node))
        blocked = []
        for label,replicas in zip(('G1','G2','T'),examples[row['layout']]):
            margin = 2 - len(set(replicas.split()) & (site|{node}))
            assert margin == int(row[label])
            if margin < 0:
                blocked.append(label)
        assert row['blocked'] == ';'.join(blocked)
    assert len(seen) == 36
with Path(__file__).with_name('distribution.csv').open() as f:
    rows = list(csv.reader(f))[1:]
    assert len(rows) == 13
    for i, count in enumerate(counts):
        assert count == Counter({int(r[0]): int(r[i+1]) for r in rows})
for expected, layout in [(0, ['A1 A2 B1 B2 C1','A1 A2 B3 C2 C3','A3 B1 B2 C2 C3']),
                         (8, ['A3 B2 B3 C2 C3','A3 B1 B3 C1 C3','A2 B1 B2 C1 C2'])]:
    groups = [set(g.split()) for g in layout]
    assert not set.intersection(*groups)
    assert sum(all(len(g-site-{n}) >= 3 for g in groups)
               for site in sites.values() for n in nodes-site) == expected
for placement, expected in [([1,1,1],(0,6)), ([2,2,1],(4,10))]:
    n = sum(placement)
    outcomes = [2*(n-lost-1)>n for lost in placement for _ in range(n-lost)]
    assert (sum(outcomes),len(outcomes)) == expected
print('OK: distributions, examples, single-group checks and batch sizes')
