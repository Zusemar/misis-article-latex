"""One-at-a-time vs simultaneous maintenance. Python 3.10+."""
import csv
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path

nodes = set(range(9))
domains = [set(range(i, i + 3)) for i in (0, 3, 6)]
groups = [set(c) for c in combinations(nodes, 5)
          if all(len(d.intersection(c)) <= 2 for d in domains)]


def masks(domain):
    # Bit j corresponds to subset j of the six remaining nodes.
    remaining = sorted(nodes - domain)
    subsets = [{v for i,v in enumerate(remaining) if j & (1 << i)}
               for j in range(64)]
    valid = [sum(1 << j for j,s in enumerate(subsets) if len(g-domain-s) >= 3)
             for g in groups]
    sizes = [sum(1 << j for j,s in enumerate(subsets) if len(s)==k) for k in range(7)]
    return valid, sizes


def check_example():
    # 0..8 = A1,A2,A3,B1,B2,B3,C1,C2,C3
    for replica, expected in [(6, [(5,7),(7,8)]), (7, [])]:
        layout = [{0,1,3,4,6}, {0,3,4,6,7}, {2,3,5,replica,8}]
        assert all(g in groups for g in layout) and set.union(*layout) == nodes
        for i, site in enumerate(domains):
            def safe(stops):
                return all(len(g-site-set(stops)) >= 3 for g in layout)
            singles = [v for v in sorted(nodes-site) if safe([v])]
            assert singles == [[5,7,8], [], [1]][i]
            pairs = [p for p in combinations(singles,2) if safe(p)]
            assert pairs == (expected if i == 0 else [])
            assert not any(safe(p) for p in combinations(singles,3))


def run():
    check_example()
    tables = [masks(d) for d in domains]
    hist = Counter()
    by_profile = defaultdict(Counter)
    for a,b,c in product(range(len(groups)), repeat=3):
        x,y,z = groups[a],groups[b],groups[c]
        if x|y|z != nodes:
            continue
        limit = 3 if x & y & z else 2
        signature, maxima = [], []
        for valid, sizes in tables:
            allowed = valid[a] & valid[b] & valid[c]
            singles = (allowed & sizes[1]).bit_count()
            batch = max(k for k in range(7) if allowed & sizes[k])
            assert (singles == 0) == (batch == 0)
            assert batch <= singles and (6-batch)*limit >= 9
            hist[limit,singles,batch] += 1
            signature.append(allowed & sizes[1])
            maxima.append(batch)
        if limit == 3:
            by_profile[tuple(signature)][tuple(maxima)] += 1
    summary = Counter()
    for signature, outcomes in by_profile.items():
        key = (min(mask.bit_count() for mask in signature), int(len(outcomes)>1))
        summary[key,'profiles'] += 1
        summary[key,'layouts'] += sum(outcomes.values())
    with Path(__file__).with_name('ambiguity.csv').open('w',newline='') as f:
        out = csv.writer(f)
        out.writerow(['H','multiple_batch_vectors','profiles','layouts'])
        for key in sorted({k for k,_ in summary}):
            out.writerow([*key,summary[key,'profiles'],summary[key,'layouts']])
    assert sum(v for (l,_,_),v in hist.items() if l == 2) == 45198*3
    assert hist[3,3,1] == 60264 and hist[3,3,2] == 58320
    assert sum(n for (l,k,b),n in hist.items() if l == 2 and k > 1 and b == 1) == 39528
    with (Path(__file__).with_name('maintenance_batches.csv')).open('w',newline='') as f:
        out = csv.writer(f)
        out.writerow(['actual_peak_groups_per_node','single_candidates','max_simultaneous','layout_domain_pairs'])
        for key,value in sorted(hist.items()):
            out.writerow([*key,value])
    print(sorted(hist.items()))


if __name__ == '__main__':
    run()
