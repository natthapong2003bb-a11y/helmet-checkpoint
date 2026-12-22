# Helmet Checkpoint

ระบบต้นแบบตรวจจับการไม่สวมหมวกนิรภัยสำหรับผู้ขับขี่รถจักรยานยนต์ ด้วย Python, Flask, OpenCV และ YOLOv8

โครงการนี้เริ่มจากกล้อง CCTV 1 ตัวก่อน และแยกการเปิดกล้องไปทำบนเครื่องที่เข้าถึงกล้องได้จริงผ่าน **Camera Agent** เพราะ Render ไม่สามารถเปิดกล้อง USB ของ Notebook หรือเข้าถึงเครือข่าย LAN ส่วนตัวของผู้ใช้โดยตรงได้

## โครงสร้าง Repository

- `helmet_checkpoint_project/helmet_checkpoint/` — เว็บแอป Flask ที่ Deploy บน Render
- `helmet_checkpoint_project/camera_agent/` — โปรแกรม Camera Agent สำหรับเปิดกล้องและประมวลผลบนเครื่องภายใน
- `helmet_checkpoint_project/helmet_checkpoint/data/model/best.pt` — โมเดล YOLO ที่เว็บแอปและ Agent ใช้ร่วมกัน
- `.github/workflows/tests.yml` — ชุดทดสอบอัตโนมัติบน GitHub Actions
- สคริปต์ทดลองรุ่นก่อนที่ Root — เก็บไว้ระหว่างตรวจสอบ ไม่ใช่จุดเริ่มต้นของแอป Flask หลัก

## การติดตั้งและทดสอบ

ดูคู่มือติดตั้งเว็บแอปที่ [README ของแอปหลัก](helmet_checkpoint_project/helmet_checkpoint/README.md) และคู่มือ Camera Agent ที่ [README ของ Camera Agent](helmet_checkpoint_project/camera_agent/README.md)

## กล้อง

- ใช้ `CAM_01` เพียงตัวเดียวในรุ่นปัจจุบัน
- Camera Agent ต้องทำงานบน Notebook/PC ที่เชื่อมต่อกับกล้อง USB หรืออยู่ในเครือข่ายเดียวกับ CCTV/NVR
- ตั้งแหล่งภาพในเครื่อง Agent ผ่าน `CAMERA_SOURCE` เช่น `0` สำหรับ Webcam หรือ RTSP URL ที่ผู้ดูแลกล้องให้มา
- Agent ส่ง Heartbeat และภาพหลักฐานเมื่อพบ `no_helmet` ไปยัง Render ผ่าน HTTPS
- รุ่นนี้ส่งภาพเหตุการณ์ ไม่ใช่ Live Video ต่อเนื่อง

**ห้าม Commit รหัสผ่าน, Secret Key, Camera Agent Token หรือ RTSP URL ที่มี Credential ลง GitHub** ให้เก็บไว้ใน Environment Variables เท่านั้น

## Render

Render ใช้ Root Directory:

`helmet_checkpoint_project/helmet_checkpoint/`

Service ปัจจุบัน Deploy จาก Branch `main` เท่านั้น การแก้ไขใน Pull Request จะยังไม่กระทบ Production จนกว่าจะผ่านการทดสอบและ Merge

## ข้อควรระวัง

- ต้องตรวจสอบผลทดสอบ GitHub Actions ก่อน Merge
- Render Free filesystem อาจไม่เหมาะกับการเก็บฐานข้อมูลและภาพหลักฐานถาวร ต้องยืนยันวิธีจัดเก็บข้อมูลก่อนใช้งานจริง
- ผลตรวจจับ AI อาจผิดพลาดจากแสง มุมกล้อง การบัง และความละเอียดภาพ จึงต้องทดสอบกับกล้องจริงก่อนนำไปใช้
- ระบบเป็นต้นแบบเพื่อการศึกษา ไม่ใช่ระบบตัดสินความผิดหรือระบุตัวบุคคล
