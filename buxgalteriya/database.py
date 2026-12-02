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

# ─────────────────────────────────────────
# KONTRAGENT (yetkazib beruvchi / subpudrat)
# ─────────────────────────────────────────
class Kontragent(db.Model):
    __tablename__ = 'kontragentlar'
    id       = db.Column(db.Integer, primary_key=True)
    nomi     = db.Column(db.String(200), nullable=False)
    inn      = db.Column(db.String(20))
    turi     = db.Column(db.String(30), default='yetkazuvchi')
    # yetkazuvchi | subpudrat | ikkalasi
    qqs_tolovchi = db.Column(db.Boolean, default=True)
    telefon  = db.Column(db.String(30))
    manzil   = db.Column(db.String(200))
    faol     = db.Column(db.Boolean, default=True)
    yaratildi= db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Kontragent {self.nomi}>'

# ─────────────────────────────────────────
# KIRIM HUJJATI (Поступление)
# ─────────────────────────────────────────
class KirimHujjat(db.Model):
    __tablename__ = 'kirim_hujjatlar'
    id             = db.Column(db.Integer, primary_key=True)
    raqam          = db.Column(db.String(100))                        # hujjat raqami
    sana           = db.Column(db.Date, nullable=False)
    korxona_id     = db.Column(db.Integer, db.ForeignKey('korxonalar.id'), nullable=False)
    kontragent_id  = db.Column(db.Integer, db.ForeignKey('kontragentlar.id'), nullable=False)
    shartnoma_id   = db.Column(db.Integer, db.ForeignKey('shartnomalar.id'), nullable=True)

    turi           = db.Column(db.String(30), default='material')
    # material | xizmat | subpudrat | asosiy_vosita

    summa_bez_qqs  = db.Column(db.Float, default=0)
    qqs_summa      = db.Column(db.Float, default=0)
    jami_summa     = db.Column(db.Float, default=0)
    qqs_stavka     = db.Column(db.Float, default=12.0)
    qqs_bor        = db.Column(db.Boolean, default=True)

    # 1C hisob raqamlari
    dt_hisob       = db.Column(db.String(10), default='2010')  # Дт (xarajat)
    kt_hisob       = db.Column(db.String(10), default='6010')  # Кт (kreditor)

    izoh           = db.Column(db.Text)
    yaratildi      = db.Column(db.DateTime, default=datetime.utcnow)

    korxona        = db.relationship('Korxona',    backref='kirim_hujjatlar')
    kontragent     = db.relationship('Kontragent', backref='kirim_hujjatlar')
    shartnoma      = db.relationship('Shartnoma',  backref='kirim_hujjatlar')

    def __repr__(self):
        return f'<KirimHujjat {self.raqam}>'

# ─────────────────────────────────────────
# BANK OPERATSIYASI
# ─────────────────────────────────────────
class BankOperatsiya(db.Model):
    __tablename__ = 'bank_operatsiyalar'
    id            = db.Column(db.Integer, primary_key=True)
    raqam         = db.Column(db.String(100))                   # to'lov topshiriqnoma №
    sana          = db.Column(db.Date, nullable=False)
    korxona_id    = db.Column(db.Integer, db.ForeignKey('korxonalar.id'), nullable=False)
    kontragent_id = db.Column(db.Integer, db.ForeignKey('kontragentlar.id'), nullable=True)
    shartnoma_id  = db.Column(db.Integer, db.ForeignKey('shartnomalar.id'), nullable=True)

    turi          = db.Column(db.String(30), default='chiqim')
    # chiqim | kirim
    # chiqim: материал учун, субпудрат учун, солиқ, ish haqi, boshqa
    # kirim:  buyurtmachidan avans, shartnoma to'lovi

    maqsad        = db.Column(db.String(50), default='material_uchun')
    # material_uchun | subpudrat_uchun | soliq | ish_haqi | avans_kirim | shartnoma_tolovi | boshqa

    summa         = db.Column(db.Float, default=0)
    valyuta       = db.Column(db.String(10), default='UZS')

    # 1C hisob raqamlari
    dt_hisob      = db.Column(db.String(10), default='6010')
    kt_hisob      = db.Column(db.String(10), default='5110')

    izoh          = db.Column(db.Text)
    yaratildi     = db.Column(db.DateTime, default=datetime.utcnow)

    korxona       = db.relationship('Korxona',    backref='bank_operatsiyalar')
    kontragent    = db.relationship('Kontragent', backref='bank_operatsiyalar')
    shartnoma     = db.relationship('Shartnoma',  backref='bank_operatsiyalar')

    def __repr__(self):
        return f'<Bank {self.raqam} {self.summa}>'

# ─────────────────────────────────────────
# XODIM
# ─────────────────────────────────────────
class Xodim(db.Model):
    __tablename__ = 'xodimlar'
    id          = db.Column(db.Integer, primary_key=True)
    korxona_id  = db.Column(db.Integer, db.ForeignKey('korxonalar.id'), nullable=False)
    fio         = db.Column(db.String(150), nullable=False)
    lavozim     = db.Column(db.String(100))
    pasport     = db.Column(db.String(30))
    jshshir     = db.Column(db.String(20))           # JSHSHIR (14 raqam)
    hisob_raqam = db.Column(db.String(30))           # plastik karta / hisob raqam
    bank_nomi   = db.Column(db.String(100))
    ish_haqqi   = db.Column(db.Float, default=0)     # oylik maosh
    faol        = db.Column(db.Boolean, default=True)
    yaratildi   = db.Column(db.DateTime, default=datetime.utcnow)

    korxona     = db.relationship('Korxona', backref='xodimlar')

    def __repr__(self):
        return f'<Xodim {self.fio}>'

# ─────────────────────────────────────────
# ISH HAQI HISOBLASH (oylik vedomost)
# ─────────────────────────────────────────
class IshHaqqi(db.Model):
    __tablename__ = 'ish_haqqilar'
    id            = db.Column(db.Integer, primary_key=True)
    korxona_id    = db.Column(db.Integer, db.ForeignKey('korxonalar.id'), nullable=False)
    xodim_id      = db.Column(db.Integer, db.ForeignKey('xodimlar.id'), nullable=False)
    yil           = db.Column(db.Integer, nullable=False)
    oy            = db.Column(db.Integer, nullable=False)          # 1-12

    # Hisoblash
    maosh         = db.Column(db.Float, default=0)                 # oylik maosh
    qoshimcha     = db.Column(db.Float, default=0)                 # qo'shimcha to'lov
    jami_hisoblangan = db.Column(db.Float, default=0)              # jami hisoblangan

    # Ushlab qolish
    jshds         = db.Column(db.Float, default=0)                 # JShDS 12%
    ijtimoiy_soliq= db.Column(db.Float, default=0)                 # Ijtimoiy soliq 12%
    boshqa_ushlab = db.Column(db.Float, default=0)

    # To'lash
    qolga_beriladigan = db.Column(db.Float, default=0)             # qo'lga beriladigan
    tolov_turi    = db.Column(db.String(20), default='perechisleniya')
    # perechisleniya | kassa

    holat         = db.Column(db.String(20), default='hisoblangan')
    # hisoblangan | tolangan

    izoh          = db.Column(db.Text)
    yaratildi     = db.Column(db.DateTime, default=datetime.utcnow)

    korxona       = db.relationship('Korxona', backref='ish_haqqilar')
    xodim         = db.relationship('Xodim',   backref='ish_haqqilar')

    def __repr__(self):
        return f'<IshHaqqi {self.xodim_id} {self.yil}/{self.oy}>'
