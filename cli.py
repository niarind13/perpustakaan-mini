
from models import KonflikError, ValidasiError, buat_bahan

koleksi = []


def tampilkan():
    if not koleksi:
        print("Koleksi masih kosong")

    for nomor, bahan in enumerate(koleksi, start=1):
        status = "Tersedia" if bahan.tersedia else "Dipinjam"
        print(
            f"{nomor}. {bahan.judul} ({bahan.tahun}) "
            f"- {bahan.keterangan()} [{status}]"
        )


def tambah():
    data = {
        "tipe": input("Tipe (buku/majalah): "),
        "judul": input("Judul: "),
        "penulis": input("Penulis/Penerbit: "),
        "tahun": int(input("Tahun: ")),
    }

    koleksi.append(buat_bahan(data))
    print("Berhasil ditambahkan")


def pilih():
    nomor = int(input("Nomor bahan: "))

    if nomor < 1 or nomor > len(koleksi):
        raise ValidasiError("Nomor tidak ada")

    return koleksi[nomor - 1]


def main():
    while True:
        print("\n1.Lihat 2.Tambah 3.Pinjam 4.Kembalikan 0.Keluar")
        menu = input("Pilih: ")

        try:
            if menu == "1":
                tampilkan()

            elif menu == "2":
                tambah()

            elif menu == "3":
                pilih().pinjam()
                print("Berhasil dipinjam")

            elif menu == "4":
                bahan = pilih()
                denda = bahan.hitung_denda(
                    int(input("Hari terlambat: "))
                )
                bahan.kembalikan()
                print(f"Berhasil dikembalikan. Denda: Rp{denda}")

            elif menu == "0":
                break

            else:
                print("Menu tidak dikenal")

        except ValueError:
            print("Error: masukkan angka yang benar")

        except (ValidasiError, KonflikError) as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()