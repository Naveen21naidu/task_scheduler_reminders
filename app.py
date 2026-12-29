from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import json
import logging
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)

app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    'DATABASE_URL', 'sqlite:///task_scheduler.db'
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['VAPID_PUBLIC_KEY'] = os.getenv('VAPID_PUBLIC_KEY', '')
app.config['VAPID_PRIVATE_KEY'] = os.getenv('VAPID_PRIVATE_KEY', '')
app.config['VAPID_CLAIMS_EMAIL'] = os.getenv('VAPID_CLAIMS_EMAIL', 'mailto:admin@example.com')

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ─────────────────────────────────────
# MODELS
# ─────────────────────────────────────

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    tasks = db.relationship('Task', backref='owner', lazy=True)

class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    task = db.Column(db.String(200), nullable=False)
    due_datetime = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='pending')


class PushSubscription(db.Model):
    __tablename__ = 'push_subscriptions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    endpoint = db.Column(db.Text, nullable=False, unique=True)
    subscription_json = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class ReminderDelivery(db.Model):
    __tablename__ = 'reminder_deliveries'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False, index=True)
    reminder_type = db.Column(db.String(20), nullable=False)
    outcome = db.Column(db.String(20), nullable=False, default='sent')
    delivered_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    __table_args__ = (db.UniqueConstraint('task_id', 'reminder_type', name='uq_task_reminder_type'),)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ─────────────────────────────────────
# ROUTES
# ─────────────────────────────────────

@app.route('/')
@login_required
def home():
    tasks = Task.query.filter_by(user_id=current_user.id).all()
    now = datetime.now(ZoneInfo('Asia/Kolkata')).replace(tzinfo=None)
    for task in tasks:
        if task.status == 'pending' and task.due_datetime < now:
            task.status = 'overdue'
    db.session.commit()
    return render_template('home.html', tasks=tasks)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered! Please login.', 'danger')
            return redirect(url_for('register'))
        password = generate_password_hash(request.form['password'])
        user = User(username=username, email=email, password=password)
        db.session.add(user)
        db.session.commit()
        flash('Account created! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('home'))
        flash('Invalid email or password!', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('login'))

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_task():
    if request.method == 'POST':
        task = Task(
            user_id=current_user.id,
            task=request.form['task'],
            due_datetime=datetime.strptime(request.form['due_datetime'], '%Y-%m-%dT%H:%M'),
            status='pending'
        )
        db.session.add(task)
        db.session.commit()
        flash('Task added successfully!', 'success')
        return redirect(url_for('home'))
    return render_template('add_task.html')

@app.route('/edit/<int:task_id>', methods=['GET', 'POST'])
@login_required
def edit_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    if request.method == 'POST':
        task.task = request.form['task']
        task.due_datetime = datetime.strptime(request.form['due_datetime'], '%Y-%m-%dT%H:%M')
        ReminderDelivery.query.filter_by(task_id=task.id).delete()
        db.session.commit()
        flash('Task updated!', 'success')
        return redirect(url_for('home'))
    return render_template('edit_task.html', task=task)

@app.route('/delete/<int:task_id>')
@login_required
def delete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    ReminderDelivery.query.filter_by(task_id=task.id).delete()
    db.session.delete(task)
    db.session.commit()
    flash('Task deleted!', 'success')
    return redirect(url_for('home'))

@app.route('/complete/<int:task_id>')
@login_required
def complete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    task.status = 'completed'
    db.session.commit()
    flash('Task completed! 🎉', 'success')
    return redirect(url_for('home'))

@app.route('/undo/<int:task_id>')
@login_required
def undo_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    task.status = 'pending'
    db.session.commit()
    flash('Task marked as pending!', 'success')
    return redirect(url_for('home'))



@app.route('/api/push/public-key', methods=['GET'])
@login_required
def push_public_key():
    if not app.config['VAPID_PUBLIC_KEY']:
        return {'error': 'Push notifications are not configured on the server.'}, 503
    return {'publicKey': app.config['VAPID_PUBLIC_KEY']}

@app.route('/api/push/subscribe', methods=['POST'])
@login_required
def push_subscribe():
    payload = request.get_json(silent=True) or {}
    endpoint = payload.get('endpoint')
    if not endpoint or not payload.get('keys'):
        return {'error': 'Invalid push subscription.'}, 400
    existing = PushSubscription.query.filter_by(endpoint=endpoint).first()
    if existing:
        existing.user_id = current_user.id
        existing.subscription_json = json.dumps(payload)
    else:
        db.session.add(PushSubscription(
            user_id=current_user.id,
            endpoint=endpoint,
            subscription_json=json.dumps(payload)
        ))
    db.session.commit()
    return {'ok': True}, 201

@app.route('/api/push/unsubscribe', methods=['POST'])
@login_required
def push_unsubscribe():
    payload = request.get_json(silent=True) or {}
    endpoint = payload.get('endpoint')
    if endpoint:
        PushSubscription.query.filter_by(user_id=current_user.id, endpoint=endpoint).delete()
        db.session.commit()
    return {'ok': True}

def _send_task_push(task, reminder_type):
    from pywebpush import webpush, WebPushException
    subscriptions = PushSubscription.query.filter_by(user_id=task.user_id).all()
    if not subscriptions:
        return False
    titles = {
        'before': ('Task due in 30 minutes', f'"{task.task}" is due in 30 minutes.'),
        'due': ('Task due now', f'"{task.task}" is due now.'),
        'overdue': ('Task overdue', f'"{task.task}" has been overdue for 15 minutes.')
    }
    title, body = titles[reminder_type]
    payload = json.dumps({
        'title': title, 'body': body,
        'icon': '/static/icons/icon-192.png',
        'url': '/', 'tag': f'task-{task.id}-{reminder_type}'
    })
    sent = False
    for subscription in subscriptions:
        try:
            webpush(
                subscription_info=json.loads(subscription.subscription_json),
                data=payload,
                vapid_private_key=app.config['VAPID_PRIVATE_KEY'],
                vapid_claims={'sub': app.config['VAPID_CLAIMS_EMAIL']}
            )
            sent = True
        except WebPushException as exc:
            status = getattr(getattr(exc, 'response', None), 'status_code', None)
            if status in (404, 410):
                db.session.delete(subscription)
            app.logger.warning('Push delivery failed for subscription %s: %s', subscription.id, exc)
        except Exception:
            app.logger.exception('Unexpected push delivery failure')
    return sent

def process_due_reminders():
    """Send at most the latest eligible reminder per task; never replay a backlog burst."""
    from sqlalchemy import and_
    now = datetime.now(ZoneInfo('Asia/Kolkata')).replace(tzinfo=None)
    tasks = Task.query.filter(Task.status != 'completed').all()
    for task in tasks:
        due = task.due_datetime
        milestones = [
            ('before', due - timedelta(minutes=30)),
            ('due', due),
            ('overdue', due + timedelta(minutes=15))
        ]
        eligible = [kind for kind, when in milestones if when <= now]
        if not eligible:
            continue
        # If several milestones were missed while the worker was down, skip the older ones.
        already = {r.reminder_type: r for r in ReminderDelivery.query.filter_by(task_id=task.id).all()}
        unsent_eligible = [kind for kind in eligible if kind not in already]
        if not unsent_eligible:
            if task.status != 'completed' and due < now:
                task.status = 'overdue'
            continue
        chosen = unsent_eligible[-1]
        for kind in unsent_eligible[:-1]:
            db.session.add(ReminderDelivery(task_id=task.id, reminder_type=kind, outcome='skipped'))
        if task.status != 'completed' and chosen == 'overdue':
            task.status = 'overdue'
        if task.status != 'completed':
            success = _send_task_push(task, chosen)
            db.session.add(ReminderDelivery(
                task_id=task.id, reminder_type=chosen,
                outcome='sent' if success else 'no_subscription'
            ))
        else:
            db.session.add(ReminderDelivery(task_id=task.id, reminder_type=chosen, outcome='skipped'))
    db.session.commit()

def run_scheduler():
    from apscheduler.schedulers.blocking import BlockingScheduler
    scheduler = BlockingScheduler(timezone='Asia/Kolkata')
    scheduler.add_job(
        lambda: _scheduler_job(),
        trigger='interval', seconds=30,
        id='task_reminders', max_instances=1, coalesce=True,
        misfire_grace_time=60
    )
    app.logger.info('Task reminder worker started (Asia/Kolkata, every 30 seconds).')
    scheduler.start()

def _scheduler_job():
    with app.app_context():
        try:
            process_due_reminders()
        except Exception:
            db.session.rollback()
            app.logger.exception('Reminder scheduler cycle failed')


with app.app_context():
    db.create_all()

if __name__ == '__main__':
    if os.getenv('RUN_SCHEDULER') == '1':
        run_scheduler()
    else:
        app.run(debug=True)
