import time, json, re, os, hashlib
from pathlib import Path
import links


def manifests(small=False):
    text = (
        (Path(os.environ["APPDATA"]) / "miHoYo/HYP/1_2/modules/sophon/sophon.log")
        .read_text(encoding="utf8", errors="ignore")
        .replace(chr(92) + "/", "/")
    )
    out = {}
    for m in re.finditer('"manifest" *: *[{]', text):
        try:
            obj, n = json.JSONDecoder().raw_decode(text[m.end() - 1 : m.end() + 2000])
            start = m.end() - 1 + n
            meta = json.JSONDecoder().raw_decode(
                text[text.index("{", start, start + 80) :][:2048]
            )[0]
            prefix = meta["url_prefix"]
            key = obj["id"]
            size = int(obj["compressed_size"])
            if (
                not prefix.startswith("https://")
                or meta.get("url_suffix")
                or meta.get("encryption")
                or meta.get("password")
            ):
                continue
            host = prefix.split("/")[2]
            if host not in [
                "autopatchcn." + g + ".com"
                for g in ["yuanshen", "hygxbgd", "bhsr", "juequling"]
            ]:
                continue
            path = prefix[len("https://" + host) :].rstrip("/") + "/" + key
            if (
                not re.fullmatch("/[A-Za-z0-9/_-][A-Za-z0-9/_.-]{10,270}", path)
                or ".." in path
            ):
                continue
            if not ("/manifests/" in path and key.startswith("manifest_")):
                continue
            if not 10000 <= size <= 12000000:
                continue
            if small and size > 1500000:
                continue
            if size > out.get(host, ("", 0))[1]:
                out[host] = (path, size)
        except (KeyError, IndexError, TypeError, ValueError):
            continue
    return out


def fetch(host, ip, info, count, limit=None):
    path, size = info
    con = links.connect(host, ip)
    rows = []
    try:
        for n in range(count):
            if con.sock is None:
                break
            length = min(size, limit) if limit else size
            headers = {"Accept-Encoding": "identity"}
            if length < size:
                headers["Range"] = "bytes=0-" + str(length - 1)
            t = time.perf_counter()
            con.request("GET", path, headers=headers)
            resp = con.getresponse()
            start = time.perf_counter()
            if (
                resp.status != (206 if length < size else 200)
                or int(resp.getheader("Content-Length", 0)) != length
            ):
                raise ValueError("status " + str(resp.status))
            if (
                length < size
                and resp.getheader("Content-Range") != f"bytes 0-{length - 1}/{size}"
            ):
                raise ValueError("content range")
            data = resp.read(length + 1)
            finish = time.perf_counter()
            if len(data) != length:
                raise ValueError("length")
            rows.append(
                [
                    round((start - t) * 1000, 2),
                    round(length / 1e6 / (finish - t), 2),
                    round(length / 1e6 / (finish - start), 2),
                    hashlib.sha256(data).hexdigest(),
                ]
            )
    finally:
        con.close()
    return rows
