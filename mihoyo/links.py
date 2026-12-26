"""Bound, certificate-checked public download comparison. Discards received data."""

import socket, ssl, http.client, psutil

import ipaddress, os

interface = os.environ.get("CAMPUS_INTERFACE", "以太网")
v4 = v6 = None


def configure():
    global v4, v6
    addresses = psutil.net_if_addrs()[interface]
    if not psutil.net_if_stats()[interface].isup:
        raise RuntimeError("Network unavailable")
    v4 = next(
        a.address
        for a in addresses
        if a.family == socket.AF_INET
        and ipaddress.ip_address(a.address) in ipaddress.ip_network("10.0.0.0/8")
    )
    v6 = next(
        a.address
        for a in addresses
        if a.family == socket.AF_INET6 and ipaddress.ip_address(a.address).is_global
    )


ctx = ssl.create_default_context()


def connect(h, ip):
    s = socket.create_connection(
        (ip, 443), timeout=4, source_address=(v6 if ":" in ip else v4, 0)
    )
    c = http.client.HTTPSConnection(h, timeout=4, context=ctx)
    c.sock = ctx.wrap_socket(s, server_hostname=h)
    return c
