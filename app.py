
import os
import sqlite3

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from database import Perpustakaan
from models import (
    KonflikError,
    TidakDitemukanError,
    ValidasiError
)


ID = "<int(max=999999999):id>"


def sukses(data, status=200):
    return jsonify({
        "sukses": True,
        "data": data
    }), status


def gagal(pesan, status):
    return jsonify({
        "sukses": False,
        "error": pesan
    }), status


def baca_json():
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        raise ValidasiError(
            "Body harus berupa objek JSON yang tidak kosong"
        )

    return data


def buat_app(db_path=None):
    app = Flask(__name__)

    perpus = Perpustakaan(
        db_path or os.getenv(
            "DB_PATH",
            "data/perpustakaan.db"
        )
    )

    @app.get("/")
    def beranda():
        return app.send_static_file("index.html")

    @app.get("/api/health")
    def health():
        try:
            perpus.semua()
        except sqlite3.Error:
            return gagal(
                "Database tidak dapat diakses",
                503
            )

        return sukses({"status": "ok"})

    @app.get("/api/bahan")
    def daftar():
        hasil = perpus.semua(
            request.args.get("tipe"),
            request.args.get("cari", "")
        )

        return sukses([
            b.ke_dict() for b in hasil
        ])

    @app.get(f"/api/bahan/{ID}")
    def detail(id):
        return sukses(
            perpus.ambil(id).ke_dict()
        )

    @app.post("/api/bahan")
    def tambah():
        return sukses(
            perpus.tambah(baca_json()).ke_dict(),
            201
        )

    @app.put(f"/api/bahan/{ID}")
    def ubah(id):
        return sukses(
            perpus.ubah(id, baca_json()).ke_dict()
        )

    @app.delete(f"/api/bahan/{ID}")
    def hapus(id):
        perpus.hapus(id)
        return sukses({"id": id})

    @app.post(f"/api/bahan/{ID}/pinjam")
    def pinjam(id):
        return sukses(
            perpus.pinjam(
                id,
                baca_json().get("peminjam")
            ).ke_dict()
        )

    @app.post(f"/api/bahan/{ID}/kembali")
    def kembali(id):
        bahan, denda = perpus.kembalikan(
            id,
            baca_json().get("hari_telat")
        )

        return sukses({
            **bahan.ke_dict(),
            "denda": denda
        })

    @app.errorhandler(ValidasiError)
    def salah_input(e):
        return gagal(str(e), 400)

    @app.errorhandler(TidakDitemukanError)
    def tidak_ada(e):
        return gagal(str(e), 404)

    @app.errorhandler(KonflikError)
    def bentrok(e):
        return gagal(str(e), 409)

    @app.errorhandler(HTTPException)
    def error_http(e):
        pesan = {
            404: "Alamat tidak ditemukan",
            405: "Method tidak diizinkan"
        }

        return gagal(
            pesan.get(e.code, e.description),
            e.code
        )

    @app.errorhandler(Exception)
    def error_server(e):
        app.logger.exception(e)
        return gagal(
            "Terjadi kesalahan di server",
            500
        )

    return app


app = buat_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000
    )