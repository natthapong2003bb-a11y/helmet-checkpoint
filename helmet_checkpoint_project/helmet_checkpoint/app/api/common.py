from functools import wraps
from flask import session, jsonify
def login_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if "user_id" not in session: return jsonify(error="กรุณาเข้าสู่ระบบใหม่"),401
        return fn(*a,**kw)
    return wrapper
def admin_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if "user_id" not in session: return jsonify(error="กรุณาเข้าสู่ระบบใหม่"),401
        if session.get("role")!="admin": return jsonify(error="ไม่มีสิทธิ์เข้าถึง"),403
        return fn(*a,**kw)
    return wrapper
