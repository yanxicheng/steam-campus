import links

"""Exercise campus routing on loopback with a separate, temporary Mihomo process."""

import hashlib, http.client, json, os, secrets, socket, ssl, subprocess, time
from pathlib import Path
from contextlib import contextmanager
import hyp_preflight as pf


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextmanager
def isolated(host, ns):
    work = pf.OUT / ("probe-" + secrets.token_hex(5))
    work.mkdir(parents=True)
    api, proxy = port(), port()
    while proxy == api:
        proxy = port()
    token = secrets.token_hex(18)
    cfg = {
        "mode": "rule",
        "bind-address": "127.0.0.1",
        "allow-lan": False,
        "mixed-port": proxy,
        "external-controller": "127.0.0.1:" + str(api),
        "secret": token,
        "ipv6": True,
        "interface-name": links.interface,
        "tun": {"enable": False},
        "dns": {
            "enable": True,
            "ipv6": True,
            "enhanced-mode": "fake-ip",
            "nameserver": ["system"],
            "nameserver-policy": {host: ns},
        },
        "rules": ["AND,((DOMAIN," + host + "),(DST-PORT,443)),DIRECT", "MATCH,REJECT"],
    }
    exe = Path(os.environ["ProgramFiles"]) / "Clash Verge/verge-mihomo.exe"
    file = work / "test.yaml"
    file.write_text(json.dumps(cfg), encoding="utf8")
    proc = subprocess.Popen(
        [str(exe), "-d", str(work), "-f", str(file)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )

    def get(path, body=None):
        con = http.client.HTTPConnection("127.0.0.1", api, timeout=5)
        try:
            con.request(
                "GET" if body is None else "PUT",
                path,
                body=None if body is None else json.dumps(body).encode(),
                headers={
                    "Authorization": "Bearer " + token,
                    "Content-Type": "application/json",
                },
            )
            res = con.getresponse()
            if res.status not in (200, 204):
                raise ValueError("isolated controller status " + str(res.status))
            return json.load(res) if res.status == 200 else {}
        finally:
            con.close()

    try:
        for _ in range(65):
            if proc.poll() is not None:
                raise RuntimeError(
                    "isolated core startup "
                    + proc.stdout.read()
                    .decode(errors="ignore")
                    .replace(token, "")[-320:]
                )
            try:
                if get("/version").get("meta"):
                    break
            except OSError:
                time.sleep(0.08)
        else:
            raise TimeoutError("isolated core")
        yield proxy, get, cfg
    finally:
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(4)
        proc.stdout.close()
        file.write_text("{}", encoding="utf8")


def receive(host, proxy, api, info, limit=None):
    con = http.client.HTTPSConnection(
        "127.0.0.1", proxy, context=ssl.create_default_context(), timeout=10
    )
    try:
        headers = {"Host": host, "Accept-Encoding": "identity"}
        size = min(info[1], limit) if limit else info[1]
        if size < info[1]:
            headers["Range"] = "bytes=0-" + str(size - 1)
        con.set_tunnel(host, 443)
        con.connect()
        source = str(con.sock.getsockname()[1])
        con.request("GET", info[0], headers=headers)
        r = con.getresponse()
        items = api("/connections").get("connections") or []
        peers = [
            x["metadata"].get("remoteDestination") or x["metadata"].get("destinationIP")
            for x in items
            if x["metadata"].get("host") == host
            and "DIRECT" in x["chains"]
            and str(x["metadata"].get("sourcePort")) == source
        ]
        if r.status != (206 if size < info[1] else 200) or len(peers) != 1:
            raise RuntimeError(("probe", r.status, peers))
        if (
            size < info[1]
            and r.getheader("Content-Range") != f"bytes 0-{size - 1}/{info[1]}"
        ):
            raise RuntimeError("unexpected range")
        body = r.read(size + 1)
        if len(body) != size:
            raise RuntimeError("manifest size")
        return {
            "peer": peers[0],
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
        }
    finally:
        con.close()
