"""
File-based storage layer for the RDBMS
"""
import sys
import os
import json
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from typing import Dict, List, Any, Optional
from pathlib import Path
from core.schema import TableSchema, Column, Constraint, Index


class TableStorage:
    def __init__(self, db_path: str, table_name: str):
        self.db_path = Path(db_path)
        self.table_name = table_name
        self.schema_file = self.db_path / f"{table_name}.schema.json"
        self.data_file = self.db_path / f"{table_name}.data.json"
        self.indexes_dir = self.db_path / f"{table_name}_indexes"

        # Ensure directories exist
        self.db_path.mkdir(exist_ok=True)
        self.indexes_dir.mkdir(exist_ok=True)

    def save_schema(self, schema: TableSchema) -> None:
        """Save table schema to file"""
        schema_data = {
            'name': schema.name,
            'columns': {
                name: {
                    'type': str(col.type),
                    'nullable': col.nullable,
                    'default': col.default,
                    'auto_increment': col.auto_increment
                } for name, col in schema.columns.items()
            },
            'constraints': [
                {
                    'name': c.name,
                    'type': c.type,
                    'columns': c.columns,
                    'referenced_table': c.referenced_table,
                    'referenced_columns': c.referenced_columns
                } for c in schema.constraints
            ],
            'indexes': [
                {
                    'name': idx.name,
                    'columns': idx.columns,
                    'unique': idx.unique
                } for idx in schema.indexes
            ]
        }

        with open(self.schema_file, 'w') as f:
            json.dump(schema_data, f, indent=2)

    def load_schema(self) -> Optional[TableSchema]:
        """Load table schema from file"""
        if not self.schema_file.exists():
            return None

        with open(self.schema_file, 'r') as f:
            schema_data = json.load(f)

        from datatypes.data_types import ColumnType

        columns = {}
        for name, col_data in schema_data['columns'].items():
            columns[name] = Column(
                name=name,
                type=ColumnType.from_string(col_data['type']),
                nullable=col_data['nullable'],
                default=col_data['default'],
                auto_increment=col_data['auto_increment']
            )

        constraints = []
        for c_data in schema_data['constraints']:
            constraints.append(Constraint(
                name=c_data['name'],
                type=c_data['type'],
                columns=c_data['columns'],
                referenced_table=c_data.get('referenced_table'),
                referenced_columns=c_data.get('referenced_columns')
            ))

        indexes = []
        for idx_data in schema_data['indexes']:
            indexes.append(Index(
                name=idx_data['name'],
                table=schema_data['name'],
                columns=idx_data['columns'],
                unique=idx_data['unique']
            ))

        return TableSchema(
            name=schema_data['name'],
            columns=columns,
            constraints=constraints,
            indexes=indexes
        )

    def save_data(self, rows: List[Dict[str, Any]]) -> None:
        """Save table data to file"""
        with open(self.data_file, 'w') as f:
            json.dump(rows, f, indent=2, default=str)

    def load_data(self) -> List[Dict[str, Any]]:
        """Load table data from file"""
        if not self.data_file.exists():
            return []

        with open(self.data_file, 'r') as f:
            return json.load(f)

    def append_row(self, row: Dict[str, Any]) -> None:
        """Append a single row to the data file"""
        rows = self.load_data()
        rows.append(row)
        self.save_data(rows)

    def update_row(self, row_index: int, row: Dict[str, Any]) -> None:
        """Update a specific row"""
        rows = self.load_data()
        if 0 <= row_index < len(rows):
            rows[row_index] = row
            self.save_data(rows)

    def delete_row(self, row_index: int) -> None:
        """Delete a specific row"""
        rows = self.load_data()
        if 0 <= row_index < len(rows):
            rows.pop(row_index)
            self.save_data(rows)

    def save_index(self, index_name: str, index_data: Dict[str, List[int]]) -> None:
        """Save index data to file"""
        index_file = self.indexes_dir / f"{index_name}.json"
        with open(index_file, 'w') as f:
            json.dump(index_data, f, indent=2)

    def load_index(self, index_name: str) -> Dict[str, List[int]]:
        """Load index data from file"""
        index_file = self.indexes_dir / f"{index_name}.json"
        if not index_file.exists():
            return {}

        with open(index_file, 'r') as f:
            return json.load(f)

    def delete_table(self) -> None:
        """Delete all table files"""
        if self.schema_file.exists():
            self.schema_file.unlink()
        if self.data_file.exists():
            self.data_file.unlink()

        # Delete all index files
        for index_file in self.indexes_dir.glob("*.json"):
            index_file.unlink()

        if self.indexes_dir.exists():
            self.indexes_dir.rmdir()


class Database:
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.mkdir(exist_ok=True)
        self.tables: Dict[str, TableStorage] = {}

    def get_table(self, table_name: str) -> TableStorage:
        """Get or create table storage"""
        if table_name not in self.tables:
            self.tables[table_name] = TableStorage(self.db_path, table_name)
        return self.tables[table_name]

    def list_tables(self) -> List[str]:
        """List all tables in the database"""
        tables = []
        for schema_file in self.db_path.glob("*.schema.json"):
            table_name = schema_file.stem
            tables.append(table_name)
        return tables

    def table_exists(self, table_name: str) -> bool:
        """Check if table exists"""
        return (self.db_path / f"{table_name}.schema.json").exists()
