# ระบบตรวจจับการไม่สวมหมวกนิรภัยสำหรับผู้ขับขี่รถจักรยานยนต์

**โครงงาน ปวส.2 · ระบบต้นแบบเพื่อการศึกษา**

ระบบประกอบด้วยเว็บแอป Flask, ฐานข้อมูล, ประวัติการตรวจจับ และ YOLOv8 สำหรับจำแนก 2 คลาสคือ `with_helmet` และ `no_helmet` (ระบบแปลง `with_helmet` เป็น `helmet` ในประวัติ) โดยแยกโปรแกรมเปิดกล้องเป็น Camera Agent เพื่อให้ทำงานบนเครื่องที่เข้าถึงกล้องจริงได้

> Render ไม่สามารถเปิดกล้อง USB ที่ต่อกับ Notebook ของผู้ใช้ หรือเข้าถึง CCTV ในเครือข่าย LAN ส่วนตัวได้โดยตรง จึงต้องรัน Camera Agent บน Notebook/PC ที่ต่อกับกล้องหรืออยู่ในเครือข่ายเดียวกับ CCTV/NVR

## 1. ความต้องการ

- Python 3.10 หรือ 3.11
- RAM 8 GB ขึ้นไป (GPU NVIDIA เป็นทางเลือก)
- เว็บแอปใช้ไฟล์โมเดล `data/model/best.pt` ที่อยู่ใน Repository นี้แล้ว
- Camera Agent ต้องอยู่บนเครื่องที่เปิดกล้อง USB หรือเข้าถึง RTSP ของ CCTV/NVR ได้

## 2. ติดตั้งเว็บแอปในเครื่อง

1. เข้าโฟลเดอร์ `helmet_checkpoint_project/helmet_checkpoint/`
2. สร้าง Virtual Environment และติดตั้งแพ็กเกจ

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

3. คัดลอก `.env.example` เป็น `.env` แล้วกำหนด Secret และรหัสผ่านที่ปลอดภัย
4. เริ่มเว็บแอป

```bash
python run.py
```

5. เปิด `http://localhost:5000`

บัญชีเริ่มต้นสร้างจาก `.env` ในการติดตั้งครั้งแรกเท่านั้น หากฐานข้อมูลมีบัญชีอยู่แล้ว ระบบจะไม่สร้างบัญชีซ้ำ

## 3. ตั้งค่า Camera Agent

ดูคู่มือฉบับเต็มที่ [Camera Agent README](../camera_agent/README.md)

ภาพรวมการทำงาน:

1. ติดตั้งแพ็กเกจใน `helmet_checkpoint_project/camera_agent/`
2. ตั้ง `SERVER_URL` เป็น URL เว็บแอป
3. ตั้ง `CAMERA_AGENT_TOKEN` ให้ตรงกับ Environment Variable บน Render
4. ตั้ง `CAMERA_ID=CAM_01`
5. ตั้ง `CAMERA_SOURCE=0` สำหรับกล้อง Notebook หรือ RTSP URL สำหรับ CCTV/NVR
6. รัน `python agent.py`

Camera Agent เปิดกล้องและรัน YOLO บนเครื่องภายใน จากนั้นส่ง Heartbeat และผลตรวจจับ `helmet` / `no_helmet` ไปยังเว็บแอปผ่าน HTTPS โดยแนบภาพหลักฐานเฉพาะเหตุการณ์ `no_helmet`

Camera Agent ส่ง Heartbeat, ผลตรวจจับ และภาพตัวอย่างที่มีกรอบ/ป้ายกำกับ AI ไปยังเว็บแอปผ่าน HTTPS หน้า Live Camera แสดงภาพตัวอย่างผ่าน MJPEG stream ที่ต้องเข้าสู่ระบบก่อนดูได้

## 4. การตั้งค่ากล้อง

ไฟล์ `data/cameras.json` มี `CAM_01` เพียงตัวเดียวและตั้งเป็น Agent-managed:

```json
[
  {
    "id": "CAM_01",
    "name": "กล้อง CCTV",
    "location": "ระบุจุดติดตั้งจริง",
    "mode": "agent",
    "source": "agent://CAM_01",
    "enabled": true,
    "cooldown": 8
  }
]
```

อย่าใส่ RTSP URL หรือรหัสผ่านกล้องในไฟล์ที่ Commit ขึ้น GitHub ให้กำหนด `CAMERA_SOURCE` ในเครื่อง Camera Agent แทน

## 5. การตั้งค่า Render

Root Directory:

`helmet_checkpoint_project/helmet_checkpoint/`

Build Command:

`pip install -r requirements.txt`

Start Command:

`waitress-serve --listen=0.0.0.0:$PORT run:app`

Health Check Path:

`/health`

Environment Variables ที่จำเป็น:

- `SECRET_KEY` — Secret สำหรับ Flask Session
- `COOKIE_SECURE=true` — บังคับใช้ Secure Cookie บน HTTPS
- `ADMIN_USERNAME`, `ADMIN_PASSWORD` — บัญชีผู้ดูแลระบบ
- `CAMERA_AGENT_TOKEN` — Token สำหรับยืนยัน Camera Agent

ค่า Secret ต้องอยู่ใน Render Dashboard > Environment เท่านั้น ห้ามใส่ใน Repository หรือส่งในแชต

## 6. API สำหรับ Camera Agent

- `POST /api/agent/heartbeat` — แจ้งสถานะ online/offline
- `POST /api/agent/events` — ส่งผลตรวจจับและภาพหลักฐาน JPEG แบบ Base64

ทั้งสอง API ต้องส่ง Header:

`Authorization: Bearer <CAMERA_AGENT_TOKEN>`

API ตรวจสอบ Token, Camera ID, ชนิดคลาส, Confidence และขนาดภาพก่อนบันทึกเหตุการณ์

## 7. โครงสร้างหลัก

- `app/api/` — API และการตรวจสอบสิทธิ์
- `app/models.py` — ตารางฐานข้อมูล
- `app/services/` — จัดการกล้อง, Audit และ Event Bus
- `app/detector/` — โหลด YOLO และวาดกรอบตรวจจับ (สำหรับโหมดประมวลผลในเครื่อง)
- `data/model/best.pt` — โมเดลตรวจจับที่ Camera Agent ใช้
- `data/db/` — ฐานข้อมูล
- `data/evidence/` — ภาพหลักฐาน
- `tests/` — ชุดทดสอบ

## 8. ทดสอบ

จากโฟลเดอร์แอปหลัก:

```bash
pytest -q
```

GitHub Actions จะรันทดสอบอัตโนมัติเมื่อมี Pull Request หรือ Push ไปยัง Branch ที่กำหนด

## 9. ข้อจำกัดก่อนใช้งานจริง

- โมเดลที่ตรวจสอบพบมี 2 คลาส: `with_helmet` และ `no_helmet`; ต้องทดสอบกับภาพ CCTV จริงก่อนใช้งาน
- ต้องทดสอบกล้อง CCTV จริงและปรับความละเอียด/Confidence ให้เหมาะสม
- Render Free filesystem อาจไม่เก็บฐานข้อมูลและภาพหลักฐานถาวร ต้องใช้ Persistent Disk หรือฐานข้อมูล/พื้นที่เก็บไฟล์ภายนอกก่อนใช้งานจริง
- ภาพ Live Preview เป็นภาพที่ Camera Agent ส่งขึ้นเว็บเป็นระยะ ความลื่นไหลขึ้นกับความเร็วของเครื่องกลาง เครือข่าย และการเชื่อมต่อ Render
- ต้องกำหนดระยะเวลาเก็บภาพ, สิทธิ์ผู้เข้าถึง, การสำรองข้อมูล และมาตรการคุ้มครองข้อมูลส่วนบุคคล
- AI อาจตรวจจับผิดพลาดจากแสง มุมกล้อง การบัง และความละเอียดภาพ ห้ามใช้ผลตรวจจับเป็นการตัดสินโทษโดยอัตโนมัติ
