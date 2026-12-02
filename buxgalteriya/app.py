from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from database import db, User, Korxona, Buyurtmachi, Shartnoma, Kontragent, KirimHujjat, BankOperatsiya, Xodim, IshHaqqi
from datetime import date, datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY']          = 'buxgalteriya-maxfiy-kalit-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///buxgalteriya.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view       = 'login'
login_manager.login_message    = 'Iltimos, tizimga kiring'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ─────────────────────────────────────────
# BAZANI YARATISH + BOSHLANG'ICH MA'LUMOT
# ─────────────────────────────────────────
def create_tables():
    with app.app_context():
        db.create_all()
        # Admin foydalanuvchi yo'q bo'lsa — yaratamiz
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username  = 'admin',
                password  = generate_password_hash('Admin123!'),
                full_name = 'Bosh buxgalter'
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Admin yaratildi: admin / Admin123!")

# ─────────────────────────────────────────
# LOGIN
# ─────────────────────────────────────────
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user     = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user, remember=True)
            return redirect(url_for('dashboard'))
        else:
            flash('Login yoki parol noto\'g\'ri!', 'danger')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ─────────────────────────────────────────
# DASHBOARD (bosh sahifa)
# ─────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    jami_korxona    = Korxona.query.filter_by(faol=True).count()
    jami_shartnoma  = Shartnoma.query.filter_by(holat='faol').count()
    jami_kirim      = KirimHujjat.query.count()
    jami_bank       = BankOperatsiya.query.count()
    oxirgi_shartnomalar = Shartnoma.query.order_by(Shartnoma.yaratildi.desc()).limit(5).all()
    oxirgi_kirim    = KirimHujjat.query.order_by(KirimHujjat.yaratildi.desc()).limit(5).all()
    korxonalar      = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    return render_template('dashboard.html',
                           jami_korxona=jami_korxona,
                           jami_shartnoma=jami_shartnoma,
                           jami_kirim=jami_kirim,
                           jami_bank=jami_bank,
                           korxonalar=korxonalar,
                           oxirgi_shartnomalar=oxirgi_shartnomalar,
                           oxirgi_kirim=oxirgi_kirim)

# ─────────────────────────────────────────
# KORXONALAR
# ─────────────────────────────────────────
@app.route('/korxonalar')
@login_required
def korxonalar_list():
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    return render_template('korxonalar.html', korxonalar=korxonalar)

@app.route('/korxona/yangi', methods=['GET', 'POST'])
@login_required
def korxona_yangi():
    if request.method == 'POST':
        k = Korxona(
            nomi         = request.form['nomi'],
            inn          = request.form.get('inn'),
            stir         = request.form.get('stir'),
            mfo          = request.form.get('mfo'),
            hisob_raqam  = request.form.get('hisob_raqam'),
            bank_nomi    = request.form.get('bank_nomi'),
            direktor     = request.form.get('direktor'),
            buxgalter    = request.form.get('buxgalter'),
            manzil       = request.form.get('manzil'),
            telefon      = request.form.get('telefon'),
            qqs_tolovchi = True,
            qqs_stavka   = 12.0
        )
        db.session.add(k)
        db.session.commit()
        flash(f'✅ {k.nomi} korxonasi qo\'shildi!', 'success')
        return redirect(url_for('korxonalar_list'))

    return render_template('korxona_form.html', korxona=None, title='Yangi korxona')

@app.route('/korxona/<int:kid>/tahrir', methods=['GET', 'POST'])
@login_required
def korxona_tahrir(kid):
    k = Korxona.query.get_or_404(kid)
    if request.method == 'POST':
        k.nomi        = request.form['nomi']
        k.inn         = request.form.get('inn')
        k.stir        = request.form.get('stir')
        k.mfo         = request.form.get('mfo')
        k.hisob_raqam = request.form.get('hisob_raqam')
        k.bank_nomi   = request.form.get('bank_nomi')
        k.direktor    = request.form.get('direktor')
        k.buxgalter   = request.form.get('buxgalter')
        k.manzil      = request.form.get('manzil')
        k.telefon     = request.form.get('telefon')
        db.session.commit()
        flash(f'✅ {k.nomi} ma\'lumotlari yangilandi!', 'success')
        return redirect(url_for('korxonalar_list'))

    return render_template('korxona_form.html', korxona=k, title='Tahrirlash')

@app.route('/korxona/<int:kid>/ochirish')
@login_required
def korxona_ochirish(kid):
    k = Korxona.query.get_or_404(kid)
    k.faol = False
    db.session.commit()
    flash(f'🗑️ {k.nomi} o\'chirildi', 'warning')
    return redirect(url_for('korxonalar_list'))

# ─────────────────────────────────────────
# BUYURTMACHILAR
# ─────────────────────────────────────────
@app.route('/buyurtmachilar')
@login_required
def buyurtmachilar_list():
    buyurtmachilar = Buyurtmachi.query.filter_by(faol=True).order_by(Buyurtmachi.nomi).all()
    return render_template('buyurtmachilar.html', buyurtmachilar=buyurtmachilar)

@app.route('/buyurtmachi/yangi', methods=['GET', 'POST'])
@login_required
def buyurtmachi_yangi():
    if request.method == 'POST':
        b = Buyurtmachi(
            nomi    = request.form['nomi'],
            inn     = request.form.get('inn'),
            manzil  = request.form.get('manzil'),
            telefon = request.form.get('telefon'),
            izoh    = request.form.get('izoh'),
        )
        db.session.add(b)
        db.session.commit()
        flash(f'✅ {b.nomi} qo\'shildi!', 'success')
        return redirect(url_for('buyurtmachilar_list'))
    return render_template('buyurtmachi_form.html', b=None, title='Yangi buyurtmachi')

@app.route('/buyurtmachi/<int:bid>/tahrir', methods=['GET', 'POST'])
@login_required
def buyurtmachi_tahrir(bid):
    b = Buyurtmachi.query.get_or_404(bid)
    if request.method == 'POST':
        b.nomi    = request.form['nomi']
        b.inn     = request.form.get('inn')
        b.manzil  = request.form.get('manzil')
        b.telefon = request.form.get('telefon')
        b.izoh    = request.form.get('izoh')
        db.session.commit()
        flash(f'✅ {b.nomi} yangilandi!', 'success')
        return redirect(url_for('buyurtmachilar_list'))
    return render_template('buyurtmachi_form.html', b=b, title='Tahrirlash')

@app.route('/buyurtmachi/<int:bid>/ochirish')
@login_required
def buyurtmachi_ochirish(bid):
    b = Buyurtmachi.query.get_or_404(bid)
    b.faol = False
    db.session.commit()
    flash(f'🗑️ {b.nomi} o\'chirildi', 'warning')
    return redirect(url_for('buyurtmachilar_list'))

# ─────────────────────────────────────────
# SHARTNOMALAR
# ─────────────────────────────────────────
@app.route('/shartnomalar')
@login_required
def shartnomalar_list():
    holat     = request.args.get('holat', '')
    korxona_id= request.args.get('korxona_id', '')
    q         = request.args.get('q', '')

    query = Shartnoma.query
    if holat:
        query = query.filter_by(holat=holat)
    if korxona_id:
        query = query.filter_by(korxona_id=int(korxona_id))
    if q:
        query = query.filter(
            (Shartnoma.raqam.ilike(f'%{q}%')) |
            (Shartnoma.obyekt_nomi.ilike(f'%{q}%'))
        )

    shartnomalar = query.order_by(Shartnoma.sana.desc()).all()
    korxonalar   = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    # Jami summa
    jami = sum(s.jami_summa for s in shartnomalar)
    jami_qqs = sum(s.qqs_summa for s in shartnomalar)

    return render_template('shartnomalar.html',
                           shartnomalar=shartnomalar,
                           korxonalar=korxonalar,
                           jami=jami,
                           jami_qqs=jami_qqs,
                           holat=holat,
                           korxona_id=korxona_id,
                           q=q)

@app.route('/shartnoma/yangi', methods=['GET', 'POST'])
@login_required
def shartnoma_yangi():
    korxonalar     = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    buyurtmachilar = Buyurtmachi.query.filter_by(faol=True).order_by(Buyurtmachi.nomi).all()

    if request.method == 'POST':
        qqs_bor       = request.form.get('qqs_bor') == 'on'
        summa_bez_qqs = float(request.form.get('summa_bez_qqs', 0) or 0)
        qqs_stavka    = float(request.form.get('qqs_stavka', 12) or 12)
        qqs_summa     = round(summa_bez_qqs * qqs_stavka / 100, 2) if qqs_bor else 0
        jami_summa    = round(summa_bez_qqs + qqs_summa, 2)

        # Buyurtmachi — yangi bo'lishi mumkin
        buyurtmachi_id = request.form.get('buyurtmachi_id')
        if buyurtmachi_id == 'yangi':
            yb = Buyurtmachi(nomi=request.form.get('yangi_buyurtmachi_nomi','Noma\'lum'))
            db.session.add(yb)
            db.session.flush()
            buyurtmachi_id = yb.id

        s = Shartnoma(
            raqam           = request.form['raqam'],
            sana            = datetime.strptime(request.form['sana'], '%Y-%m-%d').date(),
            korxona_id      = int(request.form['korxona_id']),
            buyurtmachi_id  = int(buyurtmachi_id),
            turi            = request.form.get('turi', 'tender'),
            summa_bez_qqs   = summa_bez_qqs,
            qqs_stavka      = qqs_stavka,
            qqs_summa       = qqs_summa,
            jami_summa      = jami_summa,
            qqs_bor         = qqs_bor,
            obyekt_nomi     = request.form.get('obyekt_nomi'),
            obyekt_manzil   = request.form.get('obyekt_manzil'),
            ish_turi        = request.form.get('ish_turi'),
            boshlanish_sana = datetime.strptime(request.form['boshlanish_sana'], '%Y-%m-%d').date() if request.form.get('boshlanish_sana') else None,
            tugash_sana     = datetime.strptime(request.form['tugash_sana'], '%Y-%m-%d').date() if request.form.get('tugash_sana') else None,
            holat           = 'faol',
            izoh            = request.form.get('izoh'),
        )
        db.session.add(s)
        db.session.commit()
        flash(f'✅ Shartnoma №{s.raqam} qo\'shildi!', 'success')
        return redirect(url_for('shartnomalar_list'))

    return render_template('shartnoma_form.html',
                           s=None,
                           korxonalar=korxonalar,
                           buyurtmachilar=buyurtmachilar,
                           title='Yangi shartnoma',
                           today=date.today().isoformat())

@app.route('/shartnoma/<int:sid>/tahrir', methods=['GET', 'POST'])
@login_required
def shartnoma_tahrir(sid):
    s              = Shartnoma.query.get_or_404(sid)
    korxonalar     = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    buyurtmachilar = Buyurtmachi.query.filter_by(faol=True).order_by(Buyurtmachi.nomi).all()

    if request.method == 'POST':
        qqs_bor       = request.form.get('qqs_bor') == 'on'
        summa_bez_qqs = float(request.form.get('summa_bez_qqs', 0) or 0)
        qqs_stavka    = float(request.form.get('qqs_stavka', 12) or 12)
        qqs_summa     = round(summa_bez_qqs * qqs_stavka / 100, 2) if qqs_bor else 0
        jami_summa    = round(summa_bez_qqs + qqs_summa, 2)

        s.raqam           = request.form['raqam']
        s.sana            = datetime.strptime(request.form['sana'], '%Y-%m-%d').date()
        s.korxona_id      = int(request.form['korxona_id'])
        s.buyurtmachi_id  = int(request.form['buyurtmachi_id'])
        s.turi            = request.form.get('turi', 'tender')
        s.summa_bez_qqs   = summa_bez_qqs
        s.qqs_stavka      = qqs_stavka
        s.qqs_summa       = qqs_summa
        s.jami_summa      = jami_summa
        s.qqs_bor         = qqs_bor
        s.obyekt_nomi     = request.form.get('obyekt_nomi')
        s.obyekt_manzil   = request.form.get('obyekt_manzil')
        s.ish_turi        = request.form.get('ish_turi')
        s.boshlanish_sana = datetime.strptime(request.form['boshlanish_sana'], '%Y-%m-%d').date() if request.form.get('boshlanish_sana') else None
        s.tugash_sana     = datetime.strptime(request.form['tugash_sana'], '%Y-%m-%d').date() if request.form.get('tugash_sana') else None
        s.holat           = request.form.get('holat', 'faol')
        s.izoh            = request.form.get('izoh')
        db.session.commit()
        flash(f'✅ Shartnoma №{s.raqam} yangilandi!', 'success')
        return redirect(url_for('shartnomalar_list'))

    return render_template('shartnoma_form.html',
                           s=s,
                           korxonalar=korxonalar,
                           buyurtmachilar=buyurtmachilar,
                           title='Shartnomani tahrirlash',
                           today=date.today().isoformat())

@app.route('/shartnoma/<int:sid>')
@login_required
def shartnoma_detail(sid):
    s = Shartnoma.query.get_or_404(sid)
    return render_template('shartnoma_detail.html', s=s)

@app.route('/shartnoma/<int:sid>/holat/<holat>')
@login_required
def shartnoma_holat(sid, holat):
    s = Shartnoma.query.get_or_404(sid)
    if holat in ['faol', 'bajarilgan', 'toxtatilgan', 'bekor_qilingan']:
        s.holat = holat
        db.session.commit()
        flash(f'✅ Shartnoma holati yangilandi', 'success')
    return redirect(url_for('shartnomalar_list'))

# ─────────────────────────────────────────
# KONTRAGENTLAR
# ─────────────────────────────────────────
@app.route('/kontragentlar')
@login_required
def kontragentlar_list():
    kontragentlar = Kontragent.query.filter_by(faol=True).order_by(Kontragent.nomi).all()
    return render_template('kontragentlar.html', kontragentlar=kontragentlar)

@app.route('/kontragent/yangi', methods=['GET', 'POST'])
@login_required
def kontragent_yangi():
    if request.method == 'POST':
        k = Kontragent(
            nomi         = request.form['nomi'],
            inn          = request.form.get('inn'),
            turi         = request.form.get('turi', 'yetkazuvchi'),
            qqs_tolovchi = request.form.get('qqs_tolovchi') == 'on',
            telefon      = request.form.get('telefon'),
            manzil       = request.form.get('manzil'),
        )
        db.session.add(k)
        db.session.commit()
        flash(f'✅ {k.nomi} qo\'shildi!', 'success')
        return redirect(url_for('kontragentlar_list'))
    return render_template('kontragent_form.html', k=None, title='Yangi kontragent')

@app.route('/kontragent/<int:kid>/tahrir', methods=['GET', 'POST'])
@login_required
def kontragent_tahrir(kid):
    k = Kontragent.query.get_or_404(kid)
    if request.method == 'POST':
        k.nomi         = request.form['nomi']
        k.inn          = request.form.get('inn')
        k.turi         = request.form.get('turi', 'yetkazuvchi')
        k.qqs_tolovchi = request.form.get('qqs_tolovchi') == 'on'
        k.telefon      = request.form.get('telefon')
        k.manzil       = request.form.get('manzil')
        db.session.commit()
        flash(f'✅ {k.nomi} yangilandi!', 'success')
        return redirect(url_for('kontragentlar_list'))
    return render_template('kontragent_form.html', k=k, title='Tahrirlash')

@app.route('/kontragent/<int:kid>/ochirish')
@login_required
def kontragent_ochirish(kid):
    k = Kontragent.query.get_or_404(kid)
    k.faol = False
    db.session.commit()
    flash(f'🗑️ {k.nomi} o\'chirildi', 'warning')
    return redirect(url_for('kontragentlar_list'))

# ─────────────────────────────────────────
# KIRIM HUJJATLARI (B — Поступление)
# ─────────────────────────────────────────
# Хисоб рақамлари логикаси:
# material  → Дт 2010 / Кт 6010
# xizmat    → Дт 2010 / Кт 6010
# subpudrat → Дт 2010 / Кт 6010
# QQS kirim → Дт 4410 / Кт 6010 (QQS bo'lsa)

KIRIM_HISOB = {
    'material':      ('2010', '6010'),
    'xizmat':        ('2010', '6010'),
    'subpudrat':     ('2010', '6010'),
    'asosiy_vosita': ('0810', '6010'),
}

@app.route('/kirim')
@login_required
def kirim_list():
    korxona_id = request.args.get('korxona_id', '')
    turi       = request.args.get('turi', '')
    q          = request.args.get('q', '')

    query = KirimHujjat.query
    if korxona_id:
        query = query.filter_by(korxona_id=int(korxona_id))
    if turi:
        query = query.filter_by(turi=turi)
    if q:
        query = query.filter(KirimHujjat.raqam.ilike(f'%{q}%'))

    hujjatlar  = query.order_by(KirimHujjat.sana.desc()).all()
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    jami        = sum(h.jami_summa    for h in hujjatlar)
    jami_qqs    = sum(h.qqs_summa     for h in hujjatlar)
    jami_bqqs   = sum(h.summa_bez_qqs for h in hujjatlar)

    return render_template('kirim_list.html',
                           hujjatlar=hujjatlar,
                           korxonalar=korxonalar,
                           jami=jami, jami_qqs=jami_qqs, jami_bqqs=jami_bqqs,
                           korxona_id=korxona_id, turi=turi, q=q)

@app.route('/kirim/yangi', methods=['GET', 'POST'])
@login_required
def kirim_yangi():
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    kontragentlar = Kontragent.query.filter_by(faol=True).order_by(Kontragent.nomi).all()
    shartnomalar  = Shartnoma.query.filter_by(holat='faol').order_by(Shartnoma.raqam).all()

    if request.method == 'POST':
        qqs_bor       = request.form.get('qqs_bor') == 'on'
        summa_bez_qqs = float(request.form.get('summa_bez_qqs', 0) or 0)
        qqs_stavka    = float(request.form.get('qqs_stavka', 12) or 12)
        qqs_summa     = round(summa_bez_qqs * qqs_stavka / 100, 2) if qqs_bor else 0
        jami_summa    = round(summa_bez_qqs + qqs_summa, 2)
        turi          = request.form.get('turi', 'material')
        dt_h, kt_h    = KIRIM_HISOB.get(turi, ('2010', '6010'))
        shartnoma_id  = request.form.get('shartnoma_id') or None

        h = KirimHujjat(
            raqam         = request.form.get('raqam', ''),
            sana          = datetime.strptime(request.form['sana'], '%Y-%m-%d').date(),
            korxona_id    = int(request.form['korxona_id']),
            kontragent_id = int(request.form['kontragent_id']),
            shartnoma_id  = int(shartnoma_id) if shartnoma_id else None,
            turi          = turi,
            summa_bez_qqs = summa_bez_qqs,
            qqs_stavka    = qqs_stavka,
            qqs_summa     = qqs_summa,
            jami_summa    = jami_summa,
            qqs_bor       = qqs_bor,
            dt_hisob      = dt_h,
            kt_hisob      = kt_h,
            izoh          = request.form.get('izoh'),
        )
        db.session.add(h)
        db.session.commit()
        flash(f'✅ Kirim hujjati qo\'shildi!', 'success')
        return redirect(url_for('kirim_list'))

    return render_template('kirim_form.html',
                           h=None,
                           korxonalar=korxonalar,
                           kontragentlar=kontragentlar,
                           shartnomalar=shartnomalar,
                           title='Yangi kirim hujjati',
                           today=date.today().isoformat())

@app.route('/kirim/<int:hid>/tahrir', methods=['GET', 'POST'])
@login_required
def kirim_tahrir(hid):
    h             = KirimHujjat.query.get_or_404(hid)
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    kontragentlar = Kontragent.query.filter_by(faol=True).order_by(Kontragent.nomi).all()
    shartnomalar  = Shartnoma.query.filter_by(holat='faol').order_by(Shartnoma.raqam).all()

    if request.method == 'POST':
        qqs_bor       = request.form.get('qqs_bor') == 'on'
        summa_bez_qqs = float(request.form.get('summa_bez_qqs', 0) or 0)
        qqs_stavka    = float(request.form.get('qqs_stavka', 12) or 12)
        qqs_summa     = round(summa_bez_qqs * qqs_stavka / 100, 2) if qqs_bor else 0
        jami_summa    = round(summa_bez_qqs + qqs_summa, 2)
        turi          = request.form.get('turi', 'material')
        dt_hv, kt_hv  = KIRIM_HISOB.get(turi, ('2010', '6010'))
        shartnoma_id  = request.form.get('shartnoma_id') or None

        h.raqam         = request.form.get('raqam', '')
        h.sana          = datetime.strptime(request.form['sana'], '%Y-%m-%d').date()
        h.korxona_id    = int(request.form['korxona_id'])
        h.kontragent_id = int(request.form['kontragent_id'])
        h.shartnoma_id  = int(shartnoma_id) if shartnoma_id else None
        h.turi          = turi
        h.summa_bez_qqs = summa_bez_qqs
        h.qqs_stavka    = qqs_stavka
        h.qqs_summa     = qqs_summa
        h.jami_summa    = jami_summa
        h.qqs_bor       = qqs_bor
        h.dt_hisob      = dt_hv
        h.kt_hisob      = kt_hv
        h.izoh          = request.form.get('izoh')
        db.session.commit()
        flash('✅ Hujjat yangilandi!', 'success')
        return redirect(url_for('kirim_list'))

    return render_template('kirim_form.html',
                           h=h,
                           korxonalar=korxonalar,
                           kontragentlar=kontragentlar,
                           shartnomalar=shartnomalar,
                           title='Hujjatni tahrirlash',
                           today=date.today().isoformat())

@app.route('/kirim/<int:hid>/ochirish')
@login_required
def kirim_ochirish(hid):
    h = KirimHujjat.query.get_or_404(hid)
    db.session.delete(h)
    db.session.commit()
    flash('🗑️ Hujjat o\'chirildi', 'warning')
    return redirect(url_for('kirim_list'))

# ─────────────────────────────────────────
# BANK OPERATSIYALARI (C)
# ─────────────────────────────────────────
# Provodka logikasi:
# chiqim — material uchun: Дт 6010 / Кт 5110
# chiqim — subpudrat uchun: Дт 6010 / Кт 5110
# chiqim — soliq: Дт 6410 / Кт 5110
# chiqim — ish haqi: Дт 6710 / Кт 5110
# kirim  — buyurtmachidan avans: Дт 5110 / Кт 6210

BANK_HISOB = {
    'material_uchun':   ('6010', '5110'),
    'subpudrat_uchun':  ('6010', '5110'),
    'soliq':            ('6410', '5110'),
    'ish_haqi':         ('6710', '5110'),
    'avans_kirim':      ('5110', '6210'),
    'shartnoma_tolovi': ('5110', '4010'),
    'boshqa_chiqim':    ('9430', '5110'),
    'boshqa_kirim':     ('5110', '9390'),
}

@app.route('/bank')
@login_required
def bank_list():
    korxona_id = request.args.get('korxona_id', '')
    turi       = request.args.get('turi', '')
    q          = request.args.get('q', '')

    query = BankOperatsiya.query
    if korxona_id:
        query = query.filter_by(korxona_id=int(korxona_id))
    if turi:
        query = query.filter_by(turi=turi)
    if q:
        query = query.filter(
            (BankOperatsiya.raqam.ilike(f'%{q}%')) |
            (BankOperatsiya.izoh.ilike(f'%{q}%'))
        )

    operatsiyalar = query.order_by(BankOperatsiya.sana.desc()).all()
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    jami_kirim  = sum(o.summa for o in operatsiyalar if o.turi == 'kirim')
    jami_chiqim = sum(o.summa for o in operatsiyalar if o.turi == 'chiqim')
    saldo       = jami_kirim - jami_chiqim

    return render_template('bank_list.html',
                           operatsiyalar=operatsiyalar,
                           korxonalar=korxonalar,
                           jami_kirim=jami_kirim,
                           jami_chiqim=jami_chiqim,
                           saldo=saldo,
                           korxona_id=korxona_id, turi=turi, q=q)

@app.route('/bank/yangi', methods=['GET', 'POST'])
@login_required
def bank_yangi():
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    kontragentlar = Kontragent.query.filter_by(faol=True).order_by(Kontragent.nomi).all()
    shartnomalar  = Shartnoma.query.filter_by(holat='faol').order_by(Shartnoma.raqam).all()

    if request.method == 'POST':
        maqsad        = request.form.get('maqsad', 'material_uchun')
        turi          = 'kirim' if maqsad in ('avans_kirim', 'shartnoma_tolovi', 'boshqa_kirim') else 'chiqim'
        dt_h, kt_h    = BANK_HISOB.get(maqsad, ('9430', '5110'))
        kontragent_id = request.form.get('kontragent_id') or None
        shartnoma_id  = request.form.get('shartnoma_id') or None

        o = BankOperatsiya(
            raqam         = request.form.get('raqam', ''),
            sana          = datetime.strptime(request.form['sana'], '%Y-%m-%d').date(),
            korxona_id    = int(request.form['korxona_id']),
            kontragent_id = int(kontragent_id) if kontragent_id else None,
            shartnoma_id  = int(shartnoma_id)  if shartnoma_id  else None,
            turi          = turi,
            maqsad        = maqsad,
            summa         = float(request.form.get('summa', 0) or 0),
            dt_hisob      = dt_h,
            kt_hisob      = kt_h,
            izoh          = request.form.get('izoh'),
        )
        db.session.add(o)
        db.session.commit()
        flash('✅ Bank operatsiyasi qo\'shildi!', 'success')
        return redirect(url_for('bank_list'))

    return render_template('bank_form.html',
                           o=None,
                           korxonalar=korxonalar,
                           kontragentlar=kontragentlar,
                           shartnomalar=shartnomalar,
                           title='Yangi bank operatsiyasi',
                           today=date.today().isoformat())

@app.route('/bank/<int:oid>/tahrir', methods=['GET', 'POST'])
@login_required
def bank_tahrir(oid):
    o             = BankOperatsiya.query.get_or_404(oid)
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    kontragentlar = Kontragent.query.filter_by(faol=True).order_by(Kontragent.nomi).all()
    shartnomalar  = Shartnoma.query.filter_by(holat='faol').order_by(Shartnoma.raqam).all()

    if request.method == 'POST':
        maqsad        = request.form.get('maqsad', 'material_uchun')
        turi          = 'kirim' if maqsad in ('avans_kirim', 'shartnoma_tolovi', 'boshqa_kirim') else 'chiqim'
        dt_hv, kt_hv  = BANK_HISOB.get(maqsad, ('9430', '5110'))
        kontragent_id = request.form.get('kontragent_id') or None
        shartnoma_id  = request.form.get('shartnoma_id') or None

        o.raqam         = request.form.get('raqam', '')
        o.sana          = datetime.strptime(request.form['sana'], '%Y-%m-%d').date()
        o.korxona_id    = int(request.form['korxona_id'])
        o.kontragent_id = int(kontragent_id) if kontragent_id else None
        o.shartnoma_id  = int(shartnoma_id)  if shartnoma_id  else None
        o.turi          = turi
        o.maqsad        = maqsad
        o.summa         = float(request.form.get('summa', 0) or 0)
        o.dt_hisob      = dt_hv
        o.kt_hisob      = kt_hv
        o.izoh          = request.form.get('izoh')
        db.session.commit()
        flash('✅ Operatsiya yangilandi!', 'success')
        return redirect(url_for('bank_list'))

    return render_template('bank_form.html',
                           o=o,
                           korxonalar=korxonalar,
                           kontragentlar=kontragentlar,
                           shartnomalar=shartnomalar,
                           title='Operatsiyani tahrirlash',
                           today=date.today().isoformat())

@app.route('/bank/<int:oid>/ochirish')
@login_required
def bank_ochirish(oid):
    o = BankOperatsiya.query.get_or_404(oid)
    db.session.delete(o)
    db.session.commit()
    flash('🗑️ Operatsiya o\'chirildi', 'warning')
    return redirect(url_for('bank_list'))

# ─────────────────────────────────────────
# XODIMLAR
# ─────────────────────────────────────────
@app.route('/xodimlar')
@login_required
def xodimlar_list():
    korxona_id = request.args.get('korxona_id', '')
    query = Xodim.query.filter_by(faol=True)
    if korxona_id:
        query = query.filter_by(korxona_id=int(korxona_id))
    xodimlar   = query.order_by(Xodim.fio).all()
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    return render_template('xodimlar.html', xodimlar=xodimlar,
                           korxonalar=korxonalar, korxona_id=korxona_id)

@app.route('/xodim/yangi', methods=['GET', 'POST'])
@login_required
def xodim_yangi():
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    if request.method == 'POST':
        x = Xodim(
            korxona_id  = int(request.form['korxona_id']),
            fio         = request.form['fio'],
            lavozim     = request.form.get('lavozim'),
            pasport     = request.form.get('pasport'),
            jshshir     = request.form.get('jshshir'),
            hisob_raqam = request.form.get('hisob_raqam'),
            bank_nomi   = request.form.get('bank_nomi'),
            ish_haqqi   = float(request.form.get('ish_haqqi', 0) or 0),
        )
        db.session.add(x)
        db.session.commit()
        flash(f'✅ {x.fio} qo\'shildi!', 'success')
        return redirect(url_for('xodimlar_list'))
    return render_template('xodim_form.html', x=None,
                           korxonalar=korxonalar, title='Yangi xodim')

@app.route('/xodim/<int:xid>/tahrir', methods=['GET', 'POST'])
@login_required
def xodim_tahrir(xid):
    x          = Xodim.query.get_or_404(xid)
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    if request.method == 'POST':
        x.korxona_id  = int(request.form['korxona_id'])
        x.fio         = request.form['fio']
        x.lavozim     = request.form.get('lavozim')
        x.pasport     = request.form.get('pasport')
        x.jshshir     = request.form.get('jshshir')
        x.hisob_raqam = request.form.get('hisob_raqam')
        x.bank_nomi   = request.form.get('bank_nomi')
        x.ish_haqqi   = float(request.form.get('ish_haqqi', 0) or 0)
        db.session.commit()
        flash(f'✅ {x.fio} yangilandi!', 'success')
        return redirect(url_for('xodimlar_list'))
    return render_template('xodim_form.html', x=x,
                           korxonalar=korxonalar, title='Tahrirlash')

@app.route('/xodim/<int:xid>/ochirish')
@login_required
def xodim_ochirish(xid):
    x = Xodim.query.get_or_404(xid)
    x.faol = False
    db.session.commit()
    flash(f'🗑️ {x.fio} o\'chirildi', 'warning')
    return redirect(url_for('xodimlar_list'))

# ─────────────────────────────────────────
# ISH HAQI (D)
# ─────────────────────────────────────────
# Provodka:
# Дт 2010 / Кт 6710  — ish haqi hisoblash
# Дт 6710 / Кт 6520  — JShDS ushlab qolish (12%)
# Дт 6710 / Кт 6530  — Ijtimoiy soliq (12%)
# Дт 6710 / Кт 5110  — perechisleniya (to'lash)

JSHDS_STAVKA       = 0.12   # 12%
IJTIMOIY_STAVKA    = 0.12   # 12%

@app.route('/ishhaqi')
@login_required
def ishhaqi_list():
    korxona_id = request.args.get('korxona_id', '')
    yil        = request.args.get('yil', str(date.today().year))
    oy         = request.args.get('oy', str(date.today().month))

    query = IshHaqqi.query.filter_by(yil=int(yil), oy=int(oy))
    if korxona_id:
        query = query.filter_by(korxona_id=int(korxona_id))

    vedomost   = query.order_by(IshHaqqi.yaratildi.desc()).all()
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    jami_hisoblangan  = sum(v.jami_hisoblangan   for v in vedomost)
    jami_jshds        = sum(v.jshds              for v in vedomost)
    jami_ijtimoiy     = sum(v.ijtimoiy_soliq      for v in vedomost)
    jami_qolga        = sum(v.qolga_beriladigan  for v in vedomost)

    return render_template('ishhaqi_list.html',
                           vedomost=vedomost,
                           korxonalar=korxonalar,
                           jami_hisoblangan=jami_hisoblangan,
                           jami_jshds=jami_jshds,
                           jami_ijtimoiy=jami_ijtimoiy,
                           jami_qolga=jami_qolga,
                           korxona_id=korxona_id,
                           yil=yil, oy=oy)

@app.route('/ishhaqi/yangi', methods=['GET', 'POST'])
@login_required
def ishhaqi_yangi():
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    xodimlar   = Xodim.query.filter_by(faol=True).order_by(Xodim.fio).all()

    if request.method == 'POST':
        maosh          = float(request.form.get('maosh', 0) or 0)
        qoshimcha      = float(request.form.get('qoshimcha', 0) or 0)
        jami_hisob     = maosh + qoshimcha
        jshds          = round(jami_hisob * JSHDS_STAVKA, 2)
        ijtimoiy       = round(jami_hisob * IJTIMOIY_STAVKA, 2)
        boshqa_ushlab  = float(request.form.get('boshqa_ushlab', 0) or 0)
        qolga          = round(jami_hisob - jshds - ijtimoiy - boshqa_ushlab, 2)

        ih = IshHaqqi(
            korxona_id        = int(request.form['korxona_id']),
            xodim_id          = int(request.form['xodim_id']),
            yil               = int(request.form['yil']),
            oy                = int(request.form['oy']),
            maosh             = maosh,
            qoshimcha         = qoshimcha,
            jami_hisoblangan  = jami_hisob,
            jshds             = jshds,
            ijtimoiy_soliq    = ijtimoiy,
            boshqa_ushlab     = boshqa_ushlab,
            qolga_beriladigan = qolga,
            tolov_turi        = request.form.get('tolov_turi', 'perechisleniya'),
            holat             = 'hisoblangan',
            izoh              = request.form.get('izoh'),
        )
        db.session.add(ih)
        db.session.commit()
        flash(f'✅ Ish haqi hisoblandi!', 'success')
        return redirect(url_for('ishhaqi_list'))

    return render_template('ishhaqi_form.html',
                           ih=None,
                           korxonalar=korxonalar,
                           xodimlar=xodimlar,
                           title='Ish haqi hisoblash',
                           today=date.today(),
                           jshds_stavka=int(JSHDS_STAVKA*100),
                           ijtimoiy_stavka=int(IJTIMOIY_STAVKA*100))

@app.route('/ishhaqi/<int:ihid>/tolash')
@login_required
def ishhaqi_tolash(ihid):
    ih = IshHaqqi.query.get_or_404(ihid)
    ih.holat = 'tolangan'
    db.session.commit()
    flash(f'✅ Ish haqi to\'landi deb belgilandi', 'success')
    return redirect(url_for('ishhaqi_list'))

@app.route('/ishhaqi/<int:ihid>/ochirish')
@login_required
def ishhaqi_ochirish(ihid):
    ih = IshHaqqi.query.get_or_404(ihid)
    db.session.delete(ih)
    db.session.commit()
    flash('🗑️ O\'chirildi', 'warning')
    return redirect(url_for('ishhaqi_list'))

# API — xodim maoshi (AJAX uchun)
@app.route('/api/xodim/<int:xid>/maosh')
@login_required
def api_xodim_maosh(xid):
    from flask import jsonify
    x = Xodim.query.get_or_404(xid)
    return jsonify({'maosh': x.ish_haqqi, 'fio': x.fio})

# ─────────────────────────────────────────
# ISHGA TUSHURISH
# ─────────────────────────────────────────
if __name__ == '__main__':
    create_tables()
    app.run(debug=True, port=5000)
