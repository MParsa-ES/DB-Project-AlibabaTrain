"""Rebuild the phase 2 database from the collected local files."""
import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', required=True, help='Existing empty PostgreSQL database or connection string')
    parser.add_argument('--psql', default='psql', help='Path to the PostgreSQL psql executable')
    parser.add_argument('--orders', type=int, default=600000)
    parser.add_argument('--users', type=int, default=100000)
    parser.add_argument('--trains', type=int, default=100)
    parser.add_argument('--real-only', action='store_true', help='Do not generate synthetic records')
    args = parser.parse_args()

    if not args.real_only and not (1 <= args.orders <= 2000000 and 1 <= args.users <= args.orders and 1 <= args.trains <= 10000):
        parser.error('Require 1 <= orders <= 2000000, 1 <= users <= orders, and 1 <= trains <= 10000')

    psql = [args.psql, '-X', '-v', 'ON_ERROR_STOP=1', '-d', args.database]
    check = "SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname IN ('rail_real','rail_synthetic','train_stage')) OR EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f','S'));"
    occupied = subprocess.run(psql + ['-At', '-c', check], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
    if occupied != 'f':
        parser.exit(1, 'The target database is not empty; no files were generated and no database changes were made.\n')

    for script in ('audit_searches.py', 'extract.py', 'validate_locations.py', 'build_staging.py', 'build_real.py',
                   'extract_observation_details.py', 'build_observation_details.py', 'match_routes.py', 'build_stops.py'):
        subprocess.run([sys.executable, str(ROOT / 'phase2' / 'src' / script)], cwd=ROOT, check=True)

    subprocess.run(psql + ['-f', str(ROOT / 'phase2' / 'sql' / 'build_real.sql')], cwd=ROOT, check=True)
    for script in ('check_staging.sql', 'verify_real.sql'):
        subprocess.run(psql + ['-f', str(ROOT / 'phase2' / 'sql' / script)], cwd=ROOT, check=True)

    if not args.real_only:
        subprocess.run([sys.executable, str(ROOT / 'phase2' / 'generator' / 'generate_bulk.py'),
                        '--orders', str(args.orders), '--users', str(args.users), '--trains', str(args.trains)], cwd=ROOT, check=True)
        subprocess.run(psql + ['-f', str(ROOT / 'phase2' / 'data' / 'processed' / 'synthetic_bulk.sql')], cwd=ROOT, check=True)
    subprocess.run(psql + ['-f', str(ROOT / 'phase2' / 'sql' / 'count_rows.sql')], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
