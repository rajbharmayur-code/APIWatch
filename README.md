# APIWatch

## An Automated Web-Based Platform for API Health Monitoring, Performance Tracking, and Failure Alerting

APIWatch is a web-based API monitoring platform designed to continuously monitor APIs, track their health and performance, maintain check history, detect failures, and generate alerts when an API becomes unavailable or returns an unexpected status.

The platform also provides Gemini AI-powered analysis to help interpret recent API monitoring data.

---

## Features

- 🔐 User registration and login
- 📊 Dashboard for monitoring API health
- ➕ Add new APIs for monitoring
- ✏️ Edit API configuration
- 🗑️ Delete monitored APIs
- 🟢 Enable/disable API monitoring
- ❤️ Health checks for monitored APIs
- ⚡ Manual "Check Now" functionality
- 📈 Response-time and performance statistics
- 📝 API check history
- 🚨 Failure and status-code alerts
- 🔄 Automatic monitoring using a scheduler
- ✅ Automatic recovery detection
- 🤖 Gemini AI-powered API analysis
- 🎨 Responsive dark-themed web interface
- 🗄️ MySQL database for persistent data storage

---

## Technology Stack

### Frontend
- HTML5
- CSS3
- JavaScript

### Backend
- Python
- Flask
- APScheduler
- Requests

### Database
- MySQL

### AI
- Google Gemini API

### Deployment
- Gunicorn
- Aiven MySQL

---

## Project Structure

```text
APIWatch/
│
├── Backend/
│   ├── app.py
│   ├── config.py
│   ├── db.py
│   ├── scheduler.py
│   │
│   ├── routes/
│   │   ├── ai_routes.py
│   │   ├── api_routes.py
│   │   ├── auth.py
│   │   └── health_check.py
│   │
│   └── utils/
│       └── calculations.py
│
├── Database/
│   └── apiwatch.sql
│
├── Frontend/
│   ├── static/
│   │   ├── css/
│   │   └── js/
│   │
│   └── templates/
│
├── .gitignore
├── README.md
└── requirements.txt