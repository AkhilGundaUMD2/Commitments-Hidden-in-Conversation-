"""The data and the reported results: the gold validates and matches the frozen copy, the splits
are clean, every TEST run used the frozen settings, and re-scoring the saved TEST runs gives the
reported numbers. Read only: nothing in data/, runs/ or results/ is written."""
import json
import shutil

import pytest
import yaml

from src.freeze import check, sha256
from src.load import load_gold, split_uids
from src.validate_gold import validate

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
SPEC = json.load(open("results/test/systems.json", encoding="utf-8"))
TEST_RUNS = [r for runs in SPEC["groups"].values() for r in runs]


def test_gold_validates():
    _, errors, _ = validate(CFG)
    assert errors == []


def test_gold_is_the_frozen_one():
    freeze = json.load(open("results/freeze/freeze.json", encoding="utf-8"))
    assert sha256(CFG["gold_path"]) == freeze["gold_sha256"]


def test_gold_size_and_splits():
    gold = load_gold(CFG["gold_path"])
    dev, test = split_uids(CFG, "dev"), split_uids(CFG, "test")
    assert not set(dev) & set(test)
    assert not set(CFG.get("excluded") or []) & set(dev + test)
    assert len(dev) + len(test) == 24
    assert set(gold) <= set(dev + test)
    count = lambda us: sum(len(gold.get(u, [])) for u in us)
    assert (count(dev), count(test)) == (87, 137)


def test_there_are_three_test_runs_per_system():
    assert {k: len(v) for k, v in SPEC["groups"].items()} == {
        "direct": 3, "summarize-then-extract": 3, "tracker": 3}


@pytest.mark.slow
@pytest.mark.parametrize("run", TEST_RUNS)
def test_test_run_matches_the_freeze(run, capsys):
    assert check(run), capsys.readouterr().out


@pytest.mark.slow
def test_freeze_check_catches_a_changed_setting(tmp_path):
    fake = tmp_path / "run"
    fake.mkdir()
    cfg = json.load(open(f"{TEST_RUNS[0]}/config.json", encoding="utf-8"))
    (fake / "config.json").write_text(json.dumps({**cfg, "max_tokens": 32000}), encoding="utf-8")
    assert not check(fake)
    (fake / "config.json").write_text(json.dumps({**cfg, "mock": True}), encoding="utf-8")
    assert not check(fake)


@pytest.fixture(scope="module")
def tnorm():
    from src.match import norm
    from src.test_analysis import load_texts
    _, texts = load_texts(SPEC)
    return {u: norm(t) for u, t in texts.items()}


@pytest.mark.slow
@pytest.mark.parametrize("run", TEST_RUNS)
def test_test_run_reproduces_its_reported_scores(run, tnorm):
    """Re-score the saved predictions in memory; precision, recall and F1 must equal metrics.json."""
    from src.metrics import prf
    from src.score import MATCHERS
    from src.test_analysis import rescore
    reported = json.load(open(f"{run}/metrics.json", encoding="utf-8"))
    docs = rescore(run, tnorm)
    n_pred = sum(x["d"]["n_pred"] for x in docs)
    n_gold = sum(x["d"]["n_gold"] for x in docs)
    for name in MATCHERS:
        tp = sum(len(x["d"][name]["pairs"]) for x in docs)
        p, r, f = prf(tp, n_pred, n_gold)
        m = reported[name]
        assert tp == m["n_matched"]
        assert (p, r, f) == pytest.approx((m["precision"], m["recall"], m["f1"]))


def test_reported_table_comes_from_the_runs():
    """Every row of results/test/systems.csv (the paper's TEST table) equals its run's metrics.json."""
    import csv
    rows = list(csv.DictReader(open("results/test/systems.csv", encoding="utf-8")))
    assert sorted(r["run"] for r in rows) == sorted(run.split("/")[-1] for run in TEST_RUNS)
    for row in rows:
        run = next(r for r in TEST_RUNS if r.endswith(row["run"]))
        assert run in SPEC["groups"][row["group"]]
        m = json.load(open(f"{run}/metrics.json", encoding="utf-8"))
        assert float(row["F1"]) == pytest.approx(m["match"]["f1"])
        assert float(row["F1 match2"]) == pytest.approx(m["match2"]["f1"])
        assert int(row["Pred"]) == m["n_pred"]
