"""One selected game, one attended session. No edits to the saved profile."""

import contextlib
import ipaddress
import json
import re
import socket
import ssl
import time
import uuid
import psutil
import campus as c
import hyp_session as s
import hyp_preflight as pf
import planet_select as planet
import links

TARGET = "222.200.254.73"
KNOWN = {
    "58.205.220.237",
    "58.205.220.238",
    "240c:c0a9:1402:80::b00:54",
    "240c:c0a9:1402:80::b00:58",
    "240e:97d:10:3500:3::11",
    "240e:97d:10:3500:3::12",
}
KNOWN.update("210.38.3." + str(i) for i in range(49, 57))


def scoped_tls(addresses):
    nets = [ipaddress.ip_network("0.0.0.0/0"), ipaddress.ip_network("::/0")]
    for value in sorted(addresses):
        ip = ipaddress.ip_address(value)
        if not ip.is_global or ip.is_multicast:
            raise ValueError("unexpected address")
        parent = next(n for n in nets if ip in n)
        nets.remove(parent)
        nets.extend(parent.address_exclude(ipaddress.ip_network(ip)))
    if sum(n.num_addresses for n in nets) != 2**32 + 2**128 - len(addresses):
        raise ValueError("unexpected scope")
    return {
        "enable": True,
        "parse-pure-ip": True,
        "force-dns-mapping": False,
        "override-destination": True,
        "sniff": {"TLS": {"ports": [443]}},
        "skip-dst-address": list(map(str, nets)),
    }


def payload(raw, host, addresses):
    cfg = c.yaml.safe_load(raw)
    if (
        host not in s.HOSTS.values()
        or "sniffer" in cfg
        or host in cfg["hosts"]
        or cfg["dns"].get("use-hosts") is not True
        or cfg["dns"]["nameserver-policy"].get(host) != "system"
    ):
        raise ValueError("incompatible settings")
    changed, count = re.subn(
        r"(?m)^hosts:\n( +)(?=\S)",
        lambda m: m[0] + host + ": " + TARGET + "\n" + m[1],
        raw,
    )
    cfg["hosts"][host] = TARGET
    cfg["sniffer"] = scoped_tls(addresses)
    changed += "\nsniffer: " + json.dumps(cfg["sniffer"]) + "\n"
    if count != 1 or c.yaml.safe_load(changed) != cfg:
        raise ValueError("unexpected configuration change")
    return changed


def candidate(host):
    links.configure()
    if (
        host not in s.HOSTS.values()
        or not s.precheck()
        or s.current_policy(host) != "system"
    ):
        return None
    v4 = pf.pools(host)
    v6 = pf.pools(host, 28)
    pool = set(v4) | set(v6)
    if not pool or len(pool) > 48:
        return None
    # Historical addresses are included because the launcher caches raw IPs.
    # The hosts override only names the selected game.
    info, limit = pf.sample_info(host)

    def sample(ip):
        return pf.catalog.fetch(host, ip, info, 1, limit=limit)[0][3]

    expected = sample(TARGET)
    for ip in sorted(pool - {TARGET})[:3]:
        try:
            actual = sample(ip)
        except (OSError, ValueError, IndexError):
            continue
        if actual != expected:
            raise ValueError("manifest mismatch")
        break
    else:
        if TARGET not in pool:
            return None
    return (pool | KNOWN) - {TARGET}


def ports():
    ids = {
        v.pid
        for v in psutil.process_iter(["name"])
        if (v.info["name"] or "").lower() == "hyp.exe"
    }
    return {
        a.laddr.port
        for a in psutil.net_connections("tcp")
        if a.pid in ids and a.raddr and a.raddr.port == 443
    }


def flows(host, addresses):
    result = {}
    owned = ports()
    for row in c.api("/connections").get("connections") or []:
        m = row["metadata"]
        name = m.get("sniffHost") or m.get("host")
        ip = m.get("remoteDestination") or m.get("destinationIP")
        port = int(m.get("sourcePort") or 0)
        if name == host or (not name and port in owned and ip in addresses | {TARGET}):
            result[row["id"]] = (
                ip,
                int(row["download"]),
                "DIRECT" in row["chains"],
                port in owned,
                name == host,
            )
    return result


def close_idle(key):
    if str(uuid.UUID(key)) != key:
        raise ValueError("invalid id")
    pipe = c.yaml.safe_load(c.RUN.read_text("utf8"))[
        "external-controller-pipe"
    ].replace("sidecar-release", "production")
    if not pipe.startswith("\\\\.\\pipe\\"):
        raise ValueError("not local")
    w = c.win32file
    f = w.CreateFile(
        pipe, w.GENERIC_READ | w.GENERIC_WRITE, 0, None, w.OPEN_EXISTING, 0, None
    )
    try:
        msg = (
            "DELETE /connections/"
            + key
            + " HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\nContent-Length: 0\r\n\r\n"
        )
        w.WriteFile(f, msg.encode())
        if w.ReadFile(f, 65536)[1].splitlines()[0].split()[1] != b"204":
            raise RuntimeError("connection not closed")
    finally:
        f.Close()


def probe(host, ip):
    with socket.create_connection((ip, 443), timeout=6) as sock:
        with ssl.create_default_context().wrap_socket(
            sock, server_hostname=host
        ) as tls:
            port = str(tls.getsockname()[1])
            for row in c.api("/connections")["connections"] or []:
                m = row["metadata"]
                if (
                    str(m.get("sourcePort")) == port
                    and m.get("remoteDestination") == TARGET
                    and (m.get("sniffHost") or m.get("host")) == host
                    and "DIRECT" in row["chains"]
                ):
                    return
    raise RuntimeError("direct path not verified")


def retire(host, addresses, old):
    for key, flow in flows(host, addresses).items():
        if flow[0] == TARGET and flow[2]:
            continue
        if not flow[3] or not flow[4] or old.get(key) != flow:
            raise RuntimeError("请先从托盘退出米哈游启动器后重试")
        if flows(host, addresses).get(key) == flow:
            close_idle(key)


@contextlib.contextmanager
def provision(folder, host, addresses):
    old = flows(host, addresses)
    time.sleep(1)
    snapshot = s.backup(folder)
    raw = c.RUN.read_text("utf8")
    changed = payload(raw, host, addresses)
    if not s.same_profile(snapshot) or any(
        old.get(k) != v for k, v in flows(host, addresses).items()
    ):
        raise RuntimeError("请先暂停正在进行的下载")
    # This process is single-session. Keep the original guard and its rollback checks.
    original = s.switch_payload

    def build(text, name, ip):
        if (text, name, ip) != (raw, host, TARGET):
            raise ValueError("unexpected request")
        return changed

    s.switch_payload = build
    try:
        with s.guarded(folder, snapshot, raw, host, TARGET):
            planet.HOST = host
            if planet.peer() != TARGET:
                raise RuntimeError("未命中指定节点")
            for family in (4, 6):
                addr = next(
                    (
                        a
                        for a in sorted(addresses)
                        if ipaddress.ip_address(a).version == family
                    ),
                    None,
                )
                if addr:
                    probe(host, addr)
            retire(host, addresses, old)
            yield snapshot
    finally:
        s.switch_payload = original


def monitor(folder, host, addresses, snapshot):
    prev = flows(host, addresses)
    start = tick = report = time.monotonic()
    last = first = None
    total = 0
    with (folder / "transfer.jsonl").open("x", encoding="utf8") as log:
        while True:
            time.sleep(0.6)
            cur = flows(host, addresses)
            now = time.monotonic()
            for key, (ip, n, direct, _, _) in cur.items():
                delta = max(0, n - prev.get(key, (None, 0))[1])
                if not delta:
                    continue
                if ip != TARGET or not direct:
                    print("检测到其他节点，结束临时指定。")
                    return
                total += delta
                last = now
                if first is None:
                    first = tick
                print(
                    json.dumps([round(now - start, 2), ip, delta]), file=log, flush=True
                )
            if now - report >= 10:
                if not s.same_profile(snapshot):
                    raise RuntimeError("配置已更新")
                if first is not None:
                    print(
                        f"{TARGET}  已监测 {total / 1e6:.1f} MB，平均 {total / 1e6 / (last - first):.1f} MB/s",
                        flush=True,
                    )
                report = now
            if (last is not None and now - last >= 20) or (
                last is None and now - start >= 300
            ):
                return
            prev, tick = cur, now
