"""The weekly job puts the pack it drafted on the page, all at once or not at all, and render accepts only that text."""
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

import render
import replay
from pmo import steering

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import pack_to_page  # noqa: E402

NEWEST = max(p.name for p in replay.saved())
WORKFLOW = (ROOT / ".github/workflows/steering-pack.yml").read_text(encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    """A scratch copy with what the weekly job has when the step runs: the build's files, the new pack and its facts."""
    page = json.loads((ROOT / "data/page.json").read_text(encoding="utf-8"))
    for name in set(render.read_from(ROOT) + (render.PAGE, f"packs/{NEWEST}", f"packs/{NEWEST[:-3]}.facts.json")):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    facts = json.loads((tmp_path / "data/facts.json").read_text(encoding="utf-8"))
    if page.get("pack"):                                         # put the scratch copy back to what a build leaves
        narrative = steering.template_narrative(facts)
        page.pop("pack")
        page["narrative_sha256"] = hashlib.sha256(narrative.encode()).hexdigest()
        (tmp_path / "data/page.json").write_text(json.dumps(page), encoding="utf-8")
        (tmp_path / "docs/steering-pack.md").write_text(render.HEAD + narrative + render.MARK + json.dumps(steering.check(narrative, facts)) + "\n", encoding="utf-8")
        (tmp_path / render.PAGE).write_text(render.page(tmp_path), encoding="utf-8")
    assert json.loads((tmp_path / f"packs/{NEWEST[:-3]}.facts.json").read_text(encoding="utf-8")) == facts, "the newest pack was written from the committed facts"
    return tmp_path


def _bytes(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_the_pack_goes_on_the_page_whole_and_the_page_checks(repo, capsys):
    before = json.loads((repo / "data/page.json").read_text(encoding="utf-8"))
    assert pack_to_page.main([f"packs/{NEWEST}"], repo) == 0 and "The page shows" in capsys.readouterr().out
    assert render.main(["--check"], repo) == 0
    body = render.pack_body((repo / f"packs/{NEWEST}").read_text(encoding="utf-8"))
    saved = (repo / "docs/steering-pack.md").read_text(encoding="utf-8")
    facts = json.loads((repo / "data/facts.json").read_text(encoding="utf-8"))
    assert saved == render.HEAD + body + render.MARK + json.dumps(steering.check(body, facts)) + "\n"
    after = json.loads((repo / "data/page.json").read_text(encoding="utf-8"))
    assert after == {**before, "pack": f"packs/{NEWEST}", "narrative_sha256": hashlib.sha256(body.encode()).hexdigest()}
    page = (repo / render.PAGE).read_text(encoding="utf-8")
    assert f"<pre>{html.escape(body)}</pre>" in page and f"The text of <a style='color:#1d4a4f' href='https://github.com/ferdinandozcc/pmo-data-foundation/blob/main/packs/{NEWEST}'>" in page
    assert "Written by the template" not in page and not body.startswith("#") and body.startswith("Facts as of")


def test_every_saved_pack_passes_the_check_without_its_heading():
    for pack in replay.saved():
        text, facts = pack.read_text(encoding="utf-8"), json.loads(pack.with_suffix(".facts.json").read_text(encoding="utf-8"))
        body = render.pack_body(text)
        assert text.startswith("# ") and text.strip() == text.splitlines()[0] + "\n\n" + body, pack.name
        assert steering.check(body, facts)["passed"] and render.MARK not in body, pack.name
    assert render.pack_body("No heading here.\n\n# Later heading\n") == "No heading here.\n\n# Later heading"


def _spoil_check(repo):
    path = repo / f"packs/{NEWEST}"
    path.write_text(path.read_text(encoding="utf-8") + "\nThe backlog holds 1847 open defects.\n", encoding="utf-8")


def _other_facts(repo):
    path = repo / f"packs/{NEWEST[:-3]}.facts.json"
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "sprint": 99}), encoding="utf-8")


def _mark(repo):
    path = repo / f"packs/{NEWEST}"
    path.write_text(path.read_text(encoding="utf-8") + "\n\nGrounding check: fine\n", encoding="utf-8")


@pytest.mark.parametrize("spoil, name, said", [
    (lambda r: None, "packs/replay.json", "is not a saved pack"),
    (lambda r: None, "packs/../packs/x.md", "is not a saved pack"),
    (lambda r: None, "packs/2031-01-06.md", "is not a saved pack"),
    (lambda r: (r / f"packs/{NEWEST[:-3]}.facts.json").unlink(), None, "facts.json is missing"),
    (_other_facts, None, "written from other facts than data/facts.json"),
    (_spoil_check, None, "does not pass the grounding check"),
    (_mark, None, "holds the line that ends the text"),
    (lambda r: (r / "packs/replay.json").write_text('{"packs": {}}', encoding="utf-8"), None, "The page does not render"),
])
def test_a_pack_that_cannot_go_on_the_page_changes_nothing(repo, capsys, spoil, name, said):
    spoil(repo)
    before = _bytes(repo)
    assert pack_to_page.main([name or f"packs/{NEWEST}"], repo) == 1
    assert said in capsys.readouterr().err and _bytes(repo) == before


def test_when_one_file_cannot_be_written_the_others_are_put_back(repo, monkeypatch):
    out, before, real = pack_to_page.files(f"packs/{NEWEST}", repo), _bytes(repo), Path.write_text

    def fails_on_the_page(self, *a, **k):
        if self.name == "index.html":
            raise OSError("disk full")
        return real(self, *a, **k)

    monkeypatch.setattr(Path, "write_text", fails_on_the_page)
    with pytest.raises(OSError):
        pack_to_page.write(out, repo)
    assert _bytes(repo) == before


def test_render_accepts_only_the_text_of_the_pack_that_is_named(repo, capsys):
    assert pack_to_page.main([f"packs/{NEWEST}"], repo) == 0
    good = _bytes(repo)

    def refused(change, said):
        for name, data in good.items():
            (repo / name).write_bytes(data)
        change()
        assert render.main(["--check"], repo) == 1 and said in capsys.readouterr().err, said

    pack, page = repo / f"packs/{NEWEST}", repo / "data/page.json"
    edit = lambda f: page.write_text(json.dumps(f(json.loads(page.read_text(encoding="utf-8")))), encoding="utf-8")  # noqa: E731
    refused(lambda: pack.write_text(pack.read_text(encoding="utf-8").replace("Off track", "On track"), encoding="utf-8"), "is not the text of")
    refused(pack.unlink, "is missing")
    refused(lambda: edit(lambda p: {**p, "pack": "docs/steering-pack.md"}), "names a pack that is not a file such as")
    refused(lambda: edit(lambda p: {**p, "pack": 7}), "names a pack that is not a file such as")
    refused(lambda: edit(lambda p: {**p, "narrative_sha256": "0" * 64}), "is not the text of")
    saved = repo / "docs/steering-pack.md"
    refused(lambda: saved.write_text(saved.read_text(encoding="utf-8").replace("Off track", "On track"), encoding="utf-8"), "is not the text of")


def test_the_draft_made_without_a_model_goes_on_the_page_as_the_template_text(repo):
    """The job with no key makes its pack from the saved template text, as the workflow's own step does."""
    saved, facts = (repo / "docs/steering-pack.md").read_text(encoding="utf-8"), json.loads((repo / "data/facts.json").read_text(encoding="utf-8"))
    narrative = saved[len(render.HEAD):].split(render.MARK)[0]
    assert narrative == steering.template_narrative(facts)
    (repo / "packs/2031-01-06.md").write_text(f"# Weekly steering pack, sprint {facts['sprint']}\n\n{narrative}\n", encoding="utf-8")
    shutil.copy(repo / "data/facts.json", repo / "packs/2031-01-06.facts.json")
    assert pack_to_page.main(["packs/2031-01-06.md"], repo) == 0 and render.main(["--check"], repo) == 0
    assert (repo / "docs/steering-pack.md").read_text(encoding="utf-8").startswith(render.HEAD + narrative + render.MARK)


def test_the_weekly_job_puts_the_pack_on_the_page_after_the_gate_and_stops_if_it_cannot():
    names = re.findall(r"^      - name: (.+)$", WORKFLOW, re.M)
    order = [next(i for i, n in enumerate(names) if n.startswith(start)) for start in
             ("Snapshot the facts", "Grounding gate", "Put this pack on the page", "Pull request description", "Open the pull request")]
    assert order == sorted(order) and len(set(order)) == 5
    step = WORKFLOW.split("- name: Put this pack on the page")[1].split("\n      - name:")[0]
    assert step.index("python tools/pack_to_page.py packs/${{ steps.d.outputs.date }}.md") < step.index("python render.py --check")
    assert "continue-on-error" not in step and "|| true" not in step, "a failure here stops the job, so no pull request shows a page of another text"
    assert "check_packs.py --require-snapshots packs/" in WORKFLOW
    paths = WORKFLOW.split("add-paths: |")[1]
    assert all(name in paths or f"{name.split('/')[0]}/*.json" in paths for name in pack_to_page.WRITTEN)
    assert "replay.py" not in WORKFLOW, "the replay is not rewritten by the paid job"


def test_the_tool_calls_no_model_and_the_page_says_which_text_it_shows():
    source = (ROOT / "tools/pack_to_page.py").read_text(encoding="utf-8")
    assert not re.search(r"anthropic|requests|urllib|datetime|time\.", source)
    page = (ROOT / render.PAGE).read_text(encoding="utf-8")
    named = json.loads((ROOT / "data/page.json").read_text(encoding="utf-8")).get("pack")
    assert ("The text of <a" in page) is bool(named) and ("Written by the template from the facts of this build." in page) is not bool(named)
