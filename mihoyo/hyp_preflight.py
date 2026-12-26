"""Serial, bounded comparisons of public HYP metadata. No launcher or live config writes."""

import collections, http.client, ipaddress, secrets
import socketserver, statistics, struct, threading, time
from contextlib import contextmanager
from pathlib import Path
import campus_answers as dns
import hyp_alias as catalog
import planet_select as p

GAMES = {
    g: "autopatchcn." + g + ".com" for g in ("hygxbgd", "yuanshen", "bhsr", "juequling")
}
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "hyp-fast"


def pools(host, kind=1):
    if host not in GAMES.values() or kind not in (1, 28):
        raise ValueError("host/type")
    found = {}
    for server in p.SERVERS:
        try:
            start = time.monotonic()
            answers = dns.resolve(host, server, kind)
            cname_ttl = min((ttl for t, v, ttl in answers if t == 5), default=60)
            for t, ip, ttl in answers:
                if (
                    t == kind
                    and ipaddress.ip_address(ip).is_global
                    and min(ttl, cname_ttl) > 1
                ):
                    expiry = start + min(ttl, cname_ttl, 60)
                    found[ip] = max(found.get(ip, 0), expiry)
        except (OSError, ValueError, IndexError, struct.error):
            continue
    return found


def score(rows):
    if len(rows) != 4 or any(r[1] <= 0 for r in rows):
        return 0
    return round(statistics.harmonic_mean(x[1] for x in rows[1:]), 2)


def choose(results, default, valid, now):
    eligible = {
        ip: r
        for ip, r in results.items()
        if len(r) == 2 and min(r) > 0 and valid.get(ip, 0) > now + 2
    }
    if default not in eligible:
        return None
    base = eligible[default]
    wins = [
        ip
        for ip, r in eligible.items()
        if ip != default and all(y >= x * 1.2 and y >= x + 4 for y, x in zip(r, base))
    ]
    return max(wins, key=lambda ip: min(eligible[ip]), default=None)


def sample_info(host):
    if host not in GAMES.values():
        raise ValueError("unsupported game")
    small = catalog.manifests(small=True).get(host)
    if small and small[1] >= 250000:
        return small, small[1]
    full = catalog.manifests()[host]
    return full, min(1048576, full[1])


def fresh(host, peer, budget=36000000):
    valid = {**pools(host, 1), **pools(host, 28)}
    if peer in valid and len(valid) == 1:
        return {
            "host": host,
            "baseline": peer,
            "decision": "only_current",
            "max_bytes": 0,
        }, None
    candidates = [ip for ip in valid if ip != peer and valid[ip] > time.monotonic() + 6]
    if peer not in valid or not candidates:
        return {"host": host, "baseline": peer, "decision": "no_fresh_pair"}, None
    info, size = sample_info(host)
    if size * 16 > budget or size < 250000:
        return {"decision": "large_manifest_skip", "baseline": peer, "host": host}, None
    # Include both address families even when one pool is much larger.
    other = [ip for ip in candidates if (":" in ip) != (":" in peer)]
    first_other = secrets.choice(other) if other else None
    if first_other:
        candidates.remove(first_other)
    peers = [peer] + ([first_other] if first_other else [])
    peers += secrets.SystemRandom().sample(
        candidates, min(len(candidates), min(4, budget // (8 * size)) - len(peers))
    )
    first = None
    results = collections.defaultdict(list)
    spent = 0
    start = time.monotonic()
    for order in (peers, peers[::-1]):
        for ip in order:
            if time.monotonic() > start + 14 or valid[ip] <= time.monotonic() + 2:
                continue
            spent += size * 4
            try:
                rows = catalog.fetch(host, ip, info, 4, limit=size)
                if not rows:
                    continue
                if first is None and ip == peer:
                    first = rows[0][3]
                if not first or any(x[3] != first for x in rows):
                    return {"host": host, "decision": "content_mismatch"}, None
                results[ip].append(score(rows))
            except (ValueError, OSError, http.client.HTTPException):
                continue
    renewed = {**pools(host, 1), **pools(host, 28)}
    valid = {ip: min(t, renewed.get(ip, 0)) for ip, t in valid.items()}
    chosen = choose(results, peer, valid, time.monotonic())
    report = {
        "host": host,
        "baseline": peer,
        "warm_MBps": dict(results),
        "decision": "prefer" if chosen else "keep",
        "chosen": chosen,
        "sha256": first,
        "max_bytes": spent,
        "elapsed": round(time.monotonic() - start, 2),
    }
    return report, (chosen, valid[chosen]) if chosen else None


class Choice:
    def __init__(self, host, selection=None, look=pools):
        self.host, self.selection, self.look = host, selection, look
        self.log = collections.deque(maxlen=40)

    def query(self, packet):
        if (
            len(packet) < 17
            or len(packet) > 512
            or packet[2] & 248
            or packet[4:6] != bytes([0, 1])
        ):
            return None
        try:
            host, end = dns.name(packet, 12)
            kind, cls = struct.unpack_from("!HH", packet, end)
            if host.lower() != self.host or cls != 1 or kind not in (1, 28):
                return None
            now = time.monotonic()
            # Do not mask the other family once the winning answer expires.
            mask = False
            if self.selection and self.selection[1] > now + 1:
                ip = self.selection[0]
                win_type = 28 if ":" in ip else 1
                if (
                    win_type != kind
                    and self.look(self.host, win_type).get(ip, 0) > time.monotonic() + 1
                ):
                    mask = self.selection[1] > time.monotonic() + 1
            valid = {} if mask else self.look(self.host, kind).copy()
            now = time.monotonic()
            all_ips = [x for x, t in valid.items() if t > now + 1]
            chosen = None
            if (
                self.selection
                and self.selection[0] in all_ips
                and self.selection[1] > now + 1
            ):
                chosen, limit = self.selection
                all_ips = [chosen]
                valid[chosen] = min(valid[chosen], limit)
            self.log.append([kind, all_ips, chosen])
            rr = []
            for ip in all_ips[:12]:
                raw = ipaddress.ip_address(ip).packed
                if len(raw) != (4 if kind == 1 else 16):
                    continue
                ttl = min(8, int(valid[ip] - now))
                rr.append(struct.pack("!HHHIH", 0xC00C, kind, 1, ttl, len(raw)) + raw)
            return (
                packet[:2]
                + struct.pack(
                    "!HHHHH", 0x8180 if rr or mask else 0x8182, 1, len(rr), 0, 0
                )
                + packet[12 : end + 4]
                + b"".join(rr)
            )
        except (IndexError, ValueError, OSError, struct.error):
            return None


@contextmanager
def local_dns(choice):
    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            raw, udp = self.request
            answer = choice.query(raw)
            if answer:
                udp.sendto(answer, self.client_address)

    srv = socketserver.ThreadingUDPServer(("127.0.0.1", 0), Handler)
    srv.daemon_threads = True
    thread = threading.Thread(
        target=srv.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True
    )
    thread.start()
    try:
        yield "udp://127.0.0.1:" + str(srv.server_address[1])
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(2)
