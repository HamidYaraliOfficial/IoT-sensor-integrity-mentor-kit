from __future__ import annotations

import numpy as np
import pytest


pytest.importorskip("sklearn", reason="scikit-learn is an optional dependency")


def test_group_split_has_no_group_overlap_and_nonempty_sets():
    from iot_sensor_integrity.evaluation.splitting import grouped_train_validation_test_indices

    groups = np.repeat([f"scenario-{i}" for i in range(10)], 12)
    result = grouped_train_validation_test_indices(groups, random_state=123)
    assert all(len(indices) > 0 for indices in result.values())
    group_sets = {name: set(groups[indices]) for name, indices in result.items()}
    assert not group_sets["train"] & group_sets["validation"]
    assert not group_sets["train"] & group_sets["test"]
    assert not group_sets["validation"] & group_sets["test"]


@pytest.mark.parametrize("groups", [
    ["one"] * 8,
    ["a", "b", "c", None, "d"],
])
def test_group_split_rejects_insufficient_or_missing_groups(groups):
    from iot_sensor_integrity.evaluation.splitting import grouped_train_validation_test_indices

    with pytest.raises(ValueError):
        grouped_train_validation_test_indices(groups)


def test_group_split_rejects_invalid_fractions():
    from iot_sensor_integrity.evaluation.splitting import grouped_train_validation_test_indices

    with pytest.raises(ValueError):
        grouped_train_validation_test_indices(
            [f"g{i}" for i in range(10)], test_size=0.6, validation_size=0.4
        )
