import hashlib
import json
import pytest

ARGS = ("encode", "httpx", "0.28.0", "proxies")
NOTE = "The old `proxies` parameter was dropped in this version."


def source(vm, text=NOTE, status=200, **changes):
    data = dict(tag_name="0.28.0", draft=False, prerelease=False, body=text,
                html_url="https://github.com/encode/httpx/releases/tag/0.28.0")
    data.update(changes)
    vm.mock_web(r"^https://api\.github\.com/repos/encode/httpx/releases/tags/0\.28\.0$",
                {"status": status, "body": json.dumps(data)})


@pytest.fixture
def witness(direct_vm, direct_deploy):
    direct_vm.check_pickling = True
    return direct_deploy("contracts/ReleaseWitness.py")


@pytest.mark.parametrize("label", ["REMOVED", "DEPRECATED", "UNCLEAR"])
def test_record_and_validator_replay(direct_vm, witness, label, monkeypatch):
    # gltest 0.31.0rc1 has a no-op Sandbox host call. Replay the real
    # closure in-process and wrap its value, leaving strict_eq unmodified.
    # This checks comparison behavior only. Studio tests cover real isolation.
    import genlayer as gl
    monkeypatch.setattr(gl.vm, "spawn_sandbox", lambda fn: gl.vm.Return(calldata=fn()))
    source(direct_vm)
    direct_vm.mock_llm(r"Classify the API change.*proxies", label)
    witness.inspect_release(*ARGS)
    assert direct_vm.run_validator(index=0)
    assert direct_vm.run_validator(index=1)
    direct_vm.clear_mocks()
    direct_vm.mock_llm("Classify", "  " + label.lower() + "\n")
    assert direct_vm.run_validator(index=1)
    alternative = 2 if label == "REMOVED" else 1
    assert not direct_vm.run_validator(index=1, leader_result=alternative)
    direct_vm.clear_mocks()
    source(direct_vm, NOTE + " Edited.")
    assert not direct_vm.run_validator(index=0)
    data = json.loads(witness.lookup("Encode", "HTTPX", *ARGS[2:]))
    assert data["label"] == label and data["line"] == NOTE
    assert data["sha256"] == hashlib.sha256(NOTE.encode()).hexdigest()
    assert data["submitted_by"]
    assert not witness.lookup(*ARGS[:3], "other")


def test_edits_are_append_only(direct_vm, witness):
    source(direct_vm)
    direct_vm.mock_llm("Classify", "REMOVED")
    witness.inspect_release(*ARGS)
    original = witness.lookup(*ARGS)
    with direct_vm.expect_revert("Snapshot already recorded"):
        witness.inspect_release(*ARGS)
    direct_vm.clear_mocks()
    source(direct_vm, "Correction: `proxies` now warns.")
    direct_vm.mock_llm("Classify", "DEPRECATED")
    witness.inspect_release(*ARGS)
    assert json.loads(witness.lookup(*ARGS))["label"] == "DEPRECATED"
    assert witness.snapshot(*ARGS, json.loads(original)["sha256"]) == original
    direct_vm.clear_mocks()
    source(direct_vm)
    witness.inspect_release(*ARGS)
    assert witness.lookup(*ARGS) == original


@pytest.mark.parametrize("bad", ["..", "a/../../b", "x?y", "x%20", "", "a"*81, "x#y", "測"])
def test_path_guard(direct_vm, witness, bad):
    with direct_vm.expect_revert("Invalid release coordinate"):
        witness.inspect_release(bad, *ARGS[1:])


@pytest.mark.parametrize("changes, error", [
    (dict(status=429), "Release unavailable"),
    (dict(draft=True), "stable release"),
    (dict(prerelease=True), "stable release"),
    (dict(tag_name="v0"), "stable release"),
    (dict(html_url="https://example.org/elsewhere"), "stable release"),
    (dict(text=None), "Missing or oversized"),
    (dict(text="Only `proxies_v2` changed"), "Need one short line"),
    (dict(text=NOTE+"\n"+NOTE), "Need one short line"),
    (dict(text=NOTE+"x"*320), "Need one short line"),
])
def test_reject_bad_sources(direct_vm, witness, changes, error):
    source(direct_vm, **changes)
    with direct_vm.expect_revert(error):
        witness.inspect_release(*ARGS)
    assert not witness.lookup(*ARGS)


def test_invalid_label(direct_vm, witness):
    source(direct_vm)
    direct_vm.mock_llm("Classify", "REMOVED but perhaps still exists")
    with direct_vm.expect_revert("Invalid model label"):
        witness.inspect_release(*ARGS)
    assert not witness.lookup(*ARGS)
