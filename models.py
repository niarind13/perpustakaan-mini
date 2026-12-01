
from abc import ABC, abstractmethod


class ValidasiError(Exception):
    """Input tidak valid (HTTP 400)."""


class TidakDitemukanError(Exception):
    """Data tidak ada (HTTP 404)."""


class KonflikError(Exception):
    """Aksi bentrok dengan status data (HTTP 409)."""


def cek_teks(nilai, nama):
    if not isinstance(nilai, str) or not nilai.strip():
        raise ValidasiError(
            f"'{nama}' wajib berupa teks dan tidak boleh kosong"
        )
    return nilai.strip()


class BahanPustaka(ABC):
    TIPE = ""
    DENDA_PER_HARI = 0

    def __init__(self, judul, penulis, tahun, tersedia=True, id=None):
        self.id = id
        self.judul = judul
        self.penulis = penulis
        self.tahun = tahun
        self.__tersedia = bool(tersedia)

    @property
    def judul(self):
        return self.__judul

    @judul.setter
    def judul(self, nilai):
        self.__judul = cek_teks(nilai, "judul")

    @property
    def penulis(self):
        return self.__penulis

    @penulis.setter
    def penulis(self, nilai):
        self.__penulis = cek_teks(nilai, "penulis")

    @property
    def tahun(self):
        return self.__tahun

    @tahun.setter
    def tahun(self, nilai):
        if type(nilai) is not int or not 1900 <= nilai <= 2100:
            raise ValidasiError(
                "'tahun' wajib angka bulat antara 1900 dan 2100"
            )
        self.__tahun = nilai

    @property
    def tersedia(self):
        return self.__tersedia

    def pinjam(self):
        if not self.__tersedia:
            raise KonflikError("Bahan pustaka sedang dipinjam")
        self.__tersedia = False

    def kembalikan(self):
        if self.__tersedia:
            raise KonflikError("Bahan pustaka tidak sedang dipinjam")
        self.__tersedia = True

    def hitung_denda(self, hari_telat):
        if type(hari_telat) is not int or not 0 <= hari_telat <= 3650:
            raise ValidasiError(
                "'hari_telat' wajib angka bulat antara 0 dan 3650"
            )
        return hari_telat * self.DENDA_PER_HARI

    @abstractmethod
    def keterangan(self):
        pass

    def ke_dict(self):
        return {
            "id": self.id,
            "tipe": self.TIPE,
            "judul": self.judul,
            "penulis": self.penulis,
            "tahun": self.tahun,
            "tersedia": self.tersedia,
            "keterangan": self.keterangan(),
        }


class Buku(BahanPustaka):
    TIPE = "buku"
    DENDA_PER_HARI = 1000

    def keterangan(self):
        return f"Buku karya {self.penulis}"


class Majalah(BahanPustaka):
    TIPE = "majalah"
    DENDA_PER_HARI = 500
    DENDA_MAKSIMAL = 10000

    def keterangan(self):
        return f"Majalah terbitan {self.penulis}"

    def hitung_denda(self, hari_telat):
        return min(
            super().hitung_denda(hari_telat),
            self.DENDA_MAKSIMAL
        )


JENIS = {
    "buku": Buku,
    "majalah": Majalah
}


def buat_bahan(data, tersedia=True, id=None):
    tipe = data.get("tipe")

    if not isinstance(tipe, str) or tipe not in JENIS:
        raise ValidasiError("'tipe' wajib 'buku' atau 'majalah'")

    return JENIS[tipe](
        data.get("judul"),
        data.get("penulis"),
        data.get("tahun"),
        tersedia,
        id
    )