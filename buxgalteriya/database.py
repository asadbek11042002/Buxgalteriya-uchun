from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

# ─────────────────────────────────────────
# FOYDALANUVCHI
# ─────────────────────────────────────────
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    full_name= db.Column(db.String(100))
    created  = db.Column(db.DateTime, default=datetime.utcnow)

# ─────────────────────────────────────────
# KORXONA
# ─────────────────────────────────────────
class Korxona(db.Model):
    __tablename__ = 'korxonalar'
    id         = db.Column(db.Integer, primary_key=True)
    nomi       = db.Column(db.String(200), nullable=False)       # korxona nomi
    inn        = db.Column(db.String(20), unique=True)            # INN
    stir       = db.Column(db.String(20))                         # STIR
    mfo        = db.Column(db.String(10))                         # bank MFO
    hisob_raqam= db.Column(db.String(30))                         # hisob raqam
    bank_nomi  = db.Column(db.String(100))                        # bank nomi
    direktor   = db.Column(db.String(100))                        # direktor FIO
    buxgalter  = db.Column(db.String(100))                        # buxgalter FIO
    manzil     = db.Column(db.String(200))                        # yuridik manzil
    telefon    = db.Column(db.String(30))
    qqs_tolovchi = db.Column(db.Boolean, default=True)            # QQS to'lovchimi
    qqs_stavka   = db.Column(db.Float, default=12.0)              # QQS stavkasi (%)
    faol       = db.Column(db.Boolean, default=True)
    yaratildi  = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Korxona {self.nomi}>'
