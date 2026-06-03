# Tugas Besar Jaringan Komputer Modul 8 — Versi HTML for TESTING

Paket ini memakai file **HTML for TESTING** sebagai document root web server.

## Apakah ada perubahan dari versi sebelumnya?

Ada perubahan kecil tetapi penting:

1. `webserver.py` diubah agar `DOCUMENT_ROOT = "HTML"`.
2. `webserver.py` sekarang mendukung file statis selain HTML, yaitu CSS, PNG, JPG, JPEG, GIF, SVG, ICO, MP4, dan file lain via MIME type.
3. Struktur file HTML tidak lagi hanya `index.html` dan `page.html` di root folder, tetapi berada di dalam folder `HTML/`.
4. File Python tetap hanya 3:
   - `client.py`
   - `proxy.py`
   - `webserver.py`
5. Instruksi pengujian path disesuaikan memakai path dari folder HTML testing.

## Struktur Folder

```text
tubes_jarkom_modul8_html_testing/
├── client.py
├── proxy.py
├── webserver.py
└── HTML/
    ├── index.html
    ├── page.html
    ├── implementation.html
    ├── osi.html
    ├── qos.html
    ├── tcpip.html
    ├── css/
    │   └── style.css
    ├── assets/
    │   ├── iflab.png
    │   ├── network.png
    │   ├── osi.mp4
    │   ├── osi.png
    │   ├── tcpip-flow.png
    │   └── tcpip.png
    └── status/
        ├── 404.html
        ├── 500.html
        ├── 502.html
        └── 504.html
```

## Konfigurasi IP

### Pada `proxy.py`

Ubah IP Web Server:

```python
WEB_SERVER_IP = "192.168.1.12"
WEB_SERVER_PORT = 8000
```

### Pada `client.py`

Ubah IP Proxy dan Web Server:

```python
PROXY_IP = "192.168.1.11"
PROXY_PORT = 8080

WEB_SERVER_IP = "192.168.1.12"
WEB_SERVER_UDP_PORT = 9000
```

## Cara Menjalankan

### 1. Laptop Web Server

Pastikan folder `HTML/` berada sejajar dengan `webserver.py`.

```bash
python webserver.py
```

Server akan aktif pada:

```text
TCP HTTP : 0.0.0.0:8000
UDP Echo : 0.0.0.0:9000
```

### 2. Laptop Proxy

Ubah `WEB_SERVER_IP` di `proxy.py`, lalu jalankan:

```bash
python proxy.py
```

Proxy aktif pada:

```text
0.0.0.0:8080
```

### 3. Laptop Client

Ubah `PROXY_IP` dan `WEB_SERVER_IP` di `client.py`.

Mode TCP/HTTP:

```bash
python client.py tcp /index.html
python client.py tcp /implementation.html
python client.py tcp /osi.html
python client.py tcp /qos.html
python client.py tcp /tcpip.html
python client.py tcp /tidak_ada.html
```

Mode UDP/QoS:

```bash
python client.py udp --count 10
```

## Path Testing yang Disarankan

| Pengujian | Command |
|---|---|
| Halaman utama | `python client.py tcp /index.html` |
| Halaman implementasi | `python client.py tcp /implementation.html` |
| Halaman OSI | `python client.py tcp /osi.html` |
| Halaman QoS | `python client.py tcp /qos.html` |
| Halaman TCP/IP | `python client.py tcp /tcpip.html` |
| CSS asset | `python client.py tcp /css/style.css` |
| PNG asset | `python client.py tcp /assets/iflab.png` |
| 404 | `python client.py tcp /tidak_ada.html` |
| UDP QoS | `python client.py udp --count 10` |

## Catatan Pengujian Cache

Untuk menguji cache:

```bash
python client.py tcp /index.html
python client.py tcp /index.html
```

Ekspektasi:

- Request pertama: `Cache MISS`
- Request kedua: `Cache HIT`

Lakukan juga untuk asset:

```bash
python client.py tcp /css/style.css
python client.py tcp /css/style.css
```

## Catatan Penting

- Client HTTP tetap **tidak langsung** mengakses Web Server.
- Client HTTP tetap diarahkan ke Proxy port 8080.
- Proxy meneruskan request ke Web Server port 8000.
- Client UDP/QoS tetap langsung ke Web Server port 9000, karena UDP dipakai untuk pengukuran QoS.
- File Python tetap hanya 3, sesuai ketentuan.
