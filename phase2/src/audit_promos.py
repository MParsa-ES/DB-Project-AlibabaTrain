"""Offline promo audit: no raw text or identifiers printed."""
import csv, json, unicodedata
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1]/'data'
files = {}
for p in (root/'raw').rglob('*.json'):
    if p.name in files:
        raise ValueError('Ambiguous raw filename')
    files[p.name] = p
cache = {}
counts = Counter()
pairs = set()
seen = set()
invalid = 0
with (root/'processed/searches/observations.csv').open(encoding='utf-8-sig',newline='') as f:
    for r in csv.DictReader(f):
        name = Path(r['file']).name
        index = int(r['row'])-1
        if name not in cache:
            cache[name] = json.loads(files[name].read_text(encoding='utf-8-sig'))['result']['departing']
        if index < 0 or (name,index) in seen:
            raise ValueError('Invalid observation index')
        seen.add((name,index))
        entry = cache[name][index]
        if not r['proposalId'] or str(entry.get('proposalId')) != r['proposalId']:
            raise ValueError('Observation mismatch; check source snapshot')
        for text in entry.get('specialOfferTexts') or []:
            if not isinstance(text,str) or not text.strip():
                invalid += 1
                continue
            text = ' '.join(unicodedata.normalize('NFC',text).split())
            counts[text] += 1
            pairs.add((r['offer_id'],text))
print('Verified observations:',len(seen))
print('Raw promo items:',counts.total()+invalid,'Invalid:',invalid)
print('Distinct labels:',len(counts))
print('Offers with labels:',len({o for o,t in pairs}))
print('Distinct offer-label pairs:',len(pairs))
print('Top frequencies only:',[v for _,v in counts.most_common(10)])
