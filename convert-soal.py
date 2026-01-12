import streamlit as st
import pandas as pd
import xml.etree.ElementTree as ET
import re
import io

def create_answer(parent, answer_text, fraction_value):
    """Membuat elemen <answer> di dalam parent XML."""
    if isinstance(answer_text, str):
        answer_text = re.sub(r'^<p>(.*?)</p>$', r'\1', answer_text.strip())
    else:
        answer_text = str(answer_text)

    html_text = f"<p>{answer_text}</p>"
    answer = ET.SubElement(parent, "answer", fraction=str(fraction_value), format="html")
    text_tag = ET.SubElement(answer, "text")
    text_tag.text = html_text
    feedback = ET.SubElement(answer, "feedback", format="html")
    ET.SubElement(feedback, "text")

def create_category_block(parent, category_name):
    """Membuat blok <question type='category'> yang benar (Logika V6)."""
    # Menghapus "Top / Latihan Soal /", hanya menyisakan nama kategori
    category_path = f"{category_name}"
    
    question = ET.SubElement(parent, "question", type="category")
    category_tag = ET.SubElement(question, "category")
    text_tag = ET.SubElement(category_tag, "text")
    text_tag.text = category_path
    
    info_tag = ET.SubElement(question, "info", format="html")
    info_text = ET.SubElement(info_tag, "text")
    info_text.text = f"Category: {category_name}"

def convert_csv_to_xml(uploaded_file_object):
    """
    Membaca file CSV yang diunggah, memprosesnya sesuai logika V7,
    dan mengembalikan data XML dalam bentuk bytes.
    """
    try:
        df = pd.read_csv(uploaded_file_object)
        df.fillna('', inplace=True)
        
        df.sort_values(by='Category', inplace=True)
        
        quiz = ET.Element("quiz")
        total_questions = 0
        current_category = None

        for _, row in df.iterrows():
            kode_soal = str(row['KODE SOAL']).strip()
            kategori = str(row['Category']).strip()
            
            if not kode_soal or not kategori:
                continue

            if kategori != current_category:
                create_category_block(quiz, kategori)
                current_category = kategori

            total_questions += 1

            question = ET.SubElement(quiz, "question", type="multichoice")
            
            name_tag = ET.SubElement(question, "name")
            name_text = ET.SubElement(name_tag, "text")
            name_text.text = kode_soal

            soal_text = str(row['SOAL']).strip()
            jawaban_a = str(row['A']).strip()
            jawaban_b = str(row['B']).strip()
            jawaban_c = str(row['C']).strip()
            jawaban_d = str(row['D']).strip()

            correct_answers_raw = str(row['ANSWER']).strip().upper()
            correct_answers = [ans.strip() for ans in correct_answers_raw.split(',')]
            num_correct = len(correct_answers)

            if num_correct == 0:
                st.warning(f"PERINGATAN: Soal '{kode_soal}' dilewati (tidak ada jawaban benar).")
                continue 

            is_single = (num_correct == 1)
            ET.SubElement(question, "single").text = "true" if is_single else "false"
            
            fraction_per_correct = 100.0 / num_correct 
            
            num_incorrect = 4 - num_correct 
            

            penalty_per_incorrect = 0.0

            questiontext_tag = ET.SubElement(question, "questiontext", format="html")
            questiontext_text = ET.SubElement(questiontext_tag, "text")
            questiontext_text.text = f"<p>{soal_text}</p>"
  
            ET.SubElement(question, "defaultgrade").text = "1.0000000"
            ET.SubElement(question, "penalty").text = "0.3333333"
            ET.SubElement(question, "hidden").text = "0"
            ET.SubElement(question, "shuffleanswers").text = "true"
            ET.SubElement(question, "answernumbering").text = "abc"
            
            # Tambahkan jawaban (A, B, C, D)
            options = {'A': jawaban_a, 'B': jawaban_b, 'C': jawaban_c, 'D': jawaban_d}
            
            for letter, text in options.items():
                if not text: # Lewati jika pilihan jawaban kosong
                    continue
                    
                if letter in correct_answers:
                    fraction = fraction_per_correct
                else:
                    fraction = penalty_per_incorrect # Akan selalu 0.0
                
                fraction = round(fraction, 7)
                create_answer(question, text, fraction)

        tree = ET.ElementTree(quiz)
        ET.indent(tree, space="  ") # Menggunakan 2 spasi 
        
        # Buat buffer byte di memori
        xml_bytes_io = io.BytesIO()
        tree.write(xml_bytes_io, encoding="UTF-8", xml_declaration=True)
        xml_bytes_io.seek(0) # Kembali ke awal buffer
        
        # Kirim pesan sukses ke UI
        st.success(f"--- KONVERSI BERHASIL (VERSI 7 - TANPA PENALTI) ---")
        st.info(f"Total soal yang dikonversi: {total_questions}")
        st.markdown("Format XML ini mendukung 'A' (single) dan 'A,C' (multi) di kolom ANSWER.")
        st.markdown("**PERHATIAN:** Jawaban salah pada soal multi-answer akan bernilai 0 (bukan negatif).")

        return xml_bytes_io, total_questions

    except KeyError as e:
        st.error(f"Error: Kolom {e} tidak ditemukan di CSV. Mohon periksa nama kolom (case-sensitive).")
        return None, 0
    except Exception as e:
        st.error(f"Terjadi error saat pemrosesan: {e}")
        return None, 0

# --- UI STREAMLIT ---

st.set_page_config(page_title="Konverter CSV ke Moodle XML", layout="centered")
st.title("Konverter CSV ke Moodle XML")
st.write("Unggah file CSV Anda (format 'Soal Cloud') untuk dikonversi menjadi file XML Moodle (V7 Multi-Answer, No Penalty).")

# 1. Tombol Upload
uploaded_file = st.file_uploader("Pilih file CSV", type=["csv"])

if uploaded_file is not None:
    # Tampilkan nama file
    st.write(f"File yang diunggah: `{uploaded_file.name}`")
    
    # Buat tombol untuk memulai konversi
    if st.button("Mulai Konversi Sekarang"):
        # Tampilkan spinner saat memproses
        with st.spinner("Sedang memproses file CSV Anda..."):
            xml_data, question_count = convert_csv_to_xml(uploaded_file)
        
        # 3. Tombol Download (jika konversi sukses)
        if xml_data and question_count > 0:
            
            # Buat nama file output dinamis
            output_filename = f"moodle_bank_soal_{uploaded_file.name.split('.')[0]}_v7.xml"
            
            st.download_button(
                label="Unduh File XML Sekarang",
                data=xml_data,
                file_name=output_filename,
                mime="application/xml"
            )
        elif xml_data and question_count == 0:
             st.warning("Konversi selesai, tetapi tidak ada soal yang diproses. Periksa file CSV Anda.")
        else:
            pass
