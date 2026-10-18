#!/usr/bin/env python3
"""Timer entry point: import submitted manifests, then process the local queue."""
import sys
import time
import ingest
import pipeline as p


def main():
    with p.locked():
        state_path = p.ROOT / 'ingest-state.json'
        state = p.read_json(state_path, {})
        for path in sorted((p.ROOT / 'inbox').glob('*.source.json')):
            fingerprint = p.digest(path)
            previous = state.get(path.name, {})
            if previous.get('sha') == fingerprint and previous.get('state') == 'imported':
                continue
            if previous.get('sha') == fingerprint and previous.get('attempts', 0) >= 3:
                continue
            if (previous.get('sha') == fingerprint and previous.get('state') == 'failed'
                    and time.time() - previous.get('at', 0) < 3600):
                continue
            try:
                outputs = ingest.fetch(path)
                state[path.name] = {'sha': fingerprint, 'state': 'imported', 'outputs': outputs}
            except Exception as e:
                attempts = previous.get('attempts', 0) + 1 if previous.get('sha') == fingerprint else 1
                state[path.name] = {'sha': fingerprint, 'state': 'failed', 'error': str(e), 'at': time.time(), 'attempts': attempts}
                print(f'{path.name}: {e}', file=sys.stderr, flush=True)
            p.write_json(state_path, state)
    p.run_worker()


if __name__ == '__main__':
    try:
        main()
    except p.WorkerBusy:
        print('Another worker is processing this queue; next timer run will continue.', flush=True)
