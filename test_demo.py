#!/usr/bin/env python3
"""
Demo script for the Pesapal RDBMS implementation
"""
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from core.engine import DatabaseEngine
from query.parser import SQLParser
from query.executor import QueryExecutor


def main():
    print("=== Pesapal RDBMS Demo ===\n")

    # Initialize database
    db_path = "demo_db"
    engine = DatabaseEngine(db_path)
    parser = SQLParser()
    executor = QueryExecutor(engine)

    print("1. Creating tables...")

    # Create users table
    create_users_sql = """
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTO_INCREMENT,
        name VARCHAR(100) NOT NULL,
        email VARCHAR(255) UNIQUE NOT NULL,
        age INTEGER
    )
    """
    parsed = parser.parse(create_users_sql)
    result = executor.execute(parsed)
    print(f"✓ {result}")

    # Create tasks table
    create_tasks_sql = """
    CREATE TABLE tasks (
        id INTEGER PRIMARY KEY AUTO_INCREMENT,
        title VARCHAR(200) NOT NULL,
        description VARCHAR(500),
        status VARCHAR(20) DEFAULT 'pending',
        user_id INTEGER
    )
    """
    parsed = parser.parse(create_tasks_sql)
    result = executor.execute(parsed)
    print(f"✓ {result}")

    print("\n2. Inserting data...")

    # Insert users
    users_data = [
        ("Alice Johnson", "alice@example.com", 28),
        ("Bob Smith", "bob@example.com", 34),
        ("Carol Williams", "carol@example.com", 26)
    ]

    for name, email, age in users_data:
        insert_sql = f"INSERT INTO users (name, email, age) VALUES ('{name}', '{email}', {age})"
        parsed = parser.parse(insert_sql)
        result = executor.execute(parsed)
        print(f"✓ Inserted user: {name}")

    # Insert tasks
    tasks_data = [
        ("Complete project proposal", "Write and submit the Q1 project proposal", "in_progress", 1),
        ("Review code changes", "Review pull requests for the new feature", "pending", 2),
        ("Update documentation", "Update API documentation with new endpoints", "completed", 3)
    ]

    for title, desc, status, user_id in tasks_data:
        insert_sql = f"INSERT INTO tasks (title, description, status, user_id) VALUES ('{title}', '{desc}', '{status}', {user_id})"
        parsed = parser.parse(insert_sql)
        result = executor.execute(parsed)
        print(f"✓ Inserted task: {title}")

    print("\n3. Creating indexes...")

    # Create indexes
    index_sql = "CREATE INDEX idx_tasks_status ON tasks (status)"
    parsed = parser.parse(index_sql)
    result = executor.execute(parsed)
    print(f"✓ {result}")

    print("\n4. Querying data...")

    # Select all users
    select_sql = "SELECT * FROM users"
    parsed = parser.parse(select_sql)
    users = executor.execute(parsed)
    print("Users:")
    for user in users:
        print(f"  - {user['name']} ({user['email']}) - Age: {user['age']}")

    # Select tasks with WHERE condition
    select_sql = "SELECT * FROM tasks WHERE status = 'pending'"
    parsed = parser.parse(select_sql)
    tasks = executor.execute(parsed)
    print(f"\nPending tasks: {len(tasks)}")
    for task in tasks:
        print(f"  - {task['title']} ({task['status']})")

    print("\n5. Demonstrating JOIN...")

    # JOIN query
    join_sql = """
    SELECT users.name, tasks.title, tasks.status
    FROM users
    JOIN tasks ON users.id = tasks.user_id
    """
    parsed = parser.parse(join_sql)
    results = executor.execute(parsed)
    print("Task assignments:")
    print(f"Found {len(results)} results")
    if results:
        print(f"First result keys: {list(results[0].keys())}")
        print(f"First result: {results[0]}")
    for result in results:
        # Use the correct key names
        user_name_key = None
        task_title_key = None
        task_status_key = None
        for key in result.keys():
            if key.endswith('.name'):
                user_name_key = key
            elif key.endswith('.title'):
                task_title_key = key
            elif key.endswith('.status'):
                task_status_key = key
        if user_name_key and task_title_key and task_status_key:
            print(f"  - {result[user_name_key]}: {result[task_title_key]} ({result[task_status_key]})")

    print("\n6. Updating data...")

    # Update a task
    update_sql = "UPDATE tasks SET status = 'completed' WHERE id = 3"
    parsed = parser.parse(update_sql)
    result = executor.execute(parsed)
    print(f"✓ {result}")

    print("\n7. Deleting data...")

    # Delete a user (this will work since no foreign key constraints)
    delete_sql = "DELETE FROM users WHERE name = 'Alice Johnson'"
    parsed = parser.parse(delete_sql)
    result = executor.execute(parsed)
    print(f"✓ {result}")

    print("\n=== Demo completed successfully! ===")
    print(f"Database files created in: {db_path}/")


if __name__ == "__main__":
    main()
