#!/usr/bin/env python3
from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import os

app = Flask(__name__)

# Initialize database
DATABASE = 'database.db'

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            goal1 TEXT NOT NULL,
            goal2 TEXT,
            goal3 TEXT,
            sacrifice_suggestion TEXT
        )
        ''')
        conn.execute('''
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            activity TEXT NOT NULL,
            hours REAL NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        ''')
        conn.commit()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/submit_goals', methods=['POST'])
def submit_goals():
    goal1 = request.form.get('goal1')
    goal2 = request.form.get('goal2')
    goal3 = request.form.get('goal3')
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('INSERT INTO users (goal1, goal2, goal3) VALUES (?, ?, ?)', 
                       (goal1, goal2, goal3))
        user_id = cursor.lastrowid
        conn.commit()
    
    return redirect(url_for('log_activities', user_id=user_id))

@app.route('/log_activities/<int:user_id>')
def log_activities(user_id):
    return render_template('log_activities.html', user_id=user_id)

@app.route('/submit_activities', methods=['POST'])
def submit_activities():
    user_id = request.form.get('user_id')
    activities = request.form.getlist('activity')
    hours = request.form.getlist('hours')
    
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        for activity, hour in zip(activities, hours):
            if activity and hour:
                cursor.execute('INSERT INTO activities (user_id, activity, hours) VALUES (?, ?, ?)', 
                               (user_id, activity, float(hour)))
        conn.commit()
    
    return redirect(url_for('suggestions', user_id=user_id))

@app.route('/suggestions/<int:user_id>')
def suggestions(user_id):
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT goal1, goal2, goal3 FROM users WHERE id = ?', (user_id,))
        goals = cursor.fetchone()
        
        cursor.execute('SELECT activity, hours FROM activities WHERE user_id = ?', (user_id,))
        activities = cursor.fetchall()
        
        # Simple algorithm: suggest sacrificing the most time-consuming activity
        if activities:
            sacrifice = max(activities, key=lambda x: x[1])
            suggestion = f"Reduce time spent on '{sacrifice[0]}' ({sacrifice[1]} hours/day) to make time for your goals."
        else:
            suggestion = "No activities logged. Try logging your daily habits to get suggestions!"
        
        cursor.execute('UPDATE users SET sacrifice_suggestion = ? WHERE id = ?', 
                       (suggestion, user_id))
        conn.commit()
    
    return render_template('suggestions.html', goals=goals, suggestion=suggestion)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)