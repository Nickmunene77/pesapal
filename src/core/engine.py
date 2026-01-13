"""
Core database engine handling CRUD operations and constraints
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from typing import Dict, List, Any, Optional, Set
from core.schema import TableSchema, Constraint
from storage.storage import Database, TableStorage
from storage.indexing import IndexManager
import copy


class DatabaseEngine:
    def __init__(self, db_path: str):
        self.database = Database(db_path)
        self.schemas: Dict[str, TableSchema] = {}
        self.index_managers: Dict[str, IndexManager] = {}

    def create_table(self, schema: TableSchema) -> None:
        """Create a new table"""
        if self.database.table_exists(schema.name):
            raise ValueError(f"Table '{schema.name}' already exists")

        # Validate schema
        schema.__post_init__()

        # Save schema
        table_storage = self.database.get_table(schema.name)
        table_storage.save_schema(schema)

        # Initialize empty data file
        table_storage.save_data([])

        # Store schema in memory
        self.schemas[schema.name] = schema

        # Initialize index manager
        self.index_managers[schema.name] = IndexManager(table_storage)

        # Create indexes for constraints
        self._create_constraint_indexes(schema)

    def drop_table(self, table_name: str) -> None:
        """Drop a table"""
        if not self.database.table_exists(table_name):
            raise ValueError(f"Table '{table_name}' does not exist")

        # Remove from memory
        if table_name in self.schemas:
            del self.schemas[table_name]
        if table_name in self.index_managers:
            del self.index_managers[table_name]

        # Delete files
        table_storage = self.database.get_table(table_name)
        table_storage.delete_table()

    def insert_row(self, table_name: str, row: Dict[str, Any]) -> int:
        """Insert a row into a table"""
        if table_name not in self.schemas:
            self._load_table_schema(table_name)

        schema = self.schemas[table_name]
        table_storage = self.database.get_table(table_name)
        index_manager = self.index_managers[table_name]

        # Validate and convert row
        schema.validate_row(row)
        converted_row = schema.convert_row(row)

        # Handle auto-increment columns
        self._handle_auto_increment(schema, converted_row, table_storage)

        # Check unique constraints
        self._check_unique_constraints(schema, converted_row, table_storage)

        # Add row
        rows = table_storage.load_data()
        row_index = len(rows)
        rows.append(converted_row)
        table_storage.save_data(rows)

        # Update indexes
        index_manager.add_row(converted_row, row_index)

        return row_index

    def select_rows(self, table_name: str, conditions: Optional[Dict[str, Any]] = None,
                   columns: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Select rows from a table"""
        if table_name not in self.schemas:
            self._load_table_schema(table_name)

        table_storage = self.database.get_table(table_name)
        index_manager = self.index_managers[table_name]

        rows = table_storage.load_data()

        # Apply conditions
        if conditions:
            matching_indices = index_manager.find_rows(conditions)
            if matching_indices:
                rows = [rows[i] for i in matching_indices if i < len(rows)]
            else:
                # Fallback to full scan if no index matches
                rows = [row for row in rows if self._matches_conditions(row, conditions)]

        # Select specific columns
        if columns:
            rows = [{col: row.get(col) for col in columns if col in row} for row in rows]

        return rows

    def update_rows(self, table_name: str, updates: Dict[str, Any],
                   conditions: Optional[Dict[str, Any]] = None) -> int:
        """Update rows in a table"""
        if table_name not in self.schemas:
            self._load_table_schema(table_name)

        schema = self.schemas[table_name]
        table_storage = self.database.get_table(table_name)
        index_manager = self.index_managers[table_name]

        rows = table_storage.load_data()
        updated_count = 0

        # Find rows to update
        if conditions:
            indices_to_update = []
            for i, row in enumerate(rows):
                if self._matches_conditions(row, conditions):
                    indices_to_update.append(i)
        else:
            indices_to_update = list(range(len(rows)))

        # Update rows
        for i in indices_to_update:
            old_row = copy.deepcopy(rows[i])
            new_row = copy.deepcopy(rows[i])

            # Apply updates
            for col, value in updates.items():
                if col in schema.columns:
                    schema.columns[col].type.validate(value)
                    new_row[col] = schema.columns[col].type.convert(value)

            # Check unique constraints
            self._check_unique_constraints(schema, new_row, table_storage, exclude_index=i)

            # Update the row
            rows[i] = new_row
            index_manager.update_row(old_row, new_row, i)
            updated_count += 1

        if updated_count > 0:
            table_storage.save_data(rows)

        return updated_count

    def delete_rows(self, table_name: str, conditions: Optional[Dict[str, Any]] = None) -> int:
        """Delete rows from a table"""
        if table_name not in self.schemas:
            self._load_table_schema(table_name)

        table_storage = self.database.get_table(table_name)
        index_manager = self.index_managers[table_name]

        rows = table_storage.load_data()
        indices_to_delete = set()

        # Find rows to delete
        for i, row in enumerate(rows):
            if not conditions or self._matches_conditions(row, conditions):
                indices_to_delete.add(i)

        if not indices_to_delete:
            return 0

        # Delete rows (in reverse order to maintain indices)
        deleted_count = 0
        for i in sorted(indices_to_delete, reverse=True):
            row = rows.pop(i)
            index_manager.remove_row(row, i)
            deleted_count += 1

        table_storage.save_data(rows)
        return deleted_count

    def create_index(self, table_name: str, index_name: str, columns: List[str], unique: bool = False) -> None:
        """Create an index on a table"""
        if table_name not in self.index_managers:
            self._load_table_schema(table_name)

        index_manager = self.index_managers[table_name]
        index_manager.create_index(index_name, columns, unique)

        # Update schema
        schema = self.schemas[table_name]
        from .schema import Index
        schema.indexes.append(Index(index_name, table_name, columns, unique))

        # Save updated schema
        table_storage = self.database.get_table(table_name)
        table_storage.save_schema(schema)

    def _load_table_schema(self, table_name: str) -> None:
        """Load table schema from disk"""
        table_storage = self.database.get_table(table_name)
        schema = table_storage.load_schema()

        if not schema:
            raise ValueError(f"Table '{table_name}' does not exist")

        self.schemas[table_name] = schema
        self.index_managers[table_name] = IndexManager(table_storage)

    def _matches_conditions(self, row: Dict[str, Any], conditions: Dict[str, Any]) -> bool:
        """Check if a row matches the given conditions"""
        for col, condition in conditions.items():
            if isinstance(condition, dict):
                # New format: {'value': value, 'operator': operator}
                expected_value = condition['value']
                operator = condition['operator']
            else:
                # Old format: just the value (equality)
                expected_value = condition
                operator = '='

            actual_value = row.get(col)

            if operator == '=':
                if actual_value != expected_value:
                    return False
            elif operator == '!=':
                if actual_value == expected_value:
                    return False
            elif operator == '>':
                if actual_value is None or expected_value is None or actual_value <= expected_value:
                    return False
            elif operator == '<':
                if actual_value is None or expected_value is None or actual_value >= expected_value:
                    return False
            elif operator == '>=':
                if actual_value is None or expected_value is None or actual_value < expected_value:
                    return False
            elif operator == '<=':
                if actual_value is None or expected_value is None or actual_value > expected_value:
                    return False

        return True

    def _handle_auto_increment(self, schema: TableSchema, row: Dict[str, Any], table_storage: TableStorage) -> None:
        """Handle auto-increment columns"""
        for col_name, column in schema.columns.items():
            if column.auto_increment and col_name not in row:
                # Find the maximum value for this column
                rows = table_storage.load_data()
                max_value = 0
                for r in rows:
                    if col_name in r and isinstance(r[col_name], int):
                        max_value = max(max_value, r[col_name])
                row[col_name] = max_value + 1

    def _check_unique_constraints(self, schema: TableSchema, row: Dict[str, Any],
                                table_storage: TableStorage, exclude_index: int = None) -> None:
        """Check unique constraints"""
        existing_rows = table_storage.load_data()

        for constraint in schema.get_unique_constraints():
            # Get values for constraint columns
            constraint_values = []
            for col in constraint.columns:
                constraint_values.append(row.get(col))

            # Check against existing rows
            for i, existing_row in enumerate(existing_rows):
                if exclude_index is not None and i == exclude_index:
                    continue

                existing_values = []
                for col in constraint.columns:
                    existing_values.append(existing_row.get(col))

                if constraint_values == existing_values:
                    raise ValueError(f"Unique constraint '{constraint.name}' violated")

    def _create_constraint_indexes(self, schema: TableSchema) -> None:
        """Create indexes for constraints"""
        index_manager = self.index_managers[schema.name]

        # Create indexes for unique constraints
        for constraint in schema.get_unique_constraints():
            index_name = f"idx_{schema.name}_{constraint.name}"
            index_manager.create_index(index_name, constraint.columns, unique=True)
