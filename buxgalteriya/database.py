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

# ─────────────────────────────────────────
# BUYURTMACHI (ZAKAZCHIK)
# ─────────────────────────────────────────
class Buyurtmachi(db.Model):
    __tablename__ = 'buyurtmachilar'
    id      = db.Column(db.Integer, primary_key=True)
    nomi    = db.Column(db.String(200), nullable=False)   # tashkilot nomi
    inn     = db.Column(db.String(20))
    manzil  = db.Column(db.String(200))
    telefon = db.Column(db.String(30))
    izoh    = db.Column(db.String(300))
    faol    = db.Column(db.Boolean, default=True)
    yaratildi = db.Column(db.DateTime, default=datetime.utcnow)

    shartnomalar = db.relationship('Shartnoma', backref='buyurtmachi', lazy=True)

    def __repr__(self):
        return f'<Buyurtmachi {self.nomi}>'

# ─────────────────────────────────────────
# SHARTNOMA
# ─────────────────────────────────────────
class Shartnoma(db.Model):
    __tablename__ = 'shartnomalar'
    id               = db.Column(db.Integer, primary_key=True)
    raqam            = db.Column(db.String(100), nullable=False)   # shartnoma raqami
    sana             = db.Column(db.Date, nullable=False)           # shartnoma sanasi
    korxona_id       = db.Column(db.Integer, db.ForeignKey('korxonalar.id'), nullable=False)
    buyurtmachi_id   = db.Column(db.Integer, db.ForeignKey('buyurtmachilar.id'), nullable=False)

    # Shartnoma turi
    turi             = db.Column(db.String(50), default='tender')
    # tender | davlat_xaridi | oddiy | subpudrat

    # Moliyaviy
    summa_bez_qqs    = db.Column(db.Float, default=0)   # QQSsiz summa
    qqs_summa        = db.Column(db.Float, default=0)   # QQS miqdori
    jami_summa       = db.Column(db.Float, default=0)   # jami (QQS bilan)
    qqs_stavka       = db.Column(db.Float, default=12.0)
    qqs_bor          = db.Column(db.Boolean, default=True)

    # Obyekt ma'lumoti
    obyekt_nomi      = db.Column(db.String(300))        # qurilish obyekti nomi
    obyekt_manzil    = db.Column(db.String(300))        # obyekt manzili
    ish_turi         = db.Column(db.String(200))
    # Umumqurilish | Kapital ta'mirlash | Qurilish-montaj | Kommunikatsiya | boshqa

    # Muddatlar
    boshlanish_sana  = db.Column(db.Date)
    tugash_sana      = db.Column(db.Date)

    # Holat
    holat            = db.Column(db.String(30), default='faol')
    # faol | bajarilgan | toxtatilgan | bekor_qilingan

    izoh             = db.Column(db.Text)
    yaratildi        = db.Column(db.DateTime, default=datetime.utcnow)

    korxona          = db.relationship('Korxona', backref='shartnomalar')

    @property
    def bajarilgan_foiz(self):
        """Hisoblangan bajarilish foizi (keyinchalik aktlar bo'yicha)"""
        return 0

    def __repr__(self):
        return f'<Shartnoma {self.raqam}>'
