# RingkasBencana

Proyek UAS Sistem Operasi untuk meringkas berita bencana berbahasa
Indonesia menggunakan model AI yang dijalankan di sistem sendiri.

## Menjalankan proyek di WSL

```bash
python3 -m venv ~/ringkasbencana-venv
source ~/ringkasbencana-venv/bin/activate
python -m pip install -r requirements.txt
```

Dataset dikelola oleh DVC, sehingga Git hanya menyimpan file `.dvc`.
Jika remote DVC belum tersedia, minta arsip `dataset_ringkasbencana.zip`
kepada anggota kelompok dan ekstrak di root repository:

```bash
unzip /path/to/dataset_ringkasbencana.zip
dvc status
python -m experiments.evaluate --output experiments/hasil_rouge_lokal.csv
```

Arsip berisi `data/uji_awal/` (30 berita beserta acuan) dan
`data/indosum_200/` (200 sampel beserta acuan). Dataset tidak perlu
dipaksa masuk Git.

