from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from database import db, User, Korxona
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
    jami_korxona = Korxona.query.filter_by(faol=True).count()
    korxonalar   = Korxona.query.filter_by(faol=True).order_by(Korxona.nomi).all()
    return render_template('dashboard.html',
                           jami_korxona=jami_korxona,
                           korxonalar=korxonalar)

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
# ISHGA TUSHURISH
# ─────────────────────────────────────────
if __name__ == '__main__':
    create_tables()
    app.run(debug=True, port=5000)
