"""Validate serial HTTP/2 speed estimates against HTTP/1.1 on the same campus addresses."""

import json
import subprocess
import time

import hyp_preflight as pf
import links


def h2(host, ip, info, n, expiry, window="default", limit=None):
    path, total = info
    size = min(total, limit) if limit else total
    if expiry < time.monotonic() + 1 or host not in pf.GAMES.values():
        raise ValueError("expired")
    data = dict(
        host=host,
        ip=ip,
        src=links.v6 if ":" in ip else links.v4,
        path=path,
        size=size,
        total=total,
        n=n,
        window=window,
        deadline=int((time.time() + expiry - time.monotonic()) * 1000),
    )
    cmd = ["node", "--use-system-ca", str(pf.ROOT / "hyp_protocol.cjs")]
    child = subprocess.run(
        cmd,
        input=json.dumps(data),
        capture_output=True,
        text=True,
        timeout=12,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if child.returncode:
        raise RuntimeError("node " + str(child.returncode) + " " + child.stderr[:65])
    rows = json.loads(child.stdout)
    if len(rows) != n or len(set(x["sha256"] for x in rows)) != 1:
        raise RuntimeError("invalid transfer")
    return [
        [
            round(r["ttfb"], 2),
            round(r["bytes"] / r["ms"] / 1000, 2),
            r["id"],
            r["sha256"],
        ]
        for r in rows
    ]
