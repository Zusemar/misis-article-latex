"""Run with Python 3.10+; no external dependencies."""
import csv
from collections import Counter
from itertools import combinations, product
from pathlib import Path

nodes = range(9)
sites = [set(range(i, i + 3)) for i in (0, 3, 6)]
events = [site | {v} for site in sites for v in nodes if v not in site]
groups = [set(g) for g in combinations(nodes, 5)
          if max(len(site.intersection(g)) for site in sites) <= 2]


def calculate():
    # The slow node and the stopped node are distinct and ordered.
    late = [f | {w} for f in events for w in nodes if w not in f]
    timely = [sum(1 << i for i,f in enumerate(late) if len(g-f) >= 3)
              for g in groups]
    assert len(late) == 90
    sensitivity = Counter()
    masks = [sum(1 << i for i, failed in enumerate(events) if len(g - failed) >= 3)
             for g in groups]
    assert len(groups) == 81 and len(events) == 18
    assert all(m.bit_count() == 12 for m in masks)
    total, limited, profiles = Counter(), Counter(), Counter()
    for a, b, t in product(range(len(groups)), repeat=3):
        common = masks[a] & masks[b] & masks[t]
        k = common.bit_count()
        total[k] += 1
        if not groups[a] & groups[b] & groups[t]:
            limited[k] += 1
            used = len(groups[a] | groups[b] | groups[t])
            # Six consecutive bits for each failed site.
            counts = sorted(((common >> offset) & 63).bit_count() for offset in (0, 6, 12))
            profiles[used, k, *counts] += 1
            if used == 9:
                j = (timely[a] & timely[b] & timely[t]).bit_count()
                sensitivity[k,counts[0],j] += 1
    assert sum(total.values()) == 81**3
    assert total[0] == 162 and total[12] == 81
    assert 3 * sum(k*n for k,n in total.items()) == 16 * 81**3
    assert sum(limited.values()) == 56862 and max(limited) == 8
    return total, limited, profiles, sensitivity


def report(layout):
    """Return all physical scenarios, margins and blocking groups."""
    for i, site in enumerate(sites):
        for node in sorted(set(nodes) - site):
            margins = [len(g - site - {node}) - 3 for g in layout]
            blocked = [g for g,m in zip(('G1','G2','T'), margins) if m < 0]
            yield ('ABC'[i], 'ABC'[node//3]+str(node%3+1), *margins, ';'.join(blocked))


if __name__ == '__main__':
    total, limited, profiles, sensitivity = calculate()
    with Path(__file__).with_name('slow.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['K','H','timely_of_90','layouts'])
        for key,count in sorted(sensitivity.items()):
            writer.writerow([*key,count])
    with Path(__file__).with_name('profiles.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['used','K','min','middle','max','layouts'])
        for key,count in sorted(profiles.items()):
            writer.writerow([*key,count])
    examples = {
        'max_total': [{2,4,5,7,8}, {1,3,5,6,8}, {0,3,4,6,7}],
        'balanced': [{2,4,5,7,8}, {1,2,3,6,8}, {0,1,3,5,7}],
    }
    with Path(__file__).with_name('stops.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['layout','site','node','G1','G2','T','blocked'])
        for name,layout in examples.items():
            for row in report(layout):
                writer.writerow([name,*row])
    with Path(__file__).with_name('distribution.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['K', 'capacity_3', 'capacity_2'])
        for k in range(13):
            writer.writerow([k, total[k], limited[k]])
    print('Layouts:', sum(total.values()), sum(limited.values()))
