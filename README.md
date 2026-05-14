# DevMonitor Pro - Windows System Monitor

![Version](https://img.shields.io/badge/Version-2.1-blue)
![Python](https://img.shields.io/badge/Python-3.7+-green)
![Windows](https://img.shields.io/badge/Windows-10%2F11-blue)

Monitor sistem real-time modern untuk Windows, dioptimalkan untuk laptop Advan.

## ✨ Fitur

- **CPU & RAM** - Circular progress bar + grafik real-time
- **Disk & Network** - Monitoring kecepatan baca/tulis & bandwidth
- **Fan Speed** - Deteksi RPM kipas + suhu CPU
- **Battery** - Status baterai, charging, estimasi waktu
- **Process Manager** - Lihat & hentikan proses (seperti Task Manager)
- **UI Modern** - Dark theme, glassmorphism, animasi smooth, scroll mouse

## 📦 Instalasi

```bash
# 1. Install dependencies
pip install psutil

# 2. (Opsional) Untuk monitoring hardware lebih baik
pip install wmi

# 3. Jalankan program
python monitor.pyw

Fitur Utama
Fitur	Cara Pakai
Lihat CPU/RAM	Circular progress bar & grafik di bagian atas
Cek Disk/Network	Kartu System Resources menampilkan kecepatan real-time
Monitor Kipas	Fan Speed card (RPM + suhu CPU)
Status Baterai	Battery card (persen, charging, sisa waktu)
Akhiri Proses	Pilih proses → klik "End Task" → konfirmasi
Scroll	Gunakan mouse wheel untuk navigasi
Warna Indikator
🔵 Biru - Normal (< 70%)

🟡 Kuning - Warning (70-90%)

🔴 Merah - Critical (> 90%)

🔧 Troubleshooting
Masalah	Solusi
No module named 'psutil'	pip install psutil
Fan Speed "N/A"	pip install wmi atau jalankan sebagai Admin
Gagal End Task	Jalankan sebagai Administrator
UI terlalu kecil	Resize window manual

📝 Konfigurasi Cepat
Always on Top: Tambahkan sebelum mainloop():

python
self.root.attributes('-topmost', True)
Ubah Refresh Rate (default 1 detik):

python
self.root.after(500, self.update_loop)  # 0.5 detik

📄 Lisensi
MIT License - Bebas digunakan dan dimodifikasi.
Dibuat dengan Python & Tkinter | Dioptimalkan untuk Windows


## Ringkasan Penggunaan:

1. **Install**: `pip install psutil`
2. **Jalankan**: `python devmonitor_pro.py`
3. **Monitor**: Lihat CPU, RAM, Disk, Network, Fan, Baterai
4. **Kelola Proses**: Pilih proses → End Task
5. **Navigasi**: Scroll dengan mouse

Simpel dan langsung bisa dipakai! 🚀
