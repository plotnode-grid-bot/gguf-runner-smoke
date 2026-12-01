#!/usr/bin/env python3
"""The gate forwards only after the token. A wrong token gets nothing."""
import socket
import threading
import time

from rpc_gate import client, serve


def _free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def _recv_some(sock):
    sock.settimeout(2)
    try:
        return sock.recv(64)
    except socket.timeout:
        return b""


def test_token_roundtrip_and_reject():
    upstream = socket.socket()
    upstream.bind(("127.0.0.1", 0))
    upstream.listen(8)
    uport = upstream.getsockname()[1]
    gport = _free_port()
    lport = _free_port()
    token = "abcdefghijklmnop"
    threading.Thread(target=serve, args=(f"127.0.0.1:{gport}", f"127.0.0.1:{uport}", token), daemon=True).start()
    threading.Thread(target=client, args=(f"127.0.0.1:{lport}", f"127.0.0.1:{gport}", token), daemon=True).start()
    time.sleep(0.2)
    box = {}

    def accept():
        upstream.settimeout(3)
        box["conn"] = upstream.accept()[0]

    threading.Thread(target=accept, daemon=True).start()
    caller = socket.create_connection(("127.0.0.1", lport), timeout=2)
    caller.sendall(b"hello-rpc")
    for _ in range(20):
        if "conn" in box:
            break
        time.sleep(0.05)
    up_client = box["conn"]
    assert _recv_some(up_client) == b"hello-rpc"
    up_client.sendall(b"pong")
    assert _recv_some(caller) == b"pong"

    bare = socket.create_connection(("127.0.0.1", gport), timeout=2)
    bare.sendall(b"nope\n")
    assert _recv_some(bare) == b""
    print("rpc gate ok")


if __name__ == "__main__":
    test_token_roundtrip_and_reject()
