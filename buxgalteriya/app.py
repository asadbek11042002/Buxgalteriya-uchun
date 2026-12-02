from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from database import db, User, Korxona, Buyurtmachi, Shartnoma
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
    jami_korxona   = Korxona.query.filter_by(faol=True).count()
    jami_shartnoma = Shartnoma.query.filter_by(holat='faol').count()
    korxonalar     = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    # Oxirgi 5 ta shartnoma
    oxirgi_shartnomalar = Shartnoma.query.order_by(Shartnoma.yaratildi.desc()).limit(5).all()
    return render_template('dashboard.html',
                           jami_korxona=jami_korxona,
                           jami_shartnoma=jami_shartnoma,
                           korxonalar=korxonalar,
                           oxirgi_shartnomalar=oxirgi_shartnomalar)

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
# ISHGA TUSHURISH
# ─────────────────────────────────────────
if __name__ == '__main__':
    create_tables()
    app.run(debug=True, port=5000)
