"""
SQL-like query parser and executor
"""
import re
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum


class QueryType(Enum):
    CREATE_TABLE = "CREATE_TABLE"
    INSERT = "INSERT"
    SELECT = "SELECT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    CREATE_INDEX = "CREATE_INDEX"
    DROP_TABLE = "DROP_TABLE"


class ParsedQuery:
    def __init__(self, query_type: QueryType, **kwargs):
        self.query_type = query_type
        self.table_name = kwargs.get('table_name')
        self.columns = kwargs.get('columns', [])
        self.values = kwargs.get('values', [])
        self.conditions = kwargs.get('conditions', {})
        self.updates = kwargs.get('updates', {})
        self.index_name = kwargs.get('index_name')
        self.unique = kwargs.get('unique', False)
        self.schema_data = kwargs.get('schema_data')
        self.join_table = kwargs.get('join_table')
        self.join_condition = kwargs.get('join_condition')


class SQLParser:
    def __init__(self):
        # SQL patterns
        self.create_table_pattern = re.compile(
            r'CREATE\s+TABLE\s+(\w+)\s*\((.+)\)',
            re.IGNORECASE | re.DOTALL
        )

        self.insert_pattern = re.compile(
            r'INSERT\s+INTO\s+(\w+)\s*(?:\(([^)]+)\))?\s*VALUES\s*\(([^)]+)\)',
            re.IGNORECASE
        )

        self.select_pattern = re.compile(
            r'SELECT\s+(.+?)\s+FROM\s+(\w+)(?:\s+WHERE\s+(.+?))?(?:\s+JOIN\s+(.+?)\s+ON\s+(.+?))?\s*$',
            re.IGNORECASE | re.DOTALL
        )

        self.update_pattern = re.compile(
            r'UPDATE\s+(\w+)\s+SET\s+(.+?)(?:\s+WHERE\s+(.+?))?\s*$',
            re.IGNORECASE | re.DOTALL
        )

        self.delete_pattern = re.compile(
            r'DELETE\s+FROM\s+(\w+)(?:\s+WHERE\s+(.+))?',
            re.IGNORECASE | re.DOTALL
        )

        self.create_index_pattern = re.compile(
            r'CREATE\s+(UNIQUE\s+)?INDEX\s+(\w+)\s+ON\s+(\w+)\s*\(([^)]+)\)',
            re.IGNORECASE
        )

        self.drop_table_pattern = re.compile(
            r'DROP\s+TABLE\s+(\w+)',
            re.IGNORECASE
        )

    def parse(self, sql: str) -> ParsedQuery:
        """Parse SQL query into ParsedQuery object"""
        sql = sql.strip()

        # Try different query types
        if sql.upper().startswith('CREATE TABLE'):
            return self._parse_create_table(sql)
        elif sql.upper().startswith('INSERT'):
            return self._parse_insert(sql)
        elif sql.upper().startswith('SELECT'):
            return self._parse_select(sql)
        elif sql.upper().startswith('UPDATE'):
            return self._parse_update(sql)
        elif sql.upper().startswith('DELETE'):
            return self._parse_delete(sql)
        elif sql.upper().startswith('CREATE INDEX'):
            return self._parse_create_index(sql)
        elif sql.upper().startswith('DROP TABLE'):
            return self._parse_drop_table(sql)
        else:
            raise ValueError(f"Unsupported SQL query: {sql}")

    def _parse_create_table(self, sql: str) -> ParsedQuery:
        """Parse CREATE TABLE statement"""
        match = self.create_table_pattern.match(sql)
        if not match:
            raise ValueError("Invalid CREATE TABLE syntax")

        table_name = match.group(1)
        columns_str = match.group(2)

        # Parse column definitions
        columns = self._parse_column_definitions(columns_str)

        # Extract constraints and indexes
        schema_data = {
            'table_name': table_name,
            'columns': columns,
            'constraints': [],
            'indexes': []
        }

        # Look for constraints in column definitions
        for col_def in columns:
            if 'PRIMARY KEY' in col_def.get('constraints', []):
                schema_data['constraints'].append({
                    'name': f'pk_{table_name}_{col_def["name"]}',
                    'type': 'PRIMARY KEY',
                    'columns': [col_def['name']]
                })

        return ParsedQuery(QueryType.CREATE_TABLE, schema_data=schema_data)

    def _parse_column_definitions(self, columns_str: str) -> List[Dict[str, Any]]:
        """Parse column definitions from CREATE TABLE"""
        columns = []
        # Split by commas, but be careful with function calls
        parts = self._split_by_comma(columns_str)

        for part in parts:
            part = part.strip()
            if not part:
                continue

            # Parse column definition: name type [constraints]
            tokens = part.split()
            if len(tokens) < 2:
                continue

            col_name = tokens[0]
            col_type = tokens[1]

            # Handle VARCHAR(size)
            if col_type.upper() == 'VARCHAR' and len(tokens) > 2:
                if tokens[2].startswith('(') and tokens[2].endswith(')'):
                    col_type = f'VARCHAR{tokens[2]}'
                    tokens = tokens[3:]
                else:
                    tokens = tokens[2:]
            else:
                tokens = tokens[2:]

            # Parse constraints
            constraints = []
            nullable = True
            default = None
            auto_increment = False

            i = 0
            while i < len(tokens):
                token = tokens[i].upper()
                if token == 'NOT':
                    if i + 1 < len(tokens) and tokens[i + 1].upper() == 'NULL':
                        nullable = False
                        i += 2
                    else:
                        i += 1
                elif token == 'NULL':
                    nullable = True
                    i += 1
                elif token == 'PRIMARY':
                    if i + 1 < len(tokens) and tokens[i + 1].upper() == 'KEY':
                        constraints.append('PRIMARY KEY')
                        nullable = False
                        i += 2
                    else:
                        i += 1
                elif token == 'AUTO_INCREMENT':
                    auto_increment = True
                    i += 1
                elif token == 'DEFAULT':
                    if i + 1 < len(tokens):
                        default = tokens[i + 1]
                        i += 2
                    else:
                        i += 1
                else:
                    i += 1

            columns.append({
                'name': col_name,
                'type': col_type,
                'nullable': nullable,
                'default': default,
                'auto_increment': auto_increment,
                'constraints': constraints
            })

        return columns

    def _parse_insert(self, sql: str) -> ParsedQuery:
        """Parse INSERT statement"""
        match = self.insert_pattern.match(sql)
        if not match:
            raise ValueError("Invalid INSERT syntax")

        table_name = match.group(1)
        columns_str = match.group(2)
        values_str = match.group(3)

        columns = []
        if columns_str:
            columns = [col.strip() for col in columns_str.split(',')]

        values = self._parse_values(values_str)

        return ParsedQuery(
            QueryType.INSERT,
            table_name=table_name,
            columns=columns,
            values=values
        )

    def _parse_select(self, sql: str) -> ParsedQuery:
        """Parse SELECT statement"""
        match = self.select_pattern.match(sql)
        if not match:
            raise ValueError("Invalid SELECT syntax")

        columns_str = match.group(1)
        table_name = match.group(2)
        where_clause = match.group(3)
        join_clause = match.group(4)
        join_condition = match.group(5)

        # Parse columns
        if columns_str.upper().strip() == '*':
            columns = []
        else:
            columns = [col.strip() for col in columns_str.split(',')]

        # Parse WHERE conditions
        conditions = {}
        if where_clause:
            conditions = self._parse_conditions(where_clause)

        # Parse JOIN information
        join_table = None
        join_cond = {}
        if join_clause and join_condition:
            join_table = join_clause.strip()
            join_cond = self._parse_join_condition(join_condition)

        return ParsedQuery(
            QueryType.SELECT,
            table_name=table_name,
            columns=columns,
            conditions=conditions,
            join_table=join_table,
            join_condition=join_cond
        )

    def _parse_update(self, sql: str) -> ParsedQuery:
        """Parse UPDATE statement"""
        match = self.update_pattern.match(sql)
        if not match:
            raise ValueError("Invalid UPDATE syntax")

        table_name = match.group(1)
        set_clause = match.group(2)
        where_clause = match.group(3)

        # Parse SET clause
        updates = self._parse_set_clause(set_clause)

        # Parse WHERE conditions
        conditions = {}
        if where_clause:
            conditions = self._parse_conditions(where_clause)

        return ParsedQuery(
            QueryType.UPDATE,
            table_name=table_name,
            updates=updates,
            conditions=conditions
        )

    def _parse_delete(self, sql: str) -> ParsedQuery:
        """Parse DELETE statement"""
        match = self.delete_pattern.match(sql)
        if not match:
            raise ValueError("Invalid DELETE syntax")

        table_name = match.group(1)
        where_clause = match.group(2)

        conditions = {}
        if where_clause:
            conditions = self._parse_conditions(where_clause)

        return ParsedQuery(
            QueryType.DELETE,
            table_name=table_name,
            conditions=conditions
        )

    def _parse_create_index(self, sql: str) -> ParsedQuery:
        """Parse CREATE INDEX statement"""
        match = self.create_index_pattern.match(sql)
        if not match:
            raise ValueError("Invalid CREATE INDEX syntax")

        unique_str = match.group(1)
        index_name = match.group(2)
        table_name = match.group(3)
        columns_str = match.group(4)

        unique = unique_str is not None and unique_str.upper().strip() == 'UNIQUE'
        columns = [col.strip() for col in columns_str.split(',')]

        return ParsedQuery(
            QueryType.CREATE_INDEX,
            table_name=table_name,
            index_name=index_name,
            columns=columns,
            unique=unique
        )

    def _parse_drop_table(self, sql: str) -> ParsedQuery:
        """Parse DROP TABLE statement"""
        match = self.drop_table_pattern.match(sql)
        if not match:
            raise ValueError("Invalid DROP TABLE syntax")

        table_name = match.group(1)

        return ParsedQuery(QueryType.DROP_TABLE, table_name=table_name)

    def _split_by_comma(self, text: str) -> List[str]:
        """Split by comma, respecting parentheses"""
        parts = []
        current = ""
        paren_depth = 0

        for char in text:
            if char == '(':
                paren_depth += 1
                current += char
            elif char == ')':
                paren_depth -= 1
                current += char
            elif char == ',' and paren_depth == 0:
                parts.append(current)
                current = ""
            else:
                current += char

        if current:
            parts.append(current)

        return parts

    def _parse_values(self, values_str: str) -> List[Any]:
        """Parse VALUES clause"""
        # Simple parsing - split by comma and strip quotes
        values = []
        in_string = False
        current = ""
        quote_char = None

        for char in values_str:
            if not in_string and char in ["'", '"']:
                in_string = True
                quote_char = char
                current += char
            elif in_string and char == quote_char:
                in_string = False
                current += char
            elif not in_string and char == ',':
                values.append(current.strip())
                current = ""
            else:
                current += char

        if current.strip():
            values.append(current.strip())

        # Remove quotes from string values
        parsed_values = []
        for val in values:
            val = val.strip()
            if (val.startswith("'") and val.endswith("'")) or (val.startswith('"') and val.endswith('"')):
                parsed_values.append(val[1:-1])
            else:
                # Try to convert to number
                try:
                    if '.' in val:
                        parsed_values.append(float(val))
                    else:
                        parsed_values.append(int(val))
                except ValueError:
                    parsed_values.append(val)

        return parsed_values

    def _parse_conditions(self, conditions_str: str) -> Dict[str, Any]:
        """Parse WHERE conditions (simple key=value pairs)"""
        conditions = {}

        # Simple parsing for key=value conditions separated by AND
        parts = conditions_str.split('AND')
        for part in parts:
            part = part.strip()
            if '=' in part and not part.upper().startswith(('>=', '<=', '!=', '<>')):
                # Handle simple equality
                key, value = part.split('=', 1)
                key = key.strip()
                value = value.strip()
                operator = '='
            elif '>=' in part:
                key, value = part.split('>=', 1)
                key = key.strip()
                value = value.strip()
                operator = '>='
            elif '<=' in part:
                key, value = part.split('<=', 1)
                key = key.strip()
                value = value.strip()
                operator = '<='
            elif '!=' in part or '<>' in part:
                if '!=' in part:
                    key, value = part.split('!=', 1)
                else:
                    key, value = part.split('<>', 1)
                key = key.strip()
                value = value.strip()
                operator = '!='
            elif '>' in part:
                key, value = part.split('>', 1)
                key = key.strip()
                value = value.strip()
                operator = '>'
            elif '<' in part:
                key, value = part.split('<', 1)
                key = key.strip()
                value = value.strip()
                operator = '<'
            else:
                continue

            # Remove quotes from value
            if (value.startswith("'") and value.endswith("'")) or (value.startswith('"') and value.endswith('"')):
                value = value[1:-1]
            elif value.upper() == 'NULL':
                value = None
            else:
                # Try to convert to number
                try:
                    if '.' in value:
                        value = float(value)
                    else:
                        value = int(value)
                except ValueError:
                    pass

            # Store condition with operator
            conditions[key] = {'value': value, 'operator': operator}

        return conditions

    def _parse_set_clause(self, set_str: str) -> Dict[str, Any]:
        """Parse SET clause"""
        updates = {}

        # Split by comma
        parts = set_str.split(',')
        for part in parts:
            part = part.strip()
            if '=' in part:
                key, value = part.split('=', 1)
                key = key.strip()
                value = value.strip()

                # Remove quotes from value
                if (value.startswith("'") and value.endswith("'")) or (value.startswith('"') and value.endswith('"')):
                    value = value[1:-1]
                elif value.upper() == 'NULL':
                    value = None
                else:
                    # Try to convert to number
                    try:
                        if '.' in value:
                            value = float(value)
                        else:
                            value = int(value)
                    except ValueError:
                        pass

                updates[key] = value

        return updates

    def _parse_join_condition(self, join_condition: str) -> Dict[str, str]:
        """Parse JOIN ON condition (table1.col = table2.col)"""
        condition = {}
        join_condition = join_condition.strip()

        # Simple parsing for table1.col = table2.col
        if '=' in join_condition:
            left, right = join_condition.split('=', 1)
            left = left.strip()
            right = right.strip()

            # Extract column references (assume format: table.column)
            if '.' in left and '.' in right:
                left_table, left_col = left.split('.', 1)
                right_table, right_col = right.split('.', 1)

                condition = {
                    'left_table': left_table.strip(),
                    'left_column': left_col.strip(),
                    'right_table': right_table.strip(),
                    'right_column': right_col.strip()
                }

        return condition
