import streamlit as st
import sqlite3
import qrcode
import io
import csv
from datetime import datetime
 
st.set_page_config(page_title="Smart Attendance", page_icon="📋")
DB = "absensi.db"
 
# Membuat tabel database jika belum ada
def siapkan_database():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS absensi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sesi TEXT,
            nim TEXT,
            nama TEXT,
            waktu TEXT,
            UNIQUE(sesi, nim)
        )
    """)
    conn.commit()
    conn.close()
 
siapkan_database()
 
# Menyimpan absensi
def simpan_absensi(sesi, nim, nama):
    conn = sqlite3.connect(DB)
    try:
        conn.execute(
            "INSERT INTO absensi (sesi, nim, nama, waktu) VALUES (?, ?, ?, ?)",
            (sesi, nim, nama, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        hasil = True
    except sqlite3.IntegrityError:
        hasil = False
    conn.close()
    return hasil
 
# Membaca data absensi
def baca_absensi(sesi):
    conn = sqlite3.connect(DB)
    data = conn.execute(
        "SELECT nim, nama, waktu FROM absensi WHERE sesi=? ORDER BY id DESC",
        (sesi,)
    ).fetchall()
    conn.close()
    return data
 
st.title("📋 Smart Attendance QR Code")
 
# Jika halaman dibuka dengan parameter sesi, tampilkan form mahasiswa
sesi_url = st.query_params.get("sesi")
 
if sesi_url:
    st.subheader("Form Absensi Mahasiswa")
    st.write("Sesi:", sesi_url)
 
    with st.form("form_absensi"):
        nim = st.text_input("NIM")
        nama = st.text_input("Nama lengkap")
        kirim = st.form_submit_button("Kirim Absensi")
 
    if kirim:
        if nim.strip() and nama.strip():
            if simpan_absensi(sesi_url, nim.strip(), nama.strip()):
                st.success("Absensi berhasil dicatat!")
            else:
                st.warning("NIM ini sudah mengisi absensi untuk sesi ini.")
        else:
            st.error("NIM dan nama wajib diisi.")
 
# Jika tidak ada parameter sesi, tampilkan halaman dosen
else:
    st.subheader("Dashboard Dosen")
 
    sesi = st.text_input("Nama sesi / mata kuliah", "PBO-Pertemuan-1")
    alamat_ip = st.text_input(
        "Alamat laptop",
        placeholder="Contoh: http://192.168.1.10:8501"
    )
 
    if sesi.strip() and alamat_ip.strip():
        alamat = (
            alamat_ip.strip().rstrip("/")
            + "/?sesi="
            + sesi.strip().replace(" ", "-")
        )
 
        # Membuat QR Code
        qr = qrcode.make(alamat)
        buffer = io.BytesIO()
        qr.save(buffer, format="PNG")
 
        st.markdown("### QR Code Absensi")
        st.image(buffer.getvalue(), width=220)
        st.caption("Mahasiswa scan QR ini menggunakan kamera HP.")
 
        st.markdown("### Daftar Kehadiran")
        data = baca_absensi(sesi.strip().replace(" ", "-"))
        st.metric("Jumlah Mahasiswa Hadir", len(data))
 
        if data:
            st.dataframe(
                data,
                use_container_width=True,
                column_config={
                    "0": "NIM",
                    "1": "Nama",
                    "2": "Waktu"
                }
            )
 
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["NIM", "Nama", "Waktu"])
            writer.writerows(data)
 
            st.download_button(
                "Download daftar hadir CSV",
                output.getvalue().encode("utf-8-sig"),
                file_name="daftar_hadir.csv",
                mime="text/csv"
            )
        else:
            st.info("Belum ada mahasiswa yang hadir.")
 
    else:
        st.info("Isi alamat IP laptop untuk menampilkan QR Code.")
