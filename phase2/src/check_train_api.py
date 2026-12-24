import argparse
import time
from datetime import date
from urllib.parse import quote
import requests

URL = 'https://ws.alibaba.ir/api/v2/train/available'


def call(method, url, **kwargs):
    try:
        response = requests.request(method, url, timeout=(8, 25), allow_redirects=False, **kwargs)
    except requests.RequestException as exc:
        raise SystemExit(f'{method}: {type(exc).__name__}') from None
    print(f'{method}: HTTP {response.status_code}')
    if response.status_code != 200:
        raise SystemExit('Stopped: unexpected HTTP status.')
    try:
        body = response.json()
    except ValueError:
        raise SystemExit('Stopped: not JSON.') from None
    if not isinstance(body, dict) or body.get('success') is False or not isinstance(body.get('result'), dict):
        raise SystemExit('Stopped: API error or unexpected response.')
    return body['result']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('departure', type=date.fromisoformat)
    day = parser.parse_args().departure
    if day < date.today():
        parser.error('Choose a current or future date.')
    payload = {'departureDate': day.isoformat(), 'origin': 'IFN', 'destination': 'MHD',
               'passengerCount': 1, 'isExclusiveCompartment': False, 'ticketType': 'Family'}
    rid = call('POST', URL, json=payload).get('requestId')
    if not isinstance(rid, (str, int)) or not rid or str(rid) in ('.', '..'):
        raise SystemExit('Stopped: missing or invalid request ID.')
    time.sleep(3)
    result = call('GET', URL + '/' + quote(str(rid), safe=''))
    print('Completed:', result.get('isCompleted') is True)
    offers = result.get('departing')
    print('Raw offers:', len(offers) if isinstance(offers, list) else 'unavailable')


if __name__ == '__main__':
    main()
