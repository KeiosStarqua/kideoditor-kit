from __future__ import annotations

import ast
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[3] / "src" / "kideoditor_kit"


def _imported_modules(path: Path) -> set[tuple[str, bool]]:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    rel = path.resolve().relative_to(SRC).with_suffix("")
    pkg_parts = [SRC.name, *rel.parts[:-1]]
    modules: set[tuple[str, bool]] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add((alias.name, False))
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                if node.module:
                    modules.add((node.module, False))
                continue
            base_parts = pkg_parts[: len(pkg_parts) - (node.level - 1)]
            if node.module:
                modules.add((".".join([*base_parts, *node.module.split(".")]), True))
            else:
                for alias in node.names:
                    modules.add((".".join([*base_parts, alias.name]), True))
    return modules


def _python_files(layer: str) -> list[Path]:
    root = SRC / layer
    if not root.exists():
        return []
    return sorted(root.rglob("*.py"))


def _is_within(module: str, layer: str) -> bool:
    return module == f"kideoditor_kit.{layer}" or module.startswith(f"kideoditor_kit.{layer}.")


def test_execution_layer_imports_no_kideoditor_modules_and_only_stdlib() -> None:
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    for path in _python_files("execution"):
        for module, is_relative in _imported_modules(path):
            if is_relative:
                assert _is_within(module, "execution"), f"{path.relative_to(SRC)} imports {module}"
                continue
            assert not module.startswith("kideoditor_kit"), (
                f"{path.relative_to(SRC)} imports {module}"
            )
            assert module.split(".")[0] in stdlib, (
                f"{path.relative_to(SRC)} imports non-stdlib module {module}"
            )


def test_contracts_imports_no_outer_layers() -> None:
    forbidden = ("adapters", "application", "cli", "domains")
    for path in _python_files("contracts"):
        for module, _ in _imported_modules(path):
            for layer in forbidden:
                assert not _is_within(module, layer), f"{path.relative_to(SRC)} imports {module}"


def test_domains_never_import_cli_or_pipeline() -> None:
    for path in _python_files("domains"):
        for module, _ in _imported_modules(path):
            assert not _is_within(module, "cli"), f"{path.relative_to(SRC)} imports {module}"
            assert not _is_within(module, "pipeline"), f"{path.relative_to(SRC)} imports {module}"


def test_adapters_never_import_cli_or_pipeline() -> None:
    for path in _python_files("adapters"):
        for module, _ in _imported_modules(path):
            assert not _is_within(module, "cli"), f"{path.relative_to(SRC)} imports {module}"
            assert not _is_within(module, "pipeline"), f"{path.relative_to(SRC)} imports {module}"
