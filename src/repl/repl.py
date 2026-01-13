"""
Interactive REPL (Read-Eval-Print Loop) for the RDBMS
"""
import sys
import os
from pathlib import Path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.engine import DatabaseEngine
from query.parser import SQLParser
from query.executor import QueryExecutor
from query.parser import QueryType


class RDBMSRepl:
    def __init__(self, db_path: str = "rdbms_db"):
        self.db_path = db_path
        self.engine = DatabaseEngine(db_path)
        self.parser = SQLParser()
        self.executor = QueryExecutor(self.engine)
        self.running = False

    def start(self):
        """Start the REPL"""
        self.running = True
        print("=" * 50)
        print("Welcome to Pesapal RDBMS!")
        print("Type SQL commands or 'help' for help, 'quit' to exit")
        print("=" * 50)

        while self.running:
            try:
                # Get user input
                user_input = input("rdbms> ").strip()

                if not user_input:
                    continue

                # Handle special commands
                if user_input.lower() in ['quit', 'exit', '\\q']:
                    self.running = False
                    print("Goodbye!")
                    break
                elif user_input.lower() in ['help', '\\h', '?']:
                    self._show_help()
                    continue
                elif user_input.lower() in ['tables', '\\t']:
                    self._show_tables()
                    continue
                elif user_input.lower() in ['clear', '\\c']:
                    os.system('cls' if os.name == 'nt' else 'clear')
                    continue

                # Execute SQL command
                self._execute_sql(user_input)

            except KeyboardInterrupt:
                print("\nUse 'quit' to exit properly.")
            except EOFError:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")

    def _execute_sql(self, sql: str):
        """Execute SQL command"""
        try:
            # Parse the query
            parsed_query = self.parser.parse(sql)

            # Execute the query
            result = self.executor.execute(parsed_query)

            # Display result
            self._display_result(result, parsed_query.query_type)

        except Exception as e:
            print(f"SQL Error: {e}")

    def _display_result(self, result, query_type: QueryType):
        """Display query result"""
        if query_type == QueryType.SELECT:
            if not result:
                print("No results found.")
                return

            # Display as table
            if result:
                # Get column names from first row
                columns = list(result[0].keys())

                # Calculate column widths
                col_widths = {}
                for col in columns:
                    col_widths[col] = max(len(col), max(len(str(row.get(col, ''))) for row in result))

                # Print header
                header = " | ".join(col.ljust(col_widths[col]) for col in columns)
                print(header)
                print("-" * len(header))

                # Print rows
                for row in result:
                    row_str = " | ".join(str(row.get(col, '')).ljust(col_widths[col]) for col in columns)
                    print(row_str)

                print(f"\n{len(result)} row(s) returned.")

        else:
            # For non-SELECT queries, just print the result message
            print(result)

    def _show_help(self):
        """Show help information"""
        help_text = """
Pesapal RDBMS Commands:

SQL Commands:
  CREATE TABLE table_name (column definitions...)
  INSERT INTO table_name [columns] VALUES (values...)
  SELECT [columns] FROM table_name [WHERE conditions]
  UPDATE table_name SET updates [WHERE conditions]
  DELETE FROM table_name [WHERE conditions]
  CREATE [UNIQUE] INDEX index_name ON table_name (columns)
  DROP TABLE table_name

Special Commands:
  help, \\h, ?    - Show this help
  tables, \\t     - List all tables
  clear, \\c      - Clear screen
  quit, exit, \\q - Exit REPL

Examples:
  CREATE TABLE users (id INTEGER PRIMARY KEY AUTO_INCREMENT, name VARCHAR(100) NOT NULL, email VARCHAR(255) UNIQUE);
  INSERT INTO users (name, email) VALUES ('John Doe', 'john@example.com');
  SELECT * FROM users WHERE name = 'John Doe';
  UPDATE users SET email = 'john.doe@example.com' WHERE id = 1;
  DELETE FROM users WHERE id = 1;
  CREATE INDEX idx_users_email ON users (email);
        """
        print(help_text)

    def _show_tables(self):
        """Show list of tables"""
        try:
            tables = self.engine.database.list_tables()
            if not tables:
                print("No tables found.")
            else:
                print("Tables:")
                for table in tables:
                    print(f"  {table}")
        except Exception as e:
            print(f"Error listing tables: {e}")


def main():
    """Main entry point for REPL"""
    import argparse

    parser = argparse.ArgumentParser(description='Pesapal RDBMS REPL')
    parser.add_argument('--db', default='rdbms_db', help='Database directory path')
    args = parser.parse_args()

    # Create database directory if it doesn't exist
    Path(args.db).mkdir(exist_ok=True)

    # Start REPL
    repl = RDBMSRepl(args.db)
    repl.start()


if __name__ == "__main__":
    main()
