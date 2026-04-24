<div align="center">

# 💸 FinSight AI

**An AI-powered Smart Expense Tracker built for real-world financial management**

*Track Smarter • Spend Better • Predict Faster*

[![Flask](https://img.shields.io/badge/Flask-Backend-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![MySQL](https://img.shields.io/badge/MySQL-Database-4479A1?style=for-the-badge&logo=mysql&logoColor=white)](https://www.mysql.com/)
[![Chart.js](https://img.shields.io/badge/Chart.js-Analytics-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)](https://www.chartjs.org/)
[![Python](https://img.shields.io/badge/Python-AI%20Logic-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![ReportLab](https://img.shields.io/badge/ReportLab-PDF%20Export-CC0000?style=for-the-badge)](https://www.reportlab.com/)

</div>

---

## 📌 What is FinSight AI?

Most student projects stop at CRUD. FinSight AI goes further.

It's a full-stack expense tracker with **predictive spending analytics**, **admin oversight**, **chart visualizations**, and **PDF/CSV export** — all wired into a secure Flask application backed by MySQL.

Built to demonstrate real product thinking, not just coding ability.

---

## ✨ Features

### 🔐 Authentication
- User registration, login, and logout
- Session-based route protection
- Separate admin login and control panel

### 💸 Expense Management
- Add and delete expenses with category tagging
- View full expense history and recent activity
- Category-wise organization for structured tracking

### 📊 Smart Dashboard
- Monthly spending total
- Highest spending category at a glance
- **Predicted month-end expense** using AI logic
- Smart spending insights and budget warnings

### 📈 Analytics
- Monthly expense **bar chart** via Chart.js
- Category-wise **pie chart** for spending breakdown

### ⚠️ Budget Alerts
- Set a custom monthly budget limit
- Automatic warning when limit is exceeded

### 📤 Export
- Export expenses to **CSV**
- Download a formatted **PDF report** via ReportLab

---

## 🛠️ Tech Stack

| Layer | Technology | Role |
|-------|-----------|------|
| Frontend | HTML, CSS, JavaScript | UI and interactivity |
| Backend | Flask (Python) | Routing, logic, APIs |
| Database | MySQL | Persistent storage |
| Charts | Chart.js | Visual analytics |
| Reports | ReportLab | PDF generation |

---

## 🧑‍💼 Admin Dashboard

A dedicated admin panel provides system-wide control, separate from the user dashboard.

| Capability | Description |
|-----------|-------------|
| View All Users | Monitor every registered account |
| View All Expenses | Access records across all users |
| Delete Any Expense | Full admin removal authority |
| Monitor High Spenders | Flag users exceeding thresholds |

**Default Admin Credentials**
```
Email    : admin@tracker.local
Password : Admin@123
```

---

## 📂 Project Structure

```
FinSight-AI/
│
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
│
├── config/
│   └── db.py               # Database connection config
│
├── templates/
│   ├── index.html          # Main dashboard
│   ├── login.html          # Login page
│   ├── register.html       # Registration page
│   └── admin.html          # Admin control panel
│
├── static/
│   ├── style.css           # Global styles
│   ├── script.js           # Dashboard logic
│   ├── auth.js             # Auth scripts
│   └── admin.js            # Admin panel scripts
│
└── README.md
```

---

## ⚙️ Getting Started

### 1. Clone the repo
```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd FinSight-AI
```

### 2. Create a virtual environment
```bash
python -m venv .venv
```

### 3. Activate it

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Configure your database

Open `config/db.py` and set your MySQL password:
```python
password = "your_mysql_password"
```

### 6. Run the app
```bash
python app.py
```

### 7. Open in browser
```
http://127.0.0.1:5000
```

---

## 📄 Resume Description

> Developed **FinSight AI**, a full-stack AI-powered expense tracker using Flask, MySQL, HTML/CSS/JavaScript, and Chart.js. Implemented predictive spending analytics, category-based budget alerts, a secure session-based login system, PDF/CSV export, and a dedicated admin dashboard for financial monitoring.

---

## 🔭 Future Scope

- [ ] ML-based deep expense prediction with multi-month learning
- [ ] Automated monthly email reports
- [ ] Google OAuth login
- [ ] OTP-based two-factor authentication
- [ ] Mobile app (React Native / Flutter)
- [ ] Family expense sharing and group budgets

---

## 🏆 Why This Project Stands Out

| Typical Student Project | FinSight AI |
|------------------------|-------------|
| Basic Todo / Notes app | Full-stack product with real data logic |
| No analytics | Chart.js visualizations + PDF/CSV export |
| Single user, no roles | Admin panel with system-wide controls |
| No predictions | AI-powered month-end expense forecasting |
| Generic CRUD | Placement-ready with real business context |

---

<div align="center">

**Built with Flask + MySQL + Python for internship, placement, and portfolio use.**

If this helped you — ⭐ star the repo, add it to your resume, and showcase it on LinkedIn.

</div>
