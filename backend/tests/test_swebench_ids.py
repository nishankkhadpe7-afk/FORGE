from forge.packages import pytest_id


def test_junit_ids_become_pytest_node_ids(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_cart.py").write_text("", encoding="utf-8")
    assert pytest_id("tests.test_cart::test_add_lines", tmp_path) == "tests/test_cart.py::test_add_lines"
    assert pytest_id("tests.test_cart::test_tax[10-0.07-0.70]", tmp_path) == "tests/test_cart.py::test_tax[10-0.07-0.70]"


def test_class_based_tests_keep_the_class_segment(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_cart.py").write_text("", encoding="utf-8")
    assert pytest_id("tests.test_cart.TestCart::test_x", tmp_path) == "tests/test_cart.py::TestCart::test_x"


def test_unknown_file_falls_back_to_the_original_id(tmp_path):
    assert pytest_id("tests.test_missing::test_x", tmp_path) == "tests.test_missing::test_x"
