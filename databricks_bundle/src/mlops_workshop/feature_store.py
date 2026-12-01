"""Platform-neutral helpers for the Unity Catalog feature-store workflow.

The Databricks notebook owns Spark and Unity Catalog SQL calls. This module
owns deterministic entity keys and train/test reconstruction so the behavior
is unit-testable without a Spark runtime.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from mlops_workshop.data import DatasetSplit

ENTITY_COLUMN = "entity_id"
SPLIT_COLUMN = "data_split"


@dataclass(frozen=True)
class FeatureStoreFrames:
    """Offline feature and label frames sharing the same stable entity key."""

    features: pd.DataFrame
    labels: pd.DataFrame
    feature_names: list[str]


@dataclass(frozen=True)
class FeatureTableNames:
    """Fully qualified Unity Catalog names used by the workshop."""

    feature_table: str
    labels_table: str
    predictions_table: str

    @classmethod
    def from_catalog_schema(cls, catalog: str, schema: str) -> FeatureTableNames:
        if not catalog or not schema:
            raise ValueError("catalog and schema must be non-empty")
        prefix = f"{catalog}.{schema}"
        return cls(
            feature_table=f"{prefix}.model_features",
            labels_table=f"{prefix}.model_labels",
            predictions_table=f"{prefix}.batch_predictions",
        )


def build_feature_store_frames(split: DatasetSplit) -> FeatureStoreFrames:
    """Create one offline feature table and one labels table.

    Entity IDs are deterministic and globally unique across train and test.
    The target is deliberately kept out of the feature table to avoid label
    leakage and to make the training join visible in the demo.
    """
    train_count = len(split.x_train)
    train_features = split.x_train.copy()
    train_features.insert(0, ENTITY_COLUMN, range(train_count))
    train_features[SPLIT_COLUMN] = "train"

    test_features = split.x_test.copy()
    test_features.insert(0, ENTITY_COLUMN, range(train_count, train_count + len(split.x_test)))
    test_features[SPLIT_COLUMN] = "test"

    train_labels = pd.DataFrame(
        {
            ENTITY_COLUMN: train_features[ENTITY_COLUMN],
            SPLIT_COLUMN: "train",
            "target": split.y_train.astype(int),
        }
    )
    test_labels = pd.DataFrame(
        {
            ENTITY_COLUMN: test_features[ENTITY_COLUMN],
            SPLIT_COLUMN: "test",
            "target": split.y_test.astype(int),
        }
    )

    return FeatureStoreFrames(
        features=pd.concat([train_features, test_features], ignore_index=True),
        labels=pd.concat([train_labels, test_labels], ignore_index=True),
        feature_names=list(split.feature_names),
    )


def join_feature_labels(
    features: pd.DataFrame,
    labels: pd.DataFrame,
    split_name: str,
    feature_names: list[str],
) -> tuple[pd.DataFrame, pd.Series]:
    """Recreate a supervised split from governed features and labels."""
    if split_name not in {"train", "test"}:
        raise ValueError("split_name must be 'train' or 'test'")
    required_features = {ENTITY_COLUMN, SPLIT_COLUMN, *feature_names}
    required_labels = {ENTITY_COLUMN, SPLIT_COLUMN, "target"}
    if missing := required_features - set(features.columns):
        raise ValueError(f"feature columns missing: {sorted(missing)}")
    if missing := required_labels - set(labels.columns):
        raise ValueError(f"label columns missing: {sorted(missing)}")

    feature_slice = features.loc[features[SPLIT_COLUMN] == split_name]
    label_slice = labels.loc[labels[SPLIT_COLUMN] == split_name, [ENTITY_COLUMN, "target"]]
    joined = feature_slice.merge(label_slice, on=ENTITY_COLUMN, how="inner", validate="one_to_one")
    if len(joined) != len(feature_slice):
        raise ValueError("feature/label join lost rows; entity keys are inconsistent")
    return joined[feature_names].reset_index(drop=True), joined["target"].reset_index(drop=True)
