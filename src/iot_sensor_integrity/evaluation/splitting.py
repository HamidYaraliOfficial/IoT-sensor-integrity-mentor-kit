"""Group-aware dataset splitting to prevent scenario-level leakage."""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np


def grouped_train_validation_test_indices(
    groups: Sequence[Any],
    *,
    test_size: float = 0.2,
    validation_size: float = 0.2,
    random_state: int = 42,
) -> dict[str, np.ndarray]:
    """Split row indices so each scenario/device group belongs to one partition.

    validation_size and test_size are fractions of the full dataset. Splits are
    generated with GroupShuffleSplit and are mutually exclusive by group.
    """
    try:
        from sklearn.model_selection import GroupShuffleSplit
    except ImportError as exc:  # pragma: no cover
        raise ImportError("Group splitting requires scikit-learn; install .[ml].") from exc

    group_array = np.asarray(groups, dtype=object)
    if group_array.ndim != 1 or group_array.size < 3:
        raise ValueError("groups must be a one-dimensional sequence with at least 3 rows")
    if any(value is None for value in group_array):
        raise ValueError("groups must not contain null values")
    unique_groups = np.unique(group_array.astype(str))
    if unique_groups.size < 3:
        raise ValueError("at least 3 distinct groups are required")
    if not 0.0 < test_size < 1.0 or not 0.0 < validation_size < 1.0:
        raise ValueError("test_size and validation_size must be in (0, 1)")
    if test_size + validation_size >= 1.0:
        raise ValueError("test_size + validation_size must be less than 1")

    row_indices = np.arange(group_array.size)
    first = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train_val_idx, test_idx = next(first.split(row_indices, groups=group_array))
    relative_validation_size = validation_size / (1.0 - test_size)
    second = GroupShuffleSplit(
        n_splits=1,
        test_size=relative_validation_size,
        random_state=random_state + 1,
    )
    train_local, validation_local = next(
        second.split(train_val_idx, groups=group_array[train_val_idx])
    )
    train_idx = train_val_idx[train_local]
    validation_idx = train_val_idx[validation_local]

    train_groups = set(group_array[train_idx].astype(str))
    validation_groups = set(group_array[validation_idx].astype(str))
    test_groups = set(group_array[test_idx].astype(str))
    if train_groups & validation_groups or train_groups & test_groups or validation_groups & test_groups:
        raise RuntimeError("group leakage detected in generated split")
    return {
        "train": np.sort(train_idx),
        "validation": np.sort(validation_idx),
        "test": np.sort(test_idx),
    }
