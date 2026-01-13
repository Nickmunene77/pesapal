"""
Query executor that translates parsed queries to database operations
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from typing import List, Dict, Any, Optional
from query.parser import ParsedQuery, QueryType
from core.engine import DatabaseEngine
from core.schema import TableSchema, Column, Constraint, Index
from datatypes.data_types import ColumnType, DataType


class QueryExecutor:
    def __init__(self, engine: DatabaseEngine):
        self.engine = engine

    def execute(self, query: ParsedQuery) -> Any:
        """Execute a parsed query"""
        if query.query_type == QueryType.CREATE_TABLE:
            return self._execute_create_table(query)
        elif query.query_type == QueryType.INSERT:
            return self._execute_insert(query)
        elif query.query_type == QueryType.SELECT:
            return self._execute_select(query)
        elif query.query_type == QueryType.UPDATE:
            return self._execute_update(query)
        elif query.query_type == QueryType.DELETE:
            return self._execute_delete(query)
        elif query.query_type == QueryType.CREATE_INDEX:
            return self._execute_create_index(query)
        elif query.query_type == QueryType.DROP_TABLE:
            return self._execute_drop_table(query)
        else:
            raise ValueError(f"Unsupported query type: {query.query_type}")

    def _execute_create_table(self, query: ParsedQuery) -> str:
        """Execute CREATE TABLE query"""
        schema_data = query.schema_data

        # Build columns
        columns = {}
        constraints = []

        for col_data in schema_data['columns']:
            # Parse column type
            type_str = col_data['type']
            if type_str.upper().startswith('VARCHAR'):
                if '(' in type_str and ')' in type_str:
                    base_type, size_part = type_str.split('(', 1)
                    size = int(size_part.rstrip(')'))
                    col_type = ColumnType(DataType.VARCHAR, size)
                else:
                    col_type = ColumnType(DataType.VARCHAR, 255)  # Default size
            else:
                col_type = ColumnType(DataType(type_str.upper()))

            column = Column(
                name=col_data['name'],
                type=col_type,
                nullable=col_data['nullable'],
                default=col_data['default'],
                auto_increment=col_data['auto_increment']
            )
            columns[col_data['name']] = column

        # Build schema
        schema = TableSchema(
            name=schema_data['table_name'],
            columns=columns,
            constraints=constraints,
            indexes=[]
        )

        self.engine.create_table(schema)
        return f"Table '{schema_data['table_name']}' created successfully"

    def _execute_insert(self, query: ParsedQuery) -> str:
        """Execute INSERT query"""
        table_name = query.table_name
        columns = query.columns
        values = query.values

        # Build row dictionary
        if columns and len(columns) != len(values):
            raise ValueError("Number of columns and values must match")

        if columns:
            row = dict(zip(columns, values))
        else:
            # If no columns specified, assume all columns in order
            if table_name not in self.engine.schemas:
                self.engine._load_table_schema(table_name)
            schema = self.engine.schemas[table_name]
            all_columns = list(schema.columns.keys())
            if len(values) != len(all_columns):
                raise ValueError(f"Expected {len(all_columns)} values, got {len(values)}")
            row = dict(zip(all_columns, values))

        row_index = self.engine.insert_row(table_name, row)
        return f"Row inserted successfully at index {row_index}"

    def _execute_select(self, query: ParsedQuery) -> List[Dict[str, Any]]:
        """Execute SELECT query"""
        table_name = query.table_name
        columns = query.columns
        conditions = query.conditions
        join_table = query.join_table
        join_condition = query.join_condition

        if join_table and join_condition:
            # Perform JOIN operation
            rows = self._execute_join(table_name, join_table, join_condition, conditions, columns)
        else:
            # Simple SELECT from single table
            rows = self.engine.select_rows(table_name, conditions, columns if columns else None)

        return rows

    def _execute_join(self, left_table: str, right_table: str, join_condition: Dict[str, str],
                     conditions: Dict[str, Any], columns: List[str]) -> List[Dict[str, Any]]:
        """Execute JOIN operation (currently only INNER JOIN)"""
        # Get all rows from both tables
        left_rows = self.engine.select_rows(left_table, None, None)
        right_rows = self.engine.select_rows(right_table, None, None)

        # Perform inner join
        joined_rows = []

        left_col = join_condition.get('left_column')
        right_col = join_condition.get('right_column')

        if not left_col or not right_col:
            raise ValueError("Invalid JOIN condition")

        for left_row in left_rows:
            for right_row in right_rows:
                # Check join condition
                if left_row.get(left_col) == right_row.get(right_col):
                    # Create joined row with table prefixes to avoid column name conflicts
                    joined_row = {}

                    # Add left table columns
                    for key, value in left_row.items():
                        joined_row[f"{left_table}.{key}"] = value

                    # Add right table columns
                    for key, value in right_row.items():
                        joined_row[f"{right_table}.{key}"] = value

                    # Apply WHERE conditions if any
                    if conditions and not self._matches_conditions_for_join(joined_row, conditions):
                        continue

                    joined_rows.append(joined_row)

        # Select specific columns if requested
        if columns:
            result_rows = []
            for row in joined_rows:
                selected_row = {}
                for col in columns:
                    # For qualified column names like 'users.name', use as-is
                    if col in row:
                        selected_row[col] = row[col]
                    elif '.' not in col:
                        # For unqualified names, try both table prefixes
                        left_col_name = f"{left_table}.{col}"
                        right_col_name = f"{right_table}.{col}"
                        if left_col_name in row:
                            selected_row[col] = row[left_col_name]
                        elif right_col_name in row:
                            selected_row[col] = row[right_col_name]
                result_rows.append(selected_row)
            return result_rows

        return joined_rows

    def _matches_conditions_for_join(self, row: Dict[str, Any], conditions: Dict[str, Any]) -> bool:
        """Check if a joined row matches WHERE conditions"""
        for col, condition in conditions.items():
            if isinstance(condition, dict):
                expected_value = condition['value']
                operator = condition['operator']
            else:
                expected_value = condition
                operator = '='

            # Handle table.column references
            if '.' in col:
                actual_value = row.get(col)
            else:
                # Try to find column in either table
                actual_value = row.get(col)

            # For simplicity in JOIN, only support equality for now
            if operator == '=':
                if actual_value != expected_value:
                    return False
            else:
                # For other operators, skip filtering (not supported in JOIN WHERE)
                continue

        return True

    def _execute_update(self, query: ParsedQuery) -> str:
        """Execute UPDATE query"""
        table_name = query.table_name
        updates = query.updates
        conditions = query.conditions

        updated_count = self.engine.update_rows(table_name, updates, conditions)
        return f"{updated_count} row(s) updated"

    def _execute_delete(self, query: ParsedQuery) -> str:
        """Execute DELETE query"""
        table_name = query.table_name
        conditions = query.conditions

        deleted_count = self.engine.delete_rows(table_name, conditions)
        return f"{deleted_count} row(s) deleted"

    def _execute_create_index(self, query: ParsedQuery) -> str:
        """Execute CREATE INDEX query"""
        table_name = query.table_name
        index_name = query.index_name
        columns = query.columns
        unique = query.unique

        self.engine.create_index(table_name, index_name, columns, unique)
        index_type = "unique" if unique else "non-unique"
        return f"{index_type.capitalize()} index '{index_name}' created on {table_name}({', '.join(columns)})"

    def _execute_drop_table(self, query: ParsedQuery) -> str:
        """Execute DROP TABLE query"""
        table_name = query.table_name

        self.engine.drop_table(table_name)
        return f"Table '{table_name}' dropped successfully"
