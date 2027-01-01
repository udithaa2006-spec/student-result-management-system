from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from flask_mysqldb import MySQL
import MySQLdb.cursors
import os
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__, static_folder='static', static_url_path='/static')
app.secret_key = os.environ['SECRET_KEY']

# MySQL configurations
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = os.environ['MYSQL_PASSWORD']
app.config['MYSQL_DB'] = 'student_results'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'
mysql = MySQL(app)

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user_type = request.form['user_type']
        
        if user_type == 'student':
            cursor = mysql.connection.cursor()
            cursor.execute('SELECT * FROM students WHERE reg_no = %s AND password = %s', (username, password))
            student = cursor.fetchone()
            if student:
                session['loggedin'] = True
                session['reg_no'] = student['reg_no']
                session['name'] = student['name']
                session['user_type'] = 'student'
                return redirect(url_for('student_dashboard'))
            else:
                flash('Invalid registration number or password', 'danger')
        else:
            cursor = mysql.connection.cursor()
            cursor.execute('SELECT * FROM teachers WHERE username = %s AND password = %s', (username, password))
            teacher = cursor.fetchone()
            if teacher:
                session['loggedin'] = True
                session['teacher_id'] = teacher['teacher_id']
                session['name'] = teacher['name']
                session['subject'] = teacher['subject']
                session['user_type'] = 'teacher'
                return redirect(url_for('teacher_dashboard'))
            else:
                flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/student')
def student_dashboard():
    if 'loggedin' in session and session['user_type'] == 'student':
        reg_no = session['reg_no']
        
        cursor = mysql.connection.cursor()
        cursor.execute('SELECT * FROM students WHERE reg_no = %s', (reg_no,))
        student = cursor.fetchone()
        
        cursor.execute('''
            SELECT s.name as subject_name, r.marks 
            FROM results r 
            JOIN subjects s ON r.subject_id = s.subject_id 
            WHERE r.reg_no = %s
        ''', (reg_no,))
        results = cursor.fetchall()
        
        total = sum(result['marks'] for result in results) if results else 0
        
        return render_template('student.html', student=student, results=results, total=total)
    else:
        return redirect(url_for('login'))

@app.route('/teacher')
def teacher_dashboard():
    if 'loggedin' in session and session['user_type'] == 'teacher':
        subject = session['subject']
        
        cursor = mysql.connection.cursor()
        cursor.execute('SELECT subject_id FROM subjects WHERE name = %s', (subject,))
        subject_data = cursor.fetchone()
        
        if subject_data:
            subject_id = subject_data['subject_id']
            
            cursor.execute('''
                SELECT s.reg_no, s.name, r.marks 
                FROM students s 
                LEFT JOIN results r ON s.reg_no = r.reg_no AND r.subject_id = %s
                ORDER BY s.name
            ''', (subject_id,))
            students = cursor.fetchall()
            
            return render_template('teacher.html', students=students, subject=subject)
        else:
            flash('Subject not found', 'danger')
            return redirect(url_for('login'))
    else:
        return redirect(url_for('login'))

@app.route('/update_marks', methods=['POST'])
def update_marks():
    if 'loggedin' in session and session['user_type'] == 'teacher':
        subject = session['subject']
        
        cursor = mysql.connection.cursor()
        cursor.execute('SELECT subject_id FROM subjects WHERE name = %s', (subject,))
        subject_data = cursor.fetchone()
        
        if subject_data:
            subject_id = subject_data['subject_id']
            
            reg_no = request.form['reg_no']
            marks = request.form['marks']
            
            cursor.execute('SELECT * FROM results WHERE reg_no = %s AND subject_id = %s', (reg_no, subject_id))
            existing = cursor.fetchone()
            
            if existing:
                cursor.execute('UPDATE results SET marks = %s WHERE reg_no = %s AND subject_id = %s', 
                             (marks, reg_no, subject_id))
            else:
                cursor.execute('INSERT INTO results (reg_no, subject_id, marks) VALUES (%s, %s, %s)', 
                             (reg_no, subject_id, marks))
            
            mysql.connection.commit()
            flash('Marks updated successfully', 'success')
        else:
            flash('Subject not found', 'danger')
        
        return redirect(url_for('teacher_dashboard'))
    else:
        return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)