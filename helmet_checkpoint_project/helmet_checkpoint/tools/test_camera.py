"""
ทดสอบ Webcam หรือกล้อง CCTV (RTSP) ด้วย OpenCV

ตัวอย่าง:
  python tools/test_camera.py
  python tools/test_camera.py --source 1
  python tools/test_camera.py --source "rtsp://USER:PASS@192.168.1.100:554/stream1"

กด Q หรือ ESC เพื่อปิดหน้าต่าง
"""
import argparse
import cv2


def parse_source(value: str):
    # ถ้าเป็นตัวเลข ให้แปลงเป็น camera index; ค่าอื่นถือเป็น URL/string
    return int(value) if value.isdigit() else value


def main():
    parser = argparse.ArgumentParser(description="ทดสอบ Webcam / CCTV RTSP")
    parser.add_argument(
        "--source",
        default="0",
        help='หมายเลข Webcam เช่น 0 หรือ RTSP URL ของ CCTV'
    )
    args = parser.parse_args()

    source = parse_source(args.source)
    print(f"กำลังเปิดกล้อง: {source}")

    camera = cv2.VideoCapture(source)
    if not camera.isOpened():
        print("เปิดกล้องไม่สำเร็จ")
        print("- Webcam: ตรวจสอบสิทธิ์ Camera ใน Windows และลอง --source 1")
        print("- CCTV: ตรวจสอบ RTSP URL, username/password และเครือข่าย")
        return 1

    print("เปิดกล้องสำเร็จ กด Q หรือ ESC เพื่อออก")
    window_name = "Helmet Checkpoint - Camera Test"

    try:
        while True:
            ok, frame = camera.read()
            if not ok or frame is None:
                print("อ่านภาพจากกล้องไม่ได้")
                break

            cv2.imshow(window_name, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
