from inspect import signature

from forge.generate.prompts import developer_prompt, tester_prompt as build_tester_prompt


def test_tester_prompt_uses_only_spec_and_base_files():
    spec = {"title": "Cart pricing"}
    base_files = {"cart/pricing.py": "def tax(): ..."}
    reference = "def private_reference(): return 483"
    developer = developer_prompt(spec, {**base_files, "cart/private.py": reference}, ["cart/private.py"])
    tester = build_tester_prompt(spec, base_files)
    assert list(signature(build_tester_prompt).parameters) == ["spec", "files"]
    assert reference in developer[1]["content"]
    assert reference not in tester[1]["content"]
    assert "def tax()" in tester[1]["content"]
