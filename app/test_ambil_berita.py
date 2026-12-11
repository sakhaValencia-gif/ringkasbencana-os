"""Tes kecil untuk ambil_berita. Jalankan: python -m pytest app/test_ambil_berita.py"""
import socket

import httpx
import pytest

import ambil_berita as ab

HALAMAN = ("<html><body><article><h1>Banjir</h1>"
           + "".join(f"<p>Banjir melanda kabupaten ke-{i} di Sumatera Utara dan warga mengungsi ke posko terdekat.</p>" for i in range(6))
           + "</article></body></html>")


@pytest.fixture(autouse=True)
def dns_palsu(monkeypatch):
    asli = socket.getaddrinfo

    def palsu(host, *a, **k):
        if host.endswith(".test"):
            return [(socket.AF_INET, 0, 0, "", ("93.184.216.34", 0))]
        return asli(host, *a, **k)

    monkeypatch.setattr(ab.socket, "getaddrinfo", palsu)


def klien(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def situs(robots="", status=200, ctype="text/html", body=HALAMAN):
    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404 if not robots else 200, text=robots)
        return httpx.Response(status, text=body, headers={"content-type": ctype})
    return klien(handler)


def test_berhasil_mengambil_isi():
    assert "Sumatera Utara" in ab.ambil_teks("https://berita.test/banjir", situs())


@pytest.mark.parametrize("url", ["ftp://berita.test/x", "http://127.0.0.1:8000/", "http://10.0.0.5/"])
def test_tolak_skema_dan_alamat_internal(url):
    with pytest.raises(ab.GagalAmbil):
        ab.ambil_teks(url, situs())


def test_tolak_jika_robots_melarang():
    with pytest.raises(ab.GagalAmbil, match="robots"):
        ab.ambil_teks("https://berita.test/banjir", situs(robots="User-agent: *\nDisallow: /"))


def test_tolak_situs_403():
    with pytest.raises(ab.GagalAmbil, match="403"):
        ab.ambil_teks("https://berita.test/banjir", situs(status=403))


def test_pengalihan_ke_alamat_internal_ditolak():
    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(302, headers={"location": "http://127.0.0.1:8001/"})
    with pytest.raises(ab.GagalAmbil, match="internal"):
        ab.ambil_teks("https://berita.test/x", klien(handler))


def test_halaman_terlalu_pendek_atau_bukan_html():
    with pytest.raises(ab.GagalAmbil):
        ab.ambil_teks("https://berita.test/x", situs(body="<html><body><p>singkat</p></body></html>"))
    with pytest.raises(ab.GagalAmbil, match="HTML"):
        ab.ambil_teks("https://berita.test/x", situs(ctype="application/pdf"))
