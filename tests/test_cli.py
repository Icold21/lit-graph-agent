from lit_graph.cli import main
from lit_graph.config import settings


def test_check_rejects_path_traversal():
    assert main(["--check", "--id", "../outside"]) == 1


def test_delete_requires_confirmation_in_non_interactive_mode(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "default_vaults_dir", tmp_path)
    base = tmp_path / "demo"
    base.mkdir()
    (base / "_state.json").write_text("{}", encoding="utf-8")

    assert main(["--delete", "--id", "demo"]) == 1
    assert base.exists()

    assert main(["--delete", "--id", "demo", "--yes"]) == 0
    assert not base.exists()
