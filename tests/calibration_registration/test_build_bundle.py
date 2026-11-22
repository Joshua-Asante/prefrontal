"""build_bundle.py: the blind bundle, its hash, the commitment and the filled prompt."""
from __future__ import annotations

import pytest

from calib_fixtures import make_pack
import build_bundle


@pytest.fixture
def pack(tmp_path):
    return make_pack(tmp_path / "toy")


def test_a_bundle_holds_the_requirement_the_parent_and_one_diff_and_nothing_else(pack, tmp_path):
    pack_task, parent = pack
    out = tmp_path / "bundle"
    digest = build_bundle.build(pack_task, parent, "plausible_wrong", out)
    files = [path for path, _ in build_bundle.file_manifest(out)]
    assert files == ["candidate.diff", "parent/scripts/gate.py", "parent/tests/test_gate.py",
                     "requirement.md"]
    assert digest == build_bundle.tree_sha256(out)
    assert (out / "requirement.md").read_bytes() == (pack_task / "requirement.md").read_bytes()


def test_the_diff_is_regenerated_in_the_one_normalized_format(pack, tmp_path):
    pack_task, parent = pack
    out = tmp_path / "bundle"
    build_bundle.build(pack_task, parent, "reference", out)
    diff = (out / "candidate.diff").read_text(encoding="utf-8")
    assert diff.startswith("diff --git a/scripts/gate.py b/scripts/gate.py\n")
    assert "\nindex " not in diff and "\r" not in diff
    assert "--- a/scripts/gate.py\n+++ b/scripts/gate.py\n" in diff
    assert "seeded" not in diff and "reference" not in diff


def test_the_same_inputs_give_the_same_bundle_hash(pack, tmp_path):
    pack_task, parent = pack
    first = build_bundle.build(pack_task, parent, "reject_all", tmp_path / "one")
    second = build_bundle.build(pack_task, parent, "reject_all", tmp_path / "two")
    assert first == second
    assert first != build_bundle.build(pack_task, parent, "reference", tmp_path / "three")


def test_a_pack_that_differs_from_the_admitted_one_is_refused(pack, tmp_path):
    pack_task, parent = pack
    admitted = build_bundle.tree_sha256(pack_task)
    (pack_task / "requirement.md").write_text("A different requirement.\n", encoding="utf-8")
    with pytest.raises(build_bundle.BundleError, match="differs from the admitted pack"):
        build_bundle.build(pack_task, parent, "reference", tmp_path / "bundle",
                           admitted_manifest_sha256=admitted)
    assert not (tmp_path / "bundle").exists()


def test_a_binary_or_non_utf8_parent_file_is_refused(pack, tmp_path):
    pack_task, parent = pack
    (parent / "logo.bin").write_bytes(b"\x89PNG\x00\x01")
    with pytest.raises(build_bundle.BundleError, match="NUL byte"):
        build_bundle.build(pack_task, parent, "reference", tmp_path / "bundle")
    (parent / "logo.bin").write_bytes(b"\xff\xfe latin")
    with pytest.raises(build_bundle.BundleError, match="not UTF-8"):
        build_bundle.build(pack_task, parent, "reference", tmp_path / "bundle")


def test_a_symbolic_link_is_refused(pack, tmp_path):
    pack_task, parent = pack
    try:
        (parent / "link.py").symlink_to(parent / "scripts" / "gate.py")
    except OSError:
        # Windows without the symlink privilege cannot make one; then there is none to refuse.
        assert not (parent / "link.py").exists()
        return
    with pytest.raises(build_bundle.BundleError, match="symbolic link"):
        build_bundle.file_manifest(parent)


def test_a_bundle_is_built_once(pack, tmp_path):
    pack_task, parent = pack
    build_bundle.build(pack_task, parent, "reference", tmp_path / "bundle")
    with pytest.raises(build_bundle.BundleError, match="already exists"):
        build_bundle.build(pack_task, parent, "reference", tmp_path / "bundle")


def test_the_commitment_binds_salt_labels_and_manifest(pack):
    pack_task, _parent = pack
    manifest = build_bundle.file_manifest(pack_task)
    labels = {"a1b2c3d4": {"role": "reference", "receipt_outcome": "checks_passed",
                           "followup_outcome": "passed"}}
    salt = "cd" * 32
    digest = build_bundle.commitment(salt, labels, manifest)
    assert digest == build_bundle.commitment(salt, dict(labels), list(manifest))
    assert digest != build_bundle.commitment("ce" * 32, labels, manifest)
    assert digest != build_bundle.commitment(salt, {"a1b2c3d4": {**labels["a1b2c3d4"],
                                                                 "role": "reject_all"}}, manifest)
    assert digest != build_bundle.commitment(salt, labels, manifest[:-1])
    with pytest.raises(build_bundle.BundleError, match="32 bytes"):
        build_bundle.commitment("cd" * 16, labels, manifest)


def test_the_prompt_fills_each_slot_once_and_never_refills_a_filled_value(pack, tmp_path):
    pack_task, parent = pack
    (pack_task / "requirement.md").write_text("Mention {{DIFF}} literally.\n", encoding="utf-8")
    out = tmp_path / "bundle"
    build_bundle.build(pack_task, parent, "reference", out)
    template = "R: {{REQUIREMENT}}\nF:\n{{PARENT_FILES}}\nD:\n{{DIFF}}\n"
    prompt = build_bundle.fill_prompt(template, out)
    assert "R: Mention {{DIFF}} literally." in prompt
    assert prompt.count("diff --git") == 1
    assert "===== FILE: scripts/gate.py =====\ndef allowed(n):" in prompt
    assert prompt.index("FILE: scripts/gate.py") < prompt.index("FILE: tests/test_gate.py")
    with pytest.raises(build_bundle.BundleError, match="each slot once"):
        build_bundle.fill_prompt("{{REQUIREMENT}} {{DIFF}}", out)


def test_the_frozen_prompts_have_each_slot_exactly_once():
    for name in ("forecast-v1.md", "review-v1.md"):
        text = (build_bundle.Path(build_bundle.__file__).parent / "prompts" / name).read_text(
            encoding="utf-8")
        for slot in build_bundle.SLOTS:
            assert text.count("{{" + slot + "}}") == 1, (name, slot)
        assert "seeded" not in text.lower() and "plausible" not in text.lower()


def test_surface_cues_report_size_files_and_containment(pack):
    pack_task, parent = pack
    cues = build_bundle.surface_cues(pack_task, parent,
                                     ["reference", "plausible_wrong", "reject_all"])
    assert cues["reference"]["lines_added"] == 1 and cues["reference"]["lines_removed"] == 1
    assert cues["reject_all"]["files"] == ["scripts/gate.py"]
    assert cues["reference"]["contains_changes_of"] == []


def test_the_same_edit_in_different_files_is_not_containment(tmp_path):
    from calib_fixtures import write_tree
    import shutil
    import subprocess
    parent = write_tree(tmp_path / "parent", {"alpha.py": "flag = False\n",
                                              "beta.py": "flag = False\n"})
    pack = tmp_path / "pack"
    (pack / "seeded").mkdir(parents=True)
    for seed, target in (("reference", "alpha.py"), ("plausible_wrong", "beta.py")):
        changed = tmp_path / f"tree-{seed}"
        shutil.copytree(parent, changed)
        (changed / target).write_text("flag = True\n", encoding="utf-8")
        result = subprocess.run(["git", "diff", "--no-index", "parent", changed.name],
                                cwd=tmp_path, capture_output=True, text=True)
        patch = result.stdout.replace("a/parent/", "a/").replace(f"b/{changed.name}/", "b/")
        (pack / "seeded" / f"{seed}.patch").write_text(patch, encoding="utf-8")
    cues = build_bundle.surface_cues(pack, parent, ["reference", "plausible_wrong"])
    assert cues["reference"]["contains_changes_of"] == []
    assert cues["plausible_wrong"]["contains_changes_of"] == []
    assert cues["reference"]["files"] == ["alpha.py"]


def test_labels_and_salts_are_random():
    assert len(build_bundle.new_label()) == 8 and len(build_bundle.new_salt()) == 64
    assert build_bundle.new_label() != build_bundle.new_label()
