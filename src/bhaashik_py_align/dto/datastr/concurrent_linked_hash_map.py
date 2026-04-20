"""
Thread-safe ordered dictionary implementation.

Ported from Java BhaashikAlignmentAPI.
"""

from typing import TypeVar, Generic, Iterator, Optional, Dict, List, Set, ItemsView
from collections import OrderedDict
from threading import RLock
import copy

K = TypeVar('K')
V = TypeVar('V')


class ConcurrentLinkedHashMap(Generic[K, V]):
    """
    A thread-safe ordered dictionary that maintains insertion order.

    This class provides a concurrent implementation of an ordered map,
    using a lock to synchronize all operations. It maintains the order
    of insertion like LinkedHashMap in Java.

    Type Parameters:
        K: Key type
        V: Value type
    """

    def __init__(
        self,
        initial_capacity: Optional[int] = None,
        load_factor: Optional[float] = None,
        access_order: bool = False,
        initial_data: Optional[Dict[K, V]] = None
    ):
        """
        Initialize a ConcurrentLinkedHashMap.

        Args:
            initial_capacity: Initial capacity hint (for compatibility, not used in Python)
            load_factor: Load factor hint (for compatibility, not used in Python)
            access_order: If True, access order is used; if False, insertion order (default)
            initial_data: Optional dictionary to initialize with
        """
        self._lock = RLock()
        self._map: OrderedDict[K, V] = OrderedDict()
        self._access_order = access_order

        if initial_data is not None:
            with self._lock:
                self._map.update(initial_data)

    def put(self, key: K, value: V) -> Optional[V]:
        """
        Associate the specified value with the specified key.

        Args:
            key: Key with which the specified value is to be associated
            value: Value to be associated with the specified key

        Returns:
            Previous value associated with key, or None if there was no mapping
        """
        with self._lock:
            old_value = self._map.get(key)
            self._map[key] = value

            # If access_order is True, move to end
            if self._access_order and key in self._map:
                self._map.move_to_end(key)

            return old_value

    def get(self, key: K, default: Optional[V] = None) -> Optional[V]:
        """
        Get the value associated with the specified key.

        Args:
            key: Key whose associated value is to be returned
            default: Default value to return if key is not found

        Returns:
            Value associated with the key, or default if not found
        """
        with self._lock:
            value = self._map.get(key, default)

            # If access_order is True, move to end on access
            if self._access_order and key in self._map:
                self._map.move_to_end(key)

            return value

    def remove(self, key: K) -> Optional[V]:
        """
        Remove the mapping for the specified key.

        Args:
            key: Key whose mapping is to be removed

        Returns:
            Previous value associated with key, or None if there was no mapping
        """
        with self._lock:
            return self._map.pop(key, None)

    def clear(self) -> None:
        """Remove all mappings from the map."""
        with self._lock:
            self._map.clear()

    def contains_key(self, key: K) -> bool:
        """
        Check if the map contains a mapping for the specified key.

        Args:
            key: Key whose presence is to be tested

        Returns:
            True if the map contains a mapping for the key
        """
        with self._lock:
            return key in self._map

    def contains_value(self, value: V) -> bool:
        """
        Check if the map maps one or more keys to the specified value.

        Args:
            value: Value whose presence is to be tested

        Returns:
            True if the map maps one or more keys to the value
        """
        with self._lock:
            return value in self._map.values()

    def size(self) -> int:
        """
        Get the number of key-value mappings.

        Returns:
            Number of mappings
        """
        with self._lock:
            return len(self._map)

    def is_empty(self) -> bool:
        """
        Check if the map contains no key-value mappings.

        Returns:
            True if the map is empty
        """
        with self._lock:
            return len(self._map) == 0

    def entry_set(self) -> Set[tuple[K, V]]:
        """
        Get a set view of the mappings.

        Returns:
            A new set containing all key-value pairs
        """
        with self._lock:
            return set(self._map.items())

    def key_set(self) -> Set[K]:
        """
        Get a set view of the keys.

        Returns:
            A new set containing all keys
        """
        with self._lock:
            return set(self._map.keys())

    def values(self) -> List[V]:
        """
        Get a list view of the values.

        Returns:
            A new list containing all values
        """
        with self._lock:
            return list(self._map.values())

    def items(self) -> List[tuple[K, V]]:
        """
        Get a list of key-value pairs in order.

        Returns:
            A new list of tuples containing all key-value pairs
        """
        with self._lock:
            return list(self._map.items())

    def keys(self) -> List[K]:
        """
        Get a list of keys in order.

        Returns:
            A new list containing all keys in insertion order
        """
        with self._lock:
            return list(self._map.keys())

    # Python dict-like interface methods

    def __setitem__(self, key: K, value: V) -> None:
        """Support dict[key] = value syntax."""
        self.put(key, value)

    def __getitem__(self, key: K) -> V:
        """Support dict[key] syntax."""
        with self._lock:
            return self._map[key]

    def __delitem__(self, key: K) -> None:
        """Support del dict[key] syntax."""
        with self._lock:
            del self._map[key]

    def __contains__(self, key: K) -> bool:
        """Support 'key in dict' syntax."""
        return self.contains_key(key)

    def __len__(self) -> int:
        """Support len(dict) syntax."""
        return self.size()

    def __iter__(self) -> Iterator[K]:
        """Support iteration over keys."""
        with self._lock:
            return iter(list(self._map.keys()))

    def __repr__(self) -> str:
        """String representation of the map."""
        with self._lock:
            return f"ConcurrentLinkedHashMap({dict(self._map)})"

    def __str__(self) -> str:
        """String representation of the map."""
        with self._lock:
            return str(dict(self._map))

    def __copy__(self) -> 'ConcurrentLinkedHashMap[K, V]':
        """Create a shallow copy."""
        with self._lock:
            new_map = ConcurrentLinkedHashMap[K, V](
                access_order=self._access_order
            )
            new_map._map = self._map.copy()
            return new_map

    def __deepcopy__(self, memo: dict) -> 'ConcurrentLinkedHashMap[K, V]':
        """Create a deep copy."""
        with self._lock:
            new_map = ConcurrentLinkedHashMap[K, V](
                access_order=self._access_order
            )
            new_map._map = copy.deepcopy(self._map, memo)
            return new_map
