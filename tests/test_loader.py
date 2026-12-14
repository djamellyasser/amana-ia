from collections import Counter

import pytest

from src.data import loader


def test_loading():
    assert next(loader.records("train"))["split"] == "train"
    with pytest.raises(ValueError):
        next(loader.records("test"))


def test_invalid(tmp_path, monkeypatch):
    monkeypatch.setattr(loader, "ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "data/dev.jsonl").write_text('{"text":"ع"}\nbad\n', "utf8")
    issues = Counter()
    assert list(loader.records("dev", issues)) == [{"text": "ع"}]
    assert issues["invalid_json"] == 1
