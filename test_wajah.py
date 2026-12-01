"""Tes: aturan penerimaan verifikasi wajah (periksa_wajah) dengan pendeteksi palsu, supaya deterministik dan tanpa gambar wajah.
Jalankan: pytest -q test_wajah.py"""
import io

import pytest
from PIL import Image

import app as A

W, H = 480, 640


class Pendeteksi:
    def __init__(self, kotak):
        self.kotak = kotak

    def detectMultiScale(self, gray, skala, tetangga, minSize=None):
        return list(self.kotak)


def _foto():
    b = io.BytesIO()
    Image.new("L", (W, H), 128).save(b, "JPEG")
    return b.getvalue()


def _kotak(lebar_rasio=0.6, dx=0, dy=0):
    ow, _ = A.ukuran_oval(W, H)
    w = int(ow * lebar_rasio)
    return (W // 2 - w // 2 + dx, H // 2 - w // 2 + dy, w, w)


def _pasang(monkeypatch, *daftar):
    monkeypatch.setattr(A, "kaskade_wajah", lambda: [Pendeteksi(d) for d in daftar])


def test_satu_pendeteksi_cukup(monkeypatch):
    """Regresi: dulu dua pendeteksi harus sepakat sehingga wajah asli di cahaya redup sering ditolak."""
    _pasang(monkeypatch, [_kotak()], [])
    assert A.periksa_wajah(_foto()) == (True, "ok")
    _pasang(monkeypatch, [], [_kotak()])
    assert A.periksa_wajah(_foto()) == (True, "ok")


def test_tak_ada_wajah(monkeypatch):
    _pasang(monkeypatch, [], [])
    ok, pesan = A.periksa_wajah(_foto())
    assert not ok and "tidak terdeteksi" in pesan


def test_di_luar_bingkai(monkeypatch):
    _pasang(monkeypatch, [_kotak(dx=-220, dy=-290)], [])
    ok, pesan = A.periksa_wajah(_foto())
    assert not ok and "bingkai oval" in pesan


def test_terlalu_jauh_dan_terlalu_dekat(monkeypatch):
    _pasang(monkeypatch, [_kotak(lebar_rasio=0.2)], [])
    assert "terlalu jauh" in A.periksa_wajah(_foto())[1]
    _pasang(monkeypatch, [_kotak(lebar_rasio=1.8)], [])
    assert "terlalu dekat" in A.periksa_wajah(_foto())[1]


def test_sedikit_meleset_dari_pusat_masih_diterima(monkeypatch):
    ow, oh = A.ukuran_oval(W, H)
    _pasang(monkeypatch, [_kotak(dx=int(ow * 0.55), dy=0)], [])     # pusat wajah sedikit di luar tepi oval (kuadrat jarak ~1.2)
    assert A.periksa_wajah(_foto())[0]
