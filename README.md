# 🎓 Smart Classroom & Timetable Scheduler

An AI-powered, conflict-free academic timetable scheduling system built with **Python + Flask + SQLite**, using advanced **Graph Coloring (DSatur)** and **Constraint Satisfaction Problem (CSP)** algorithms.

## 🚀 Features

- ⚡ **DSatur Graph Coloring** — assigns time slots with minimal chromatic number
- 🔗 **AC-3 Arc Consistency** — prunes constraint domains before search
- 🧠 **CSP Backtracking** with MRV + LCV heuristics
- 📅 **Conflict-free timetable** generation in milliseconds
- 🏫 Manage Faculty, Rooms, Subjects, and Sections via a modern UI
- 📤 Export timetable as CSV
- 🌐 Beautiful dark-mode web interface

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3, Flask, SQLAlchemy |
| Database | SQLite |
| Frontend | Vanilla HTML/CSS/JS |
| Algorithms | Graph Coloring (DSatur), CSP (AC-3 + Backtracking) |

## 📦 Setup & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the application
python run.py
```

Then open **http://localhost:5000** in your browser.

## 📁 Project Structure

```
classroom/
├── backend/
│   ├── database/
│   │   └── models.py       # SQLAlchemy models
│   └── scheduler/
│       ├── engine.py        # Main scheduling engine
│       ├── graph_coloring.py # DSatur algorithm
│       └── csp_solver.py    # AC-3 + Backtracking CSP
├── frontend/
│   ├── index.html           # Main SPA shell
│   ├── style.css            # Premium dark UI styles
│   └── app.js               # Frontend logic
├── run.py                   # Application entry point
└── requirements.txt
```

## 🧠 Algorithm Overview

### DSatur Graph Coloring
Builds a conflict graph where courses sharing faculty or section are connected. DSatur picks the node with the highest **saturation degree** first, yielding a near-optimal chromatic number — the minimum number of time slots needed.

- Time Complexity: **O(n² log n)**
- Space: **O(n + m)**

### CSP with AC-3 + Backtracking
AC-3 prunes domains via arc consistency before search begins. Backtracking uses **MRV** (Minimum Remaining Values) to select variables and **LCV** (Least Constraining Value) to order domain values. Forward checking detects failures early.

- AC-3 Complexity: **O(cd³)**
- With MRV+LCV: **Polynomial in practice**

## 📸 Screenshots

> Dashboard with live stats, recent schedule runs, and quick-action cards.

## 📄 License

MIT License — free to use and modify.
