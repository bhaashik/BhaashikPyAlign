"""
Generic thread-safe data structure for representing alignments between linguistic units.

Ported from Java BhaashikAlignmentAPI.
"""

from typing import TypeVar, Generic, Dict, Set, Optional, Callable, Any, List
from threading import RLock
from sortedcontainers import SortedSet
import copy

from .alignment_ds_metadata import AlignmentDSMetaData
from .utils.functions.ternary_function import TernaryFunctionType

S = TypeVar('S')  # Source linguistic unit type
T = TypeVar('T')  # Target linguistic unit type
U = TypeVar('U')  # Source units container type
V = TypeVar('V')  # Target units container type


class PropertyChangeEvent:
    """Event object for property change notifications."""

    def __init__(self, property_name: str, old_value: Any, new_value: Any):
        self.property_name = property_name
        self.old_value = old_value
        self.new_value = new_value


# Type alias for property change listeners
PropertyChangeListener = Callable[[PropertyChangeEvent], None]


class AlignmentDataStructure(Generic[S, T, U, V]):
    """
    A generic thread-safe data structure for representing alignments between two linguistic units.

    This class provides bidirectional alignment tracking with thread-safe operations.
    It supports various operations like adding/removing alignments, merging/splitting units,
    and maintains contiguous indices through automatic reindexing.

    Type Parameters:
        S: Type of source linguistic unit (e.g., word, phrase, sentence)
        T: Type of target linguistic unit (e.g., word, phrase, sentence)
        U: Type of source units container (e.g., sentence string)
        V: Type of target units container (e.g., sentence string)
    """

    # Property change event names
    PROP_SOURCE_UNIT_CHANGED = "sourceUnitChanged"
    PROP_TARGET_UNIT_CHANGED = "targetUnitChanged"
    PROP_ALIGNMENT_ADDED = "alignmentAdded"
    PROP_ALIGNMENT_REMOVED = "alignmentRemoved"
    PROP_SOURCEUNITSCONTAINER = "sourceUnitsContainer"
    PROP_TARGETUNITSCONTAINER = "targetUnitsContainer"
    PROP_ALIGNMENTS_CLEARED = "alignmentsCleared"
    PROP_SENTENCEPAIRMEDADATA = "sentencePairMedaData"
    PROP_SRCTOTGTSENPAIRMETADATA = "srcToTgtSenPairMetaDataChanged"
    PROP_TGTTOSRCSENPAIRMETADATA = "tgtToSrcSenPairMetaDataChanged"

    def __init__(
        self,
        src_to_tgt_metadata: Optional[AlignmentDSMetaData[S, T, U, V]] = None,
        tgt_to_src_metadata: Optional[AlignmentDSMetaData[S, T, U, V]] = None,
        source_units_container: Optional[U] = None,
        target_units_container: Optional[V] = None
    ):
        """
        Construct an alignment data structure.

        Args:
            src_to_tgt_metadata: Metadata for source-to-target alignment
            tgt_to_src_metadata: Metadata for target-to-source alignment
            source_units_container: Container for source units
            target_units_container: Container for target units
        """
        # Thread safety lock
        self._lock = RLock()

        # Metadata
        self._src_to_tgt_sen_pair_metadata = AlignmentDSMetaData[S, T, U, V]()
        self._tgt_to_src_sen_pair_metadata = AlignmentDSMetaData[S, T, U, V]()

        if src_to_tgt_metadata is not None:
            self._src_to_tgt_sen_pair_metadata.make_copy(src_to_tgt_metadata)
        if tgt_to_src_metadata is not None:
            self._tgt_to_src_sen_pair_metadata.make_copy(tgt_to_src_metadata)

        # Mapping of source indices to target indices
        self._src_to_tgt_alignment_indices: Dict[int, SortedSet] = {}
        self._tgt_to_src_alignment_indices: Dict[int, SortedSet] = {}

        # Mapping of indices to actual linguistic units
        self._src_index_to_unit_map: Dict[int, S] = {}
        self._tgt_index_to_unit_map: Dict[int, T] = {}

        # Containers
        self._source_units_container = source_units_container
        self._target_units_container = target_units_container

        # Property change listeners
        self._property_change_listeners: List[PropertyChangeListener] = []

    def has_alignment(self, source_index: int, target_index: int) -> bool:
        """
        Check if an alignment exists between a source index and a target index.

        Args:
            source_index: The source unit index
            target_index: The target unit index

        Returns:
            True if an alignment exists, False otherwise
        """
        with self._lock:
            return target_index in self._src_to_tgt_alignment_indices.get(
                source_index, SortedSet()
            )

    def get_aligned_targets(self, source_index: int) -> SortedSet:
        """
        Retrieve the set of aligned target indices for a given source index.

        Args:
            source_index: The source unit index

        Returns:
            A sorted set of target indices aligned with the given source index
        """
        with self._lock:
            return self._src_to_tgt_alignment_indices.get(source_index, SortedSet()).copy()

    def get_aligned_sources(self, target_index: int) -> SortedSet:
        """
        Retrieve the set of aligned source indices for a given target index.

        Args:
            target_index: The target unit index

        Returns:
            A sorted set of source indices aligned with the given target index
        """
        with self._lock:
            return self._tgt_to_src_alignment_indices.get(target_index, SortedSet()).copy()

    def add_alignment(self, source_index: int, target_index: int) -> None:
        """
        Add an alignment between a source index and a target index.

        Args:
            source_index: The source unit index
            target_index: The target unit index
        """
        with self._lock:
            # Add to source-to-target mapping
            if source_index not in self._src_to_tgt_alignment_indices:
                self._src_to_tgt_alignment_indices[source_index] = SortedSet()
            added = source_index not in self._src_to_tgt_alignment_indices[source_index]
            self._src_to_tgt_alignment_indices[source_index].add(target_index)

            # Add to target-to-source mapping
            if target_index not in self._tgt_to_src_alignment_indices:
                self._tgt_to_src_alignment_indices[target_index] = SortedSet()
            added_reverse = target_index not in self._tgt_to_src_alignment_indices[target_index]
            self._tgt_to_src_alignment_indices[target_index].add(source_index)

            if added or added_reverse:
                self._fire_property_change(
                    self.PROP_ALIGNMENT_ADDED,
                    None,
                    [source_index, target_index]
                )

    def remove_alignment(self, source_index: int, target_index: int) -> None:
        """
        Remove an alignment between a source unit index and a target unit index.

        Args:
            source_index: The source unit index
            target_index: The target unit index
        """
        with self._lock:
            removed = False
            removed_reverse = False

            # Remove from source-to-target mapping
            if source_index in self._src_to_tgt_alignment_indices:
                self._src_to_tgt_alignment_indices[source_index].discard(target_index)
                if not self._src_to_tgt_alignment_indices[source_index]:
                    del self._src_to_tgt_alignment_indices[source_index]
                removed = True

            # Remove from target-to-source mapping
            if target_index in self._tgt_to_src_alignment_indices:
                self._tgt_to_src_alignment_indices[target_index].discard(source_index)
                if not self._tgt_to_src_alignment_indices[target_index]:
                    del self._tgt_to_src_alignment_indices[target_index]
                removed_reverse = True

            if removed and removed_reverse:
                self._fire_property_change(
                    self.PROP_ALIGNMENT_REMOVED,
                    [source_index, target_index],
                    None
                )

    def add_source_unit(self, index: int, unit: S) -> None:
        """
        Add a source unit at a specific index.

        Args:
            index: The index to add the unit at
            unit: The source unit to add

        Raises:
            IndexOutOfBoundsError: If the index is invalid
        """
        with self._lock:
            if index < 0 or index > len(self._src_index_to_unit_map):
                raise IndexError("Invalid index for adding source unit.")

            self._src_index_to_unit_map[index] = unit
            if index not in self._src_to_tgt_alignment_indices:
                self._src_to_tgt_alignment_indices[index] = SortedSet()

            # Call the reindex function to maintain contiguous indices
            self._reindex_alignments()

    def add_target_unit(self, index: int, unit: T) -> None:
        """
        Add a target unit at a specific index.

        Args:
            index: The index to add the unit at
            unit: The target unit to add

        Raises:
            IndexOutOfBoundsError: If the index is invalid
        """
        with self._lock:
            if index < 0 or index > len(self._tgt_index_to_unit_map):
                raise IndexError("Invalid index for adding target unit.")

            self._tgt_index_to_unit_map[index] = unit
            if index not in self._tgt_to_src_alignment_indices:
                self._tgt_to_src_alignment_indices[index] = SortedSet()

            # Call the reindex function to maintain contiguous indices
            self._reindex_alignments()

    def get_source_unit(self, index: int) -> Optional[S]:
        """
        Retrieve the source unit at a specific index.

        Args:
            index: The source unit index

        Returns:
            The source unit at the index, or None if not found
        """
        with self._lock:
            return self._src_index_to_unit_map.get(index)

    def get_target_unit(self, index: int) -> Optional[T]:
        """
        Retrieve the target unit at a specific index.

        Args:
            index: The target unit index

        Returns:
            The target unit at the index, or None if not found
        """
        with self._lock:
            return self._tgt_index_to_unit_map.get(index)

    def remove_source_unit(self, index: int) -> None:
        """
        Remove a source unit at a specific index.

        Args:
            index: The index of the source unit to remove
        """
        with self._lock:
            if index not in self._src_index_to_unit_map:
                return

            del self._src_index_to_unit_map[index]
            self._src_to_tgt_alignment_indices.pop(index, None)

            # Remove references from target alignments
            for target_index in list(self._tgt_to_src_alignment_indices.keys()):
                self._tgt_to_src_alignment_indices[target_index].discard(index)
                if not self._tgt_to_src_alignment_indices[target_index]:
                    del self._tgt_to_src_alignment_indices[target_index]

            # Call the reindex function
            self._reindex_alignments()

    def remove_target_unit(self, index: int) -> None:
        """
        Remove a target unit at a specific index.

        Args:
            index: The index of the target unit to remove
        """
        with self._lock:
            if index not in self._tgt_index_to_unit_map:
                return

            del self._tgt_index_to_unit_map[index]
            self._tgt_to_src_alignment_indices.pop(index, None)

            # Remove references from source alignments
            for source_index in list(self._src_to_tgt_alignment_indices.keys()):
                self._src_to_tgt_alignment_indices[source_index].discard(index)
                if not self._src_to_tgt_alignment_indices[source_index]:
                    del self._src_to_tgt_alignment_indices[source_index]

            # Call the reindex function
            self._reindex_alignments()

    def merge_source_units(self, index_to_keep: int, index_to_merge: int) -> None:
        """
        Merge two source units.

        Args:
            index_to_keep: The index of the unit to keep
            index_to_merge: The index of the unit to merge into index_to_keep
        """
        with self._lock:
            if index_to_merge not in self._src_index_to_unit_map:
                return

            # Merge linguistic units
            merged_unit = self._src_index_to_unit_map[index_to_keep]
            self._fire_property_change(
                "sourceUnitMerged",
                self._src_index_to_unit_map[index_to_merge],
                merged_unit
            )
            self._src_index_to_unit_map[index_to_keep] = merged_unit

            # Merge alignments
            if index_to_keep not in self._src_to_tgt_alignment_indices:
                self._src_to_tgt_alignment_indices[index_to_keep] = SortedSet()

            merge_targets = self._src_to_tgt_alignment_indices.get(index_to_merge, SortedSet())
            self._src_to_tgt_alignment_indices[index_to_keep].update(merge_targets)

            for tgt_index in merge_targets:
                if tgt_index in self._tgt_to_src_alignment_indices:
                    self._tgt_to_src_alignment_indices[tgt_index].discard(index_to_merge)
                    self._tgt_to_src_alignment_indices[tgt_index].add(index_to_keep)

            # Remove old index
            self.remove_source_unit(index_to_merge)

    def merge_target_units(self, index_to_keep: int, index_to_merge: int) -> None:
        """
        Merge two target units.

        Args:
            index_to_keep: The index of the unit to keep
            index_to_merge: The index of the unit to merge into index_to_keep
        """
        with self._lock:
            if index_to_merge not in self._tgt_index_to_unit_map:
                return

            # Merge linguistic units
            merged_unit = self._tgt_index_to_unit_map[index_to_keep]
            self._fire_property_change(
                "targetUnitMerged",
                self._tgt_index_to_unit_map[index_to_merge],
                merged_unit
            )
            self._tgt_index_to_unit_map[index_to_keep] = merged_unit

            # Merge alignments
            if index_to_keep not in self._tgt_to_src_alignment_indices:
                self._tgt_to_src_alignment_indices[index_to_keep] = SortedSet()

            merge_sources = self._tgt_to_src_alignment_indices.get(index_to_merge, SortedSet())
            self._tgt_to_src_alignment_indices[index_to_keep].update(merge_sources)

            for src_index in merge_sources:
                if src_index in self._src_to_tgt_alignment_indices:
                    self._src_to_tgt_alignment_indices[src_index].discard(index_to_merge)
                    self._src_to_tgt_alignment_indices[src_index].add(index_to_keep)

            # Remove old index
            self.remove_target_unit(index_to_merge)

    def split_source_unit(self, index: int, first_part: S, second_part: S) -> None:
        """
        Split a source unit into two parts.

        Args:
            index: The index of the unit to split
            first_part: The first part of the split unit
            second_part: The second part of the split unit

        Raises:
            ValueError: If the source unit at index doesn't exist
        """
        with self._lock:
            if index not in self._src_index_to_unit_map:
                raise ValueError(f"Source unit at index {index} does not exist.")

            # Preserve existing alignments
            existing_alignments = self._src_to_tgt_alignment_indices.get(index, SortedSet()).copy()

            # Remove old unit
            del self._src_index_to_unit_map[index]
            self._src_to_tgt_alignment_indices.pop(index, None)

            # Add new units at the same position
            self._src_index_to_unit_map[index] = first_part
            self._src_index_to_unit_map[index + 1] = second_part

            # Distribute alignments
            self._src_to_tgt_alignment_indices[index] = existing_alignments.copy()
            self._src_to_tgt_alignment_indices[index + 1] = existing_alignments.copy()

            # Call the reindex function
            self._reindex_alignments()

    def split_target_unit(self, index: int, first_part: T, second_part: T) -> None:
        """
        Split a target unit into two parts.

        Args:
            index: The index of the unit to split
            first_part: The first part of the split unit
            second_part: The second part of the split unit

        Raises:
            ValueError: If the target unit at index doesn't exist
        """
        with self._lock:
            if index not in self._tgt_index_to_unit_map:
                raise ValueError(f"Target unit at index {index} does not exist.")

            # Preserve existing alignments
            existing_alignments = self._tgt_to_src_alignment_indices.get(index, SortedSet()).copy()

            # Remove old unit
            del self._tgt_index_to_unit_map[index]
            self._tgt_to_src_alignment_indices.pop(index, None)

            # Add new units at the same position
            self._tgt_index_to_unit_map[index] = first_part
            self._tgt_index_to_unit_map[index + 1] = second_part

            # Distribute alignments
            self._tgt_to_src_alignment_indices[index] = existing_alignments.copy()
            self._tgt_to_src_alignment_indices[index + 1] = existing_alignments.copy()

            # Call the reindex function
            self._reindex_alignments()

    def merge_contiguous_source_units(
        self, start_index: int, end_index: int, merged_unit: S
    ) -> None:
        """
        Merge contiguous source units in a range.

        Args:
            start_index: The first index in the range to merge
            end_index: The last index in the range to merge
            merged_unit: The new merged unit

        Raises:
            ValueError: If the range is invalid
        """
        with self._lock:
            if start_index > end_index or start_index not in self._src_index_to_unit_map:
                raise ValueError("Invalid range for merging source units.")

            merged_alignments = SortedSet()
            for i in range(start_index, end_index + 1):
                if i in self._src_to_tgt_alignment_indices:
                    merged_alignments.update(self._src_to_tgt_alignment_indices[i])

            for i in range(start_index, end_index + 1):
                self._src_index_to_unit_map.pop(i, None)
                self._src_to_tgt_alignment_indices.pop(i, None)

            self._src_index_to_unit_map[start_index] = merged_unit
            self._src_to_tgt_alignment_indices[start_index] = merged_alignments

            # Call the reindex function
            self._reindex_alignments()

    def merge_contiguous_target_units(
        self, start_index: int, end_index: int, merged_unit: T
    ) -> None:
        """
        Merge contiguous target units in a range.

        Args:
            start_index: The first index in the range to merge
            end_index: The last index in the range to merge
            merged_unit: The new merged unit

        Raises:
            ValueError: If the range is invalid
        """
        with self._lock:
            if start_index > end_index or start_index not in self._tgt_index_to_unit_map:
                raise ValueError("Invalid range for merging target units.")

            # Collect all alignments from merged units
            merged_alignments = SortedSet()
            for i in range(start_index, end_index + 1):
                if i in self._tgt_to_src_alignment_indices:
                    merged_alignments.update(self._tgt_to_src_alignment_indices[i])

            # Remove old units
            for i in range(start_index, end_index + 1):
                self._tgt_index_to_unit_map.pop(i, None)
                self._tgt_to_src_alignment_indices.pop(i, None)

            # Assign merged unit to start index
            self._tgt_index_to_unit_map[start_index] = merged_unit
            self._tgt_to_src_alignment_indices[start_index] = merged_alignments

            # Shift remaining indices
            shift_count = end_index - start_index
            i = end_index + 1
            while i in self._tgt_index_to_unit_map:
                self._tgt_index_to_unit_map[i - shift_count] = self._tgt_index_to_unit_map.pop(i)
                self._tgt_to_src_alignment_indices[i - shift_count] = (
                    self._tgt_to_src_alignment_indices.pop(i)
                )

                # Update source alignments
                for source_index in list(self._src_to_tgt_alignment_indices.keys()):
                    if i in self._src_to_tgt_alignment_indices[source_index]:
                        self._src_to_tgt_alignment_indices[source_index].discard(i)
                        self._src_to_tgt_alignment_indices[source_index].add(i - shift_count)

                i += 1

            self._fire_property_change("mergedTargetUnits", None, merged_unit)

    def clear_alignments(self) -> None:
        """Clear all alignments."""
        with self._lock:
            self._tgt_to_src_alignment_indices.clear()
            self._src_to_tgt_alignment_indices.clear()

            self._fire_property_change("alignmentsCleared", None, None)

    def _reindex_alignments(self) -> None:
        """Reindex the source and target units to maintain contiguous indices."""
        # Reindex source units
        new_src_index_to_unit_map: Dict[int, S] = {}
        new_src_to_tgt_alignment_indices: Dict[int, SortedSet] = {}

        new_src_index = 0
        src_index_mapping: Dict[int, int] = {}
        for old_index in sorted(self._src_index_to_unit_map.keys()):
            new_src_index_to_unit_map[new_src_index] = self._src_index_to_unit_map[old_index]
            src_index_mapping[old_index] = new_src_index
            new_src_index += 1

        for old_index in self._src_to_tgt_alignment_indices.keys():
            new_index = src_index_mapping[old_index]
            updated_targets = SortedSet(self._src_to_tgt_alignment_indices[old_index])
            new_src_to_tgt_alignment_indices[new_index] = updated_targets

        self._src_index_to_unit_map = new_src_index_to_unit_map
        self._src_to_tgt_alignment_indices = new_src_to_tgt_alignment_indices

        # Reindex target units
        new_tgt_index_to_unit_map: Dict[int, T] = {}
        new_tgt_to_src_alignment_indices: Dict[int, SortedSet] = {}

        new_tgt_index = 0
        tgt_index_mapping: Dict[int, int] = {}
        for old_index in sorted(self._tgt_index_to_unit_map.keys()):
            new_tgt_index_to_unit_map[new_tgt_index] = self._tgt_index_to_unit_map[old_index]
            tgt_index_mapping[old_index] = new_tgt_index
            new_tgt_index += 1

        for old_index in self._tgt_to_src_alignment_indices.keys():
            new_index = tgt_index_mapping[old_index]
            updated_sources = SortedSet(self._tgt_to_src_alignment_indices[old_index])
            new_tgt_to_src_alignment_indices[new_index] = updated_sources

        self._tgt_index_to_unit_map = new_tgt_index_to_unit_map
        self._tgt_to_src_alignment_indices = new_tgt_to_src_alignment_indices

        self._fire_property_change("indicesReordered", None, None)

    def serialize(
        self,
        serializer: Callable[['AlignmentDataStructure[S, T, U, V]', Any], None],
        output: Any
    ) -> None:
        """
        Serialize the alignment data structure using a custom serializer.

        Args:
            serializer: Custom serialization function
            output: Output target for serialization
        """
        serializer(self, output)

    @staticmethod
    def deserialize(
        deserializer: TernaryFunctionType,
        input_data: Any,
        source_class: type,
        target_class: type
    ) -> 'AlignmentDataStructure':
        """
        Deserialize an AlignmentDataStructure using a custom deserializer.

        Args:
            deserializer: Custom deserialization function
            input_data: Input data for deserialization
            source_class: Source class type
            target_class: Target class type

        Returns:
            Deserialized AlignmentDataStructure instance
        """
        return deserializer(input_data, source_class, target_class)

    # Property change support

    def add_property_change_listener(self, listener: PropertyChangeListener) -> None:
        """
        Add a property change listener.

        Args:
            listener: Callback function to be notified of property changes
        """
        with self._lock:
            if listener not in self._property_change_listeners:
                self._property_change_listeners.append(listener)

    def remove_property_change_listener(self, listener: PropertyChangeListener) -> None:
        """
        Remove a property change listener.

        Args:
            listener: Callback function to remove
        """
        with self._lock:
            if listener in self._property_change_listeners:
                self._property_change_listeners.remove(listener)

    def _fire_property_change(
        self, property_name: str, old_value: Any, new_value: Any
    ) -> None:
        """
        Fire a property change event to all listeners.

        Args:
            property_name: Name of the property that changed
            old_value: Old value of the property
            new_value: New value of the property
        """
        event = PropertyChangeEvent(property_name, old_value, new_value)
        for listener in self._property_change_listeners[:]:  # Copy to avoid modification during iteration
            try:
                listener(event)
            except Exception as e:
                # Log error but don't fail
                print(f"Error in property change listener: {e}")

    # Properties

    @property
    def source_units_container(self) -> Optional[U]:
        """Get the source units container."""
        with self._lock:
            return self._source_units_container

    @source_units_container.setter
    def source_units_container(self, value: U) -> None:
        """Set the source units container."""
        with self._lock:
            old_value = self._source_units_container
            self._source_units_container = value
            self._fire_property_change(self.PROP_SOURCEUNITSCONTAINER, old_value, value)

    @property
    def target_units_container(self) -> Optional[V]:
        """Get the target units container."""
        with self._lock:
            return self._target_units_container

    @target_units_container.setter
    def target_units_container(self, value: V) -> None:
        """Set the target units container."""
        with self._lock:
            old_value = self._target_units_container
            self._target_units_container = value
            self._fire_property_change(self.PROP_TARGETUNITSCONTAINER, old_value, value)

    @property
    def src_to_tgt_sen_pair_metadata(self) -> AlignmentDSMetaData[S, T, U, V]:
        """Get the source-to-target metadata."""
        return self._src_to_tgt_sen_pair_metadata

    @property
    def tgt_to_src_sen_pair_metadata(self) -> AlignmentDSMetaData[S, T, U, V]:
        """Get the target-to-source metadata."""
        return self._tgt_to_src_sen_pair_metadata

    # Special methods

    def __hash__(self) -> int:
        """Compute hash code for the alignment data structure."""
        with self._lock:
            return hash((
                tuple(sorted(self._src_to_tgt_alignment_indices.items())),
                tuple(sorted(self._tgt_to_src_alignment_indices.items())),
                tuple(sorted(self._src_index_to_unit_map.items())),
                tuple(sorted(self._tgt_index_to_unit_map.items())),
                self._source_units_container,
                self._target_units_container,
            ))

    def __str__(self) -> str:
        """String representation of the alignment data structure."""
        with self._lock:
            return (
                f"AlignmentDataStructure{{"
                f"srcToTgtAlignmentIndices={dict(self._src_to_tgt_alignment_indices)}, "
                f"tgtToSrcAlignmentIndices={dict(self._tgt_to_src_alignment_indices)}, "
                f"srcIndexToUnitMap={self._src_index_to_unit_map}, "
                f"tgtIndexToUnitMap={self._tgt_index_to_unit_map}"
                f"}}"
            )

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return self.__str__()
