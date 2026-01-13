# Pesapal Junior Dev Challenge 2026 - RDBMS Implementation

A complete, from-scratch implementation of a Relational Database Management System (RDBMS) with SQL-like interface and web demo.

## Features

### Core RDBMS Features
- **Data Types**: INTEGER, VARCHAR(n), BOOLEAN, DATE, DATETIME, FLOAT
- **Table Management**: CREATE TABLE with column definitions, constraints, and indexes
- **CRUD Operations**: Full Create, Read, Update, Delete functionality
- **Constraints**: Primary keys, unique constraints, NOT NULL, auto-increment
- **Indexing**: Basic B-tree style indexing for fast lookups
- **JOIN Operations**: INNER JOIN support for multi-table queries
- **SQL-like Interface**: Custom parser for SQL-like syntax

### Interfaces
- **Interactive REPL**: Command-line interface for direct SQL execution
- **Web Application**: Task management demo showcasing CRUD operations
- **File-based Storage**: JSON-based persistent storage

## Project Structure

```
src/
├── core/           # Core database engine
│   ├── data_types.py    # Data type definitions
│   ├── schema.py        # Table schema and constraints
│   └── engine.py        # Main database engine
├── storage/        # Storage layer
│   ├── storage.py       # File-based storage
│   └── indexing.py      # Indexing system
├── query/          # Query processing
│   ├── parser.py        # SQL-like parser
│   └── executor.py      # Query executor
├── repl/           # Command-line interface
│   └── repl.py          # Interactive REPL
├── web/            # Web application demo
│   ├── app.py           # Flask web app
│   └── templates/       # HTML templates
└── main.py         # Main entry point
```

## Installation & Usage

### Prerequisites
- Python 3.8+
- Flask (for web demo)

### Installation
```bash
pip install -r requirements.txt
```

### Running the REPL
```bash
python -m src.main
```

### Running the Web Demo
```bash
python -m src.main --web
```

The web application will be available at `http://localhost:5000`

## SQL Syntax Examples

### Creating Tables
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE,
    age INTEGER,
    active BOOLEAN DEFAULT true
);
```

### CRUD Operations
```sql
-- Insert
INSERT INTO users (name, email, age) VALUES ('John Doe', 'john@example.com', 30);

-- Select
SELECT * FROM users WHERE age > 25;
SELECT name, email FROM users WHERE active = true;

-- Update
UPDATE users SET age = 31 WHERE id = 1;

-- Delete
DELETE FROM users WHERE age < 18;
```

### Indexing
```sql
CREATE INDEX idx_users_email ON users (email);
CREATE UNIQUE INDEX idx_users_name ON users (name);
```

### JOIN Operations
```sql
SELECT users.name, tasks.title, tasks.status
FROM users
JOIN task_assignments ON users.id = task_assignments.user_id
JOIN tasks ON task_assignments.task_id = tasks.id;
```

## Web Demo Features

The web application demonstrates:
- Task creation, editing, and deletion
- Task status management (pending, in progress, completed)
- Priority levels (low, medium, high)
- Direct SQL interface for advanced queries
- JOIN operations demo with task assignments

## Technical Implementation Details

### Storage Layer
- **File-based**: Uses JSON files for schema and data storage
- **Schema files**: `table_name.schema.json` - stores table structure
- **Data files**: `table_name.data.json` - stores table rows
- **Index files**: `table_name_indexes/index_name.json` - stores indexes

### Indexing System
- **In-memory indexes**: Built on table load, persisted to disk
- **Composite keys**: Support for multi-column indexes
- **Unique constraints**: Automatic index creation for unique columns

### Query Processing
- **Parser**: Custom SQL-like syntax parser
- **Executor**: Translates parsed queries to database operations
- **JOIN support**: Nested loop join implementation

### Constraints & Validation
- **Primary keys**: Auto-increment support, uniqueness enforcement
- **Unique constraints**: Prevents duplicate values
- **NOT NULL**: Enforces required fields
- **Data type validation**: Ensures data integrity

## Performance Characteristics

- **Indexing**: O(log n) lookup for indexed columns
- **Full scans**: O(n) for unindexed queries
- **JOINs**: O(n*m) nested loop implementation
- **Storage**: JSON serialization (not optimized for large datasets)

## Limitations

- **Single-threaded**: No concurrency support
- **Memory-bound**: Loads entire tables into memory
- **Basic JOINs**: Only INNER JOIN implemented
- **No transactions**: ACID compliance not implemented
- **Limited data types**: Basic set of SQL data types

## Future Enhancements

- **Query optimization**: Cost-based query planner
- **Transactions**: ACID compliance with WAL
- **Concurrency**: Multi-version concurrency control
- **Advanced JOINs**: LEFT/RIGHT/FULL OUTER JOINs
- **Views**: Virtual tables support
- **Triggers**: Event-driven actions

## Credits

Built from scratch for the Pesapal Junior Dev Challenge 2026. All code is original and not based on existing RDBMS implementations.

---

**Note**: This is a learning project demonstrating RDBMS concepts. For production use, consider established databases like PostgreSQL, MySQL, or SQLite.
# pesapal
