from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_sqlalchemy import SQLAlchemy
import random, string, os
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gram_sabha.db'
app.config['SECRET_KEY'] = 'pradhan_v5_pro_key_ultimate'
db = SQLAlchemy(app)

# --- Models ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(50))
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    village = db.Column(db.String(100))
    complaints = db.relationship('Complaint', backref='author', lazy=True)

class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tracking_id = db.Column(db.String(20), unique=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    issue = db.Column(db.Text)
    status = db.Column(db.String(50), default="Pending (Lumbit)")
    remarks = db.Column(db.String(200), default="Process shuru ho gaya hai")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class News(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    content = db.Column(db.Text)
    date = db.Column(db.String(50))

with app.app_context():
    db.create_all()

# --- Routes ---
@app.route('/')
def index():
    all_news = News.query.order_by(News.id.desc()).all()
    return render_template('index.html', news=all_news)

@app.route('/api/send_otp', methods=['POST'])
def send_otp():
    otp = str(random.randint(1111, 9999))
    print(f"DEBUG OTP: {otp}")
    return jsonify({"success": True, "otp": otp})

@app.route('/register_final', methods=['POST'])
def reg_final():
    data = request.json
    uname = "user_" + "".join(random.choices(string.digits, k=4))
    pword = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    new_user = User(username=uname, password=pword, name=data['name'], email=data['email'], phone=data['phone'], village=data['village'])
    db.session.add(new_user)
    db.session.commit()
    return jsonify({"success": True, "username": uname, "password": pword})

@app.route('/api/login_step1', methods=['POST'])
def login_step1():
    data = request.json
    user = User.query.filter_by(username=data.get('u'), password=data.get('p')).first()
    if user:
        otp = str(random.randint(1111, 9999))
        session['login_otp'] = otp
        session['pending_user_id'] = user.id
        return jsonify({"success": True, "email": user.email, "otp": otp})
    return jsonify({"success": False, "msg": "Invalid Login"})

@app.route('/api/login_final', methods=['POST'])
def login_final():
    if session.get('login_otp') == request.json.get('otp'):
        user = db.session.get(User, session['pending_user_id']) # Fixed Legacy Warning
        session['user_id'] = user.id
        session['user_name'] = user.name
        return jsonify({"success": True})
    return jsonify({"success": False})

@app.route('/submit_complaint', methods=['POST'])
def submit_c():
    tid = "TRACK-" + str(random.randint(100000, 999999))
    new_c = Complaint(user_id=session['user_id'], tracking_id=tid, issue=request.json['issue'])
    db.session.add(new_c)
    db.session.commit()
    return jsonify({"success": True, "tracking_id": tid})

@app.route('/api/my_complaints')
def my_complaints():
    if 'user_id' not in session: return jsonify([])
    user_c = Complaint.query.filter_by(user_id=session['user_id']).order_by(Complaint.id.desc()).all()
    return jsonify([{"tid": c.tracking_id, "issue": c.issue, "status": c.status} for c in user_c])

@app.route('/track/<tid>')
def track(tid):
    c = Complaint.query.filter_by(tracking_id=tid).first()
    if c: return jsonify({"success": True, "status": c.status, "remarks": c.remarks, "issue": c.issue, "name": c.author.name})
    return jsonify({"success": False})

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        if request.form['user'] == 'admin' and request.form['pass'] == 'pradhan123':
            session['admin'] = True
            return redirect(url_for('admin_dash'))
    return render_template('admin_login.html')

@app.route('/admin')
def admin_dash():
    if not session.get('admin'): return redirect(url_for('admin_login'))
    complaints = Complaint.query.order_by(Complaint.id.desc()).all()
    return render_template('admin.html', complaints=complaints)

@app.route('/admin/post_news', methods=['POST'])
def post_news():
    n = News(title=request.form['title'], content=request.form['content'], date=datetime.now().strftime("%d %b"))
    db.session.add(n)
    db.session.commit()
    return redirect(url_for('admin_dash'))

@app.route('/update_status/<int:id>', methods=['POST'])
def update_status(id):
    c = db.session.get(Complaint, id)
    c.status = request.form.get('status')
    c.remarks = request.form.get('remarks')
    db.session.commit()
    return redirect(url_for('admin_dash'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
