"""Ambil isi berita dari sebuah link: hanya http(s), menolak alamat internal, patuh robots.txt."""
import ipaddress
import socket
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
import trafilatura

UA = "RingkasBencana-demo/1.0 (tugas kuliah UNESA)"
MAKS_BYTE = 2_000_000
MAKS_ALIH = 3
MIN_KATA = 30


class GagalAmbil(Exception):
    """Pesannya sudah ramah pengguna, aman ditampilkan langsung."""


def _periksa(url: str):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise GagalAmbil("Link harus diawali http:// atau https://")
    # Tolak alamat internal supaya frontend tidak bisa dipakai menembak layanan lain
    # (backend, model-service, Prometheus). shortcut: DNS bisa berubah antara cek dan
    # sambung, cukup untuk demo lokal; untuk produksi pakai proxy keluar.
    try:
        infos = socket.getaddrinfo(p.hostname, None)
    except socket.gaierror:
        raise GagalAmbil("Alamat situs tidak ditemukan.")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            raise GagalAmbil("Alamat internal tidak diizinkan.")
    return p


def _get(client: httpx.Client, url: str):
    """GET dengan pengalihan diikuti manual (tiap lompatan diperiksa) dan batas ukuran."""
    for _ in range(MAKS_ALIH + 1):
        _periksa(url)
        with client.stream("GET", url, headers={"User-Agent": UA}) as r:
            if r.is_redirect:
                url = urljoin(url, r.headers.get("location", ""))
                continue
            body = b""
            for chunk in r.iter_bytes():
                body += chunk
                if len(body) > MAKS_BYTE:
                    raise GagalAmbil("Halaman terlalu besar untuk diproses.")
            return r.status_code, r.headers.get("content-type", ""), body
    raise GagalAmbil("Terlalu banyak pengalihan.")


def ambil_teks(url: str, client: httpx.Client | None = None) -> str:
    url = url.strip()
    p = _periksa(url)
    punya_client = client is None
    client = client or httpx.Client(timeout=10.0)
    try:
        status, _, body = _get(client, f"{p.scheme}://{p.netloc}/robots.txt")
        if status == 200:
            rp = RobotFileParser()
            rp.parse(body.decode("utf-8", "replace").splitlines())
            if not rp.can_fetch(UA, url):
                raise GagalAmbil("Situs ini melarang pengambilan otomatis (robots.txt). Tempel teksnya di tab Teks.")
        elif status >= 500:
            raise GagalAmbil("robots.txt situs tidak dapat dibaca.")

        status, ctype, body = _get(client, url)
        if status in (401, 402, 403, 429):
            raise GagalAmbil(f"Situs menolak akses otomatis (HTTP {status}). Tempel teksnya di tab Teks.")
        if status != 200:
            raise GagalAmbil(f"Situs mengembalikan HTTP {status}.")
        if "html" not in ctype.lower():
            raise GagalAmbil("Link bukan halaman berita (bukan HTML).")
    except httpx.HTTPError:
        raise GagalAmbil("Situs tidak dapat dihubungi atau terlalu lama menjawab.")
    finally:
        if punya_client:
            client.close()

    teks = trafilatura.extract(body, include_comments=False, include_tables=False)
    if not teks or len(teks.split()) < MIN_KATA:
        raise GagalAmbil("Isi berita tidak terbaca (mungkin berbayar atau dimuat lewat JavaScript). Tempel teksnya di tab Teks.")
    return teks
