"""Offline structural inventory. Never prints response values or filenames."""
import json
from collections import Counter
from pathlib import Path


def scan(root):
    stats = Counter()
    groups = Counter()
    files = Counter()
    aliases = {'departing':'departing','returning':'returning','departingprebuy':'prebuy',
               'departingalternativeroute':'alternative','returnalternativeroute':'alternative',
               'badges':'badges','foodoffertexts':'food texts','specialoffertexts':'promo texts'}

    def visit(node, key, seen):
        if isinstance(node, dict):
            for k,v in node.items():
                visit(v,k.lower(),seen)
        elif isinstance(node,list) and node:
            label = aliases.get(key)
            if not label:
                if any(s in key for s in ('station','route','stop','step','path','itiner')):
                    label = 'possible stops'
                elif any(s in key for s in ('service','amenit','property','properties','policy','refund','cancel')):
                    label = 'possible details'
                else:
                    label = 'other arrays'
            groups[label] += len(node)
            seen.add(label)
            for item in node:
                visit(item,'',seen)

    for path in root.rglob('*.json'):
        stats['JSON files'] += 1
        try:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
        except (OSError,ValueError):
            stats['unreadable'] += 1
            continue
        result = data.get('result') if isinstance(data,dict) else None
        if isinstance(result,dict) and isinstance(result.get('departing'),list):
            stats['search responses'] += 1
        seen = set()
        visit(data,'',seen)
        files.update(seen)
    print(dict(stats))
    print('Nonempty arrays: files / raw items (NOT unique records)')
    for label,n in groups.most_common():
        print(f'{label}: {files[label]} / {n}')


if __name__ == '__main__':
    scan(Path(__file__).resolve().parents[1]/'data'/'raw')
