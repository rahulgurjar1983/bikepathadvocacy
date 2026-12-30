import json
import os

import pytest


def prepared(repo):
    repo.write(
        "PROGRESS.md",
        "- [ ] **Q1.2** Privacy (FR-15.18)\n"
        "- [ ] **C1.4** Works (FR-16.6)\n"
        "- [ ] **C1.5** Parking (FR-16.7)\n",
    )
    return {
        "number": 118,
        "headRefName": "loop/C1.4-physical-works",
        "createdAt": "2026-10-10T01:00:00Z",
        "isDraft": False,
        "autoMergeRequest": None,
        "statusCheckRollup": [{"name": "test", "status": "COMPLETED", "conclusion": "FAILURE"}],
    }


def test_fr0_34_open_pr_keeps_its_owner_even_when_blocked(repo):
    from gates.loopstate import input_hash
    from gates.scheduler import choose

    pr = prepared(repo)
    assert choose([pr])["row"] == "C1.4"
    repo.write(
        ".ralph/stalls.json",
        json.dumps(
            {"C1.4": {"blocked": True, "input_hash": input_hash("C1.4"), "reason": "contract"}}
        ),
    )
    picked = choose([pr])
    assert picked["state"] == "blocked"
    assert picked["row"] == "C1.4"
    assert picked["pr"] == 118
    assert "Q1.2" not in json.loads((repo.path / ".ralph/stalls.json").read_text())
    repo.write("PROMPT.md", "Contract fixed.\n")
    assert choose([pr])["state"] == "task"


def test_fr0_34_ci_wait_spends_no_model_turn(repo):
    from gates.scheduler import choose

    pr = prepared(repo)
    pr["statusCheckRollup"] = [
        {"name": "test", "status": "IN_PROGRESS", "conclusion": "", "startedAt": "b"},
        {"name": "test", "status": "COMPLETED", "conclusion": "CANCELLED", "startedAt": "a"},
    ]
    assert choose([pr])["state"] == "waiting_ci"
    pr["statusCheckRollup"] = [{"name": "test", "status": "COMPLETED", "conclusion": "SUCCESS"}]
    pr["autoMergeRequest"] = {"enabledAt": "now"}
    assert choose([pr])["state"] == "waiting_ci"
    pr["autoMergeRequest"] = None
    assert choose([pr])["state"] == "task"


def test_fr0_34_unknown_pr_owner_fails_instead_of_poisoning_a_row(repo):
    from gates.scheduler import choose

    pr = prepared(repo)
    pr["headRefName"] = "loop/C9.9-unknown"
    with pytest.raises(ValueError, match="owner"):
        choose([pr])


def test_fr0_34_repairs_only_rows_blocked_by_another_pr(repo):
    from gates.scheduler import repair

    pr = prepared(repo)
    state = {
        "Q1.2": {"blocked": True, "reason": "Private release inputs", "input_hash": "a"},
        "C1.4": {"blocked": True, "reason": "Open PR 118 needs a contract fix", "input_hash": "b"},
        "C1.5": {"blocked": True, "reason": "Open C1.4 PR 118 fails F14", "input_hash": "c"},
    }
    repo.write(".ralph/stalls.json", json.dumps(state))
    assert repair([pr]) == ["C1.5"]
    saved = json.loads((repo.path / ".ralph/stalls.json").read_text())
    assert saved["Q1.2"] == state["Q1.2"]
    assert saved["C1.4"] == state["C1.4"]
    assert not saved["C1.5"]["blocked"]
    assert saved["C1.5"]["dependency_pr"] == 118
    backups = list((repo.path / ".ralph").glob("stalls-before-repair-*.json"))
    assert len(backups) == 1
    assert json.loads(backups[0].read_text()) == state
    assert repair([pr]) == []


def test_fr0_34_all_blocked_is_distinct_from_all_done(repo):
    from gates.loopstate import input_hash
    from gates.scheduler import choose

    prepared(repo)
    repo.write(
        ".ralph/stalls.json",
        json.dumps(
            {
                ident: {"blocked": True, "input_hash": input_hash(ident), "reason": "missing input"}
                for ident in ("Q1.2", "C1.4", "C1.5")
            }
        ),
    )
    decision = choose([])
    assert decision["state"] == "blocked"
    assert len(decision["blocked_rows"]) == 3
    repo.write("PROGRESS.md", "- [x] **C1.4** Done (FR-16.6)\n")
    assert choose([])["state"] == "idle"


def test_fr0_34_blocker_uses_controller_inputs_and_reopens_for_gate_change(
    repo, tmp_path, monkeypatch
):
    from gates.loopstate import input_hash

    prepared(repo)
    control = tmp_path / "control"
    control.mkdir()
    (control / "PROGRESS.md").write_text((repo.path / "PROGRESS.md").read_text())
    monkeypatch.setenv("RALPH_CONTROL_DIR", str(control))
    original = input_hash("C1.4")
    repo.write("PROMPT.md", "Old task branch prompt.\n")
    assert input_hash("C1.4") == original
    (control / "gates").mkdir()
    (control / "gates/inputs.py").write_text("new operator rule\n")
    assert input_hash("C1.4") != original


def test_fr0_34_a_run_wait_holds_its_row_only_while_the_run_goes(repo, tmp_path, monkeypatch):
    from gates.loopstate import finish, is_blocked
    from gates.scheduler import choose

    prepared(repo)
    status = tmp_path / "status"
    status.write_text("in_progress")
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "gh").write_text(
        '#!/bin/sh\n[ "$1 $2 $3 $4 $5" = "run view 42 --json status" ] || exit 9\n'
        f'printf \'{{"status": "%s"}}\' "$(cat {status})"\n'
    )
    (tools / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}:{os.environ['PATH']}")
    result = {"row": "Q1.2", "status": "waiting_run", "reason": "snapshots run 42 still fetching"}
    repo.write(".ralph/turn-result.json", json.dumps(result))
    with pytest.raises(ValueError, match="run ID"):
        finish("Q1.2", "no", 3)
    repo.write(".ralph/turn-result.json", json.dumps(result | {"run": 42}))
    finish("Q1.2", "no", 3)
    assert is_blocked("Q1.2")
    assert choose([])["row"] == "C1.4"
    status.write_text("completed")
    assert not is_blocked("Q1.2")
    assert choose([])["row"] == "Q1.2"


def test_fr0_34_a_green_pr_that_conflicts_with_main_gets_a_turn(repo):
    from gates.scheduler import choose

    pr = prepared(repo)
    pr["statusCheckRollup"] = [{"name": "test", "status": "COMPLETED", "conclusion": "SUCCESS"}]
    pr["autoMergeRequest"] = {"enabledAt": "now"}
    pr["mergeable"] = "MERGEABLE"
    assert choose([pr])["state"] == "waiting_ci"
    pr["mergeable"] = "CONFLICTING"
    picked = choose([pr])
    assert picked["state"] == "task"
    assert picked["row"] == "C1.4"
    assert picked["pr"] == 118


def test_fr0_34_the_pr_list_asks_github_whether_each_pr_conflicts(repo, tmp_path, monkeypatch):
    from gates.scheduler import choose, fetch_prs

    pr = prepared(repo)
    pr["statusCheckRollup"] = [{"name": "test", "status": "COMPLETED", "conclusion": "SUCCESS"}]
    pr["autoMergeRequest"] = {"enabledAt": "now"}
    pr["mergeable"] = "CONFLICTING"
    (tmp_path / "pr.json").write_text(json.dumps(pr))
    fake = tmp_path / "bin/gh"
    fake.parent.mkdir()
    fake.write_text(
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        f"pr = json.load(open({str(tmp_path / 'pr.json')!r}))\n"
        "fields = sys.argv[sys.argv.index('--json') + 1].split(',')\n"
        "print(json.dumps([{key: pr[key] for key in fields if key in pr}]))\n"
    )
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake.parent}{os.pathsep}{os.environ['PATH']}")
    prs = fetch_prs()
    assert prs[0]["mergeable"] == "CONFLICTING"
    assert choose(prs)["state"] == "task"


def release(number, status, row="C1.4", run=77):
    return {
        "databaseId": run,
        "status": status,
        "displayTitle": f"Merge pull request #{number} from owner/loop/{row}-physical-works",
    }


def merged(repo):
    repo.write(
        "PROGRESS.md",
        "- [~] **C1.4** Works (FR-16.6)\n- [ ] **C1.5** Parking (FR-16.7)\n",
    )


def test_fr0_42_a_row_whose_merge_is_still_releasing_gives_way_to_the_next_row(repo):
    from gates.scheduler import choose

    merged(repo)
    assert choose([])["row"] == "C1.4"
    for status in ("queued", "in_progress", "waiting"):
        picked = choose([], [release(9, status)])
        assert picked["state"] == "task"
        assert picked["row"] == "C1.5"


def test_fr0_42_a_row_with_nothing_else_to_run_waits_without_a_model_turn(repo):
    from gates.scheduler import choose

    repo.write("PROGRESS.md", "- [~] **C1.4** Works (FR-16.6)\n")
    picked = choose([], [release(9, "in_progress")])
    assert picked["state"] == "waiting_release"
    assert picked["row"] == "C1.4"
    assert picked["run"] == 77
    assert "release" in picked["reason"]


def test_fr0_42_a_finished_release_run_lets_the_row_go_on(repo):
    from gates.scheduler import choose

    repo.write("PROGRESS.md", "- [~] **C1.4** Works (FR-16.6)\n")
    assert choose([], [release(9, "completed")]) == {
        "state": "task",
        "row": "C1.4",
        "title": "Works (FR-16.6)",
    }


def test_fr0_42_a_release_for_another_row_or_an_open_row_holds_nothing(repo):
    from gates.scheduler import choose

    merged(repo)
    assert choose([], [release(9, "in_progress", row="C1.9")])["row"] == "C1.4"
    repo.write("PROGRESS.md", "- [ ] **C1.4** Works (FR-16.6)\n")
    assert choose([], [release(9, "in_progress")])["row"] == "C1.4"
    repo.write("PROGRESS.md", "- [~] **C1.4** Works (FR-16.6)\n")
    odd = release(9, "in_progress") | {"displayTitle": "docs: tidy"}
    assert choose([], [odd])["row"] == "C1.4"


def test_fr0_42_an_open_pr_of_the_row_is_never_held_by_a_release(repo):
    from gates.scheduler import choose

    pr = prepared(repo)
    repo.write("PROGRESS.md", "- [~] **C1.4** Works (FR-16.6)\n")
    assert choose([pr], [release(9, "in_progress")])["state"] == "task"


def fake_gh(tmp_path, monkeypatch, runs):
    fake = tmp_path / "bin/gh"
    fake.parent.mkdir()
    fake.write_text(
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "if sys.argv[1:3] == ['pr', 'list']:\n"
        "    print('[]')\n"
        "elif sys.argv[1:3] == ['run', 'list']:\n"
        "    assert '--workflow' in sys.argv and 'release.yml' in sys.argv\n"
        "    assert '--branch' in sys.argv and 'main' in sys.argv\n"
        f"    {runs}\n"
        "else:\n"
        "    sys.exit(9)\n"
    )
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake.parent}{os.pathsep}{os.environ['PATH']}")


def test_fr0_42_the_release_list_comes_from_github(repo, tmp_path, monkeypatch):
    from gates.scheduler import fetch_releases

    runs = json.dumps([release(9, "in_progress")])
    fake_gh(tmp_path, monkeypatch, f"print({runs!r})")
    assert fetch_releases() == [release(9, "in_progress")]


def test_fr0_42_a_github_error_on_the_release_list_is_an_error_not_a_go(
    repo, tmp_path, monkeypatch, capsys
):
    from gates.scheduler import main

    repo.write("PROGRESS.md", "- [~] **C1.4** Works (FR-16.6)\n")
    fake_gh(
        tmp_path, monkeypatch, "print('HTTP 502 from the run list', file=sys.stderr); sys.exit(1)"
    )
    assert main(["pick"]) == 2
    assert "HTTP 502 from the run list" in capsys.readouterr().err
    assert json.loads((repo.path / ".ralph/status.json").read_text())["phase"] == "scheduler_retry"


def test_fr0_42_a_held_row_makes_the_scheduler_exit_with_the_wait_code(
    repo, tmp_path, monkeypatch, capsys
):
    from gates.scheduler import main

    repo.write("PROGRESS.md", "- [~] **C1.4** Works (FR-16.6)\n")
    runs = json.dumps([release(9, "queued")])
    fake_gh(tmp_path, monkeypatch, f"print({runs!r})")
    assert main(["pick"]) == 6
    assert json.loads((repo.path / ".ralph/status.json").read_text())["phase"] == (
        "waiting_release"
    )
