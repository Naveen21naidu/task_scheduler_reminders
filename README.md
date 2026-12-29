# Task Scheduler with Web Push Reminders

A multi-user task management web application built with Flask and PostgreSQL, designed to help users manage deadlines and receive scheduled browser notifications.

## Features

- Secure user registration and authentication
- User-specific task management (CRUD)
- Pending, completed and overdue task tracking
- Responsive dashboard with light and dark themes
- Task searching and filtering
- Progressive Web App (PWA) support
- Browser push notifications
- Persistent cloud database using Neon PostgreSQL

## Reminder Schedule

- 30 minutes before the deadline
- At the deadline
- 15 minutes after the deadline if incomplete

Reminder history is stored in the database to prevent repeated notifications during normal scheduler operation.

## Tech Stack

- Backend: Python, Flask, Flask-Login
- Frontend: HTML, CSS, JavaScript, Jinja2
- Database: PostgreSQL (Neon)
- ORM: SQLAlchemy
- Scheduler: APScheduler
- Notifications: PyWebPush, VAPID, Service Workers
- Deployment: Render, Gunicorn

## Database Tables

- users
- tasks
- push_subscriptions
- reminder_deliveries

## Local Setup

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies using `pip install -r requirements.txt`.
4. Generate VAPID keys using `python generate_keys.py`.
5. Create a `.env` file using `.env.example` as a reference.
6. Start the application using `python app.py`.
7. Start the reminder worker in a separate terminal using `python run_scheduler.py`.

## Security

- Password hashing
- Session-based authentication
- Task ownership validation
- Environment-based secret management
- VAPID-authenticated web push notifications

## Deployment

The web application is hosted on Render with Neon PostgreSQL.

Scheduled notifications require an active reminder worker. Continuous background execution is not guaranteed on free hosting.

## Live Demo

https://task-scheduler-fa2u.onrender.com/
