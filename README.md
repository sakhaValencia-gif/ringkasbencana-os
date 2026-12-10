# RingkasBencana

Proyek UAS Sistem Operasi untuk meringkas berita bencana berbahasa
Indonesia menggunakan model AI yang dijalankan di sistem sendiri.

## Menjalankan proyek di WSL

```bash
python3 -m venv ~/ringkasbencana-venv
source ~/ringkasbencana-venv/bin/activate
python -m pip install -r requirements.txt
```

Dataset evaluasi disertakan langsung di repository untuk kolaborasi.
Setelah clone atau pull, direktori `data/uji_awal/` (30 berita) dan
`data/indosum_200/` (200 sampel) sudah tersedia, termasuk ringkasan acuan.

```bash
python -m experiments.evaluate --output experiments/hasil_rouge_lokal.csv
```

File `.dvc` dipertahankan sebagai catatan snapshot eksperimen sebelumnya.
Untuk pengembangan berikutnya, gunakan Git untuk memperbarui dataset ini;
jangan menjalankan `dvc add` terhadap dataset yang sudah dilacak Git.

