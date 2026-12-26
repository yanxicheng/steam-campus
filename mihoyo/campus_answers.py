import socket, struct, secrets, ipaddress
import links


def name(buf, i, depth=0):
    if depth > 12:
        raise ValueError("loop")
    a = []
    while i < len(buf):
        v = buf[i]
        i += 1
        if not v:
            return ".".join(a), i
        if v >= 192:
            nxt = ((v & 63) << 8) + buf[i]
            tail, _ = name(buf, nxt, depth + 1)
            return ".".join(a + [tail]), i + 1
        if v > 63:
            raise ValueError("invalid")
        a.append(buf[i : i + v].decode("ascii"))
        i += v
    raise ValueError("short")


def resolve(host, server, k=1, tcp=False):
    ident = secrets.token_bytes(2)
    buf = (
        ident
        + struct.pack("!5H", 256, 1, 0, 0, 0)
        + b"".join(
            bytes([len(part)]) + part.encode("ascii") for part in host.split(".")
        )
        + struct.pack("!BHH", 0, k, 1)
    )
    with socket.socket(
        socket.AF_INET, socket.SOCK_STREAM if tcp else socket.SOCK_DGRAM
    ) as s:
        s.settimeout(1.4)
        s.bind((links.v4, 0))
        s.connect((server, 53))
        if tcp:
            s.sendall(struct.pack("!H", len(buf)) + buf)

            def recv(n):
                data = bytearray()
                while len(data) < n:
                    more = s.recv(n - len(data))
                    if not more:
                        raise ValueError("empty")
                    data.extend(more)
                return bytes(data)

            data = recv(struct.unpack("!H", recv(2))[0])
        else:
            s.send(buf)
            data = s.recv(4096)
    if data[:2] != ident or data[3] & 15 or data[2] & 2 or not data[2] & 128:
        raise ValueError("Rcode")
    q, i = name(data, 12)
    if q.lower() != host or data[i : i + 4] != buf[-4:]:
        raise ValueError("question")
    i += 4
    out = []
    allowed = {host}
    for _ in range(int.from_bytes(data[6:8], "big")):
        owner, i = name(data, i)
        t, cls, ttl, n = struct.unpack_from("!HHIH", data, i)
        i += 10
        if owner.lower() in allowed and cls == 1:
            if t == 5:
                target, _ = name(data, i)
                allowed.add(target.lower())
                out.append((t, target, ttl))
            elif t == k and n == (4 if k == 1 else 16):
                addr = ipaddress.ip_address(data[i : i + n])
                if addr.is_global:
                    out.append((t, str(addr), ttl))
        i += n
    return out
