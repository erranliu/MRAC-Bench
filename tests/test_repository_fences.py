import json
from dataclasses import replace
from types import SimpleNamespace

import pytest
import yaml
from test_spec_budget import audit, repair
from test_trial import SpecFlowAgent

from mracbench.models import BenchError
from mracbench.repository_audit import parse_audit
from mracbench.repository_flow import parse_needs_input, resume_repository_run
from mracbench.revisions import revision_policy
from mracbench.runner import run_case

REPO = SimpleNamespace(commit="fixed-head")
BODY = '{"audit_id":"a1","findings":[]}'


@pytest.mark.parametrize(
    "reply",
    [BODY, f"```json\n{BODY}\n```", f"```\n{BODY}\n```", f" \r\n```JSON\r\n{BODY}\r\n```\r\n "],
)
def test_v7_accepts_only_json_or_one_complete_wrapper(reply):
    assert parse_audit(reply, "a1", REPO, allow_fence=True) == json.loads(BODY)


@pytest.mark.parametrize("version", range(2, 7))
def test_historical_revisions_keep_rejecting_wrapped_json(version):
    policy = revision_policy("repository-spec-freeze", version)
    assert not policy.allow_fence
    with pytest.raises(BenchError, match="Invalid repository audit"):
        parse_audit(f"```json\n{BODY}\n```", "a1", REPO, allow_fence=policy.allow_fence)


@pytest.mark.parametrize(
    "reply",
    [
        f"Analysis first.\n```json\n{BODY}\n```",
        f"```json\n{BODY}\n```\nExplanation after.",
        f"```json\n{BODY}\n```\n```json\n{BODY}\n```",
        f"```json\n```json\n{BODY}\n```\n```",
        f"```json\n{BODY}",
        f"```python\n{BODY}\n```",
        '{"audit_id":"a1","findings":[],"audit_id":"a1"}',
        '{"audit_id":"a1","findings":[NaN]}',
        '{"audit_id":"wrong","findings":[]}',
        '{"audit_id":"a1","findings":[],"extra":true}',
        '{"audit_id":"a1","findings":{}}',
        '{"audit_id":"a1","findings":[{"severity":"P4","title":"T","evidence":"E"}]}',
        '{"audit_id":"a1","findings":[{"severity":"P1","title":"","evidence":"E"}]}',
        '{"audit_id":"a1","findings":[{"severity":"P1","title":"T"}]}',
        '{"audit_id":"a1","findings":[{"severity":"P1","title":"T","evidence":"E","fix":"F"}]}',
        '{"audit_id":"a1","findings":[]',
    ],
)
def test_v7_does_not_recover_prose_ambiguous_wrappers_or_invalid_content(reply):
    for text in (reply, f"```json\n{reply}\n```"):
        with pytest.raises(BenchError) as caught:
            parse_audit(text, "a1", REPO, allow_fence=True)
        assert caught.value.kind == "AUDIT_INVALID"


def test_finding_text_is_preserved_and_backticks_in_strings_are_not_removed():
    value = {
        "audit_id": "a1",
        "findings": [{"severity": "P2", "title": "中文", "evidence": "Keep ```json literally."}],
    }
    text = "```json\n" + json.dumps(value, ensure_ascii=False) + "\n```"
    assert parse_audit(text, "a1", REPO, allow_fence=True) == value


NEEDS = json.dumps(
    {"disposition": "needs_input", "reason": "Missing fact", "questions": ["Which outcome?"]}
)


def test_needs_input_wrapper_uses_the_same_narrow_policy():
    fenced = f"```json\n{NEEDS}\n```"
    assert parse_needs_input(fenced, "a1", allow_fence=True)["questions"] == ["Which outcome?"]
    with pytest.raises(BenchError):
        parse_needs_input(fenced, "a1")
    for invalid in (f"Analysis\n{fenced}", '```json\n{"disposition":"needs_input"}\n```'):
        with pytest.raises(BenchError):
            parse_needs_input(invalid, "a1", allow_fence=True)


def fenced_audit(request):
    return "```json\n" + audit(request) + "\n```"


def test_current_run_accepts_fenced_audits_and_keeps_raw_bytes(current_project, config):
    agent = SpecFlowAgent([fenced_audit, fenced_audit])
    path, result = run_case(replace(config, protocol_id="spec-mrac-v2"), agent)
    assert result["status"] == "CONVERGED", result["error"]
    assert result["protocol_version"] == 7 and result["audit_rounds"] == 2
    for stage in ("audit-01", "audit-02"):
        assert (
            (path / "raw" / stage / "final.txt").read_text(encoding="utf-8").startswith("```json")
        )
        assert json.loads((path / "audits" / f"{stage}.json").read_bytes())["findings"] == []


@pytest.mark.parametrize("version", [6, 7])
def test_saved_policy_survives_live_protocol_upgrade(current_project, config, version):
    descriptor = current_project / "protocols/spec-mrac-v2/protocol.yaml"
    data = yaml.safe_load(descriptor.read_bytes())
    data["version"] = version
    descriptor.write_text(yaml.safe_dump(data), encoding="utf-8")

    def needs(_request):
        return NEEDS

    path, initial = run_case(
        replace(config, protocol_id="spec-mrac-v2"),
        SpecFlowAgent([lambda r: audit(r, "P2"), needs]),
    )
    assert initial["status"] == "NEEDS_INPUT"
    data["version"] = 7
    descriptor.write_text(yaml.safe_dump(data), encoding="utf-8")
    answer = current_project / "answer.md"
    answer.write_text("Return null.", encoding="utf-8")
    _, result = resume_repository_run(
        path, SpecFlowAgent([repair, fenced_audit, fenced_audit]), answer
    )
    assert result["protocol_version"] == version
    assert result["status"] == ("CONVERGED" if version == 7 else "AUDIT_INVALID"), result["error"]


@pytest.mark.parametrize("partial_edit", [False, True])
def test_v7_fenced_needs_input_cannot_accept_partial_edits(current_project, config, partial_edit):
    def needs(request):
        if partial_edit:
            repair(request)
        return f"```json\n{NEEDS}\n```"

    _, result = run_case(
        replace(config, protocol_id="spec-mrac-v2"),
        SpecFlowAgent([lambda r: audit(r, "P1"), needs]),
    )
    assert result["status"] == ("FIX_INVALID" if partial_edit else "NEEDS_INPUT"), result["error"]
