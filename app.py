import os, secrets
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from functools import wraps
from flask import Flask, request, jsonify, session, render_template, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "troque-esta-chave-antes-de-publicar")
db_url = os.environ.get("DATABASE_URL", "sqlite:///controle.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "0") == "1"
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    kind = db.Column(db.String(10), nullable=False)
    description = db.Column(db.String(120), nullable=False)
    amount = db.Column(db.Numeric(12,2), nullable=False)
    trans_date = db.Column(db.Date, nullable=False, index=True)
    category = db.Column(db.String(60), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error":"Faça login para continuar."}), 401
        return fn(*args, **kwargs)
    return wrapped

def current_user():
    return db.session.get(User, session.get("user_id"))

def tx_json(t):
    return {"id":t.id,"type":t.kind,"description":t.description,"amount":float(t.amount),
            "date":t.trans_date.isoformat(),"category":t.category or ""}

@app.get("/")
def home():
    if session.get("user_id"):
        return render_template("index.html", logged_in=True, username=session.get("username",""))
    return render_template("index.html", logged_in=False, username="")

@app.get("/api/session")
def api_session():
    return jsonify({"authenticated":bool(session.get("user_id")),"username":session.get("username")})

@app.get("/api/csrf")
@login_required
def api_csrf():
    if not session.get("csrf"):
        session["csrf"] = secrets.token_urlsafe(24)
    return jsonify({"csrf": session["csrf"]})

@app.post("/api/register")
def register():
    data=request.get_json(silent=True) or {}
    username=(data.get("username") or "").strip().lower()
    password=data.get("password") or ""
    if len(username)<3 or len(username)>80:
        return jsonify(error="O usuário deve ter de 3 a 80 caracteres."),400
    if len(password)<8:
        return jsonify(error="A senha precisa ter pelo menos 8 caracteres."),400
    if User.query.filter_by(username=username).first():
        return jsonify(error="Esse usuário já existe. Faça login."),409
    user=User(username=username,password_hash=generate_password_hash(password))
    db.session.add(user); db.session.commit()
    session.clear(); session["user_id"]=user.id; session["username"]=user.username
    session["csrf"]=secrets.token_urlsafe(24)
    return jsonify(ok=True,username=username,csrf=session["csrf"])

@app.post("/api/login")
def login():
    data=request.get_json(silent=True) or {}
    username=(data.get("username") or "").strip().lower()
    password=data.get("password") or ""
    user=User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password_hash,password):
        return jsonify(error="Usuário ou senha incorretos."),401
    session.clear(); session["user_id"]=user.id; session["username"]=user.username
    session["csrf"]=secrets.token_urlsafe(24)
    return jsonify(ok=True,username=username,csrf=session["csrf"])

@app.post("/api/logout")
@login_required
def logout():
    session.clear()
    return jsonify(ok=True)

def csrf_ok():
    token=request.headers.get("X-CSRF-Token","")
    return bool(session.get("csrf")) and secrets.compare_digest(token,session["csrf"])

@app.get("/api/transactions")
@login_required
def get_transactions():
    items=Transaction.query.filter_by(user_id=session["user_id"]).order_by(Transaction.trans_date.desc(),Transaction.id.desc()).all()
    return jsonify([tx_json(t) for t in items])

@app.post("/api/transactions")
@login_required
def create_transaction():
    if not csrf_ok(): return jsonify(error="Sessão expirada. Entre novamente."),403
    data=request.get_json(silent=True) or {}
    try:
        kind=data.get("type")
        description=(data.get("description") or "").strip()
        amount=Decimal(str(data.get("amount","")).replace(",","."))
        trans_date=date.fromisoformat(data.get("date",""))
        category=(data.get("category") or "").strip()[:60]
        if kind not in ("income","expense") or not description or len(description)>120 or amount<=0 or amount>Decimal("9999999999.99"):
            raise ValueError()
    except (ValueError,InvalidOperation,TypeError):
        return jsonify(error="Confira tipo, descrição, valor e data."),400
    t=Transaction(user_id=session["user_id"],kind=kind,description=description,amount=amount,trans_date=trans_date,category=category)
    db.session.add(t);db.session.commit()
    return jsonify(tx_json(t)),201

@app.put("/api/transactions/<int:tx_id>")
@login_required
def update_transaction(tx_id):
    if not csrf_ok(): return jsonify(error="Sessão expirada. Entre novamente."),403
    t=Transaction.query.filter_by(id=tx_id,user_id=session["user_id"]).first_or_404()
    data=request.get_json(silent=True) or {}
    try:
        kind=data.get("type"); description=(data.get("description") or "").strip()
        amount=Decimal(str(data.get("amount","")).replace(",","."))
        trans_date=date.fromisoformat(data.get("date",""))
        if kind not in ("income","expense") or not description or len(description)>120 or amount<=0:
            raise ValueError()
    except (ValueError,InvalidOperation,TypeError):
        return jsonify(error="Confira tipo, descrição, valor e data."),400
    t.kind=kind;t.description=description;t.amount=amount;t.trans_date=trans_date;t.category=(data.get("category") or "").strip()[:60]
    db.session.commit()
    return jsonify(tx_json(t))

@app.delete("/api/transactions/<int:tx_id>")
@login_required
def delete_transaction(tx_id):
    if not csrf_ok(): return jsonify(error="Sessão expirada. Entre novamente."),403
    t=Transaction.query.filter_by(id=tx_id,user_id=session["user_id"]).first_or_404()
    db.session.delete(t);db.session.commit()
    return jsonify(ok=True)

@app.get("/health")
def health():
    return jsonify(status="ok")

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)),debug=False)
