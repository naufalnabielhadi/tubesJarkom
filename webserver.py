"""
webserver.py
Tugas Besar Jaringan Komputer Modul 8
Web Server TCP HTTP + UDP Echo Server berbasis socket Python.

Jalankan di Laptop Web Server.

Catatan untuk HTML for TESTING:
- Letakkan folder HTML sejajar dengan file ini.
- DOCUMENT_ROOT diarahkan ke folder HTML.
- Server mendukung file statis: .html, .css, .png, .jpg, .mp4, dll.
"""

import os
import socket
import threading
import datetime
import traceback
import mimetypes

# =========================
# KONFIGURASI WEB SERVER
# =========================
TCP_HOST = "0.0.0.0"    # Jangan ubah agar bisa diakses laptop lain di LAN
TCP_PORT = 8000
UDP_HOST = "0.0.0.0"    # Jangan ubah agar bisa menerima UDP dari laptop lain
UDP_PORT = 9000

# Untuk HTML for TESTING, folder HTML harus sejajar dengan webserver.py.
DOCUMENT_ROOT = "HTML"

BUFFER_SIZE = 4096


def timestamp() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(message: str) -> None:
    print(f"[{timestamp()}] {message}")


def get_content_type(file_path: str) -> str:
    """
    Menentukan Content-Type berdasarkan ekstensi file.
    Penting untuk file HTML testing yang punya CSS, PNG, dan MP4.
    """
    extension = os.path.splitext(file_path)[1].lower()
    explicit_types = {
        ".html": "text/html; charset=utf-8",
        ".htm": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".ico": "image/x-icon",
        ".mp4": "video/mp4",
    }
    if extension in explicit_types:
        return explicit_types[extension]

    content_type, _ = mimetypes.guess_type(file_path)
    if content_type is None:
        content_type = "application/octet-stream"

    if content_type.startswith("text/"):
        return content_type + "; charset=utf-8"
    return content_type


def build_response(status_code: int, reason: str, body: bytes, content_type: str = "text/html; charset=utf-8") -> bytes:
    headers = [
        f"HTTP/1.1 {status_code} {reason}",
        f"Date: {timestamp()}",
        "Server: SimpleSocketWebServer/1.0",
        f"Content-Length: {len(body)}",
        f"Content-Type: {content_type}",
        "Connection: close",
        "",
        "",
    ]
    return "\r\n".join(headers).encode("utf-8") + body


def load_error_page(status_code: int, reason: str, default_message: str) -> bytes:
    """
    Jika tersedia, gunakan halaman error dari HTML/status/.
    Jika tidak ada, gunakan HTML sederhana bawaan.
    """
    error_file = os.path.join(DOCUMENT_ROOT, "status", f"{status_code}.html")
    try:
        if os.path.isfile(error_file):
            with open(error_file, "rb") as file:
                return file.read()
    except Exception:
        pass

    return f"""
    <html>
      <body>
        <h1>{status_code} {reason}</h1>
        <p>{default_message}</p>
      </body>
    </html>
    """.encode("utf-8")


def sanitize_path(path: str) -> str:
    """
    Mencegah path traversal.
    - / diarahkan ke /index.html
    - Query string dihapus
    - Path seperti ../../secret ditolak
    """
    if not path or path == "/":
        path = "/index.html"

    path = path.split("?", 1)[0]

    safe_path = os.path.normpath(path.lstrip("/"))

    if safe_path.startswith("..") or os.path.isabs(safe_path):
        return ""

    return safe_path


def parse_http_request(raw_request: str):
    lines = raw_request.splitlines()
    if not lines:
        return None, None, None

    request_line = lines[0].strip()
    parts = request_line.split()

    if len(parts) < 3:
        return None, None, None

    method, path, version = parts[0], parts[1], parts[2]
    return method, path, version


def handle_tcp_client(client_socket: socket.socket, client_address) -> None:
    client_ip, client_port = client_address
    status_code = 500
    path = "-"

    try:
        raw_data = client_socket.recv(BUFFER_SIZE)
        if not raw_data:
            return

        raw_request = raw_data.decode("utf-8", errors="replace")
        method, path, version = parse_http_request(raw_request)

        if method != "GET" or not path:
            body = load_error_page(400, "Bad Request", "Only HTTP GET is supported.")
            response = build_response(400, "Bad Request", body)
            status_code = 400
        else:
            safe_file = sanitize_path(path)

            if not safe_file:
                body = load_error_page(403, "Forbidden", "Invalid path.")
                response = build_response(403, "Forbidden", body)
                status_code = 403
            else:
                file_path = os.path.join(DOCUMENT_ROOT, safe_file)

                if os.path.isfile(file_path):
                    with open(file_path, "rb") as file:
                        body = file.read()

                    content_type = get_content_type(file_path)
                    response = build_response(200, "OK", body, content_type)
                    status_code = 200
                else:
                    body = load_error_page(404, "Not Found", f"File {path} tidak ditemukan di Web Server.")
                    response = build_response(404, "Not Found", body)
                    status_code = 404

        client_socket.sendall(response)

    except Exception as exc:
        traceback.print_exc()
        body = load_error_page(500, "Internal Server Error", f"{type(exc).__name__}: {exc}")
        response = build_response(500, "Internal Server Error", body)
        status_code = 500

        try:
            client_socket.sendall(response)
        except Exception:
            pass

    finally:
        log(f"TCP from {client_ip}:{client_port} | path={path} | status={status_code}")
        client_socket.close()


def start_tcp_server() -> None:
    tcp_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    tcp_server.bind((TCP_HOST, TCP_PORT))
    tcp_server.listen(20)
    log(f"TCP HTTP Web Server aktif di {TCP_HOST}:{TCP_PORT}")
    log(f"Document root: {os.path.abspath(DOCUMENT_ROOT)}")

    while True:
        client_socket, client_address = tcp_server.accept()
        thread = threading.Thread(
            target=handle_tcp_client,
            args=(client_socket, client_address),
            daemon=True,
        )
        thread.start()


def start_udp_echo_server() -> None:
    udp_server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_server.bind((UDP_HOST, UDP_PORT))
    log(f"UDP Echo Server aktif di {UDP_HOST}:{UDP_PORT}")

    while True:
        payload, client_address = udp_server.recvfrom(BUFFER_SIZE)
        text = payload.decode("utf-8", errors="replace")
        log(f"UDP echo from {client_address[0]}:{client_address[1]} | payload='{text}'")
        udp_server.sendto(payload, client_address)


def main() -> None:
    tcp_thread = threading.Thread(target=start_tcp_server, daemon=True)
    udp_thread = threading.Thread(target=start_udp_echo_server, daemon=True)

    tcp_thread.start()
    udp_thread.start()

    log("Web Server berjalan. Tekan Ctrl+C untuk berhenti.")

    try:
        while True:
            threading.Event().wait(1)
    except KeyboardInterrupt:
        log("Web Server dihentikan.")


if __name__ == "__main__":
    main()
