"""Capture one completed train search from a manual search in a fresh Firefox window."""
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Error, sync_playwright

RAW = Path(__file__).resolve().parents[1] / 'data' / 'raw'
API = '/api/v2/train/available'


def main():
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=False)
        try:
            context = browser.new_context()
            page = context.new_page()
            pending = []
            stopped = []

            def inspect(response):
                url = urlsplit(response.url)
                path = url.path.rstrip('/')
                if url.scheme != 'https' or url.hostname != 'ws.alibaba.ir':
                    return
                if path != API and not re.fullmatch(API + r'/[^/]+', path):
                    return
                if response.status >= 400:
                    stopped.append(response.status)
                elif response.request.method == 'GET' and response.status == 200 and path != API:
                    pending.append(response)

            context.on('response', inspect)
            home = page.goto('https://www.alibaba.ir/', wait_until='domcontentloaded', timeout=60000)
            if home and home.status >= 400:
                raise SystemExit(f'Stopped: HTTP {home.status}')
            print('Search once: Train, one way, one adult. Do not sign in. Timeout: 5 minutes.')
            deadline = time.monotonic() + 300
            while time.monotonic() < deadline:
                if stopped:
                    raise SystemExit(f'Stopped: train API HTTP {stopped[0]}')
                if not pending:
                    if not context.pages:
                        raise SystemExit('Browser closed.')
                    context.pages[-1].wait_for_timeout(250)
                    continue
                response = pending.pop(0)
                payload = response.body()
                body = json.loads(payload)
                result = body.get('result') if isinstance(body, dict) else None
                if not isinstance(result, dict) or result.get('isCompleted') is not True:
                    continue
                rows = result.get('departing')
                if not isinstance(rows, list):
                    raise SystemExit('Unexpected result format. Nothing saved.')
                if stopped:
                    raise SystemExit(f'Stopped: train API HTTP {stopped[0]}')
                stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
                RAW.mkdir(parents=True, exist_ok=True)
                dest = RAW / f'search_{stamp}.json'
                with dest.open('xb') as f:
                    f.write(payload)
                print('Saved:', dest.name, '| Raw offers:', len(rows))
                return
            raise SystemExit('Timed out: no completed train response. Nothing saved.')
        finally:
            browser.close()


if __name__ == '__main__':
    try:
        main()
    except (Error, ValueError):
        raise SystemExit('Browser or JSON error. Check Firefox installation and search format.') from None
