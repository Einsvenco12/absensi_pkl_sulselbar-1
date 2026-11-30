"""Tes: impor peserta dari Excel/CSV (PIN dari NIM/NISN, singkatan divisi, pemeriksaan sebelum simpan).
Jalankan: pytest -q test_impor_peserta.py"""
import io

import openpyxl
import pandas as pd
import pytest

import app as A


@pytest.mark.parametrize("nim,pin", [
    ("20242020013", "020013"),          # lebih dari 6 digit: 6 terakhir, angka 0 di depan dipertahankan
    ("0097333143", "333143"),
    ("21058", "21058"),                 # 5 digit: dipakai semuanya
    ("H2401231115", "231115"),          # huruf di depan dibuang oleh pemotongan 6 terakhir
    (20242020013, "020013"),
    ("242283.0", "242283"),
])
def test_pin_dari_nim(nim, pin):
    assert A.pin_dari_nim(nim) == (pin, "")


@pytest.mark.parametrize("nim", ["", None, "nan", "123", "AB12CD34"])
def test_pin_dari_nim_tidak_valid(nim):
    pin, galat = A.pin_dari_nim(nim)
    assert pin is None and galat


def _df(*baris):
    return pd.DataFrame(baris, columns=A.KOLOM_IMPOR).astype(str)


def test_singkatan_divisi_semua_ada_di_daftar_resmi():
    assert set(A.SINGKATAN_DIVISI.values()) <= set(A.DIVISI_GEDUNG)
    assert A._divisi_dari_teks("DCS\n(DEKOM)") == "Divisi DCS (DEKOM)" and A.DIVISI_GEDUNG["Divisi DCS (DEKOM)"] == "B"
    assert A._divisi_dari_teks("DCS") == "Divisi Corporate Secretary (CORSEC)"
    assert A._divisi_dari_teks("DJS\n(PRIORITY)") == "Divisi Dana dan Jasa"
    assert A._divisi_dari_teks("DDL \n") == "Divisi Digitalisasi dan Layanan"
    assert A._divisi_dari_teks("divisi umum") == "Divisi Umum"
    assert A._divisi_dari_teks("DPLK") is None


def test_rapikan_nama():
    assert A._rapikan_nama("STEVY SALU'LIMBONG") == "Stevy Salu'limbong"
    assert A._rapikan_nama("EINS VENCO CHAIROU ") == "Eins Venco Chairou"


def test_siapkan_impor_menandai_masalah(eng_kosong):
    ada = A.list_peserta(eng_kosong)["nama"].tolist()
    df = _df(
        ["ALIYAH MUTHIA", "DHC", "", "20242020013", "1302102204022042", "", "", "", "", ""],
        ["BUDI", "DPLK", "", "242283", "", "", "", "", "", ""],                 # divisi tidak dikenal
        ["CITRA", "DKA", "", "", "", "", "", "", "", ""],                       # NIM kosong
        ["ALIYAH MUTHIA", "DHC", "", "20242020013", "", "", "", "", "", ""],    # dobel di berkas
        [ada[0], "DHC", "", "242283", "", "", "", "", "", ""],                  # sudah terdaftar
        ["NABIATUL HIKMAH B", "DCS\n(DEKOM)", "B", "3098222118", "", "", "", "", "", ""],   # gedung dari kolom, bukan dari divisi
        ["", "", "", "", "", "", "", "", "", ""],                               # baris kosong diabaikan
    )
    h = A.siapkan_impor(df, ada)
    assert [bool(b["error"]) for b in h] == [False, True, True, True, True, False]
    assert h[0]["pin"] == "020013" and h[0]["gedung"] == "A"
    assert h[5]["gedung"] == "B" and h[5]["divisi"] == "Divisi DCS (DEKOM)"


def test_impor_menyimpan_dan_pin_bisa_dipakai_login(eng_kosong):
    df = _df(["SALFA BILA", "DKA", "", "21058", "1302100005460477", "Univ X", "Akuntansi", "Semester 7", "2026-10-13", "2026-12-13"])
    h = A.siapkan_impor(df, A.list_peserta(eng_kosong)["nama"].tolist())
    assert A.impor_peserta(eng_kosong, h) == (1, [])
    assert A.cek_pin(eng_kosong, "Salfa Bila", "21058")
    assert not A.cek_pin(eng_kosong, "Salfa Bila", "000000")
    p = A.get_peserta(eng_kosong, "Salfa Bila")
    assert p["gedung"] == "A" and p["divisi"] == "Divisi Keuangan dan Akuntansi"
    # diulang: sudah terdaftar, tidak menimpa
    h2 = A.siapkan_impor(df, A.list_peserta(eng_kosong)["nama"].tolist())
    assert h2[0]["error"] and A.impor_peserta(eng_kosong, h2) == (0, [])


def test_baca_berkas_menjaga_angka_nol_dan_alias_kolom():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["NO.", "UNIT KERJA", "NAMA LENGKAP", "NO. REK", "NIM/NISN"])
    ws.append([1, "DHC", "ANDI AFDAL ISRA", "1302100005464375", "0097333143"])
    buf = io.BytesIO()
    wb.save(buf)
    df = A.baca_berkas_impor(buf.getvalue(), "x.xlsx")
    assert df.iloc[0]["NIM/NISN"] == "0097333143" and df.iloc[0]["Divisi"] == "DHC" and df.iloc[0]["No Rekening"] == "1302100005464375"


def test_template_bisa_dibaca_kembali():
    df = A.baca_berkas_impor(A._template_impor_xlsx(), "template.xlsx")
    assert list(df.columns) == A.KOLOM_IMPOR and len(df) == 1
