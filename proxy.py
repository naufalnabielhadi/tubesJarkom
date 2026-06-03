"""
proxy.py
Tugas Besar Jaringan Komputer Modul 8
Proxy Server TCP HTTP dengan caching Cache HIT / Cache MISS.

Jalankan di Laptop Proxy.
"""

import socket
import threading
import datetime
import time
import os

# =========================
# KONFIGURASI PROXY SERVER
# =========================
PROXY_HOST = "0.0.0.0"       # Jangan ubah agar bisa diakses laptop client lain
PROXY_PORT = 8080

# UBAH IP INI sesuai IPv4 laptop Web Server Anda.
# Contoh: WEB_SERVER_IP = "192.168.1.12"
WEB_SERVER_IP = "10.200.46.194"
WEB_SERVER_PORT = 8000

BUFFER_SIZE = 4096
WEB_SERVER_TIMEOUT = 5
CACHE_DIR = "proxy_cache"
CACHE_TTL_SECONDS = 60

cache_lock = threading.Lock()
print_lock = threading.Lock()


def timestamp() -> str:
    return datetime.datetime.now().strftime("%H:%M:%S")


def log(message: str) -> None:
    with print_lock:
        print(f"[{timestamp()}] {message}")


def log_event(label: str, message: str) -> None:
    with print_lock:
        print(f"[{timestamp()}][{label}] {message}")


def print_raw_request(client_ip: str, raw_request: str) -> None:
    with print_lock:
        print(f"\n--- Request dari {client_ip} ---")
        print(raw_request.rstrip())
        print("---")


def build_error_response(status_code: int, reason: str, message: str) -> bytes:
    body = f"""
    <html>
      <body>
        <h1>{status_code} {reason}</h1>
        <p>{message}</p>
      </body>
    </html>
    """.encode("utf-8")
    headers = [
        f"HTTP/1.1 {status_code} {reason}",
        f"Date: {timestamp()}",
        "Server: SimpleSocketProxy/1.0",
        f"Content-Length: {len(body)}",
        "Content-Type: text/html; charset=utf-8",
        "Connection: close",
        "",
        "",
    ]
    return "\r\n".join(headers).encode("utf-8") + body


def parse_http_request(raw_request: str):
    lines = raw_request.splitlines()
    if not lines:
        return None, None, None
    request_line = lines[0].strip()
    parts = request_line.split()
    if len(parts) < 3:
        return None, None, None
    return parts[0], parts[1], parts[2]


def get_status_from_response(response: bytes) -> str:
    try:
        first_line = response.split(b"\r\n", 1)[0].decode("utf-8", errors="replace")
        return first_line
    except Exception:
        return "Unknown status"


def receive_all(sock: socket.socket) -> bytes:
    chunks = []
    while True:
        data = sock.recv(BUFFER_SIZE)
        if not data:
            break
        chunks.append(data)
    return b"".join(chunks)


def get_cache_path(path: str) -> str:
    clean_path = path.split("?", 1)[0].lstrip("/")
    if not clean_path:
        clean_path = "index.html"

    safe_path = os.path.normpath(clean_path)
    if safe_path.startswith("..") or os.path.isabs(safe_path):
        safe_path = "invalid_request.cache"

    return os.path.join(CACHE_DIR, safe_path)


def get_cached_response(path: str):
    cache_path = get_cache_path(path)
    if not os.path.isfile(cache_path):
        return None, None

    age = time.time() - os.path.getmtime(cache_path)
    if age > CACHE_TTL_SECONDS:
        os.remove(cache_path)
        log_event(
            "EXPIRED",
            f"Cache {path} kadaluarsa ({age:.1f}s > {CACHE_TTL_SECONDS}s), dihapus.",
        )
        return None, None

    with open(cache_path, "rb") as cache_file:
        return cache_file.read(), age


def save_cached_response(path: str, response: bytes) -> str:
    cache_path = get_cache_path(path)
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)

    with open(cache_path, "wb") as cache_file:
        cache_file.write(response)

    return cache_path


def forward_to_web_server(path: str) -> bytes:
    request = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {WEB_SERVER_IP}:{WEB_SERVER_PORT}\r\n"
        "Connection: close\r\n"
        "User-Agent: SimpleSocketProxy/1.0\r\n"
        "\r\n"
    ).encode("utf-8")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as web_socket:
        web_socket.settimeout(WEB_SERVER_TIMEOUT)
        web_socket.connect((WEB_SERVER_IP, WEB_SERVER_PORT))
        web_socket.sendall(request)
        return receive_all(web_socket)


def handle_client(client_socket: socket.socket, client_address) -> None:
    client_ip, client_port = client_address
    path = "-"
    status_line = "-"

    try:
        raw_data = client_socket.recv(BUFFER_SIZE)
        if not raw_data:
            return

        raw_request = raw_data.decode("utf-8", errors="replace")
        print_raw_request(client_ip, raw_request)

        method, path, version = parse_http_request(raw_request)
        log_event(
            "THREAD",
            f"Thread baru untuk {client_ip}:{client_port} | Thread aktif: {threading.active_count()}",
        )
        with print_lock:
            print("Ready to serve...")

        if method != "GET" or not path:
            response = build_error_response(400, "Bad Request", "Proxy hanya mendukung HTTP GET.")
            status_line = "HTTP/1.1 400 Bad Request"
            client_socket.sendall(response)
            return

        with cache_lock:
            cached_response, cache_age = get_cached_response(path)

        if cached_response is not None:
            response = cached_response
            log_event(
                "CACHE HIT ",
                f"{client_ip} | {path} | usia cache: {cache_age:.1f}s | {len(response)} bytes",
            )
        else:
            log_event(
                "CACHE MISS",
                f"{client_ip} | {path}, diteruskan ke {WEB_SERVER_IP}:{WEB_SERVER_PORT}",
            )
            try:
                forward_start = time.time()
                response = forward_to_web_server(path)
                forward_ms = (time.time() - forward_start) * 1000
                with cache_lock:
                    cache_path = save_cached_response(path, response)
                log_event("SAVED", f"Cache disimpan: {cache_path}")
                log_event("FORWARD", f"{client_ip} | {path} | {forward_ms:.1f} ms | {len(response)} bytes")
            except socket.timeout:
                response = build_error_response(504, "Gateway Timeout", "Web Server timeout saat diakses Proxy.")
            except ConnectionRefusedError:
                response = build_error_response(502, "Bad Gateway", "Koneksi ke Web Server ditolak. Pastikan webserver.py berjalan.")
            except OSError as exc:
                response = build_error_response(502, "Bad Gateway", f"Proxy gagal menghubungi Web Server: {exc}")

        status_line = get_status_from_response(response)
        client_socket.sendall(response)

    except Exception as exc:
        response = build_error_response(500, "Internal Server Error", f"Error pada Proxy: {type(exc).__name__}: {exc}")
        status_line = "HTTP/1.1 500 Internal Server Error"
        try:
            client_socket.sendall(response)
        except Exception:
            pass
    finally:
        client_socket.close()
        log_event("CLOSED", f"Koneksi {client_ip}:{client_port} ditutup.")


def start_proxy_server() -> None:
    proxy_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    proxy_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    proxy_socket.bind((PROXY_HOST, PROXY_PORT))
    proxy_socket.listen(20)

    log_event("INFO", f"Proxy listening on port {PROXY_PORT}")
    log_event("INFO", f"Forward HTTP ke Web Server {WEB_SERVER_IP}:{WEB_SERVER_PORT}")

    while True:
        client_socket, client_address = proxy_socket.accept()
        thread = threading.Thread(target=handle_client, args=(client_socket, client_address), daemon=True)
        thread.start()


if __name__ == "__main__":
    try:
        start_proxy_server()
    except KeyboardInterrupt:
        log("Proxy Server dihentikan.")
