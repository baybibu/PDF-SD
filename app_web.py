import os
import random
import io
import zipfile
import tempfile
from datetime import datetime, timedelta
import streamlit as st
import fitz  # PyMuPDF
from tinytag import TinyTag


# ==========================================
# LOGIC XỬ LÝ PDF
# ==========================================
def generate_dynamic_data(artist, title, label, address, time_string):
    now = datetime.now()
    days_to_subtract = random.randint(2, 3)
    past_date = now - timedelta(days=days_to_subtract)

    formatted_date_1 = past_date.strftime("%B %d, %Y")
    id_1 = f"LPL607{random.randint(1000, 9999)}"
    license_1 = f"257{random.randint(1000, 9999)}"
    by_label = f"By {label}"

    date_format = past_date.strftime("%m/%d/%Y")
    business_hour_24 = random.randint(8, 16)
    random_minute = random.randint(0, 59)
    random_second = random.randint(0, 59)
    ampm = "AM" if business_hour_24 < 12 else "PM"
    hour_12 = business_hour_24 if business_hour_24 <= 12 else business_hour_24 - 12
    date_3 = f"{date_format} {hour_12:02d}:{random_minute:02d}:{random_second:02d} {ampm}"

    return {
        "DATE": formatted_date_1, "ID_1": id_1, "Artist_1": artist,
        "Title_1": title, "Label_1": label, "adress_1": address,
        "date_1": formatted_date_1, "License_1": license_1,
        "Title_2": title, "ByLabel_1": by_label, "TIMEMUSIC_": time_string,
        "DATE_3": date_3
    }


def fill_pdf_form_stream(template_bytes, data_dict):
    """Xử lý PDF trực tiếp trên bộ nhớ RAM (không cần lưu file tạm)"""
    doc = fitz.open(stream=template_bytes, filetype="pdf")
    for page in doc:
        for widget in page.widgets():
            if widget.field_name in data_dict:
                if widget.field_name in ["adress_1", "Label_1"]:
                    widget.text_multiline = True
                widget.field_value = str(data_dict[widget.field_name])
            widget.field_flags |= 1
            widget.update()
    return doc.write()


# ==========================================
# GIAO DIỆN WEB BẰNG STREAMLIT
# ==========================================
st.set_page_config(page_title="Auto Gen PDF Licenses", page_icon="📄")

st.title("🚀 Auto Gen PDF Licenses")
st.write("Phiên bản Web App - Xử lý siêu tốc")

# Form điền thông tin
with st.expander("📝 THÔNG TIN BẢN QUYỀN", expanded=True):
    artist = st.text_input("Tên nghệ sĩ (Artist):")
    label = st.text_input("Tên Label:", value="RAMIX Records")
    address = st.text_input("Địa chỉ (Address):", value="Hung Ha, Hung Yen, Vietnam")

# Upload file
st.markdown("### 📂 Dữ liệu đầu vào")
template_file = st.file_uploader("1. Tải lên file mẫu (PDF GEN.pdf)", type=["pdf"])
audio_files = st.file_uploader("2. Tải lên các file nhạc", type=['mp3', 'wav', 'flac', 'm4a'],
                               accept_multiple_files=True)

# Nút xử lý
if st.button("🚀 BẮT ĐẦU GEN PDF", use_container_width=True):
    if not artist or not label or not address:
        st.warning("⚠️ Vui lòng nhập đầy đủ Tên nghệ sĩ, Label và Địa chỉ!")
    elif not template_file:
        st.warning("⚠️ Vui lòng tải lên file PDF mẫu!")
    elif not audio_files:
        st.warning("⚠️ Vui lòng tải lên ít nhất 1 file nhạc!")
    else:
        # Chuẩn bị file ZIP trên RAM để chứa các PDF xuất ra
        zip_buffer = io.BytesIO()
        template_bytes = template_file.read()
        success_count = 0

        with st.spinner('Đang xử lý dữ liệu...'):
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
                for audio_file in audio_files:
                    try:
                        # Lấy tên bài hát
                        title = audio_file.name.rsplit('.', 1)[0]
                        if " - " in title:
                            title = title.split(" - ")[0].strip()
                        elif "-" in title:
                            title = title.split("-")[0].strip()

                        # Đọc thời lượng nhạc (cần tạo file tạm vì tinytag yêu cầu file vật lý)
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
                            tmp.write(audio_file.read())
                            tmp_path = tmp.name

                        tag = TinyTag.get(tmp_path)
                        total_secs = int(tag.duration) if tag.duration else 180
                        mins = total_secs // 60
                        secs = total_secs % 60
                        time_str = f"{mins:02d}:{secs:02d}"

                        os.remove(tmp_path)  # Xóa file tạm ngay cho nhẹ máy

                        # Gen dữ liệu và PDF
                        pdf_data = generate_dynamic_data(artist, title, label, address, time_str)
                        output_pdf_bytes = fill_pdf_form_stream(template_bytes, pdf_data)

                        # Ghi vào file ZIP
                        pdf_filename = f"Licensed_{pdf_data['ID_1']}.pdf"
                        zip_file.writestr(pdf_filename, output_pdf_bytes)
                        success_count += 1

                    except Exception as e:
                        st.error(f"Lỗi khi xử lý bài {audio_file.name}: {e}")

        if success_count > 0:
            st.success(f"✅ Đã tạo thành công {success_count}/{len(audio_files)} file PDF!")

            # Nút tải file ZIP
            st.download_button(
                label="📥 TẢI XUỐNG TẤT CẢ PDF (FILE ZIP)",
                data=zip_buffer.getvalue(),
                file_name=f"Licenses_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                mime="application/zip",
                use_container_width=True
            )