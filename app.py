import sqlite3
from datetime import date
from io import BytesIO

import pandas as pd
import streamlit as st

DB_NAME = "inventaris.db"
BATAS_STOK = 5

st.set_page_config(
    page_title="Aplikasi Inventaris Barang",
    page_icon="📦",
    layout="wide"
)

def koneksi():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def siapkan_database():
    with koneksi() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS barang (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kode TEXT NOT NULL UNIQUE,
                nama TEXT NOT NULL,
                kategori TEXT NOT NULL,
                jumlah INTEGER NOT NULL,
                satuan TEXT NOT NULL,
                lokasi TEXT NOT NULL,
                kondisi TEXT NOT NULL,
                tanggal_masuk TEXT NOT NULL,
                keterangan TEXT
            )
        """)
        conn.commit()

def ambil_data():
    with koneksi() as conn:
        return pd.read_sql_query(
            "SELECT * FROM barang ORDER BY id DESC", conn
        )

def tambah_barang(data):
    with koneksi() as conn:
        conn.execute("""
            INSERT INTO barang
            (kode, nama, kategori, jumlah, satuan, lokasi, kondisi,
             tanggal_masuk, keterangan)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, data)
        conn.commit()

def ubah_barang(id_barang, data):
    with koneksi() as conn:
        conn.execute("""
            UPDATE barang
            SET kode=?, nama=?, kategori=?, jumlah=?, satuan=?,
                lokasi=?, kondisi=?, tanggal_masuk=?, keterangan=?
            WHERE id=?
        """, (*data, id_barang))
        conn.commit()

def hapus_barang(id_barang):
    with koneksi() as conn:
        conn.execute("DELETE FROM barang WHERE id=?", (id_barang,))
        conn.commit()

siapkan_database()

st.title("📦 Aplikasi Pendataan dan Pengawasan Inventaris Barang")
st.caption("Mencatat, mencari, memperbarui, dan memantau persediaan barang.")

data = ambil_data()

with st.sidebar:
    st.header("Menu Utama")
    menu = st.radio(
        "Pilih halaman:",
        ["Dashboard", "Tambah Barang", "Data Barang", "Edit / Hapus", "Ekspor Data"]
    )
    st.divider()
    st.info(f"Peringatan stok rendah: jumlah barang ≤ {BATAS_STOK} unit.")

if menu == "Dashboard":
    st.subheader("Ringkasan Inventaris")
    total_jenis = len(data)
    total_unit = int(data["jumlah"].sum()) if not data.empty else 0
    total_kategori = int(data["kategori"].nunique()) if not data.empty else 0
    stok_rendah = int((data["jumlah"] <= BATAS_STOK).sum()) if not data.empty else 0

    a, b, c, d = st.columns(4)
    a.metric("Jenis Barang", total_jenis)
    b.metric("Total Unit", total_unit)
    c.metric("Kategori", total_kategori)
    d.metric("Stok Rendah", stok_rendah)

    st.divider()
    st.subheader("Barang yang Perlu Diperhatikan")
    if data.empty:
        st.info("Belum ada data barang. Silakan tambahkan barang terlebih dahulu.")
    else:
        rendah = data[data["jumlah"] <= BATAS_STOK]
        if rendah.empty:
            st.success("Semua persediaan barang berada di atas batas minimum.")
        else:
            st.warning(f"Ada {len(rendah)} barang dengan stok {BATAS_STOK} unit atau kurang.")
            st.dataframe(
                rendah[["kode", "nama", "kategori", "jumlah", "satuan", "lokasi"]],
                use_container_width=True,
                hide_index=True
            )

    if not data.empty:
        st.subheader("Jumlah Barang Berdasarkan Kategori")
        ringkasan = data.groupby("kategori", as_index=False)["jumlah"].sum()
        st.bar_chart(ringkasan.set_index("kategori"))

elif menu == "Tambah Barang":
    st.subheader("➕ Formulir Tambah Barang")
    with st.form("form_tambah", clear_on_submit=True):
        col1, col2 = st.columns(2)
        kode = col1.text_input("Kode Barang *", placeholder="Contoh: BRG001")
        nama = col2.text_input("Nama Barang *", placeholder="Contoh: Mouse")
        kategori = col1.selectbox(
            "Kategori",
            ["Elektronik", "Alat Tulis", "Perabot", "Perlengkapan", "Lainnya"]
        )
        satuan = col2.selectbox("Satuan", ["Unit", "Pcs", "Buah", "Box", "Set"])
        jumlah = col1.number_input("Jumlah *", min_value=0, step=1, value=1)
        lokasi = col2.text_input("Lokasi Penyimpanan", placeholder="Contoh: Ruang Laboratorium")
        kondisi = col1.selectbox("Kondisi", ["Baik", "Rusak Ringan", "Rusak Berat"])
        tanggal_masuk = col2.date_input("Tanggal Masuk", value=date.today())
        keterangan = st.text_area("Keterangan (opsional)")
        simpan = st.form_submit_button("Simpan Barang", type="primary")

    if simpan:
        if not kode.strip() or not nama.strip() or not lokasi.strip():
            st.error("Kode, nama, dan lokasi barang wajib diisi.")
        else:
            try:
                tambah_barang((
                    kode.strip().upper(), nama.strip(), kategori, int(jumlah),
                    satuan, lokasi.strip(), kondisi, tanggal_masuk.isoformat(),
                    keterangan.strip()
                ))
                st.success("Data barang berhasil disimpan.")
                st.rerun()
            except sqlite3.IntegrityError:
                st.error("Kode barang sudah digunakan. Silakan gunakan kode yang berbeda.")

elif menu == "Data Barang":
    st.subheader("📋 Daftar Inventaris Barang")
    if data.empty:
        st.info("Belum ada data barang.")
    else:
        c1, c2, c3 = st.columns([2, 1, 1])
        kata_kunci = c1.text_input("Cari kode atau nama barang")
        pilihan_kategori = c2.selectbox(
            "Filter kategori", ["Semua"] + sorted(data["kategori"].dropna().unique().tolist())
        )
        status = c3.selectbox("Status stok", ["Semua", "Stok rendah", "Stok cukup"])

        hasil = data.copy()
        if kata_kunci:
            mask = (
                hasil["kode"].str.contains(kata_kunci, case=False, na=False)
                | hasil["nama"].str.contains(kata_kunci, case=False, na=False)
            )
            hasil = hasil[mask]
        if pilihan_kategori != "Semua":
            hasil = hasil[hasil["kategori"] == pilihan_kategori]
        if status == "Stok rendah":
            hasil = hasil[hasil["jumlah"] <= BATAS_STOK]
        elif status == "Stok cukup":
            hasil = hasil[hasil["jumlah"] > BATAS_STOK]

        kolom = ["kode", "nama", "kategori", "jumlah", "satuan", "lokasi",
                 "kondisi", "tanggal_masuk", "keterangan"]
        st.write(f"Menampilkan **{len(hasil)}** dari **{len(data)}** data barang.")
        st.dataframe(hasil[kolom], use_container_width=True, hide_index=True)

elif menu == "Edit / Hapus":
    st.subheader("✏️ Edit atau Hapus Barang")
    if data.empty:
        st.info("Belum ada data yang dapat diubah atau dihapus.")
    else:
        pilihan = st.selectbox(
            "Pilih barang berdasarkan kode dan nama",
            data["id"].tolist(),
            format_func=lambda x: (
                f'{data.loc[data["id"] == x, "kode"].iloc[0]} - '
                f'{data.loc[data["id"] == x, "nama"].iloc[0]}'
            )
        )
        barang = data[data["id"] == pilihan].iloc[0]

        with st.form("form_edit"):
            col1, col2 = st.columns(2)
            kode = col1.text_input("Kode Barang", value=str(barang["kode"]))
            nama = col2.text_input("Nama Barang", value=str(barang["nama"]))
            daftar_kategori = ["Elektronik", "Alat Tulis", "Perabot", "Perlengkapan", "Lainnya"]
            kategori_lama = str(barang["kategori"])
            kategori_opsi = daftar_kategori if kategori_lama in daftar_kategori else [kategori_lama] + daftar_kategori
            kategori = col1.selectbox("Kategori", kategori_opsi, index=kategori_opsi.index(kategori_lama))
            satuan_opsi = ["Unit", "Pcs", "Buah", "Box", "Set"]
            satuan_lama = str(barang["satuan"])
            if satuan_lama not in satuan_opsi:
                satuan_opsi = [satuan_lama] + satuan_opsi
            satuan = col2.selectbox("Satuan", satuan_opsi, index=satuan_opsi.index(satuan_lama))
            jumlah = col1.number_input("Jumlah", min_value=0, step=1, value=int(barang["jumlah"]))
            lokasi = col2.text_input("Lokasi", value=str(barang["lokasi"]))
            kondisi_opsi = ["Baik", "Rusak Ringan", "Rusak Berat"]
            kondisi_lama = str(barang["kondisi"])
            if kondisi_lama not in kondisi_opsi:
                kondisi_opsi = [kondisi_lama] + kondisi_opsi
            kondisi = col1.selectbox("Kondisi", kondisi_opsi, index=kondisi_opsi.index(kondisi_lama))
            try:
                tanggal_awal = date.fromisoformat(str(barang["tanggal_masuk"]))
            except ValueError:
                tanggal_awal = date.today()
            tanggal_masuk = col2.date_input("Tanggal Masuk", value=tanggal_awal)
            keterangan = st.text_area("Keterangan", value=str(barang["keterangan"] or ""))
            simpan_edit = st.form_submit_button("Simpan Perubahan", type="primary")

        if simpan_edit:
            if not kode.strip() or not nama.strip() or not lokasi.strip():
                st.error("Kode, nama, dan lokasi barang wajib diisi.")
            else:
                try:
                    ubah_barang(pilihan, (
                        kode.strip().upper(), nama.strip(), kategori, int(jumlah),
                        satuan, lokasi.strip(), kondisi, tanggal_masuk.isoformat(),
                        keterangan.strip()
                    ))
                    st.success("Data berhasil diperbarui.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Kode barang sudah digunakan oleh barang lain.")

        st.divider()
        st.warning("Penghapusan data tidak dapat dibatalkan.")
        konfirmasi = st.checkbox("Saya yakin ingin menghapus barang ini.")
        if st.button("Hapus Barang", disabled=not konfirmasi):
            hapus_barang(pilihan)
            st.success("Data barang berhasil dihapus.")
            st.rerun()

elif menu == "Ekspor Data":
    st.subheader("📥 Ekspor Data Inventaris")
    if data.empty:
        st.info("Belum ada data untuk diekspor.")
    else:
        hasil_ekspor = data.drop(columns=["id"])
        csv_data = hasil_ekspor.to_csv(index=False).encode("utf-8-sig")
        st.write("Unduh seluruh data inventaris dalam format CSV.")
        st.download_button(
            label="Download Data CSV",
            data=csv_data,
            file_name=f"laporan_inventaris_{date.today().isoformat()}.csv",
            mime="text/csv",
            type="primary"
        )
        st.dataframe(hasil_ekspor, use_container_width=True, hide_index=True)

st.sidebar.caption("Aplikasi praktikum Dasar Pemrograman • Python + Streamlit + SQLite")
