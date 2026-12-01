import pytest
from mlops_workshop.data import prepare_dataset
from mlops_workshop.feature_store import (
    ENTITY_COLUMN,
    FeatureTableNames,
    build_feature_store_frames,
    join_feature_labels,
)


def test_feature_store_frames_keep_labels_separate_and_keys_unique():
    split = prepare_dataset()
    frames = build_feature_store_frames(split)
    assert len(frames.features) == 569
    assert frames.features[ENTITY_COLUMN].is_unique
    assert "target" not in frames.features
    assert list(frames.labels.columns) == ["entity_id", "data_split", "target"]

    x_train, y_train = join_feature_labels(
        frames.features, frames.labels, "train", frames.feature_names
    )
    assert x_train.equals(split.x_train)
    assert y_train.equals(split.y_train)


def test_feature_table_names_and_validation():
    names = FeatureTableNames.from_catalog_schema("catalog", "schema")
    assert names.feature_table == "catalog.schema.model_features"
    assert names.labels_table == "catalog.schema.model_labels"
    with pytest.raises(ValueError, match="non-empty"):
        FeatureTableNames.from_catalog_schema("", "schema")


def test_join_rejects_bad_split_missing_columns_and_lost_keys():
    split = prepare_dataset()
    frames = build_feature_store_frames(split)
    with pytest.raises(ValueError, match="train.*test"):
        join_feature_labels(frames.features, frames.labels, "validation", frames.feature_names)
    with pytest.raises(ValueError, match="feature columns missing"):
        join_feature_labels(
            frames.features.drop(columns=[frames.feature_names[0]]),
            frames.labels,
            "train",
            frames.feature_names,
        )
    with pytest.raises(ValueError, match="lost rows"):
        join_feature_labels(frames.features, frames.labels.iloc[1:], "train", frames.feature_names)
