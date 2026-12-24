"""Manual, one-way Firefox searches. No saved browser profile or request logs."""
import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
LOG = ROOT / 'logs' / 'collection_log.csv'
API = '/api/v2/train/available'
FIELDS = 'response_filename collected_at_utc origin_code destination_code departure_date offer_count status sha256'.split()


def metadata(payload):
    body = json.loads(payload)
    result = body.get('result') if isinstance(body, dict) else None
    if not isinstance(result, dict):
        raise ValueError
    if result.get('isCompleted') is not True:
        return None
    rows = result.get('departing')
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError
    routes = {(r.get('orginCode') or r.get('originCode'), r.get('destinationCode'),
               (r.get('departureDateTime') or '')[:10]) for r in rows}
    origin, dest, date = next(iter(routes)) if len(routes) == 1 else ('', '', '')
    status = 'empty' if not rows else 'complete' if origin and dest and date else 'review'
    return [origin or '', dest or '', date, str(len(rows)), status, hashlib.sha256(payload).hexdigest()]


def save(payload, info):
    now = datetime.now(timezone.utc)
    RAW.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    path = RAW / now.strftime('search_%Y%m%dT%H%M%S%fZ.json')
    with path.open('xb') as f:
        f.write(payload)
    with LOG.open('a', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        if f.tell() == 0:
            writer.writerow(FIELDS)
        writer.writerow([path.name, now.isoformat(), *info])
    print('Saved:', path.name, '| Raw offers:', info[3], '|', info[4], flush=True)


def main():
    from playwright.sync_api import Error, sync_playwright
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=False)
        page = None
        try:
            page = browser.new_page()
            pending, stopped, done = [], [], set()

            def inspect(response):
                url = urlsplit(response.url)
                path = url.path.rstrip('/')
                api = (url.scheme == 'https' and url.hostname == 'ws.alibaba.ir' and
                       re.fullmatch(API + r'(?:/[^/]+)?', path))
                if response.status >= 400 and (api or response.request.is_navigation_request()):
                    stopped.append(response.status)
                elif api and path != API and response.request.method == 'GET' and response.status == 200:
                    pending.append((path, response))

            page.on('response', inspect)
            page.goto('https://www.alibaba.ir/', wait_until='domcontentloaded', timeout=60000)
            print('Manual searches: train, one way, one adult. Stay signed out. Wait for Saved each time. Close Firefox to end.')
            while not stopped and not page.is_closed():
                if not pending:
                    page.wait_for_timeout(250)
                    continue
                key, response = pending.pop(0)
                if key in done:
                    continue
                payload = response.body()
                info = metadata(payload)
                if info is not None and not stopped:
                    save(payload, info)
                    done.add(key)
            if stopped:
                raise SystemExit(f'Stopped: HTTP {stopped[0]}')
        except Error:
            if page is None or (browser.is_connected() and not page.is_closed()):
                raise SystemExit('Stopped: browser or response error.') from None
        finally:
            if browser.is_connected():
                browser.close()


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError):
        raise SystemExit('Stopped: unexpected JSON format.') from None
    except OSError:
        raise SystemExit('Storage error. Check raw files and log before continuing.') from None
