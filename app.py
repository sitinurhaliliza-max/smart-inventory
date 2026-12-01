import streamlit as st
import json
import os
import pandas as pd

# -------------------- PENGATURAN HALAMAN --------------------
st.set_page_config(
    page_title="Smart Inventory",
    page_icon="📦",
    layout="wide"
)

FILE_DATA = "data_barang.json"

# -------------------- FUNGSI PENYIMPANAN DATA --------------------
def baca_data():
    """Membaca data inventaris dari file JSON."""
    if os.path.exists(FILE_DATA):
        try:
            with open(FILE_DATA, "r", encoding="utf-8") as file:
                data = json.load(file)

            # Menyesuaikan data lama dari praktikum sebelumnya.
            # Data lama hanya memiliki nama, harga, dan jumlah.
            for barang in data:
                if "kategori" not in barang:
                    barang["kategori"] = "Lainnya"

            return data
        except (json.JSONDecodeError, TypeError):
            st.error("File data_barang.json tidak dapat dibaca. Periksa isi file tersebut.")
            return []
    return []


def simpan_data():
    """Menyimpan seluruh data inventaris ke file JSON."""
    with open(FILE_DATA, "w", encoding="utf-8") as file:
        json.dump(st.session_state.daftar_barang, file, indent=4, ensure_ascii=False)


if "daftar_barang" not in st.session_state:
    st.session_state.daftar_barang = baca_data()

# -------------------- JUDUL DAN MENU --------------------
st.title("📦 SMART INVENTORY")
st.write("Aplikasi Pengelolaan Data Inventaris Barang")

menu = st.sidebar.radio(
    "Menu Utama",
    ["Dashboard", "Tambah Barang", "Daftar Barang", "Edit Barang", "Hapus Barang"]
)

# -------------------- DASHBOARD --------------------
if menu == "Dashboard":
    st.header("📊 Dashboard Inventaris")

    data = st.session_state.daftar_barang
    total_jenis = len(data)
    total_barang = sum(b["jumlah"] for b in data)
    total_nilai = sum(b["harga"] * b["jumlah"] for b in data)
    stok_menipis = sum(1 for b in data if b["jumlah"] < 5)

    kolom1, kolom2, kolom3, kolom4 = st.columns(4)
    kolom1.metric("Jenis Barang", total_jenis)
    kolom2.metric("Total Barang", total_barang)
    kolom3.metric("Nilai Inventaris", f"Rp{total_nilai:,}")
    kolom4.metric("Stok Menipis", stok_menipis)

    st.subheader("Informasi Stok")
    barang_menipis = [b for b in data if b["jumlah"] < 5]

    if barang_menipis:
        for barang in barang_menipis:
            st.warning(
                f"Stok {barang['nama']} tinggal {barang['jumlah']} unit!"
            )
    else:
        st.success("Tidak ada barang dengan stok menipis.")

# -------------------- TAMBAH BARANG --------------------
elif menu == "Tambah Barang":
    st.header("➕ Tambah Barang")

    with st.form("form_tambah"):
        nama = st.text_input("Nama Barang")
        kategori = st.selectbox(
            "Kategori",
            ["Elektronik", "Alat Tulis", "Perabot", "Lainnya"]
        )
        harga = st.number_input(
            "Harga Barang (Rp)", min_value=1, step=1000
        )
        jumlah = st.number_input(
            "Jumlah Barang", min_value=1, step=1
        )
        tombol = st.form_submit_button("Simpan Barang")

        if tombol:
            nama_bersih = nama.strip()

            if nama_bersih == "":
                st.error("Nama barang harus diisi.")
            elif any(
                b["nama"].lower() == nama_bersih.lower()
                for b in st.session_state.daftar_barang
            ):
                st.error("Nama barang sudah tersedia.")
            else:
                barang = {
                    "nama": nama_bersih,
                    "kategori": kategori,
                    "harga": int(harga),
                    "jumlah": int(jumlah)
                }
                st.session_state.daftar_barang.append(barang)
                simpan_data()
                st.success("Barang berhasil ditambahkan!")

# -------------------- DAFTAR BARANG DAN PENCARIAN --------------------
elif menu == "Daftar Barang":
    st.header("📋 Daftar Inventaris")
    data = st.session_state.daftar_barang

    if data:
        pencarian = st.text_input("🔍 Cari nama barang")
        hasil = [
            b for b in data
            if pencarian.lower() in b["nama"].lower()
        ]

        if hasil:
            tabel = []
            for b in hasil:
                tabel.append({
                    "Nama Barang": b["nama"],
                    "Kategori": b.get("kategori", "Lainnya"),
                    "Harga (Rp)": b["harga"],
                    "Jumlah": b["jumlah"],
                    "Nilai Stok (Rp)": b["harga"] * b["jumlah"],
                    "Status": "Stok Menipis" if b["jumlah"] < 5 else "Stok Aman"
                })

            st.dataframe(pd.DataFrame(tabel), use_container_width=True)

            csv_data = pd.DataFrame(tabel).to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Data CSV",
                data=csv_data,
                file_name="data_inventaris.csv",
                mime="text/csv"
            )
        else:
            st.warning("Barang tidak ditemukan.")
    else:
        st.info("Belum ada barang yang dimasukkan.")

# -------------------- EDIT BARANG --------------------
elif menu == "Edit Barang":
    st.header("✏️ Edit Data Barang")
    data = st.session_state.daftar_barang

    if data:
        pilihan = st.selectbox(
            "Pilih Barang",
            range(len(data)),
            format_func=lambda i: data[i]["nama"]
        )
        barang = data[pilihan]
        daftar_kategori = ["Elektronik", "Alat Tulis", "Perabot", "Lainnya"]
        kategori_lama = barang.get("kategori", "Lainnya")
        indeks_kategori = daftar_kategori.index(kategori_lama)

        with st.form("form_edit"):
            nama_baru = st.text_input("Nama Barang", value=barang["nama"])
            kategori_baru = st.selectbox(
                "Kategori", daftar_kategori, index=indeks_kategori
            )
            harga_baru = st.number_input(
                "Harga Barang (Rp)", min_value=1, value=int(barang["harga"])
            )
            jumlah_baru = st.number_input(
                "Jumlah Barang", min_value=1, value=int(barang["jumlah"])
            )
            tombol_edit = st.form_submit_button("Simpan Perubahan")

            if tombol_edit:
                nama_bersih = nama_baru.strip()
                nama_duplikat = any(
                    i != pilihan and b["nama"].lower() == nama_bersih.lower()
                    for i, b in enumerate(data)
                )

                if nama_bersih == "":
                    st.error("Nama barang tidak boleh kosong.")
                elif nama_duplikat:
                    st.error("Nama barang sudah digunakan.")
                else:
                    data[pilihan] = {
                        "nama": nama_bersih,
                        "kategori": kategori_baru,
                        "harga": int(harga_baru),
                        "jumlah": int(jumlah_baru)
                    }
                    simpan_data()
                    st.success("Data berhasil diperbarui!")
                    st.rerun()
    else:
        st.info("Belum ada barang untuk diedit.")

# -------------------- HAPUS BARANG --------------------
elif menu == "Hapus Barang":
    st.header("🗑️ Hapus Data Barang")
    data = st.session_state.daftar_barang

    if data:
        pilihan_hapus = st.selectbox(
            "Pilih barang yang akan dihapus",
            range(len(data)),
            format_func=lambda i: data[i]["nama"]
        )
        st.write("Barang dipilih:", data[pilihan_hapus]["nama"])
        konfirmasi = st.checkbox("Saya yakin ingin menghapus barang ini.")

        if st.button("Hapus Barang"):
            if konfirmasi:
                data.pop(pilihan_hapus)
                simpan_data()
                st.success("Barang berhasil dihapus.")
                st.rerun()
            else:
                st.warning("Centang konfirmasi terlebih dahulu.")
    else:
        st.info("Belum ada barang untuk dihapus.")

# -------------------- KETERANGAN SIDEBAR --------------------
st.sidebar.divider()
st.sidebar.caption("Smart Inventory")
st.sidebar.caption("Challenge Week-3 | Dasar Pemrograman Python")
