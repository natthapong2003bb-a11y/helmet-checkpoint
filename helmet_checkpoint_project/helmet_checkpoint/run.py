from app import create_app
from app.services.camera_manager import camera_manager

app = create_app()

if __name__ == "__main__":
    # เซิร์ฟเวอร์สำหรับเครือข่ายภายใน ควรใช้ Waitress ในการติดตั้งใช้งานจริงบน Windows
    try:
        from waitress import serve
        serve(app, host="0.0.0.0", port=5000, threads=16)
    except ImportError:
        app.run(host="0.0.0.0", port=5000, threaded=True, use_reloader=False)
