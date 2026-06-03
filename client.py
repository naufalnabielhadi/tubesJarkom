"""
client.py
Tugas Besar Jaringan Komputer Modul 8
Client TCP/HTTP via Proxy dan UDP/QoS ke Web Server.

Jalankan di Laptop Client.
"""

import socket
import argparse
import time
import statistics

# =========================
# KONFIGURASI CLIENT
# =========================
# UBAH IP INI sesuai IPv4 laptop Proxy Server Anda.
# Contoh: PROXY_IP = "192.168.1.11"
PROXY_IP = "10.200.46.175"
PROXY_PORT = 8080

# UBAH IP INI sesuai IPv4 laptop Web Server Anda untuk pengujian UDP/QoS.
# Contoh: WEB_SERVER_IP = "192.168.1.12"
WEB_SERVER_IP = "10.200.46.194"
WEB_SERVER_UDP_PORT = 9000

BUFFER_SIZE = 4096
TCP_TIMEOUT = 5
UDP_TIMEOUT = 1


def receive_all(sock: socket.socket) -> bytes:
    chunks = []
    while True:
        data = sock.recv(BUFFER_SIZE)
        if not data:
            break
        chunks.append(data)
    return b"".join(chunks)


def run_tcp_http(path: str) -> None:
    if not path.startswith("/"):
        path = "/" + path

    request = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {PROXY_IP}:{PROXY_PORT}\r\n"
        "Connection: close\r\n"
        "User-Agent: SimpleSocketClient/1.0\r\n"
        "\r\n"
    ).encode("utf-8")

    print("=== MODE TCP/HTTP VIA PROXY ===")
    print(f"Target Proxy : {PROXY_IP}:{PROXY_PORT}")
    print(f"Path         : {path}")

    start = time.time()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as tcp_socket:
            tcp_socket.settimeout(TCP_TIMEOUT)
            tcp_socket.connect((PROXY_IP, PROXY_PORT))
            tcp_socket.sendall(request)
            response = receive_all(tcp_socket)

        elapsed_ms = (time.time() - start) * 1000
        print(f"Waktu respons: {elapsed_ms:.2f} ms")
        print("\n=== RESPONSE HTTP ===")
        print(response.decode("utf-8", errors="replace"))

    except socket.timeout:
        print("ERROR: Timeout saat menghubungi Proxy.")
    except ConnectionRefusedError:
        print("ERROR: Connection refused. Pastikan proxy.py berjalan dan IP/port benar.")
    except OSError as exc:
        print(f"ERROR: Gagal konek ke Proxy: {exc}")


def calculate_jitter(rtts):
    if len(rtts) < 2:
        return 0.0
    diffs = [abs(rtts[i] - rtts[i - 1]) for i in range(1, len(rtts))]
    return sum(diffs) / len(diffs)


def run_udp_qos(count: int) -> None:
    print("=== MODE UDP/QoS ===")
    print(f"Target Web Server UDP : {WEB_SERVER_IP}:{WEB_SERVER_UDP_PORT}")
    print(f"Jumlah paket          : {count}")

    sent_packets = 0
    received_packets = 0
    rtts = []
    total_received_bytes = 0

    test_start = time.time()

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_socket:
        udp_socket.settimeout(UDP_TIMEOUT)

        for seq in range(1, count + 1):
            send_time = time.time()
            payload = f"Ping {seq} {send_time}"
            payload_bytes = payload.encode("utf-8")

            try:
                sent_packets += 1
                udp_socket.sendto(payload_bytes, (WEB_SERVER_IP, WEB_SERVER_UDP_PORT))

                data, server_address = udp_socket.recvfrom(BUFFER_SIZE)
                receive_time = time.time()

                rtt_ms = (receive_time - send_time) * 1000
                rtts.append(rtt_ms)
                received_packets += 1
                total_received_bytes += len(data)

                print(
                    f"Reply from {server_address[0]}:{server_address[1]} | "
                    f"seq={seq} | bytes={len(data)} | RTT={rtt_ms:.2f} ms | payload='{data.decode('utf-8', errors='replace')}'"
                )
            except socket.timeout:
                print(f"seq={seq} | Request timed out")
            except OSError as exc:
                print(f"seq={seq} | ERROR UDP: {exc}")

            time.sleep(0.1)

    test_end = time.time()
    duration = max(test_end - test_start, 0.000001)
    lost_packets = sent_packets - received_packets
    packet_loss = (lost_packets / sent_packets * 100) if sent_packets > 0 else 0
    throughput_bps = (total_received_bytes * 8) / duration

    print("\n=== HASIL QoS ===")
    print(f"Paket dikirim              : {sent_packets}")
    print(f"Paket diterima             : {received_packets}")
    print(f"Paket hilang               : {lost_packets}")
    print(f"Packet Loss                : {packet_loss:.2f}%")

    if rtts:
        print(f"RTT minimum                : {min(rtts):.2f} ms")
        print(f"RTT rata-rata              : {statistics.mean(rtts):.2f} ms")
        print(f"RTT maksimum               : {max(rtts):.2f} ms")
        print(f"Jitter                     : {calculate_jitter(rtts):.2f} ms")
    else:
        print("RTT minimum                : -")
        print("RTT rata-rata              : -")
        print("RTT maksimum               : -")
        print("Jitter                     : -")

    print(f"Throughput                 : {throughput_bps:.2f} bps")
    print(f"Durasi pengujian           : {duration:.2f} detik")


def main() -> None:
    parser = argparse.ArgumentParser(description="Client TCP/HTTP via Proxy dan UDP/QoS")
    subparsers = parser.add_subparsers(dest="mode", required=True)

    tcp_parser = subparsers.add_parser("tcp", help="Kirim HTTP GET ke Proxy")
    tcp_parser.add_argument("path", nargs="?", default="/index.html", help="Path HTTP, contoh: /index.html atau /page.html")

    udp_parser = subparsers.add_parser("udp", help="Uji QoS UDP ke Web Server")
    udp_parser.add_argument("--count", type=int, default=10, help="Jumlah paket UDP, minimal 10 disarankan")

    args = parser.parse_args()

    if args.mode == "tcp":
        run_tcp_http(args.path)
    elif args.mode == "udp":
        if args.count < 10:
            print("Catatan: ketentuan tugas meminta minimal 10 paket. Count dinaikkan menjadi 10.")
            args.count = 10
        run_udp_qos(args.count)


if __name__ == "__main__":
    main()
