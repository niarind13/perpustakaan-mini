
import os
import sqlite3
from contextlib import contextmanager

from models import (
    KonflikError,
    TidakDitemukanError,
    buat_bahan,
    cek_teks
)


SKEMA = """
CREATE TABLE IF NOT EXISTS bahan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipe TEXT NOT NULL CHECK (tipe IN ('buku', 'majalah')),
    judul TEXT NOT NULL,
    penulis TEXT NOT NULL,
    tahun INTEGER NOT NULL,
    tersedia INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS peminjaman (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bahan_id INTEGER NOT NULL REFERENCES bahan(id) ON DELETE CASCADE,
    peminjam TEXT NOT NULL,
    tgl_pinjam TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    tgl_kembali TEXT,
    denda INTEGER NOT NULL DEFAULT 0
);
"""


class Perpustakaan:

    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

        with self._koneksi() as db:
            db.executescript(SKEMA)

    @contextmanager
    def _koneksi(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")

        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _jadi_objek(baris):
        return buat_bahan(
            dict(baris),
            baris["tersedia"],
            baris["id"]
        )

    def semua(self, tipe=None, cari=""):
        with self._koneksi() as db:
            baris = db.execute(
                "SELECT * FROM bahan ORDER BY id"
            ).fetchall()

        hasil = []

        for b in baris:
            if tipe and b["tipe"] != tipe:
                continue

            if cari.lower() in b["judul"].lower():
                hasil.append(self._jadi_objek(b))

        return hasil

    def ambil(self, id):
        with self._koneksi() as db:
            baris = db.execute(
                "SELECT * FROM bahan WHERE id = ?",
                (id,)
            ).fetchone()

        if baris is None:
            raise TidakDitemukanError(
                f"Bahan dengan id {id} tidak ditemukan"
            )

        return self._jadi_objek(baris)

    def tambah(self, data):
        bahan = buat_bahan(data)

        with self._koneksi() as db:
            kursor = db.execute(
                """
                INSERT INTO bahan
                (tipe, judul, penulis, tahun)
                VALUES (?, ?, ?, ?)
                """,
                (
                    bahan.TIPE,
                    bahan.judul,
                    bahan.penulis,
                    bahan.tahun
                )
            )

        bahan.id = kursor.lastrowid
        return bahan

    def ubah(self, id, data):
        lama = self.ambil(id)

        baru = buat_bahan(
            {**lama.ke_dict(), **data},
            lama.tersedia,
            id
        )

        with self._koneksi() as db:
            db.execute(
                """
                UPDATE bahan
                SET tipe=?, judul=?, penulis=?, tahun=?
                WHERE id=?
                """,
                (
                    baru.TIPE,
                    baru.judul,
                    baru.penulis,
                    baru.tahun,
                    id
                )
            )

        return baru

    def hapus(self, id):
        if not self.ambil(id).tersedia:
            raise KonflikError(
                "Tidak bisa menghapus bahan yang sedang dipinjam"
            )

        with self._koneksi() as db:
            db.execute(
                "DELETE FROM bahan WHERE id = ?",
                (id,)
            )

    def pinjam(self, id, peminjam):
        peminjam = cek_teks(peminjam, "peminjam")
        bahan = self.ambil(id)
        bahan.pinjam()

        with self._koneksi() as db:
            hasil = db.execute(
                """
                UPDATE bahan SET tersedia = 0
                WHERE id = ? AND tersedia = 1
                """,
                (id,)
            )

            if hasil.rowcount == 0:
                raise KonflikError(
                    "Bahan pustaka sedang dipinjam"
                )

            db.execute(
                """
                INSERT INTO peminjaman (bahan_id, peminjam)
                VALUES (?, ?)
                """,
                (id, peminjam)
            )

        return bahan

    def kembalikan(self, id, hari_telat):
        bahan = self.ambil(id)

        denda = bahan.hitung_denda(hari_telat)
        bahan.kembalikan()

        with self._koneksi() as db:
            db.execute(
                "UPDATE bahan SET tersedia = 1 WHERE id = ?",
                (id,)
            )

            db.execute(
                """
                UPDATE peminjaman
                SET tgl_kembali = CURRENT_TIMESTAMP, denda = ?
                WHERE bahan_id = ? AND tgl_kembali IS NULL
                """,
                (denda, id)
            )

        return bahan, denda