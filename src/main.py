"""
Main entry point for the Pesapal RDBMS
"""
import sys
import argparse
from pathlib import Path
from .repl.repl import RDBMSRepl


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Pesapal RDBMS - A simple relational database management system',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.main                    # Start REPL with default database
  python -m src.main --db mydb         # Start REPL with custom database
  python -m src.main --web             # Start web demo
        """
    )

    parser.add_argument('--db', default='rdbms_db',
                       help='Database directory path (default: rdbms_db)')
    parser.add_argument('--web', action='store_true',
                       help='Start web application demo instead of REPL')

    args = parser.parse_args()

    # Create database directory if it doesn't exist
    Path(args.db).mkdir(exist_ok=True)

    if args.web:
        # Start web application
        from .web.app import start_web_app
        print(f"Starting web application with database: {args.db}")
        start_web_app(args.db)
    else:
        # Start REPL
        repl = RDBMSRepl(args.db)
        repl.start()


if __name__ == "__main__":
    main()
