# ไฟล์เสริมสำหรับกล้อง Helmet Checkpoint

## ไฟล์ในชุดนี้
- `data/cameras.example.json` ตัวอย่างค่ากล้อง Notebook และ CCTV
- `tools/test_camera.py` โปรแกรมทดสอบการอ่านภาพจากกล้อง

## วิธีนำไปใส่ในโปรเจกต์
แตก ZIP แล้วคัดลอกโฟลเดอร์ `data` และ `tools` ไปไว้ใน
`helmet_checkpoint_project/helmet_checkpoint/`
โดยอนุญาตให้รวมไฟล์กับโฟลเดอร์เดิมได้ แต่ไม่ต้องลบไฟล์เดิม

## ทดสอบกล้อง Notebook
เปิด Terminal/Command Prompt ที่โฟลเดอร์ `helmet_checkpoint_project/helmet_checkpoint/`
แล้วรัน:

```bash
python tools/test_camera.py
```

ถ้ามีกล้องหลายตัว ลอง:

```bash
python tools/test_camera.py --source 1
```

## ทดสอบ CCTV
ใช้ RTSP URL จริงของกล้อง:

```bash
python tools/test_camera.py --source "rtsp://USERNAME:PASSWORD@192.168.1.100:554/STREAM_PATH"
```

เปลี่ยน USERNAME, PASSWORD, IP และ STREAM_PATH ให้ตรงกับกล้องจริง
อย่าเผยแพร่ RTSP URL ที่มีรหัสผ่านใน GitHub หรือส่งให้ผู้อื่น

## ตั้งค่าใช้งานในระบบเดิม
ตรวจสอบก่อนว่าเซิร์ฟเวอร์ที่รัน Flask อยู่บนเครื่องเดียวกับกล้องหรือไม่
จากนั้นคัดลอก `data/cameras.example.json` เป็น `data/cameras.json`
และแก้ `enabled` / `source` ให้ตรงกับกล้องจริง

**สำคัญ:** ห้ามเปิด `source: 0` บน Render เพื่อหวังให้ Render เห็นกล้อง Notebook ของผู้ใช้
เพราะเลข 0 หมายถึงกล้องที่ต่ออยู่กับเครื่อง Render เอง ไม่ใช่กล้องของคอมพิวเตอร์ที่เปิดเว็บไซต์
หากต้องการให้เว็บ Render แสดงกล้อง Notebook ต้องพัฒนา Camera Agent บนเครื่องผู้ใช้
เพื่อส่งภาพไปยังเซิร์ฟเวอร์อย่างปลอดภัย ซึ่งชุดไฟล์นี้ยังไม่ใช่ Camera Agent

โปรเจกต์มี `opencv-python` อยู่ใน `requirements.txt` แล้ว หากเครื่องทดสอบยังไม่มี OpenCV ให้ติดตั้งด้วย:

```bash
pip install opencv-python
```
