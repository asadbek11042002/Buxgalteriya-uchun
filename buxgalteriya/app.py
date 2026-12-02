from flask import Flask, render_template, redirect, url_for, request, flash, session, Response
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from database import db, User, Korxona, Buyurtmachi, Shartnoma, Kontragent, KirimHujjat, BankOperatsiya, Xodim, IshHaqqi, EHF, KassaOperatsiya, Avans
from onec_export import bank_xml_yasash, ehf_chiqim_xml, ehf_kirim_xml, kirim_xml
from datetime import date, datetime
import os, io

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
    jami_ehf        = EHF.query.filter_by(turi='chiqim').count()
    jami_avans      = Avans.query.filter_by(holat='ochiq').count()
    oxirgi_shartnomalar = Shartnoma.query.order_by(Shartnoma.yaratildi.desc()).limit(5).all()
    oxirgi_kirim    = KirimHujjat.query.order_by(KirimHujjat.yaratildi.desc()).limit(5).all()
    korxonalar      = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    return render_template('dashboard.html',
                           jami_korxona=jami_korxona,
                           jami_shartnoma=jami_shartnoma,
                           jami_kirim=jami_kirim,
                           jami_bank=jami_bank,
                           jami_ehf=jami_ehf,
                           jami_avans=jami_avans,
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
# kirim  — buyurtmachidan avans: Дт 5110 / Кт 6310

BANK_HISOB = {
    'material_uchun':   ('6010', '5110'),
    'subpudrat_uchun':  ('6010', '5110'),
    'soliq':            ('6410', '5110'),
    'ish_haqi':         ('6710', '5110'),
    'avans_kirim':      ('5110', '6310'),
    'shartnoma_tolovi': ('5110', '9030'),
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
# EHF (Электрон ҳисоб-фактура)
# ─────────────────────────────────────────
# Chiqim EHF (biz yozamiz):  Дт 9030 / Кт 9030  — daromad (выручка)
# Tannarx:                   Дт 9130 / Кт 2010   — tannarx chiqarish
# QQS chiqim EHF:            Дт 9030 / Кт 6410
# Kirim EHF  (bizga keladi): Дт 2010 / Кт 6010  — xarajat
# QQS kirim EHF:             Дт 4410 / Кт 6010

@app.route('/ehf')
@login_required
def ehf_list():
    korxona_id = request.args.get('korxona_id', '')
    turi       = request.args.get('turi', '')
    holat      = request.args.get('holat', '')
    q          = request.args.get('q', '')

    query = EHF.query
    if korxona_id:
        query = query.filter_by(korxona_id=int(korxona_id))
    if turi:
        query = query.filter_by(turi=turi)
    if holat:
        query = query.filter_by(holat=holat)
    if q:
        query = query.filter(
            (EHF.raqam.ilike(f'%{q}%')) |
            (EHF.xizmat_nomi.ilike(f'%{q}%'))
        )

    ehflar     = query.order_by(EHF.sana.desc()).all()
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    jami       = sum(e.jami_summa    for e in ehflar)
    jami_qqs   = sum(e.qqs_summa     for e in ehflar)
    jami_bqqs  = sum(e.summa_bez_qqs for e in ehflar)

    return render_template('ehf_list.html',
                           ehflar=ehflar, korxonalar=korxonalar,
                           jami=jami, jami_qqs=jami_qqs, jami_bqqs=jami_bqqs,
                           korxona_id=korxona_id, turi=turi, holat=holat, q=q)

@app.route('/ehf/yangi', methods=['GET', 'POST'])
@login_required
def ehf_yangi():
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    buyurtmachilar= Buyurtmachi.query.filter_by(faol=True).order_by(Buyurtmachi.nomi).all()
    shartnomalar  = Shartnoma.query.filter_by(holat='faol').order_by(Shartnoma.raqam).all()

    if request.method == 'POST':
        qqs_bor       = request.form.get('qqs_bor') == 'on'
        miqdor        = float(request.form.get('miqdor', 1) or 1)
        narx          = float(request.form.get('narx', 0) or 0)
        summa_bez_qqs = round(miqdor * narx, 2)
        qqs_stavka    = float(request.form.get('qqs_stavka', 12) or 12)
        qqs_summa     = round(summa_bez_qqs * qqs_stavka / 100, 2) if qqs_bor else 0
        jami_summa    = round(summa_bez_qqs + qqs_summa, 2)

        e = EHF(
            raqam          = request.form['raqam'],
            sana           = datetime.strptime(request.form['sana'], '%Y-%m-%d').date(),
            korxona_id     = int(request.form['korxona_id']),
            buyurtmachi_id = int(request.form['buyurtmachi_id']) if request.form.get('buyurtmachi_id') else None,
            shartnoma_id   = int(request.form['shartnoma_id']) if request.form.get('shartnoma_id') else None,
            turi           = request.form.get('turi', 'chiqim'),
            xizmat_nomi    = request.form.get('xizmat_nomi'),
            birlik         = request.form.get('birlik', 'dona'),
            miqdor         = miqdor,
            narx           = narx,
            summa_bez_qqs  = summa_bez_qqs,
            qqs_stavka     = qqs_stavka,
            qqs_summa      = qqs_summa,
            jami_summa     = jami_summa,
            qqs_bor        = qqs_bor,
            holat          = 'yuborildi' if request.form.get('turi','chiqim') == 'chiqim' else 'keldi',
            izoh           = request.form.get('izoh'),
        )
        db.session.add(e)
        db.session.commit()
        flash(f'✅ EHF №{e.raqam} qo\'shildi!', 'success')
        return redirect(url_for('ehf_list'))

    return render_template('ehf_form.html',
                           e=None, korxonalar=korxonalar,
                           buyurtmachilar=buyurtmachilar,
                           shartnomalar=shartnomalar,
                           title='Yangi EHF',
                           today=date.today().isoformat())

@app.route('/ehf/<int:eid>/tahrir', methods=['GET', 'POST'])
@login_required
def ehf_tahrir(eid):
    e             = EHF.query.get_or_404(eid)
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    buyurtmachilar= Buyurtmachi.query.filter_by(faol=True).order_by(Buyurtmachi.nomi).all()
    shartnomalar  = Shartnoma.query.filter_by(holat='faol').order_by(Shartnoma.raqam).all()

    if request.method == 'POST':
        qqs_bor       = request.form.get('qqs_bor') == 'on'
        miqdor        = float(request.form.get('miqdor', 1) or 1)
        narx          = float(request.form.get('narx', 0) or 0)
        summa_bez_qqs = round(miqdor * narx, 2)
        qqs_stavka    = float(request.form.get('qqs_stavka', 12) or 12)
        qqs_summa     = round(summa_bez_qqs * qqs_stavka / 100, 2) if qqs_bor else 0

        e.raqam          = request.form['raqam']
        e.sana           = datetime.strptime(request.form['sana'], '%Y-%m-%d').date()
        e.korxona_id     = int(request.form['korxona_id'])
        e.buyurtmachi_id = int(request.form['buyurtmachi_id']) if request.form.get('buyurtmachi_id') else None
        e.shartnoma_id   = int(request.form['shartnoma_id']) if request.form.get('shartnoma_id') else None
        e.turi           = request.form.get('turi', 'chiqim')
        e.xizmat_nomi    = request.form.get('xizmat_nomi')
        e.birlik         = request.form.get('birlik', 'dona')
        e.miqdor         = miqdor
        e.narx           = narx
        e.summa_bez_qqs  = summa_bez_qqs
        e.qqs_stavka     = qqs_stavka
        e.qqs_summa      = qqs_summa
        e.jami_summa     = round(summa_bez_qqs + qqs_summa, 2)
        e.qqs_bor        = qqs_bor
        e.holat          = request.form.get('holat', e.holat)
        e.izoh           = request.form.get('izoh')
        db.session.commit()
        flash('✅ EHF yangilandi!', 'success')
        return redirect(url_for('ehf_list'))

    return render_template('ehf_form.html',
                           e=e, korxonalar=korxonalar,
                           buyurtmachilar=buyurtmachilar,
                           shartnomalar=shartnomalar,
                           title='EHF tahrirlash',
                           today=date.today().isoformat())

@app.route('/ehf/<int:eid>/holat/<holat>')
@login_required
def ehf_holat(eid, holat):
    e = EHF.query.get_or_404(eid)
    if holat in ['yuborildi', 'qabul_qilindi', 'rad_etildi', 'keldi']:
        e.holat = holat
        db.session.commit()
        flash('✅ EHF holati yangilandi', 'success')
    return redirect(url_for('ehf_list'))

@app.route('/ehf/<int:eid>/ochirish')
@login_required
def ehf_ochirish(eid):
    e = EHF.query.get_or_404(eid)
    db.session.delete(e)
    db.session.commit()
    flash('🗑️ EHF o\'chirildi', 'warning')
    return redirect(url_for('ehf_list'))

# ─────────────────────────────────────────
# KASSA OPERATSIYALARI
# ─────────────────────────────────────────
# PKO (kirim): Дт 5010 / Кт ...
#   buyurtmachidan naqd: Дт 5010 / Кт 6310
#   boshqa kirim:        Дт 5010 / Кт 9390
# RKO (chiqim): Дт ... / Кт 5010
#   ish haqi naqd:       Дт 6710 / Кт 5010
#   material uchun:      Дт 6010 / Кт 5010
#   xodimga avans:       Дт 4220 / Кт 5010
#   soliq:               Дт 6410 / Кт 5010
#   boshqa xarajat:      Дт 9430 / Кт 5010

KASSA_HISOB = {
    # kirim (PKO)
    'buyurtmachidan':   ('5010', '6310'),
    'boshqa_kirim':     ('5010', '9390'),
    # chiqim (RKO)
    'ish_haqi':         ('6710', '5010'),
    'material_uchun':   ('6010', '5010'),
    'xizmat_uchun':     ('6010', '5010'),
    'avans_xodim':      ('4220', '5010'),
    'soliq':            ('6410', '5010'),
    'boshqa_chiqim':    ('9430', '5010'),
}

KASSA_KIRIM_MAQSADLAR = ['buyurtmachidan', 'boshqa_kirim']

@app.route('/kassa')
@login_required
def kassa_list():
    korxona_id = request.args.get('korxona_id', '')
    turi       = request.args.get('turi', '')
    q          = request.args.get('q', '')

    query = KassaOperatsiya.query
    if korxona_id:
        query = query.filter_by(korxona_id=int(korxona_id))
    if turi:
        query = query.filter_by(turi=turi)
    if q:
        query = query.filter(
            (KassaOperatsiya.raqam.ilike(f'%{q}%')) |
            (KassaOperatsiya.izoh.ilike(f'%{q}%'))
        )

    operatsiyalar = query.order_by(KassaOperatsiya.sana.desc()).all()
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    jami_kirim  = sum(o.summa for o in operatsiyalar if o.turi == 'kirim')
    jami_chiqim = sum(o.summa for o in operatsiyalar if o.turi == 'chiqim')
    saldo       = jami_kirim - jami_chiqim

    return render_template('kassa_list.html',
                           operatsiyalar=operatsiyalar,
                           korxonalar=korxonalar,
                           jami_kirim=jami_kirim,
                           jami_chiqim=jami_chiqim,
                           saldo=saldo,
                           korxona_id=korxona_id, turi=turi, q=q)

@app.route('/kassa/yangi', methods=['GET', 'POST'])
@login_required
def kassa_yangi():
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    xodimlar      = Xodim.query.filter_by(faol=True).order_by(Xodim.fio).all()
    kontragentlar = Kontragent.query.filter_by(faol=True).order_by(Kontragent.nomi).all()

    if request.method == 'POST':
        maqsad        = request.form.get('maqsad', 'boshqa_chiqim')
        turi          = 'kirim' if maqsad in KASSA_KIRIM_MAQSADLAR else 'chiqim'
        dt_h, kt_h    = KASSA_HISOB.get(maqsad, ('9430', '5010'))
        xodim_id      = request.form.get('xodim_id') or None
        kontragent_id = request.form.get('kontragent_id') or None

        k = KassaOperatsiya(
            raqam         = request.form.get('raqam', ''),
            sana          = datetime.strptime(request.form['sana'], '%Y-%m-%d').date(),
            korxona_id    = int(request.form['korxona_id']),
            xodim_id      = int(xodim_id)      if xodim_id      else None,
            kontragent_id = int(kontragent_id) if kontragent_id else None,
            turi          = turi,
            maqsad        = maqsad,
            summa         = float(request.form.get('summa', 0) or 0),
            dt_hisob      = dt_h,
            kt_hisob      = kt_h,
            izoh          = request.form.get('izoh'),
        )
        db.session.add(k)
        db.session.commit()
        flash('✅ Kassa operatsiyasi qo\'shildi!', 'success')
        return redirect(url_for('kassa_list'))

    return render_template('kassa_form.html',
                           op=None, korxonalar=korxonalar,
                           xodimlar=xodimlar,
                           kontragentlar=kontragentlar,
                           title='Yangi kassa operatsiyasi',
                           today=date.today().isoformat())

@app.route('/kassa/<int:kid>/tahrir', methods=['GET', 'POST'])
@login_required
def kassa_tahrir(kid):
    op            = KassaOperatsiya.query.get_or_404(kid)
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    xodimlar      = Xodim.query.filter_by(faol=True).order_by(Xodim.fio).all()
    kontragentlar = Kontragent.query.filter_by(faol=True).order_by(Kontragent.nomi).all()

    if request.method == 'POST':
        maqsad        = request.form.get('maqsad', 'boshqa_chiqim')
        turi          = 'kirim' if maqsad in KASSA_KIRIM_MAQSADLAR else 'chiqim'
        dt_hv, kt_hv  = KASSA_HISOB.get(maqsad, ('9430', '5010'))
        xodim_id      = request.form.get('xodim_id') or None
        kontragent_id = request.form.get('kontragent_id') or None

        op.raqam         = request.form.get('raqam', '')
        op.sana          = datetime.strptime(request.form['sana'], '%Y-%m-%d').date()
        op.korxona_id    = int(request.form['korxona_id'])
        op.xodim_id      = int(xodim_id)      if xodim_id      else None
        op.kontragent_id = int(kontragent_id) if kontragent_id else None
        op.turi          = turi
        op.maqsad        = maqsad
        op.summa         = float(request.form.get('summa', 0) or 0)
        op.dt_hisob      = dt_hv
        op.kt_hisob      = kt_hv
        op.izoh          = request.form.get('izoh')
        db.session.commit()
        flash('✅ Operatsiya yangilandi!', 'success')
        return redirect(url_for('kassa_list'))

    return render_template('kassa_form.html',
                           op=op, korxonalar=korxonalar,
                           xodimlar=xodimlar,
                           kontragentlar=kontragentlar,
                           title='Operatsiyani tahrirlash',
                           today=date.today().isoformat())

@app.route('/kassa/<int:kid>/ochirish')
@login_required
def kassa_ochirish(kid):
    op = KassaOperatsiya.query.get_or_404(kid)
    db.session.delete(op)
    db.session.commit()
    flash('🗑️ O\'chirildi', 'warning')
    return redirect(url_for('kassa_list'))

# ─────────────────────────────────────────
# AVANS
# ─────────────────────────────────────────
# buyurtmachidan avans:    Дт 5110 / Кт 6310
# avans QQS (12%):         Дт 6310 / Кт 6410
# xodimga avans (bank):    Дт 4220 / Кт 5110
# xodimga avans (kassa):   Дт 4220 / Кт 5010
# avans hisobdan chiqarish:Дт 6310 / Кт 9030

AVANS_HISOB = {
    'buyurtmachidan': ('5110', '6310'),
    'xodimga_bank':   ('4220', '5110'),
    'xodimga_kassa':  ('4220', '5010'),
    'hisobdan_chiqarish': ('6310', '9030'),
}

@app.route('/avans')
@login_required
def avans_list():
    korxona_id = request.args.get('korxona_id', '')
    holat      = request.args.get('holat', '')
    turi       = request.args.get('turi', '')

    query = Avans.query
    if korxona_id:
        query = query.filter_by(korxona_id=int(korxona_id))
    if holat:
        query = query.filter_by(holat=holat)
    if turi:
        query = query.filter_by(turi=turi)

    avanslar   = query.order_by(Avans.sana.desc()).all()
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    jami_ochiq  = sum(a.summa for a in avanslar if a.holat == 'ochiq')
    jami_yopiq  = sum(a.summa for a in avanslar if a.holat == 'yopilgan')
    jami_qqs    = sum(a.qqs_summa for a in avanslar if a.holat == 'ochiq')

    return render_template('avans_list.html',
                           avanslar=avanslar,
                           korxonalar=korxonalar,
                           jami_ochiq=jami_ochiq,
                           jami_yopiq=jami_yopiq,
                           jami_qqs=jami_qqs,
                           korxona_id=korxona_id, holat=holat, turi=turi)

@app.route('/avans/yangi', methods=['GET', 'POST'])
@login_required
def avans_yangi():
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    buyurtmachilar= Buyurtmachi.query.filter_by(faol=True).order_by(Buyurtmachi.nomi).all()
    shartnomalar  = Shartnoma.query.filter_by(holat='faol').order_by(Shartnoma.raqam).all()
    xodimlar      = Xodim.query.filter_by(faol=True).order_by(Xodim.fio).all()

    if request.method == 'POST':
        turi        = request.form.get('turi', 'buyurtmachidan')
        tolov_usuli = request.form.get('tolov_usuli', 'bank')
        summa       = float(request.form.get('summa', 0) or 0)
        qqs_bor     = request.form.get('qqs_bor') == 'on'
        qqs_stavka  = float(request.form.get('qqs_stavka', 12) or 12)
        qqs_summa   = round(summa * qqs_stavka / 100 / (1 + qqs_stavka / 100), 2) if qqs_bor else 0

        # Hisob raqamlari
        if turi == 'buyurtmachidan':
            dt_h, kt_h = '5110', '6310'
        elif turi == 'xodimga':
            dt_h = '4220'
            kt_h = '5110' if tolov_usuli == 'bank' else '5010'
        else:
            dt_h, kt_h = '6310', '9030'

        a = Avans(
            sana           = datetime.strptime(request.form['sana'], '%Y-%m-%d').date(),
            korxona_id     = int(request.form['korxona_id']),
            shartnoma_id   = int(request.form['shartnoma_id']) if request.form.get('shartnoma_id') else None,
            buyurtmachi_id = int(request.form['buyurtmachi_id']) if request.form.get('buyurtmachi_id') else None,
            xodim_id       = int(request.form['xodim_id']) if request.form.get('xodim_id') else None,
            turi           = turi,
            tolov_usuli    = tolov_usuli,
            summa          = summa,
            qqs_bor        = qqs_bor,
            qqs_stavka     = qqs_stavka,
            qqs_summa      = qqs_summa,
            dt_hisob       = dt_h,
            kt_hisob       = kt_h,
            holat          = 'ochiq',
            izoh           = request.form.get('izoh'),
        )
        db.session.add(a)
        db.session.commit()
        flash('✅ Avans qo\'shildi!', 'success')
        return redirect(url_for('avans_list'))

    return render_template('avans_form.html',
                           a=None, korxonalar=korxonalar,
                           buyurtmachilar=buyurtmachilar,
                           shartnomalar=shartnomalar,
                           xodimlar=xodimlar,
                           title='Yangi avans',
                           today=date.today().isoformat())

@app.route('/avans/<int:aid>/tahrir', methods=['GET', 'POST'])
@login_required
def avans_tahrir(aid):
    a             = Avans.query.get_or_404(aid)
    korxonalar    = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    buyurtmachilar= Buyurtmachi.query.filter_by(faol=True).order_by(Buyurtmachi.nomi).all()
    shartnomalar  = Shartnoma.query.filter_by(holat='faol').order_by(Shartnoma.raqam).all()
    xodimlar      = Xodim.query.filter_by(faol=True).order_by(Xodim.fio).all()

    if request.method == 'POST':
        turi        = request.form.get('turi', 'buyurtmachidan')
        tolov_usuli = request.form.get('tolov_usuli', 'bank')
        summa       = float(request.form.get('summa', 0) or 0)
        qqs_bor     = request.form.get('qqs_bor') == 'on'
        qqs_stavka  = float(request.form.get('qqs_stavka', 12) or 12)
        qqs_summa   = round(summa * qqs_stavka / 100 / (1 + qqs_stavka / 100), 2) if qqs_bor else 0

        if turi == 'buyurtmachidan':
            dt_hv, kt_hv = '5110', '6310'
        elif turi == 'xodimga':
            dt_hv = '4220'
            kt_hv = '5110' if tolov_usuli == 'bank' else '5010'
        else:
            dt_hv, kt_hv = '6310', '9030'

        a.sana           = datetime.strptime(request.form['sana'], '%Y-%m-%d').date()
        a.korxona_id     = int(request.form['korxona_id'])
        a.shartnoma_id   = int(request.form['shartnoma_id']) if request.form.get('shartnoma_id') else None
        a.buyurtmachi_id = int(request.form['buyurtmachi_id']) if request.form.get('buyurtmachi_id') else None
        a.xodim_id       = int(request.form['xodim_id']) if request.form.get('xodim_id') else None
        a.turi           = turi
        a.tolov_usuli    = tolov_usuli
        a.summa          = summa
        a.qqs_bor        = qqs_bor
        a.qqs_stavka     = qqs_stavka
        a.qqs_summa      = qqs_summa
        a.dt_hisob       = dt_hv
        a.kt_hisob       = kt_hv
        a.holat          = request.form.get('holat', a.holat)
        a.izoh           = request.form.get('izoh')
        db.session.commit()
        flash('✅ Avans yangilandi!', 'success')
        return redirect(url_for('avans_list'))

    return render_template('avans_form.html',
                           a=a, korxonalar=korxonalar,
                           buyurtmachilar=buyurtmachilar,
                           shartnomalar=shartnomalar,
                           xodimlar=xodimlar,
                           title='Avans tahrirlash',
                           today=date.today().isoformat())

@app.route('/avans/<int:aid>/yopish')
@login_required
def avans_yopish(aid):
    a = Avans.query.get_or_404(aid)
    a.holat = 'yopilgan'
    db.session.commit()
    flash('✅ Avans yopildi (hisobdan chiqarildi)', 'success')
    return redirect(url_for('avans_list'))

@app.route('/avans/<int:aid>/ochirish')
@login_required
def avans_ochirish(aid):
    a = Avans.query.get_or_404(aid)
    db.session.delete(a)
    db.session.commit()
    flash('🗑️ O\'chirildi', 'warning')
    return redirect(url_for('avans_list'))

# ─────────────────────────────────────────
# E — QQS HISOBI
# ─────────────────────────────────────────
# QQS kirim:  Дт 4410 / Кт 6010  (xarid QQSi)
# QQS chiqim: Дт 6410 / Кт 6010  (avans QQSi yoki hisoblangan QQS)
# QQS to'lash: Дт 6410 / Кт 5110

@app.route('/qqs')
@login_required
def qqs_hisobi():
    korxona_id = request.args.get('korxona_id', '')
    yil        = int(request.args.get('yil',  date.today().year))
    chorak     = int(request.args.get('chorak', (date.today().month - 1) // 3 + 1))

    # Chorak oylari
    oy_boshi = (chorak - 1) * 3 + 1
    oy_oxiri = chorak * 3
    sana_dan = date(yil, oy_boshi, 1)
    import calendar
    sana_gacha = date(yil, oy_oxiri, calendar.monthrange(yil, oy_oxiri)[1])

    # Kirim QQS (xaridlar bo'yicha — Дт 4410)
    kirim_q = KirimHujjat.query
    if korxona_id:
        kirim_q = kirim_q.filter_by(korxona_id=int(korxona_id))
    kirim_q = kirim_q.filter(
        KirimHujjat.sana >= sana_dan,
        KirimHujjat.sana <= sana_gacha,
        KirimHujjat.qqs_bor == True
    )
    kirim_hujjatlar = kirim_q.order_by(KirimHujjat.sana).all()
    qqs_kirim = sum(h.qqs_summa for h in kirim_hujjatlar)

    # Chiqim QQS (savdo — shartnomalar bo'yicha)
    shart_q = Shartnoma.query
    if korxona_id:
        shart_q = shart_q.filter_by(korxona_id=int(korxona_id))
    shart_q = shart_q.filter(
        Shartnoma.sana >= sana_dan,
        Shartnoma.sana <= sana_gacha,
        Shartnoma.qqs_bor == True
    )
    shartnomalar_qqs = shart_q.order_by(Shartnoma.sana).all()
    qqs_chiqim = sum(s.qqs_summa for s in shartnomalar_qqs)

    # Hisob-kitob
    qqs_tolash = max(0, qqs_chiqim - qqs_kirim)   # to'lash kerak
    qqs_ortiqcha = max(0, qqs_kirim - qqs_chiqim) # ortiqcha (keyingi davrga)

    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    return render_template('qqs.html',
        korxonalar=korxonalar,
        korxona_id=korxona_id,
        yil=yil, chorak=chorak,
        sana_dan=sana_dan, sana_gacha=sana_gacha,
        kirim_hujjatlar=kirim_hujjatlar,
        shartnomalar_qqs=shartnomalar_qqs,
        qqs_kirim=qqs_kirim,
        qqs_chiqim=qqs_chiqim,
        qqs_tolash=qqs_tolash,
        qqs_ortiqcha=qqs_ortiqcha,
    )

# ─────────────────────────────────────────
# F — HISOBOTLAR
# ─────────────────────────────────────────

@app.route('/hisobotlar')
@login_required
def hisobotlar():
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    return render_template('hisobotlar.html', korxonalar=korxonalar)

@app.route('/hisobot/tannarx')
@login_required
def hisobot_tannarx():
    korxona_id = request.args.get('korxona_id', '')
    yil        = int(request.args.get('yil',  date.today().year))
    oy         = int(request.args.get('oy',   date.today().month))

    import calendar
    sana_dan   = date(yil, oy, 1)
    sana_gacha = date(yil, oy, calendar.monthrange(yil, oy)[1])

    def filter_korxona(q, model):
        if korxona_id:
            return q.filter_by(korxona_id=int(korxona_id))
        return q

    # Materiallar
    mat = filter_korxona(KirimHujjat.query.filter(
        KirimHujjat.turi == 'material',
        KirimHujjat.sana >= sana_dan,
        KirimHujjat.sana <= sana_gacha
    ), KirimHujjat).all()
    jami_material = sum(h.summa_bez_qqs for h in mat)

    # Xizmatlar
    xiz = filter_korxona(KirimHujjat.query.filter(
        KirimHujjat.turi == 'xizmat',
        KirimHujjat.sana >= sana_dan,
        KirimHujjat.sana <= sana_gacha
    ), KirimHujjat).all()
    jami_xizmat = sum(h.summa_bez_qqs for h in xiz)

    # Subpudrat
    sub = filter_korxona(KirimHujjat.query.filter(
        KirimHujjat.turi == 'subpudrat',
        KirimHujjat.sana >= sana_dan,
        KirimHujjat.sana <= sana_gacha
    ), KirimHujjat).all()
    jami_subpudrat = sum(h.summa_bez_qqs for h in sub)

    # Ish haqi
    ih_q = IshHaqqi.query.filter_by(yil=yil, oy=oy)
    if korxona_id:
        ih_q = ih_q.filter_by(korxona_id=int(korxona_id))
    ih_list = ih_q.all()
    jami_ishhaqi = sum(i.jami_hisoblangan for i in ih_list)
    jami_jshds   = sum(i.jshds for i in ih_list)
    jami_ijt     = sum(i.ijtimoiy_soliq for i in ih_list)

    # Bank chiqimlar (soliq, boshqa)
    bank_q = filter_korxona(BankOperatsiya.query.filter(
        BankOperatsiya.turi == 'chiqim',
        BankOperatsiya.sana >= sana_dan,
        BankOperatsiya.sana <= sana_gacha
    ), BankOperatsiya).all()
    jami_bank_chiqim = sum(o.summa for o in bank_q)

    # Jami tannarx (2010 xarajatlar)
    jami_2010 = jami_material + jami_xizmat + jami_subpudrat + jami_ishhaqi

    # Daromad (shartnomalar)
    shart_q = Shartnoma.query
    if korxona_id:
        shart_q = shart_q.filter_by(korxona_id=int(korxona_id))
    shart_q = shart_q.filter(
        Shartnoma.sana >= sana_dan,
        Shartnoma.sana <= sana_gacha
    )
    shartnomalar = shart_q.all()
    jami_daromad = sum(s.summa_bez_qqs for s in shartnomalar)
    foyda        = jami_daromad - jami_2010

    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    return render_template('hisobot_tannarx.html',
        korxonalar=korxonalar,
        korxona_id=korxona_id,
        yil=yil, oy=oy,
        sana_dan=sana_dan, sana_gacha=sana_gacha,
        jami_material=jami_material,
        jami_xizmat=jami_xizmat,
        jami_subpudrat=jami_subpudrat,
        jami_ishhaqi=jami_ishhaqi,
        jami_jshds=jami_jshds,
        jami_ijt=jami_ijt,
        jami_bank_chiqim=jami_bank_chiqim,
        jami_2010=jami_2010,
        jami_daromad=jami_daromad,
        foyda=foyda,
        shartnomalar=shartnomalar,
        mat=mat, xiz=xiz, sub=sub, ih_list=ih_list,
    )

@app.route('/hisobot/kontragent')
@login_required
def hisobot_kontragent():
    korxona_id = request.args.get('korxona_id', '')
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()

    kontragentlar = Kontragent.query.filter_by(faol=True).order_by(Kontragent.nomi).all()
    natija = []
    for k in kontragentlar:
        hujjatlar = KirimHujjat.query.filter_by(kontragent_id=k.id)
        if korxona_id:
            hujjatlar = hujjatlar.filter_by(korxona_id=int(korxona_id))
        hujjatlar = hujjatlar.all()

        bank_tolovlar = BankOperatsiya.query.filter_by(kontragent_id=k.id)
        if korxona_id:
            bank_tolovlar = bank_tolovlar.filter_by(korxona_id=int(korxona_id))
        bank_tolovlar = bank_tolovlar.filter_by(turi='chiqim').all()

        jami_qarz  = sum(h.jami_summa for h in hujjatlar)
        jami_tolandi = sum(o.summa for o in bank_tolovlar)
        qoldiq     = jami_qarz - jami_tolandi

        if jami_qarz > 0:
            natija.append({
                'kontragent': k,
                'jami_qarz': jami_qarz,
                'jami_tolandi': jami_tolandi,
                'qoldiq': qoldiq,
            })

    return render_template('hisobot_kontragent.html',
        korxonalar=korxonalar,
        korxona_id=korxona_id,
        natija=natija,
    )

# ─────────────────────────────────────────
# G — 1C EXPORT (Excel)
# ─────────────────────────────────────────

@app.route('/export')
@login_required
def export_bosh():
    korxonalar = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    return render_template('export.html', korxonalar=korxonalar)

@app.route('/export/kirim/excel')
@login_required
def export_kirim_excel():
    """Kirim hujjatlarini Excel formatda yuklab olish — 1C ga import uchun"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        flash('openpyxl o\'rnatilmagan', 'danger')
        return redirect(url_for('export_bosh'))

    korxona_id = request.args.get('korxona_id', '')
    yil        = int(request.args.get('yil',  date.today().year))
    oy         = int(request.args.get('oy',   date.today().month))

    import calendar
    sana_dan   = date(yil, oy, 1)
    sana_gacha = date(yil, oy, calendar.monthrange(yil, oy)[1])

    q = KirimHujjat.query.filter(
        KirimHujjat.sana >= sana_dan,
        KirimHujjat.sana <= sana_gacha
    )
    if korxona_id:
        q = q.filter_by(korxona_id=int(korxona_id))
    hujjatlar = q.order_by(KirimHujjat.sana).all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Kirim hujjatlari"

    # Sarlavha
    sarlavhalar = [
        '№', 'Sana', 'Hujjat raqami', 'Korxona', 'Kontragent',
        'Turi', 'Summa (QQSsiz)', 'QQS summa', 'Jami summa',
        'QQS bor', 'Дт', 'Кт', 'Izoh'
    ]
    header_fill = PatternFill("solid", fgColor="1A1A2E")
    header_font = Font(color="FFFFFF", bold=True, size=10)

    for col, sarlavha in enumerate(sarlavhalar, 1):
        cell = ws.cell(row=1, column=col, value=sarlavha)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    # Ma'lumotlar
    turlar = {
        'material': 'Material',
        'xizmat': 'Xizmat',
        'subpudrat': 'Subpudrat',
        'asosiy_vosita': 'Asosiy vosita',
    }
    for i, h in enumerate(hujjatlar, 1):
        ws.append([
            i,
            h.sana.strftime('%d.%m.%Y'),
            h.raqam or '',
            h.korxona.nomi,
            h.kontragent.nomi,
            turlar.get(h.turi, h.turi),
            h.summa_bez_qqs,
            h.qqs_summa,
            h.jami_summa,
            'Ha' if h.qqs_bor else "Yo'q",
            'Дт ' + h.dt_hisob,
            'Кт ' + h.kt_hisob,
            h.izoh or '',
        ])

    # Jami qator
    jami_row = len(hujjatlar) + 2
    ws.cell(row=jami_row, column=1, value='JAMI:')
    ws.cell(row=jami_row, column=7, value=sum(h.summa_bez_qqs for h in hujjatlar))
    ws.cell(row=jami_row, column=8, value=sum(h.qqs_summa for h in hujjatlar))
    ws.cell(row=jami_row, column=9, value=sum(h.jami_summa for h in hujjatlar))
    for col in [1, 7, 8, 9]:
        ws.cell(row=jami_row, column=col).font = Font(bold=True)

    # Ustun kengliklarini moslashtirish
    ws.column_dimensions['A'].width = 5
    ws.column_dimensions['B'].width = 12
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 30
    ws.column_dimensions['E'].width = 30
    ws.column_dimensions['F'].width = 15
    ws.column_dimensions['G'].width = 18
    ws.column_dimensions['H'].width = 18
    ws.column_dimensions['I'].width = 18

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    fayl_nomi = f"kirim_{yil}_{oy:02d}.xlsx"
    return Response(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename={fayl_nomi}'}
    )

@app.route('/export/rules/xml')
@login_required
def export_rules_xml():
    """1C Правила обмена faylini yuklab olish"""
    import os
    rules_path = os.path.join(os.path.dirname(__file__), 'onec_rules.xml')
    with open(rules_path, 'r', encoding='utf-8') as f:
        content = f.read()
    return Response(
        content,
        mimetype='application/xml',
        headers={'Content-Disposition': 'attachment; filename=pravila_obmena.xml'}
    )

@app.route('/export/bank/xml')
@login_required
def export_bank_xml():
    """Bank operatsiyalarini 1C XML formatda eksport — Универсальный обмен данными"""
    korxona_id = request.args.get('korxona_id', '')
    yil        = int(request.args.get('yil',  date.today().year))
    oy         = int(request.args.get('oy',   date.today().month))

    import calendar
    sana_dan   = date(yil, oy, 1)
    sana_gacha = date(yil, oy, calendar.monthrange(yil, oy)[1])

    q = BankOperatsiya.query.filter(
        BankOperatsiya.sana >= sana_dan,
        BankOperatsiya.sana <= sana_gacha
    )
    if korxona_id:
        q = q.filter_by(korxona_id=int(korxona_id))
    operatsiyalar = q.order_by(BankOperatsiya.sana).all()

    if not operatsiyalar:
        flash('Bu davr uchun bank operatsiyalari yo\'q!', 'warning')
        return redirect(url_for('export_bosh'))

    # Korxona
    if korxona_id:
        korxona = Korxona.query.get(int(korxona_id))
    else:
        korxona = Korxona.query.filter_by(faol=True).first()

    xml_matn = bank_xml_yasash(operatsiyalar, korxona)
    fayl_nomi = f"bank_1C_{yil}_{oy:02d}.xml"

    return Response(
        xml_matn,
        mimetype='application/xml',
        headers={'Content-Disposition': f'attachment; filename={fayl_nomi}'}
    )

@app.route('/export/ehf/xml')
@login_required
def export_ehf_xml():
    """EHF ni 1C XML formatda eksport"""
    korxona_id = request.args.get('korxona_id', '')
    yil        = int(request.args.get('yil',  date.today().year))
    oy         = int(request.args.get('oy',   date.today().month))
    turi       = request.args.get('turi', 'chiqim')  # chiqim | kirim

    import calendar
    sana_dan   = date(yil, oy, 1)
    sana_gacha = date(yil, oy, calendar.monthrange(yil, oy)[1])

    q = EHF.query.filter(
        EHF.sana >= sana_dan,
        EHF.sana <= sana_gacha,
        EHF.turi == turi
    )
    if korxona_id:
        q = q.filter_by(korxona_id=int(korxona_id))
    ehflar = q.order_by(EHF.sana).all()

    if not ehflar:
        flash('Bu davr uchun EHF yo\'q!', 'warning')
        return redirect(url_for('export_bosh'))

    if korxona_id:
        korxona = Korxona.query.get(int(korxona_id))
    else:
        korxona = Korxona.query.filter_by(faol=True).first()

    if turi == 'chiqim':
        xml_matn = ehf_chiqim_xml(ehflar, korxona)
        fayl_nomi = f"ehf_chiqim_1C_{yil}_{oy:02d}.xml"
    else:
        xml_matn = ehf_kirim_xml(ehflar, korxona)
        fayl_nomi = f"ehf_kirim_1C_{yil}_{oy:02d}.xml"

    return Response(
        xml_matn,
        mimetype='application/xml',
        headers={'Content-Disposition': f'attachment; filename={fayl_nomi}'}
    )

@app.route('/export/kirim/xml')
@login_required
def export_kirim_xml():
    """Kirim hujjatlarini 1C XML formatda eksport (ВХК)"""
    korxona_id = request.args.get('korxona_id', '')
    yil        = int(request.args.get('yil',  date.today().year))
    oy         = int(request.args.get('oy',   date.today().month))

    import calendar
    sana_dan   = date(yil, oy, 1)
    sana_gacha = date(yil, oy, calendar.monthrange(yil, oy)[1])

    q = KirimHujjat.query.filter(
        KirimHujjat.sana >= sana_dan,
        KirimHujjat.sana <= sana_gacha
    )
    if korxona_id:
        q = q.filter_by(korxona_id=int(korxona_id))
    hujjatlar = q.order_by(KirimHujjat.sana).all()

    if not hujjatlar:
        flash('Bu davr uchun kirim hujjatlari yo\'q!', 'warning')
        return redirect(url_for('export_bosh'))

    if korxona_id:
        korxona = Korxona.query.get(int(korxona_id))
    else:
        korxona = Korxona.query.filter_by(faol=True).first()

    xml_matn = kirim_xml(hujjatlar, korxona)
    fayl_nomi = f"kirim_VHK_1C_{yil}_{oy:02d}.xml"

    return Response(
        xml_matn,
        mimetype='application/xml',
        headers={'Content-Disposition': f'attachment; filename={fayl_nomi}'}
    )

@app.route('/export/bank/excel')
@login_required
def export_bank_excel():
    """Bank operatsiyalarini Excel formatda yuklab olish"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        flash('openpyxl o\'rnatilmagan', 'danger')
        return redirect(url_for('export_bosh'))

    korxona_id = request.args.get('korxona_id', '')
    yil        = int(request.args.get('yil',  date.today().year))
    oy         = int(request.args.get('oy',   date.today().month))

    import calendar
    sana_dan   = date(yil, oy, 1)
    sana_gacha = date(yil, oy, calendar.monthrange(yil, oy)[1])

    q = BankOperatsiya.query.filter(
        BankOperatsiya.sana >= sana_dan,
        BankOperatsiya.sana <= sana_gacha
    )
    if korxona_id:
        q = q.filter_by(korxona_id=int(korxona_id))
    operatsiyalar = q.order_by(BankOperatsiya.sana).all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Bank operatsiyalari"

    sarlavhalar = ['№','Sana','To\'lov №','Korxona','Kontragent','Maqsad','Tur','Summa','Дт','Кт','Izoh']
    header_fill = PatternFill("solid", fgColor="0F3460")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    for col, s in enumerate(sarlavhalar, 1):
        cell = ws.cell(row=1, column=col, value=s)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    maqsad_nomi = {
        'material_uchun':'Material uchun', 'subpudrat_uchun':'Subpudrat uchun',
        'soliq':'Soliq', 'ish_haqi':'Ish haqi', 'boshqa_chiqim':'Boshqa chiqim',
        'avans_kirim':'Avans kirim', 'shartnoma_tolovi':'Shartnoma to\'lovi',
        'boshqa_kirim':'Boshqa kirim',
    }
    for i, o in enumerate(operatsiyalar, 1):
        ws.append([
            i,
            o.sana.strftime('%d.%m.%Y'),
            o.raqam or '',
            o.korxona.nomi,
            o.kontragent.nomi if o.kontragent else '',
            maqsad_nomi.get(o.maqsad, o.maqsad),
            'Kirim' if o.turi == 'kirim' else 'Chiqim',
            o.summa,
            'Дт ' + o.dt_hisob,
            'Кт ' + o.kt_hisob,
            o.izoh or '',
        ])

    jami_row = len(operatsiyalar) + 2
    ws.cell(row=jami_row, column=1, value='JAMI:')
    ws.cell(row=jami_row, column=8, value=sum(o.summa for o in operatsiyalar))
    for col in [1, 8]:
        ws.cell(row=jami_row, column=col).font = Font(bold=True)

    for col_letter, width in [('A',5),('B',12),('C',12),('D',30),('E',30),('F',20),('G',10),('H',18)]:
        ws.column_dimensions[col_letter].width = width

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    fayl_nomi = f"bank_{yil}_{oy:02d}.xlsx"
    return Response(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename={fayl_nomi}'}
    )

@app.route('/export/ishhaqi/excel')
@login_required
def export_ishhaqi_excel():
    """Ish haqi vedomostini Excel formatda — 1C uchun"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        flash('openpyxl o\'rnatilmagan', 'danger')
        return redirect(url_for('export_bosh'))

    korxona_id = request.args.get('korxona_id', '')
    yil        = int(request.args.get('yil',  date.today().year))
    oy         = int(request.args.get('oy',   date.today().month))

    q = IshHaqqi.query.filter_by(yil=yil, oy=oy)
    if korxona_id:
        q = q.filter_by(korxona_id=int(korxona_id))
    vedomost = q.order_by(IshHaqqi.yaratildi).all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Ish haqi {yil}-{oy:02d}"

    sarlavhalar = [
        '№','FIO','Lavozim','Korxona','Oylik maosh','Qo\'shimcha',
        'Hisoblangan','JShDS 12%','Ijtimoiy 12%','Qo\'lga','To\'lov turi','Holat','JSHSHIR','Hisob raqam'
    ]
    header_fill = PatternFill("solid", fgColor="1A1A2E")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    for col, s in enumerate(sarlavhalar, 1):
        cell = ws.cell(row=1, column=col, value=s)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    for i, ih in enumerate(vedomost, 1):
        ws.append([
            i,
            ih.xodim.fio,
            ih.xodim.lavozim or '',
            ih.korxona.nomi,
            ih.maosh,
            ih.qoshimcha,
            ih.jami_hisoblangan,
            ih.jshds,
            ih.ijtimoiy_soliq,
            ih.qolga_beriladigan,
            'Perechisleniya' if ih.tolov_turi == 'perechisleniya' else 'Kassa',
            'To\'landi' if ih.holat == 'tolangan' else 'Kutmoqda',
            ih.xodim.jshshir or '',
            ih.xodim.hisob_raqam or '',
        ])

    jami_row = len(vedomost) + 2
    ws.cell(row=jami_row, column=1, value='JAMI:')
    for col_idx, field in [(7, 'jami_hisoblangan'), (8, 'jshds'), (9, 'ijtimoiy_soliq'), (10, 'qolga_beriladigan')]:
        ws.cell(row=jami_row, column=col_idx, value=sum(getattr(ih, field) for ih in vedomost))
        ws.cell(row=jami_row, column=col_idx).font = Font(bold=True)
    ws.cell(row=jami_row, column=1).font = Font(bold=True)

    for col_letter, width in [('A',5),('B',30),('C',20),('D',30),('E',15),('F',12),
                                ('G',15),('H',12),('I',12),('J',15),('K',15),('L',12),('M',18),('N',25)]:
        ws.column_dimensions[col_letter].width = width

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    fayl_nomi = f"ishhaqi_{yil}_{oy:02d}.xlsx"
    return Response(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename={fayl_nomi}'}
    )

@app.route('/export/provodkalar/excel')
@login_required
def export_provodkalar_excel():
    """Barcha provodkalarni 1C uchun yagona jadvalda eksport"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        flash('openpyxl o\'rnatilmagan', 'danger')
        return redirect(url_for('export_bosh'))

    korxona_id = request.args.get('korxona_id', '')
    yil        = int(request.args.get('yil',  date.today().year))
    oy         = int(request.args.get('oy',   date.today().month))

    import calendar
    sana_dan   = date(yil, oy, 1)
    sana_gacha = date(yil, oy, calendar.monthrange(yil, oy)[1])

    provodkalar = []  # (sana, hujjat, dt, kt, summa, izoh)

    # Kirim hujjatlari
    kh_q = KirimHujjat.query.filter(KirimHujjat.sana >= sana_dan, KirimHujjat.sana <= sana_gacha)
    if korxona_id:
        kh_q = kh_q.filter_by(korxona_id=int(korxona_id))
    for h in kh_q.all():
        provodkalar.append((h.sana, f"Kirim {h.raqam or ''}", h.dt_hisob, h.kt_hisob,
                            h.summa_bez_qqs, h.kontragent.nomi))
        if h.qqs_bor and h.qqs_summa > 0:
            provodkalar.append((h.sana, f"QQS kirim {h.raqam or ''}", '4410', h.kt_hisob,
                                h.qqs_summa, f"QQS {h.kontragent.nomi}"))

    # Bank
    bk_q = BankOperatsiya.query.filter(BankOperatsiya.sana >= sana_dan, BankOperatsiya.sana <= sana_gacha)
    if korxona_id:
        bk_q = bk_q.filter_by(korxona_id=int(korxona_id))
    for o in bk_q.all():
        provodkalar.append((o.sana, f"Bank {o.raqam or ''}", o.dt_hisob, o.kt_hisob,
                            o.summa, o.izoh or o.maqsad))

    # Ish haqi
    ih_q = IshHaqqi.query.filter_by(yil=yil, oy=oy)
    if korxona_id:
        ih_q = ih_q.filter_by(korxona_id=int(korxona_id))
    for ih in ih_q.all():
        provodkalar.append((sana_dan, f"Ish haqi {ih.xodim.fio}", '2010', '6710',
                            ih.jami_hisoblangan, 'Ish haqi hisoblash'))
        if ih.jshds > 0:
            provodkalar.append((sana_dan, f"JShDS {ih.xodim.fio}", '6710', '6520',
                                ih.jshds, 'JShDS 12%'))
        if ih.ijtimoiy_soliq > 0:
            provodkalar.append((sana_dan, f"Ijtimoiy {ih.xodim.fio}", '6710', '6530',
                                ih.ijtimoiy_soliq, 'Ijtimoiy soliq 12%'))

    provodkalar.sort(key=lambda x: x[0])

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Provodkalar {yil}-{oy:02d}"

    sarlavhalar = ['№','Sana','Hujjat','Дт','Кт','Summa','Izoh']
    header_fill = PatternFill("solid", fgColor="0F3460")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    for col, s in enumerate(sarlavhalar, 1):
        cell = ws.cell(row=1, column=col, value=s)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    for i, (sana, hujjat, dt, kt, summa, izoh) in enumerate(provodkalar, 1):
        ws.append([i, sana.strftime('%d.%m.%Y'), hujjat, dt, kt, summa, izoh])

    jami_row = len(provodkalar) + 2
    ws.cell(row=jami_row, column=1, value='JAMI:')
    ws.cell(row=jami_row, column=6, value=sum(p[4] for p in provodkalar))
    for col in [1, 6]:
        ws.cell(row=jami_row, column=col).font = Font(bold=True)

    for col_letter, width in [('A',5),('B',12),('C',30),('D',8),('E',8),('F',18),('G',30)]:
        ws.column_dimensions[col_letter].width = width

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    fayl_nomi = f"provodkalar_1C_{yil}_{oy:02d}.xlsx"
    return Response(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename={fayl_nomi}'}
    )

# ─────────────────────────────────────────
# ISHGA TUSHURISH
# ─────────────────────────────────────────
if __name__ == '__main__':
    create_tables()
    app.run(debug=True, port=5000)
