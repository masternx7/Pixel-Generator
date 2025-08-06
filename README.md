# Pixel Art Generator (Flask)

## วิธีใช้งาน
1. ติดตั้ง Python 3 และไลบรารีที่จำเป็น:
   ```bash
   pip install flask pillow numpy
   ```
2. ดาวน์โหลดหรือคัดลอกไฟล์ทั้งหมดในโปรเจกต์นี้
3. รันแอปพลิเคชัน:
   ```bash
   python app.py
   ```

## หมายเหตุ
- การตัดพื้นหลังแบบ transparent ใช้วิธีประมาณค่าจากสีมุมภาพ (simple background removal)
- รองรับเฉพาะไฟล์ PNG เท่านั้น
- ผลลัพธ์ดาวน์โหลดจะเป็นขนาด pixel art จริง ส่วนที่แสดงบนเว็บจะขยายให้ดูง่าย
