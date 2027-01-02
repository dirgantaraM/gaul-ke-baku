"""Persiapan dataset: bahasa gaul -> bahasa Indonesia baku (Kelompok 14).

Pakai: python siapkan_dataset.py
Butuh git dan Python 3.9+, tanpa library tambahan.
Sumber: STIF-Indonesia, Wibowo dkk. 2020, lisensi MIT
        https://github.com/haryoa/stif-indonesia
"""
import csv, json, random, re, subprocess
from pathlib import Path
from statistics import mean, median

SUMBER = Path("stif-indonesia")
KELOMPOK = Path("data_kelompok.csv")
KOREKSI = Path("koreksi_stif.csv")
HASIL = Path("dataset")
INSTRUKSI = "Ubah kalimat berikut menjadi bahasa Indonesia baku tanpa mengubah maknanya."
TOKEN = re.compile(r"xxx([a-z]+)xxx")
BULAN = ["Januari", "Maret", "Mei", "Juli", "September", "November"]
NAMA = """Gojek Grab Telkomsel Indosat Tokopedia Shopee Bukalapak Lazada Traveloka Twitter
Instagram Facebook WhatsApp Jakarta Bandung Surabaya Bekasi Bogor Depok Tangerang Medan
Semarang Yogyakarta Banjarmasin Banjarbaru Indonesia Smartfren Indihome""".split()
SINGKATAN = "BNI BCA BRI PLN ATM SMS CS DM XL".split()


def isi_token(inf, baku, rng):
    """Ganti token anonim dengan nilai buatan yang SAMA di kedua sisi.
    None jika tokennya tidak cocok, karena model akan belajar mengarang/menghapus angka."""
    a, b = TOKEN.findall(inf), TOKEN.findall(baku)
    if a != b:
        return None
    nilai = []
    for jenis in a:
        if jenis == "user":
            nilai.append("@akun")
        elif jenis == "number":
            nilai.append(str(rng.randint(2, 99)))
        elif jenis == "date":
            nilai.append(f"{rng.randint(1, 28)} {rng.choice(BULAN)}")
        else:
            return None
    def ganti(t):
        it = iter(nilai)
        return TOKEN.sub(lambda _: next(it), t)
    return ganti(inf), ganti(baku)


def sambung(m):
    """'bisa - bisa' -> 'bisa-bisa', 'dm - nya' -> 'dm-nya'.
    Tanda tangan admin di akhir kalimat ('kak - haski') dibiarkan."""
    a, b = m.group(1), m.group(2)
    di_akhir = m.end() == len(m.string.rstrip())
    if di_akhir and b != "nya" and b[:3] != a[:3] and a[-3:] != b[-3:]:
        return m.group(0)
    return f"{a}-{b}"


def rapikan(t):
    t = t.replace("\ufe0f", " ").replace("\u200d", " ")
    t = re.sub(r"\b([a-z]+) - ([a-z]+)\b", sambung, t)
    t = re.sub(r"\s+([.,!?;:)%])", r"\1", t)
    t = re.sub(r"([(])\s+", r"\1", t)
    t = re.sub(r'"\s*([^"]*?)\s*"', r'"\1"', t)
    return re.sub(r"\s+", " ", t).strip()


def kapital(t):
    t = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), t)
    for n in NAMA:
        t = re.sub(rf"(?<![@\w]){n}\b", n, t, flags=re.I)
    for n in SINGKATAN:
        t = re.sub(rf"\b{n}\b", n, t, flags=re.I)
    return t


GAUL = re.compile(r"\b(min|mimin|gw|gue|gua|lu|lo|gak|ga|nggak|yg|udah|banget|kalo|aja|gimana|kayak|"
                  r"dong|sih|nih|deh|kok|nyangkut|makasih|thanks|please)\b", re.I)


def pakai_koreksi(data):
    """Terapkan kolom 'perbaikan' ('hapus' = buang baris), lalu tulis ulang daftar periksa."""
    lama = {}
    if KOREKSI.exists():
        with KOREKSI.open(encoding="utf-8-sig", newline="") as f:
            contoh = f.readline(); f.seek(0)
            for r in csv.DictReader(f, delimiter=";" if ";" in contoh else ","):
                lama[r["input"]] = (r["perbaikan"] or "").strip()
    daftar, diperbaiki = [], 0
    for nama in data:
        simpan = []
        for r in data[nama]:
            baru = lama.get(r["input"], "")
            if GAUL.search(r["output"]) or r["input"] in lama:
                daftar.append([nama, r["input"], r["output"], baru])
            if baru:
                diperbaiki += 1
                if baru.lower() == "hapus":
                    continue
                r["output"] = baru
            simpan.append(r)
        data[nama] = simpan
    with KOREKSI.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bagian", "input", "output_sekarang", "perbaikan"])
        w.writerows(daftar)
    return len(daftar), diperbaiki


def kunci(t):
    return re.sub(r"[^a-z]+", " ", t.lower()).strip()


def mirip(a, b):
    a, b = set(a.split()), set(b.split())
    return len(a & b) / max(1, len(a | b)) >= 0.8


def baca_stif(nama, rng, catatan):
    d = SUMBER / "data" / "labelled"
    inf = (d / f"{nama}.inf").read_text(encoding="utf-8").rstrip("\n").split("\n")
    baku = (d / f"{nama}.for").read_text(encoding="utf-8").rstrip("\n").split("\n")
    assert len(inf) == len(baku), nama
    c = dict(awal=len(inf), token_tidak_cocok=0, panjang_janggal=0, duplikat=0)
    hasil, ada = [], set()
    for x, y in zip(inf, baku):
        pasangan = isi_token(x, y, rng)
        if pasangan is None:
            c["token_tidak_cocok"] += 1
            continue
        x, y = rapikan(pasangan[0]), kapital(rapikan(pasangan[1]))
        nx, ny = len(x.split()), len(y.split())
        if min(nx, ny) < 2 or not 0.5 <= ny / nx <= 2:
            c["panjang_janggal"] += 1
            continue
        if kunci(x) in ada:
            c["duplikat"] += 1
            continue
        ada.add(kunci(x))
        hasil.append({"input": x, "output": y, "sumber": "stif"})
    catatan[nama] = c
    return hasil


def baca_kelompok():
    """Hanya baris berstatus 'ok' yang dipakai: sudah diperiksa manusia."""
    bagian, dilewati = {"latih": [], "uji": []}, 0
    if KELOMPOK.exists():
        with KELOMPOK.open(encoding="utf-8-sig", newline="") as f:
            contoh = f.readline(); f.seek(0)
            for r in csv.DictReader(f, delimiter=";" if ";" in contoh else ","):
                if (r["status"] or "").strip().lower() != "ok":
                    dilewati += 1
                    continue
                bagian[r["bagian"].strip().lower()].append(
                    {"input": r["gaul"].strip(), "output": r["baku"].strip(), "sumber": "kelompok"})
    return bagian, dilewati


def main():
    if not SUMBER.exists():
        subprocess.run(["git", "clone", "--depth", "1",
                        "https://github.com/haryoa/stif-indonesia.git", str(SUMBER)], check=True)
    rng, catatan = random.Random(14), {}
    data = {n: baca_stif(n, rng, catatan) for n in ("train", "dev", "test")}
    perlu_cek, diperbaiki = pakai_koreksi(data)
    klp, dilewati = baca_kelompok()
    data["train"] += klp["latih"]
    data["test"] += klp["uji"]

    # Cegah kebocoran: buang data latih/validasi yang nyaris sama dengan data penilaian.
    for nama, lawan in (("dev", ["test"]), ("train", ["test", "dev"])):
        acuan = [kunci(r["input"]) for l in lawan for r in data[l]]
        bersih = [r for r in data[nama] if not any(mirip(kunci(r["input"]), a) for a in acuan)]
        catatan[nama]["mirip_data_uji"] = len(data[nama]) - len(bersih)
        data[nama] = bersih
    rng.shuffle(data["train"])

    HASIL.mkdir(exist_ok=True)
    for nama, file in (("train", "latih"), ("dev", "validasi"), ("test", "uji")):
        with (HASIL / f"{file}.jsonl").open("w", encoding="utf-8") as f:
            for r in data[nama]:
                f.write(json.dumps({"instruction": INSTRUKSI, **r}, ensure_ascii=False) + "\n")

    b = ["# Ringkasan dataset", "",
         "| | Latih | Validasi | Uji |", "|---|---|---|---|"]
    urut = ("train", "dev", "test")
    for label, k in (("Baris awal STIF", "awal"), ("Dibuang: token tidak cocok", "token_tidak_cocok"),
                     ("Dibuang: panjang janggal", "panjang_janggal"), ("Dibuang: duplikat", "duplikat"),
                     ("Dibuang: mirip data penilaian", "mirip_data_uji")):
        b.append(f"| {label} | " + " | ".join(str(catatan[n].get(k, 0)) for n in urut) + " |")
    b.append("| Data kelompok | " + " | ".join(
        str(sum(r["sumber"] == "kelompok" for r in data[n])) for n in urut) + " |")
    b.append("| **Jumlah akhir** | " + " | ".join(f"**{len(data[n])}**" for n in urut) + " |")
    for label, k in (("input", "input"), ("output", "output")):
        p = {n: [len(r[k].split()) for r in data[n]] for n in urut}
        b.append(f"| Kata per {label}: rata-rata / median / maks | " + " | ".join(
            f"{mean(p[n]):.1f} / {median(p[n]):.0f} / {max(p[n])}" for n in urut) + " |")
    b += ["", f"Baris data kelompok yang belum berstatus ok: {dilewati}", "",
          f"Jawaban STIF di daftar periksa: {perlu_cek}, sudah dikoreksi: {diperbaiki}"]
    (HASIL / "ringkasan.md").write_text("\n".join(b) + "\n", encoding="utf-8")
    print("\n".join(b))


if __name__ == "__main__":
    main()
