import socket, ssl
import campus as c

HOST = "autopatchcn.hygxbgd.com"
SERVERS = ("10.6.6.6", "10.5.5.5")


def peer():
    with socket.create_connection((HOST, 443), timeout=5) as sock:
        with ssl.create_default_context().wrap_socket(
            sock, server_hostname=HOST
        ) as tls:
            port = str(tls.getsockname()[1])
            for row in c.api("/connections")["connections"] or []:
                m = row["metadata"]
                if (
                    m.get("host") == HOST
                    and str(m.get("sourcePort")) == port
                    and "DIRECT" in row["chains"]
                ):
                    return m.get("remoteDestination") or m.get("destinationIP")
    raise RuntimeError("Cannot confirm DIRECT")
