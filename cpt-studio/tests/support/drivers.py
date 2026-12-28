"""A page test whose driver takes long: its parts side by side, one node process with a browser of its own for each. They
share the preview server and nothing else. The caller holds what comes back to its whole list, so a part that is left out
is a red test and not a shorter one."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from django.conf import settings

ROOT = Path(settings.BASE_DIR)
AT_ONCE = max(1, min(5, (os.cpu_count() or 1) // 8))  # the gestures are timed, and other tests run beside this one


def side_by_side(case, driver: Path, docs: dict, port: int, parts: list[dict]) -> list[dict]:
    """The results the driver printed, in the order of ``parts``: for each part the names in its environment that narrow
    the driver to it."""
    server = subprocess.Popen(['node', str(ROOT / 'ops' / 'dev_preview_server.cjs'), f'--port={port}'], cwd=ROOT,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as data:
        json.dump(docs, data)

    def one(part):
        return subprocess.run(['node', str(driver), f'http://127.0.0.1:{port}', data.name], cwd=ROOT, env={**os.environ, **part},
                              capture_output=True, text=True, timeout=5400, check=False)
    try:
        for _ in range(100):  # the preview answers once it listens
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        with ThreadPoolExecutor(AT_ONCE) as pool:
            ended = list(pool.map(one, parts))
    finally:
        server.terminate()
        server.wait(timeout=10)
        os.unlink(data.name)
    results = []
    for part, done in zip(parts, ended, strict=True):
        lines = done.stdout.splitlines()
        case.assertIn('DONE', lines, f'{part}: {done.stdout[-3000:]}{done.stderr[-3000:]}')
        results += [json.loads(line.split(' ', 1)[1]) for line in lines if line.startswith('RESULT ')]
    return results
