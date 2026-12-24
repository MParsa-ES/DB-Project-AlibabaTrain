"""Offline validation of collector files, including legacy raw responses."""
import csv
from collect_searches import RAW, LOG, FIELDS, metadata


def main():
    logged, seen = {}, {}
    errors = total = duplicates = 0
    if LOG.exists():
        with LOG.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.reader(f)
            if next(reader, []) != FIELDS:
                raise SystemExit('Unexpected log header')
            for row in reader:
                if len(row) != len(FIELDS) or row[0] in logged:
                    raise SystemExit('Invalid or duplicate log entry')
                logged[row[0]] = row[2:]
    files = sorted(RAW.glob('*.json'))
    for path in files:
        expected = logged.pop(path.name, None)
        try:
            info = metadata(path.read_bytes())
            if info is None:
                raise ValueError
        except (OSError, ValueError, TypeError):
            print('Incomplete or unreadable:', path.name)
            errors += 1
            continue
        total += int(info[3])
        if expected is None:
            print('Unlogged (possibly legacy):', path.name)
        elif expected != info:
            print('Log mismatch:', path.name)
            errors += 1
        if info[-1] in seen:
            print('Identical bytes:', path.name, seen[info[-1]])
            duplicates += 1
        seen[info[-1]] = path.name
    print('Files:', len(files), '| Raw offers:', total, '| Exact repeats:', duplicates,
          '| Missing files:', len(logged), '| Errors:', errors)
    if errors or logged or not files:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
