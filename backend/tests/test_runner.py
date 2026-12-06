
import pytest

from forge import runner
from forge.graph import build_graph
from forge.patches import module_source


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "docker_available", lambda: False)

    (tmp_path / "test_base.py").write_text(
        "def test_baseline():\n    assert True\n",
        encoding="utf-8",
    )

    (tmp_path / "cart").mkdir()
    (tmp_path / "cart" / "__init__.py").touch()

    return tmp_path


def test_pass_and_copy(repo):
    result = runner.run_tests(
        repo,
        extra_tests={
            "test_extra.py": "def test_extra():\n    assert True\n"
        },
    )

    assert result.passed
    assert len(result.cases) == 2
    assert result.isolation == "none"
    assert not (repo / "test_extra.py").exists()


def test_missing_docker_image_uses_local_runner(repo, monkeypatch):
    monkeypatch.setattr(runner, "docker_available", lambda: True)
    monkeypatch.setattr(runner, "_image_available", lambda image: False)

    result = runner.run_tests(repo)

    assert result.passed
    assert result.isolation == "none"


@pytest.mark.parametrize("configured_in_project", [True, False])
def test_custom_python_layout(repo, monkeypatch, configured_in_project):
    (repo / "launcher").mkdir()
    (repo / "launcher" / "inventory.py").write_text("def count():\n    return 3\n", encoding="utf-8")
    if configured_in_project:
        (repo / "pyproject.toml").write_text(
            '[tool.setuptools.packages.find]\nwhere = ["launcher"]\n', encoding="utf-8",
        )
    else:
        monkeypatch.setenv("FORGE_PYTHON_IMPORT_PATHS", "launcher")

    extra_tests = {"test_inventory.py": "from inventory import count\n\ndef test_count():\n    assert count() == 3\n"}
    assert runner.run_tests(repo, extra_tests=extra_tests).passed
    assert module_source(repo, "inventory")[0] == "launcher/inventory.py"
    assert any(node.id == "inventory.count" for node in build_graph(repo).nodes)


def test_patch_selected_test(repo):
    patch = """--- a/test_base.py
+++ b/test_base.py
@@ -1,2 +1,2 @@
 def test_baseline():
-    assert True
+    assert False
"""

    result = runner.run_tests(
        repo,
        patch=patch,
        select="test_base.py::test_baseline",
    )

    assert result.failure_kind == "assertion"
    assert "assert True" in (
        repo / "test_base.py"
    ).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "module,symbols,kind",
    [
        ("cart.discounts", ("cart.discounts",), "import_or_attribute"),
        ("unknown_dependency", ("cart.discounts",), "infra_error"),
    ],
)
def test_collection_import(repo, module, symbols, kind):
    result = runner.run_tests(
        repo,
        extra_tests={"test_feature.py": f"import {module}\n"},
        contract_symbols=symbols,
    )

    assert result.failure_kind == kind


def test_escaping_path_is_rejected(repo):
    result = runner.run_tests(
        repo,
        extra_tests={"../escaped.py": ""},
    )

    assert result.failure_kind == "infra_error"


def test_timeout(repo):
    result = runner.run_tests(
        repo,
        timeout=0.1,
        extra_tests={
            "test_slow.py": (
                "import time\n"
                "def test_slow():\n"
                "    time.sleep(10)\n"
            ),
        },
    )

    assert result.failure_kind == "infra_error"


def test_coverage_maps_only_requested_executed_lines(repo):
    (repo / "stock.py").write_text(
        "def check():\n    return 1\n",
        encoding="utf-8",
    )

    result = runner.run_tests(
        repo,
        select="test_stock.py",
        coverage_lines={"stock.py:2", "stock.py:3"},
        extra_tests={
            "test_stock.py": (
                "from stock import check\n"
                "def test_r1_example():\n"
                "    assert check() == 1\n"
            )
        },
    )

    assert result.passed
    assert result.line_coverage == {"stock.py:2": ["R1"]}
