"""Demo Gaul -> Baku: membandingkan model sebelum dan sesudah fine-tuning lewat Ollama."""
import gradio as gr
import requests

URL = "http://localhost:11434/api/chat"
SISTEM = ("Kamu mengubah kalimat bahasa gaul menjadi bahasa Indonesia baku tanpa mengubah maknanya. "
          "Jawab hanya dengan kalimat hasilnya.")
SEBELUM, SESUDAH = "llama3.2:1b", "gaul-baku"


def tanya(model, teks):
    try:
        r = requests.post(URL, timeout=120, json={
            "model": model, "stream": False, "options": {"temperature": 0, "num_predict": 120},
            "messages": [{"role": "system", "content": SISTEM}, {"role": "user", "content": teks}]})
    except requests.ConnectionError:
        return "Ollama belum berjalan. Buka aplikasi Ollama, lalu coba lagi."
    except requests.Timeout:
        return "Model terlalu lama menjawab. Coba lagi."
    if r.status_code == 404:
        return f"Model '{model}' belum ada di Ollama. Lihat langkah pemasangan di README."
    if not r.ok:
        return f"Ollama mengembalikan galat {r.status_code}."
    return r.json()["message"]["content"].strip()


def proses(teks):
    teks = (teks or "").strip()
    if not teks:
        yield "", "Tulis kalimatnya dulu."
        return
    sesudah = tanya(SESUDAH, teks)
    yield "Memproses...", sesudah
    yield tanya(SEBELUM, teks), sesudah


with gr.Blocks(title="Gaul ke Baku") as demo:
    gr.Markdown("# Gaul ke Baku\nMengubah bahasa gaul menjadi bahasa Indonesia baku, berjalan lokal di laptop.")
    masuk = gr.Textbox(label="Kalimat gaul", placeholder="gw gabisa dtg bsk, lg mager bgt", lines=2)
    tombol = gr.Button("Ubah ke baku", variant="primary")
    with gr.Row():
        a = gr.Textbox(label="Sebelum fine-tuning (llama3.2:1b)", lines=4)
        b = gr.Textbox(label="Sesudah fine-tuning (gaul-baku)", lines=4)
    gr.Examples(["gw gabisa dtg bsk, lg mager bgt", "min knp pulsa gw kepotong mulu sih",
                 "Rapat ditunda sampai minggu depan."], masuk)
    gr.on([tombol.click, masuk.submit], proses, masuk, [a, b])

if __name__ == "__main__":
    demo.launch()
