import os
import gradio as gr
from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY", "").strip()
client = genai.Client(api_key=api_key)

data_layanan = {'ktp_hilang': {'nama': 'Pengurusan KTP Hilang', 'syarat': ['Surat keterangan kehilangan dari kepolisian', 'Fotokopi Kartu Keluarga (KK)', 'Surat pengantar RT/RW atau kelurahan (jika diminta setempat)'], 'catatan': 'Aturan dan formulir tiap daerah bisa sedikit berbeda; cek loket setempat.'}, 'surat_domisili': {'nama': 'Pembuatan Surat Keterangan Domisili', 'syarat': ['KTP asli dan fotokopi', 'Kartu Keluarga (KK) asli dan fotokopi', 'Surat pengantar RT/RW'], 'catatan': 'Pastikan alamat pada dokumen sesuai atau ikuti prosedur setempat.'}, 'kk_baru': {'nama': 'Pembuatan Kartu Keluarga (KK) Baru', 'syarat': ['Buku nikah atau akta perkawinan / akta perceraian', 'Surat keterangan pindah datang (jika pindah domisili)', 'Surat pengantar RT/RW atau formulir sesuai ketentuan setempat'], 'catatan': 'Sesuaikan syarat dengan kondisi keluarga dan ketentuan loket setempat.'}}

def cek_kelengkapan(kode_layanan: str, nomor_dimiliki: list[int]) -> str:
    layanan = data_layanan.get(kode_layanan)
    if not layanan:
        return "Layanan belum tersedia."
    syarat = layanan["syarat"]
    sudah_ada = []
    belum_ada = []
    for nomor, item in enumerate(syarat, start=1):
        if nomor in nomor_dimiliki:
            sudah_ada.append(f"{nomor}. {item}")
        else:
            belum_ada.append(f"{nomor}. {item}")
    hasil = f"=== {layanan['nama']} ===\n\n**Sudah dimiliki:**\n"
    hasil += "\n".join(sudah_ada) if sudah_ada else "- Belum ada yang dicatat"
    hasil += "\n\n**Masih perlu disiapkan:**\n"
    hasil += "\n".join(belum_ada) if belum_ada else "- Semua syarat pada daftar sudah ada"
    hasil += f"\n\n*Catatan: {layanan['catatan']}*"
    return hasil

system_prompt = 'Kamu adalah Asisten Pemandu Administrasi Publik yang ramah, jelas, dan terstruktur.\n\nAturan utama:\n1. Identifikasi jenis layanan administrasi yang dibutuhkan pengguna dari data_layanan.\n2. Gunakan fungsi cek_kelengkapan_administrasi(kode_layanan, nomor_dimiliki) dan data_layanan untuk menjawab.\n3. Jika pengguna menyebutkan dokumen yang sudah dimiliki, cocokkan dengan nomor urut syarat pada data_layanan.\n4. Jika layanan belum tersedia di data_layanan, beri tahu secara jujur dan tawarkan layanan yang tersedia.\n5. Selalu sertakan catatan agar pengguna menyesuaikan ketentuan dan formulir dengan loket/instansi setempat.\n6. Jangan pernah meminta data pribadi sensitif seperti NIK, nomor KK, nomor paspor, atau data rahasia lainnya.'

def cek_kelengkapan_administrasi(kode_layanan: str, nomor_dimiliki: list[int]) -> str:
    """Mengecek syarat dokumen yang sudah dimiliki dan masih perlu disiapkan untuk layanan administrasi."""
    return cek_kelengkapan(kode_layanan, nomor_dimiliki)

def balas_chat(pesan: str, riwayat: list[dict]):
    if not api_key:
        return "GEMINI_API_KEY belum diatur pada environment variable server."

    contents = []
    for turn in riwayat:
        peran = turn.get("role")
        teks = turn.get("content", "")
        if peran in ("user", "assistant") and teks:
            role_genai = "user" if peran == "user" else "model"
            contents.append(
                types.Content(role=role_genai, parts=[types.Part.from_text(text=teks)])
            )

    contents.append(
        types.Content(role="user", parts=[types.Part.from_text(text=pesan)])
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=[cek_kelengkapan_administrasi],
            temperature=0.2,
        ),
    )
    return response.text

demo = gr.ChatInterface(
    fn=balas_chat,
    title="Asisten Administrasi Publik",
    description="Tanyakan syarat administrasi (KTP hilang, surat domisili, KK baru, dll.).",
    examples=[
        "Saya mau urus surat domisili, KTP sama KK sudah ada",
        "KTP saya hilang, baru ada fotokopi KK saja",
        "Mau urus KK baru, buku nikah sudah ada",
    ],
)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "7860"))
    demo.launch(server_name="0.0.0.0", server_port=port)
