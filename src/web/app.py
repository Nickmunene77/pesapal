"""
Web application demo for the RDBMS - Task Management System
"""
from flask import Flask, render_template, request, redirect, url_for, flash
import os
import sys
from pathlib import Path

# Add src to path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.engine import DatabaseEngine
from query.parser import SQLParser
from query.executor import QueryExecutor


app = Flask(__name__)
app.secret_key = 'pesapal_rdbms_demo_key'

# Global database connection
db_engine = None
db_parser = None
db_executor = None


def init_database(db_path: str):
    """Initialize database and create tables if needed"""
    global db_engine, db_parser, db_executor

    db_engine = DatabaseEngine(db_path)
    db_parser = SQLParser()
    db_executor = QueryExecutor(db_engine)

    # Create tasks table if it doesn't exist
    try:
        create_table_sql = """
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            title VARCHAR(200) NOT NULL,
            description VARCHAR(500),
            status VARCHAR(20) DEFAULT 'pending',
            priority VARCHAR(10) DEFAULT 'medium',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        parsed = db_parser.parse(create_table_sql)
        db_executor.execute(parsed)
        print("Tasks table created successfully")
    except Exception as e:
        print(f"Table might already exist: {e}")

    # Create users table for demo joins
    try:
        create_users_sql = """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL
        )
        """
        parsed = db_parser.parse(create_users_sql)
        db_executor.execute(parsed)
        print("Users table created successfully")

        # Insert some sample users
        insert_users = [
            "INSERT INTO users (name, email) VALUES ('Alice Johnson', 'alice@example.com')",
            "INSERT INTO users (name, email) VALUES ('Bob Smith', 'bob@example.com')",
            "INSERT INTO users (name, email) VALUES ('Carol Williams', 'carol@example.com')"
        ]
        for sql in insert_users:
            parsed = db_parser.parse(sql)
            db_executor.execute(parsed)
    except Exception as e:
        print(f"Users table setup: {e}")


@app.route('/')
def index():
    """Home page - list all tasks"""
    try:
        # Get all tasks
        select_sql = "SELECT * FROM tasks ORDER BY created_at DESC"
        parsed = db_parser.parse(select_sql)
        tasks = db_executor.execute(parsed)

        return render_template('index.html', tasks=tasks)
    except Exception as e:
        flash(f"Error loading tasks: {e}")
        return render_template('index.html', tasks=[])


@app.route('/task/new', methods=['GET', 'POST'])
def new_task():
    """Create new task"""
    if request.method == 'POST':
        title = request.form['title']
        description = request.form.get('description', '')
        status = request.form.get('status', 'pending')
        priority = request.form.get('priority', 'medium')

        try:
            insert_sql = f"""
            INSERT INTO tasks (title, description, status, priority)
            VALUES ('{title}', '{description}', '{status}', '{priority}')
            """
            parsed = db_parser.parse(insert_sql)
            result = db_executor.execute(parsed)

            flash("Task created successfully!")
            return redirect(url_for('index'))
        except Exception as e:
            flash(f"Error creating task: {e}")

    return render_template('task_form.html', task=None)


@app.route('/task/<int:task_id>/edit', methods=['GET', 'POST'])
def edit_task(task_id):
    """Edit existing task"""
    if request.method == 'POST':
        title = request.form['title']
        description = request.form.get('description', '')
        status = request.form.get('status', 'pending')
        priority = request.form.get('priority', 'medium')

        try:
            update_sql = f"""
            UPDATE tasks
            SET title = '{title}', description = '{description}',
                status = '{status}', priority = '{priority}'
            WHERE id = {task_id}
            """
            parsed = db_parser.parse(update_sql)
            result = db_executor.execute(parsed)

            flash("Task updated successfully!")
            return redirect(url_for('index'))
        except Exception as e:
            flash(f"Error updating task: {e}")

    # Get task data for editing
    try:
        select_sql = f"SELECT * FROM tasks WHERE id = {task_id}"
        parsed = db_parser.parse(select_sql)
        tasks = db_executor.execute(parsed)

        if not tasks:
            flash("Task not found")
            return redirect(url_for('index'))

        return render_template('task_form.html', task=tasks[0])
    except Exception as e:
        flash(f"Error loading task: {e}")
        return redirect(url_for('index'))


@app.route('/task/<int:task_id>/delete', methods=['POST'])
def delete_task(task_id):
    """Delete task"""
    try:
        delete_sql = f"DELETE FROM tasks WHERE id = {task_id}"
        parsed = db_parser.parse(delete_sql)
        result = db_executor.execute(parsed)

        flash("Task deleted successfully!")
    except Exception as e:
        flash(f"Error deleting task: {e}")

    return redirect(url_for('index'))


@app.route('/sql', methods=['GET', 'POST'])
def sql_interface():
    """Direct SQL interface for advanced users"""
    result = None
    error = None

    if request.method == 'POST':
        sql = request.form['sql'].strip()

        if sql:
            try:
                parsed = db_parser.parse(sql)
                result = db_executor.execute(parsed)

                if not isinstance(result, list):
                    flash(f"SQL executed: {result}")
                    result = None
            except Exception as e:
                error = str(e)

    return render_template('sql.html', result=result, error=error)


@app.route('/demo/join')
def demo_join():
    """Demonstrate JOIN operations"""
    try:
        # For demo purposes, let's create a task_assignments table
        try:
            create_assignments_sql = """
            CREATE TABLE task_assignments (
                id INTEGER PRIMARY KEY AUTO_INCREMENT,
                task_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL
            )
            """
            parsed = db_parser.parse(create_assignments_sql)
            db_executor.execute(parsed)

            # Insert some sample assignments
            assignments = [
                "INSERT INTO task_assignments (task_id, user_id) VALUES (1, 1)",
                "INSERT INTO task_assignments (task_id, user_id) VALUES (2, 2)",
                "INSERT INTO task_assignments (task_id, user_id) VALUES (3, 3)"
            ]
            for sql in assignments:
                try:
                    parsed = db_parser.parse(sql)
                    db_executor.execute(parsed)
                except:
                    pass  # Ignore if tasks don't exist
        except:
            pass  # Table might already exist

        # Perform JOIN query
        join_sql = """
        SELECT tasks.title, tasks.status, users.name, users.email
        FROM tasks
        JOIN task_assignments ON tasks.id = task_assignments.task_id
        JOIN users ON task_assignments.user_id = users.id
        """
        parsed = db_parser.parse(join_sql)
        results = db_executor.execute(parsed)

        return render_template('join_demo.html', results=results)
    except Exception as e:
        flash(f"Error in JOIN demo: {e}")
        return render_template('join_demo.html', results=[])


def start_web_app(db_path: str):
    """Start the web application"""
    # Initialize database
    init_database(db_path)

    # Set template folder
    template_dir = Path(__file__).parent / 'templates'
    app.template_folder = str(template_dir)

    # Run the app
    app.run(debug=True, host='0.0.0.0', port=5000)
