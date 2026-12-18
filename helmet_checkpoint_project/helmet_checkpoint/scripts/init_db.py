from dotenv import load_dotenv
load_dotenv()
from app import create_app, db
from app.services.user_service import ensure_initial_users
app=create_app()
with app.app_context():
    db.create_all()
    ensure_initial_users()
    print("สร้างฐานข้อมูลเรียบร้อย")
    print("ตรวจสอบ .env ว่ากำหนดบัญชีเริ่มต้นครบและเปลี่ยนรหัสผ่านแล้ว")
