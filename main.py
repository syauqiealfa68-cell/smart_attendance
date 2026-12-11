import streamlit as st
import sqlite3
import qrcode
import io
import csv
import pandas as pd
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
            kelas TEXT,
            waktu TEXT,
            UNIQUE(sesi, nim)
        )
    """)

    # TANTANGAN 1: jika absensi.db lama sudah ada (belum punya kolom kelas),
    # tambahkan kolom kelas agar tidak error.
    kolom = [row[1] for row in conn.execute("PRAGMA table_info(absensi)")]
    if "kelas" not in kolom:
        conn.execute("ALTER TABLE absensi ADD COLUMN kelas TEXT DEFAULT ''")

    conn.commit()
    conn.close()


siapkan_database()


# Menyimpan absensi (sekarang dengan kelas)
def simpan_absensi(sesi, nim, nama, kelas):
    conn = sqlite3.connect(DB)
    try:
        conn.execute(
            "INSERT INTO absensi (sesi, nim, nama, kelas, waktu) VALUES (?, ?, ?, ?, ?)",
            (sesi, nim, nama, kelas, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        hasil = True
    except sqlite3.IntegrityError:
        hasil = False
    conn.close()
    return hasil


# Membaca data absensi (sekarang dengan kelas)
def baca_absensi(sesi):
    conn = sqlite3.connect(DB)
    data = conn.execute(
        "SELECT nim, nama, kelas, waktu FROM absensi WHERE sesi=? ORDER BY id DESC",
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
        kelas = st.text_input("Kelas", placeholder="Contoh: TI-2A")  # TANTANGAN 1
        kirim = st.form_submit_button("Kirim Absensi")

    if kirim:
        if nim.strip() and nama.strip() and kelas.strip():
            if simpan_absensi(sesi_url, nim.strip(), nama.strip(), kelas.strip()):
                st.success("Absensi berhasil dicatat!")
            else:
                st.warning("NIM ini sudah mengisi absensi untuk sesi ini.")
        else:
            st.error("NIM, nama, dan kelas wajib diisi.")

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

        data = baca_absensi(sesi.strip().replace(" ", "-"))
        df = pd.DataFrame(data, columns=["NIM", "Nama", "Kelas", "Waktu"])

        # TANTANGAN 3: statistik kehadiran
        st.markdown("### Statistik Kehadiran")
        st.metric("Jumlah Mahasiswa Hadir", len(df))

        if not df.empty:
            st.write("**Daftar NIM yang sudah absen:**")
            st.write(", ".join(df["NIM"].tolist()))

            st.write("**Rekap per kelas:**")
            rekap = df.groupby("Kelas").size().reset_index(name="Jumlah Hadir")
            st.dataframe(rekap, use_container_width=True, hide_index=True)

        # Daftar kehadiran + TANTANGAN 2: pencarian
        st.markdown("### Daftar Kehadiran")
        kata_kunci = st.text_input(
            "🔍 Cari mahasiswa (NIM atau nama)",
            placeholder="Ketik NIM atau nama..."
        )

        if kata_kunci.strip():
            kunci = kata_kunci.strip()
            df_tampil = df[
                df["NIM"].str.contains(kunci, case=False, regex=False)
                | df["Nama"].str.contains(kunci, case=False, regex=False)
            ]
            st.caption(f"Ditemukan {len(df_tampil)} data untuk '{kunci}'")
        else:
            df_tampil = df

        if not df.empty:
            if df_tampil.empty:
                st.warning("Data mahasiswa tidak ditemukan.")
            else:
                st.dataframe(df_tampil, use_container_width=True, hide_index=True)

            # CSV berisi semua data (sekarang termasuk kelas)
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["NIM", "Nama", "Kelas", "Waktu"])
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
