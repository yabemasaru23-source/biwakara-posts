# 最小限のWebSocketサーバー。接続してきたクライアントへ、指定フォルダのJPEGをバイナリフレームで順に送るだけ。
import base64, glob, hashlib, os, socket, sys, threading

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

def frame(payload, opcode=0x2):
    h = bytearray([0x80 | opcode])
    n = len(payload)
    if n < 126:
        h.append(n)
    elif n < 65536:
        h.append(126); h += n.to_bytes(2, "big")
    else:
        h.append(127); h += n.to_bytes(8, "big")
    return bytes(h) + payload

def handle(conn, files):
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(4096)
        if not chunk:
            return
        data += chunk
    key = ""
    for line in data.decode("latin-1").split("\r\n"):
        if line.lower().startswith("sec-websocket-key:"):
            key = line.split(":", 1)[1].strip()
    accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
    conn.sendall(("HTTP/1.1 101 Switching Protocols\r\n"
                  "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                  f"Sec-WebSocket-Accept: {accept}\r\n\r\n").encode())
    for p in files:
        with open(p, "rb") as f:
            conn.sendall(frame(f.read()))
    conn.sendall(frame(b"EOF", opcode=0x1))

d, port = sys.argv[1], int(sys.argv[2])
files = sorted(glob.glob(os.path.join(d, "*.jpg")) + glob.glob(os.path.join(d, "*.mp4")))
print("serving", len(files), "files on", port, flush=True)
s = socket.create_server(("::1", port), family=socket.AF_INET6, dualstack_ipv6=False, reuse_port=False)
s.listen(5)
while True:
    c, _ = s.accept()
    threading.Thread(target=handle, args=(c, files), daemon=True).start()
