"""
Data types supported by the RDBMS
"""
from typing import Any, Union
from datetime import datetime
from enum import Enum


class DataType(Enum):
    INTEGER = "INTEGER"
    VARCHAR = "VARCHAR"
    BOOLEAN = "BOOLEAN"
    DATE = "DATE"
    DATETIME = "DATETIME"
    FLOAT = "FLOAT"


class ColumnType:
    def __init__(self, data_type: DataType, size: int = None):
        self.data_type = data_type
        self.size = size

    def validate(self, value: Any) -> bool:
        """Validate if a value matches this column type"""
        if value is None:
            return True  # NULL values are allowed unless NOT NULL constraint

        try:
            if self.data_type == DataType.INTEGER:
                int(value)
            elif self.data_type == DataType.VARCHAR:
                str_value = str(value)
                if self.size and len(str_value) > self.size:
                    return False
            elif self.data_type == DataType.BOOLEAN:
                # Accept various boolean representations
                if str(value).lower() in ['true', 'false', '1', '0', 'yes', 'no']:
                    pass
                else:
                    bool(value)
            elif self.data_type == DataType.FLOAT:
                float(value)
            elif self.data_type == DataType.DATE:
                if isinstance(value, str):
                    datetime.strptime(value, '%Y-%m-%d')
                elif isinstance(value, datetime):
                    pass
                else:
                    return False
            elif self.data_type == DataType.DATETIME:
                if isinstance(value, str):
                    datetime.fromisoformat(value.replace('Z', '+00:00'))
                elif isinstance(value, datetime):
                    pass
                else:
                    return False
            return True
        except (ValueError, TypeError):
            return False

    def convert(self, value: Any) -> Any:
        """Convert value to the appropriate type"""
        if value is None:
            return None

        if self.data_type == DataType.INTEGER:
            return int(value)
        elif self.data_type == DataType.VARCHAR:
            return str(value)
        elif self.data_type == DataType.BOOLEAN:
            if isinstance(value, str):
                return value.lower() in ['true', '1', 'yes']
            return bool(value)
        elif self.data_type == DataType.FLOAT:
            return float(value)
        elif self.data_type == DataType.DATE:
            if isinstance(value, str):
                return datetime.strptime(value, '%Y-%m-%d').date()
            elif isinstance(value, datetime):
                return value.date()
            return value
        elif self.data_type == DataType.DATETIME:
            if isinstance(value, str):
                return datetime.fromisoformat(value.replace('Z', '+00:00'))
            return value

        return value

    def __str__(self):
        if self.data_type == DataType.VARCHAR and self.size:
            return f"{self.data_type.value}({self.size})"
        return self.data_type.value

    @classmethod
    def from_string(cls, type_str: str) -> 'ColumnType':
        """Parse type string like 'VARCHAR(50)' or 'INTEGER'"""
        type_str = type_str.upper().strip()
        if '(' in type_str and ')' in type_str:
            base_type, size_part = type_str.split('(', 1)
            size = int(size_part.rstrip(')'))
            return cls(DataType(base_type), size)
        else:
            return cls(DataType(type_str))
