import os
import random
import io
import zipfile
import tempfile
import datetime
import streamlit as st
import fitz  # PyMuPDF
from mutagen import File  # Chuyển sang mutagen để đọc file âm thanh chuẩn hơn

# ==========================================
# LOGIC XỬ LÝ PDF
# ==========================================
def generate_dynamic_data(artist, title, label, address, time_string, selected_date):
    # Sử dụng ngày do người dùng chọn (không random lùi ngày nữa)
    formatted_date_1 = selected_date.strftime("%B %d, %Y")
    id_1 = f"LPL607{random.randint(1000, 9999)}"
    license_1 = f"257{random.randint(1000, 9999)}"
    
    # Cấu trúc: By + Tên Label + Label
    by_label = f"By {label} Label"

    date_format = selected_date.strftime("%m/%d/%Y")
    # Vẫn giữ nguyên logic random giờ giấc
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
    """Xử lý PDF trực tiếp trên bộ nhớ RAM"""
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
    
    # Bổ sung bộ chọn ngày (Mặc định là ngày hôm nay)
    selected_date = st.date_input("Ngày cấp phép (Date):", value=datetime.date.today())

# Upload file
st.markdown("### 📂 Dữ liệu đầu vào")
st.info("💡 File mẫu (PDF GEN.pdf) đã được tích hợp sẵn trên hệ thống.")
audio_files = st.file_uploader("Tải lên các file nhạc", type=['mp3', 'wav', 'flac', 'm4a'], accept_multiple_files=True)

# Nút xử lý
if st.button("🚀 BẮT ĐẦU GEN PDF", use_container_width=True):
    template_path = "PDF GEN.pdf"
    
    if not artist or not label or not address:
        st.warning("⚠️ Vui lòng nhập đầy đủ Tên nghệ sĩ, Label và Địa chỉ!")
    elif not os.path.exists(template_path):
        st.error("❌ Hệ thống đang bị thiếu file mẫu 'PDF GEN.pdf'. Vui lòng kiểm tra lại GitHub!")
    elif not audio_files:
        st.warning("⚠️ Vui lòng tải lên ít nhất 1 file nhạc!")
    else:
        zip_buffer = io.BytesIO()
        
        with open(template_path, "rb") as f:
            template_bytes = f.read()
            
        success_count = 0

        with st.spinner('Đang xử lý dữ liệu...'):
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
                for audio_file in audio_files:
                    try:
                        title = audio_file.name.rsplit('.', 1)[0]
                        if " - " in title:
                            title = title.split(" - ")[0].strip()
                        elif "-" in title:
                            title = title.split("-")[0].strip()

                        # Lưu file tạm để mutagen đọc được
                        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(audio_file.name)[1]) as tmp:
                            tmp.write(audio_file.read())
                            tmp_path = tmp.name
                        
                        # Đọc thời lượng bằng Mutagen
                        audio_info = File(tmp_path)
                        total_secs = int(audio_info.info.length) if audio_info and hasattr(audio_info, 'info') else 180
                        
                        mins = total_secs // 60
                        secs = total_secs % 60
                        time_str = f"{mins:02d}:{secs:02d}"
                        
                        os.remove(tmp_path) 

                        # Gen PDF với ngày được chọn
                        pdf_data = generate_dynamic_data(artist, title, label, address, time_str, selected_date)
                        output_pdf_bytes = fill_pdf_form_stream(template_bytes, pdf_data)
                        
                        # Thay đổi tên file PDF xuất ra để gắn với Tên bài hát
                        pdf_filename = f"License_{title}.pdf"
                        zip_file.writestr(pdf_filename, output_pdf_bytes)
                        success_count += 1
                        
                    except Exception as e:
                        st.error(f"Lỗi khi xử lý bài {audio_file.name}: {e}")

        if success_count > 0:
            st.success(f"✅ Đã tạo thành công {success_count}/{len(audio_files)} file PDF!")
            
            st.download_button(
                label="📥 TẢI XUỐNG TẤT CẢ PDF (FILE ZIP)",
                data=zip_buffer.getvalue(),
                file_name=f"Licenses_{datetime.date.today().strftime('%Y%m%d')}.zip",
                mime="application/zip",
                use_container_width=True
            )
