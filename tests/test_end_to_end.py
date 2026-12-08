"""The whole pipeline (`python -m src.run --mock`) for each system on one DEV meeting: load,
prompt, call the (mock) model, parse, place, score, write the run folder. The mock echoes the
gold plus one invented record, so it checks the plumbing, not the model. Output goes to a
temporary folder."""
import json
import subprocess
import sys

import pytest
import yaml

DOC = "DenverCityCouncil_11302015_15-0868"     # DEV, 957 words, 6 gold records


def run_mock(tmp_path, system):
    cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
    cfg["runs_dir"] = str(tmp_path / "runs")
    conf = tmp_path / "config.yaml"
    conf.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    out = subprocess.run([sys.executable, "-m", "src.run", "--mock", "--config", str(conf),
                          "--system", system, "--docs", DOC], capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr[-2000:]
    (run,) = (tmp_path / "runs").iterdir()
    return run


@pytest.mark.slow
def test_direct_end_to_end(tmp_path):
    run = run_mock(tmp_path, "direct")
    m = json.load(open(run / "metrics.json", encoding="utf-8"))
    assert m["n_gold"] == 6 and m["n_pred"] == 7                # the gold + one invented record
    assert m["match"]["recall"] == 1.0 and m["match"]["n_matched"] == 6
    assert m["unsupported_rate"] == pytest.approx(1 / 7)          # the invented record's quote
    assert m["parse_failures"] == 0
    pred = json.load(open(run / "predictions.json", encoding="utf-8"))
    assert pred["complete"]
    for f in ("config.json", "usage.json", "per_doc.json", "details.json"):
        assert (run / f).exists(), f
    assert any((run / "raw").iterdir())


@pytest.mark.slow
def test_tracker_end_to_end(tmp_path):
    run = run_mock(tmp_path, "tracker")
    m = json.load(open(run / "metrics.json", encoding="utf-8"))
    assert m["n_pred"] > 0 and m["match"]["n_matched"] > 0 and m["parse_failures"] == 0
    assert (run / "tracker" / f"{DOC}.sqlite").exists()
    units = json.load(open(run / "predictions.json", encoding="utf-8"))["documents"][0]["units"][0]
    assert units["windows"] >= 1 and units["parse_failed_windows"] == 0


@pytest.mark.slow
def test_summarize_end_to_end(tmp_path):
    run = run_mock(tmp_path, "summarize")
    m = json.load(open(run / "metrics.json", encoding="utf-8"))
    assert m["n_pred"] > 0 and m["parse_failures"] == 0
    assert any(p.name.endswith(".summary.txt") for p in (run / "raw").iterdir())
