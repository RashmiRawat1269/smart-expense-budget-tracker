# Smart Expense & Budget Tracker

Full-stack web application built with **Flask**, **MySQL**, **HTML/CSS**, and **Chart.js** to track monthly budgets, expenses, and spending trends.

## Features
- Set/update monthly budget limits (`budgets` table)
- Add and delete expenses with categories (`Food`, `Travel`, `Study`, `Shopping`, `Bills`, `Other`)
- SQL aggregations (`SUM`, `GROUP BY`) for category breakdown and daily spending charts
- 80% warning and 100%+ exceeded budget alerts

## Setup
1. Import database schema:
   ```sql
   SOURCE schema.sql;
   a.Copy .env.example to .env and add your MySQL credentials.
   b.Install dependencies:pip install -r requirements.txt
   c.Run the app:python app.py
   Open http://127.0.0.1:5000.

![Dashboard 1](screenshot/dashboard1.png.jpeg)
![Dashboard 2](screenshot/dashboard2.png.jpeg)