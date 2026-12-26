"""Measure Steam CDN traffic via the local Mihomo controller."""
import argparse
import getpass
import ipaddress
import json
import time
from collections import Counter
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


HOSTS = {"dl.steam.clngaa.com", "xz.pphimalayanrt.com", "st.dl.eccdnx.com",
         "gstore.val.smogfly.com"}
SUFFIXES = (".steamcontent.com", ".steam.ksyna.com", ".steam.cyngaa.com",
            ".dl.bscstorage.net", ".dl.pinyuncloud.com", ".steamcontent.tnkjmec.com")


def counters(data):
    active = {}
    for item in data.get("connections") or []:
        host = (item["metadata"].get("host") or "").lower().rstrip(".")
        if host in HOSTS or host.endswith(SUFFIXES):
            route = "DIRECT" if "DIRECT" in (item.get("chains") or []) else "其他"
            meta = item["metadata"]
            address = "IP未知"
            for field in ("remoteDestination", "destinationIP"):
                try:
                    ip = ipaddress.ip_address(meta.get(field) or "")
                except ValueError:
                    continue
                benchmark = ip.version == 6 and ip in ipaddress.ip_network("2001:2::/48")
                address = str(ip) if ip.is_global and not benchmark else "非公网或虚拟地址"
                break
            active[item["id"]] = ((host, address, route), item["download"])
    return active


def increments(before, now):
    result = Counter()
    for key, (node, count) in now.items():
        result[node] += max(0, count - before.get(key, (node, 0))[1])
    return result


def receiving(before, now):
    return Counter(node for key, (node, count) in now.items()
                   if count > before.get(key, (node, 0))[1])


def watch(sample, seconds):
    previous = sample()
    start = last = time.monotonic()
    totals = Counter()
    while last - start < seconds:
        time.sleep(1)
        current = sample()
        now = time.monotonic()
        delta = increments(previous, current)
        totals.update(delta)
        speed = sum(delta.values()) / 1e6 / (now - last)
        counts = receiving(previous, current)
        print(f"{speed:7.2f} MB/s  {speed * 8:7.1f} Mbps  收数连接 {sum(counts.values())}", flush=True)
        for node, size in delta.most_common():
            if size:
                print(f"  {size * 8e-6 / (now - last):7.1f} Mbps  {counts[node]} 条", *node, flush=True)
        previous, last = current, now
    print(f"全程平均 {sum(totals.values()) * 8e-6 / (last - start):.2f} Mbps")
    for node, size in totals.most_common():
        if size:
            print(f"{size / 1e6:.2f} MB", *node)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or args.seconds <= 0:
        parser.error("请提供有效端口和正整数秒数")
    request = Request(f"http://127.0.0.1:{args.port}/connections")
    secret = getpass.getpass("本机 Mihomo 控制器密钥（未设置则回车） ")
    if secret:
        request.add_unredirected_header("Authorization", "Bearer " + secret)
    opener = build_opener(ProxyHandler({}), LocalOnly())

    def sample():
        with opener.open(request, timeout=4) as response:
            return counters(json.load(response))

    try:
        watch(sample, args.seconds)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"读取失败，请核对控制器端口、密钥和接口格式 ({type(error).__name__})\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
