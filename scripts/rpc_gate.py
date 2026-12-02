#!/usr/bin/env python3
"""Token gate in front of a localhost RPC server.

llama.cpp's RPC server has no authentication. It stays on 127.0.0.1.
A public tunnel reaches this gate, not the RPC port. The first line has
to be the token. Everything after that is spliced through.
"""
import os
import socket
import sys
import threading


def _close(sock):
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass
    try:
        sock.close()
    except OSError:
        pass


def _splice(src, dst):
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        _close(src)
        _close(dst)


def _pair(left, right):
    one = threading.Thread(target=_splice, args=(left, right), daemon=True)
    two = threading.Thread(target=_splice, args=(right, left), daemon=True)
    one.start()
    two.start()
    one.join()
    two.join()


def _readline(sock, limit=200):
    buf = b""
    while b"\n" not in buf:
        if len(buf) > limit:
            return None
        chunk = sock.recv(limit)
        if not chunk:
            return None
        buf += chunk
    line, rest = buf.split(b"\n", 1)
    return line, rest


def serve(listen, upstream, token):
    host, port = listen.rsplit(":", 1)
    uh, up = upstream.rsplit(":", 1)
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, int(port)))
    server.listen(8)
    while True:
        client, _addr = server.accept()
        threading.Thread(
            target=_serve_one, args=(client, uh, int(up), token), daemon=True
        ).start()


def _serve_one(client, host, port, token):
    try:
        got = _readline(client)
        if got is None or got[0] != token.encode():
            return
        _line, rest = got
        remote = socket.create_connection((host, port), timeout=10)
        if rest:
            remote.sendall(rest)
        _pair(client, remote)
    except OSError:
        return
    finally:
        _close(client)


def client(listen, remote, token):
    host, port = listen.rsplit(":", 1)
    rh, rp = remote.rsplit(":", 1)
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, int(port)))
    server.listen(8)
    while True:
        local, _addr = server.accept()
        threading.Thread(
            target=_client_one, args=(local, rh, int(rp), token), daemon=True
        ).start()


def _client_one(local, host, port, token):
    remote = None
    try:
        remote = socket.create_connection((host, port), timeout=20)
        remote.sendall(token.encode() + b"\n")
        remote.settimeout(0.3)
        try:
            peek = remote.recv(1, socket.MSG_PEEK)
        except socket.timeout:
            peek = None
        remote.settimeout(None)
        if peek == b"":
            return
        print("gate ready", flush=True)
        _pair(local, remote)
    except OSError as exc:
        print(f"gate client failed: {exc}", flush=True)
        return
    finally:
        _close(local)
        if remote is not None:
            _close(remote)


def main():
    token = os.environ.get("SPLIT_TOKEN", "")
    if not token or "\n" in token or len(token) < 16:
        raise SystemExit("SPLIT_TOKEN must be one line of at least 16 characters")
    mode, listen, target = sys.argv[1:4]
    if mode == "server":
        serve(listen, target, token)
    elif mode == "client":
        client(listen, target, token)
    else:
        raise SystemExit("usage: rpc_gate.py server|client LISTEN TARGET")


if __name__ == "__main__":
    main()
