"""
Table schema and constraint definitions
"""
from typing import List, Dict, Set, Optional
from dataclasses import dataclass
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datatypes.data_types import ColumnType


@dataclass
class Column:
    name: str
    type: ColumnType
    nullable: bool = True
    default: Optional[str] = None
    auto_increment: bool = False

    def __post_init__(self):
        if self.auto_increment and self.type.data_type.value != 'INTEGER':
            raise ValueError("AUTO_INCREMENT can only be used with INTEGER columns")


@dataclass
class Constraint:
    name: str
    type: str  # 'PRIMARY KEY', 'UNIQUE', 'FOREIGN KEY'
    columns: List[str]
    referenced_table: Optional[str] = None
    referenced_columns: Optional[List[str]] = None


@dataclass
class Index:
    name: str
    table: str
    columns: List[str]
    unique: bool = False


@dataclass
class TableSchema:
    name: str
    columns: Dict[str, Column]
    constraints: List[Constraint]
    indexes: List[Index]

    def __post_init__(self):
        # Validate that referenced columns exist
        for constraint in self.constraints:
            for col in constraint.columns:
                if col not in self.columns:
                    raise ValueError(f"Column '{col}' in constraint '{constraint.name}' does not exist")

        # Validate primary key constraint
        primary_keys = []
        for constraint in self.constraints:
            if constraint.type == 'PRIMARY KEY':
                primary_keys.extend(constraint.columns)

        # Check that primary key columns are not nullable
        for pk_col in primary_keys:
            if self.columns[pk_col].nullable:
                raise ValueError(f"Primary key column '{pk_col}' cannot be nullable")

    def get_primary_key_columns(self) -> List[str]:
        """Get list of primary key column names"""
        for constraint in self.constraints:
            if constraint.type == 'PRIMARY KEY':
                return constraint.columns
        return []

    def get_unique_constraints(self) -> List[Constraint]:
        """Get all unique constraints (including primary key)"""
        return [c for c in self.constraints if c.type in ['PRIMARY KEY', 'UNIQUE']]

    def validate_row(self, row: Dict[str, any]) -> None:
        """Validate a row against the schema"""
        # Check required columns (skip auto-increment columns as they get filled later)
        for col_name, column in self.columns.items():
            if not column.nullable and not column.auto_increment and col_name not in row:
                raise ValueError(f"Column '{col_name}' is required")

            if col_name in row:
                if not column.type.validate(row[col_name]):
                    raise ValueError(f"Invalid value for column '{col_name}': {row[col_name]}")

        # Check for extra columns
        for col_name in row:
            if col_name not in self.columns:
                raise ValueError(f"Unknown column '{col_name}'")

    def convert_row(self, row: Dict[str, any]) -> Dict[str, any]:
        """Convert row values to appropriate types"""
        converted = {}
        for col_name, value in row.items():
            if col_name in self.columns:
                converted[col_name] = self.columns[col_name].type.convert(value)
            else:
                converted[col_name] = value
        return converted
