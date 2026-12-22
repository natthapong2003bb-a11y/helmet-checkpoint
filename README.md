# Helmet Checkpoint

ระบบตรวจจับการสวมหมวกนิรภัยสำหรับรถจักรยานยนต์ด้วย Python, Flask, OpenCV และ YOLOv8

โครงการต้นแบบเพื่อการศึกษา ปัจจุบันเตรียมเชื่อมต่อกล้อง CCTV จำนวน 1 ตัวก่อน และสามารถขยายจำนวนกล้องภายหลังได้

## โครงสร้าง Repository

- `helmet_checkpoint_project/helmet_checkpoint/` — แอปพลิเคชันหลักที่ใช้ Deploy บน Render
- `helmet_camera_addon/` — ไฟล์เสริมและเครื่องมือทดสอบกล้อง (อยู่ระหว่างรวมเข้ากับแอปหลัก)
- `best.pt`, `yolov8n.pt` — ไฟล์โมเดลที่อยู่ระดับ Repository เดิม รอจัดตำแหน่งและตรวจสอบการใช้งาน
- `app.py`, `detect_helmet_only.py`, `logger.py`, `overlay.py` — สคริปต์ทดลองรุ่นก่อน เก็บไว้ระหว่างตรวจสอบ ไม่ใช่จุดเริ่มต้นของแอป Flask หลัก
- `docs/` — เอกสารโครงการและคู่มือ (กำลังจัดระเบียบ)

## แอปหลัก

โฟลเดอร์แอปหลักคือ `helmet_checkpoint_project/helmet_checkpoint/`

ดูคู่มือติดตั้งและใช้งานได้ที่ [README ของแอปหลัก](helmet_checkpoint_project/helmet_checkpoint/README.md)

## การตั้งค่ากล้อง

ไฟล์ตั้งค่ากล้องหลัก:

`helmet_checkpoint_project/helmet_checkpoint/data/cameras.json`

ปัจจุบันให้เตรียมกล้องเพียง 1 ตัวก่อน ต้องใส่ RTSP URL ที่ถูกต้องจากผู้ดูแลกล้องก่อนเปิดใช้งานจริง

**อย่า Commit RTSP URL ที่มีชื่อผู้ใช้หรือรหัสผ่านจริงลง GitHub** ให้เก็บข้อมูลลับไว้ใน Environment Variables หรือไฟล์ตั้งค่าภายในเครื่องที่ไม่ถูกติดตามโดย Git

ข้อควรทราบ: กล้อง USB ที่ต่อกับ Notebook ไม่สามารถถูกเปิดจาก Render โดยตรงได้ ส่วนกล้อง CCTV ต้องสามารถเข้าถึงได้จากเครื่องที่รัน Camera Agent/บริการประมวลผล

## การ Deploy

Render ใช้ Root Directory:

`helmet_checkpoint_project/helmet_checkpoint/`

ห้ามย้ายหรือเปลี่ยนชื่อโฟลเดอร์นี้โดยไม่แก้การตั้งค่า Render ให้สอดคล้องกัน

## ข้อควรระวัง

- ตรวจสอบการทำงานบน Branch แยกก่อน Merge เข้า `main`
- ห้ามลบไฟล์โมเดลหรือข้อมูลหลักฐานโดยไม่ตรวจสอบการอ้างอิง
- ห้ามใส่รหัสผ่าน, Secret Key หรือ RTSP credential ลงใน Repository
- ระบบเป็นต้นแบบเพื่อการศึกษา ผลตรวจจับอาจผิดพลาด ต้องทดสอบกับภาพจากกล้องจริงก่อนใช้งาน
