"""
Indexing system for fast data retrieval
"""
from typing import Dict, List, Any, Set, Tuple
from collections import defaultdict
import json
from pathlib import Path


class Index:
    def __init__(self, name: str, columns: List[str], unique: bool = False):
        self.name = name
        self.columns = columns
        self.unique = unique
        self.data: Dict[Tuple, List[int]] = defaultdict(list)  # key -> list of row indices

    def add_row(self, row: Dict[str, Any], row_index: int) -> None:
        """Add a row to the index"""
        key = self._get_key(row)
        if self.unique and key in self.data and self.data[key]:
            raise ValueError(f"Unique constraint violation for index '{self.name}': duplicate key {key}")
        self.data[key].append(row_index)

    def remove_row(self, row: Dict[str, Any], row_index: int) -> None:
        """Remove a row from the index"""
        key = self._get_key(row)
        if key in self.data and row_index in self.data[key]:
            self.data[key].remove(row_index)
            if not self.data[key]:
                del self.data[key]

    def update_row(self, old_row: Dict[str, Any], new_row: Dict[str, Any], row_index: int) -> None:
        """Update a row in the index"""
        self.remove_row(old_row, row_index)
        self.add_row(new_row, row_index)

    def find_rows(self, conditions: Dict[str, Any]) -> Set[int]:
        """Find row indices that match the given conditions"""
        matching_rows = set()

        # Check if we have conditions for our indexed columns
        relevant_conditions = {}
        for col in self.columns:
            if col in conditions:
                relevant_conditions[col] = conditions[col]

        if not relevant_conditions:
            # No relevant conditions, return all rows
            all_rows = set()
            for row_list in self.data.values():
                all_rows.update(row_list)
            return all_rows

        # Find matching keys
        for key, row_indices in self.data.items():
            key_dict = dict(zip(self.columns, key))
            if self._matches_conditions(key_dict, relevant_conditions):
                matching_rows.update(row_indices)

        return matching_rows

    def _get_key(self, row: Dict[str, Any]) -> Tuple:
        """Extract key from row for indexing"""
        key_values = []
        for col in self.columns:
            value = row.get(col)
            # Convert to string for consistent hashing
            key_values.append(str(value) if value is not None else None)
        return tuple(key_values)

    def _matches_conditions(self, key_dict: Dict[str, Any], conditions: Dict[str, Any]) -> bool:
        """Check if key matches the given conditions"""
        for col, expected_value in conditions.items():
            if col in key_dict:
                actual_value = key_dict[col]
                # Handle None comparisons
                if actual_value is None and expected_value is None:
                    continue
                elif actual_value is None or expected_value is None:
                    return False
                elif str(actual_value) != str(expected_value):
                    return False
        return True

    def get_all_rows(self) -> Set[int]:
        """Get all row indices in this index"""
        all_rows = set()
        for row_list in self.data.values():
            all_rows.update(row_list)
        return all_rows


class IndexManager:
    def __init__(self, table_storage):
        self.table_storage = table_storage
        self.indexes: Dict[str, Index] = {}

    def create_index(self, index_name: str, columns: List[str], unique: bool = False) -> Index:
        """Create a new index"""
        if index_name in self.indexes:
            raise ValueError(f"Index '{index_name}' already exists")

        index = Index(index_name, columns, unique)
        self.indexes[index_name] = index

        # Build index from existing data
        rows = self.table_storage.load_data()
        for i, row in enumerate(rows):
            index.add_row(row, i)

        # Save index to disk
        self._save_index(index_name)

        return index

    def drop_index(self, index_name: str) -> None:
        """Drop an index"""
        if index_name not in self.indexes:
            raise ValueError(f"Index '{index_name}' does not exist")

        del self.indexes[index_name]

        # Remove index file
        index_file = self.table_storage.indexes_dir / f"{index_name}.json"
        if index_file.exists():
            index_file.unlink()

    def get_index(self, index_name: str) -> Index:
        """Get an index by name, loading from disk if needed"""
        if index_name not in self.indexes:
            # Try to load from disk
            index_data = self.table_storage.load_index(index_name)
            if index_data:
                # Reconstruct index from saved data
                # Note: We need to store metadata separately for reconstruction
                pass  # For now, we'll rebuild indexes on load

        return self.indexes.get(index_name)

    def rebuild_indexes(self, rows: List[Dict[str, Any]]) -> None:
        """Rebuild all indexes after bulk operations"""
        for index in self.indexes.values():
            index.data.clear()
            for i, row in enumerate(rows):
                index.add_row(row, i)
            self._save_index(index.name)

    def add_row(self, row: Dict[str, Any], row_index: int) -> None:
        """Add a row to all indexes"""
        for index in self.indexes.values():
            index.add_row(row, row_index)
            self._save_index(index.name)

    def update_row(self, old_row: Dict[str, Any], new_row: Dict[str, Any], row_index: int) -> None:
        """Update a row in all indexes"""
        for index in self.indexes.values():
            index.update_row(old_row, new_row, row_index)
            self._save_index(index.name)

    def remove_row(self, row: Dict[str, Any], row_index: int) -> None:
        """Remove a row from all indexes"""
        for index in self.indexes.values():
            index.remove_row(row, row_index)
            self._save_index(index.name)

    def find_rows(self, conditions: Dict[str, Any]) -> Set[int]:
        """Find rows using indexes"""
        if not self.indexes:
            return set()  # No indexes available

        # Use the first available index for now
        # In a real RDBMS, we'd choose the best index
        index = next(iter(self.indexes.values()))
        return index.find_rows(conditions)

    def _save_index(self, index_name: str) -> None:
        """Save index data to disk"""
        if index_name in self.indexes:
            index = self.indexes[index_name]
            # Convert tuple keys to strings for JSON serialization
            serializable_data = {}
            for key_tuple, row_indices in index.data.items():
                key_str = '|'.join(str(k) if k is not None else 'NULL' for k in key_tuple)
                serializable_data[key_str] = row_indices

            self.table_storage.save_index(index_name, serializable_data)

    def load_indexes(self) -> None:
        """Load all indexes from disk"""
        # This would require storing index metadata
        # For now, indexes are recreated when needed
        pass
