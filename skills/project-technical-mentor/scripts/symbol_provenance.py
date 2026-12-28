#!/usr/bin/env python3
"""Static symbol provenance extractor and snapshot verifier for project-technical-mentor.

Provides two deterministic capabilities using only the Python standard library:
1. Pre-explanation fact extraction (CLI & API):
   Parses Python (via `ast`) and JS/TS (via lightweight lexical scanning) source files,
   optionally tracing external base classes statically from a repository's `.venv` or
   `site-packages` (never importing or executing target code), and recommends one of the
   four standard provenance tags for every function/method:
   - `[框架覆写]`
   - `[框架约定]`
   - `[框架钩子/入口]`
   - `[自定义]`
2. Post-explanation snapshot verification (used by `verify_lesson.py` & `verify_feature.py`):
   Checks every non-skim code fence in a Tier 1 snapshot to guarantee:
   - No untagged functions/methods (`untagged_functions`)
   - No AST/MRO-contradicted provenance tags (`mismatched_function_tags`)
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

TAG_OVERRIDE = "框架覆写"
TAG_CONVENTION = "框架约定"
TAG_HOOK = "框架钩子/入口"
TAG_CUSTOM = "自定义"
VALID_TAGS = (TAG_OVERRIDE, TAG_CONVENTION, TAG_HOOK, TAG_CUSTOM)

_TAG_RE = re.compile(
    r"\[(框架覆写|框架约定|框架钩子/入口|自定义)(?:[：:][^\]\r\n]*)?\]"
)
_PURE_CUSTOM_RE = re.compile(
    r"纯自定义|全部为(?:项目)?\s*`?\[?自定义\]?`?"
)

_PY_EXTS = {".py", ".pyi"}
_JS_EXTS = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx"}

_PURE_TYPING_BASES = {
    "object",
    "Protocol",
    "TypedDict",
    "Enum",
    "IntEnum",
    "StrEnum",
    "Flag",
    "IntFlag",
    "NamedTuple",
    "ABC",
    "Generic",
    "Exception",
    "BaseException",
    "ValueError",
    "RuntimeError",
    "TypeError",
}

_FRAMEWORK_DECORATOR_PATTERNS = (
    "hooks.register",
    "register",
    "receiver",
    "require_POST",
    "require_GET",
    "require_http_methods",
    "require_safe",
    "login_required",
    "permission_required",
    "user_passes_test",
    "staff_member_required",
    "csrf_exempt",
    "csrf_protect",
    "register_setting",
    "register_snippet",
    "api_view",
    "shared_task",
    "app.route",
    "router.get",
    "router.post",
    "router.put",
    "router.delete",
    "router.patch",
    "bp.route",
    "blueprint.route",
)

_NON_HOOK_DECORATORS = {
    "property",
    "cached_property",
    "classmethod",
    "staticmethod",
    "abstractmethod",
    "override",
    "dataclass",
    "lru_cache",
    "cache",
    "contextmanager",
    "asynccontextmanager",
    "transaction.atomic",
    "atomic",
}

_PY_CONVENTION_DUNDERS = {
    "__str__",
    "__repr__",
    "__eq__",
    "__hash__",
    "__lt__",
    "__le__",
    "__gt__",
    "__ge__",
    "__len__",
    "__iter__",
    "__call__",
    "__enter__",
    "__exit__",
}

_HTTP_VIEW_METHODS = {"get", "post", "put", "patch", "delete", "head", "options"}

_JS_KEYWORDS = {
    "if",
    "for",
    "while",
    "switch",
    "catch",
    "with",
    "else",
    "do",
    "try",
    "finally",
    "return",
    "throw",
    "new",
    "typeof",
    "void",
    "delete",
    "await",
    "function",
    "class",
    "super",
    "this",
}

_STIMULUS_LIFECYCLE = {"initialize", "connect", "disconnect"}


def _normalize_rel_path(path_str: str) -> str:
    cleaned = path_str.strip().replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned.strip("/")


def _discover_site_packages(
    repo_path: Path | None = None,
    python_env: Path | None = None,
) -> list[Path]:
    """Locate site-packages directories statically without executing any target code."""
    roots: list[Path] = []
    candidates: list[Path] = []
    if python_env is not None:
        env = Path(python_env).resolve()
        candidates.append(env)
    if repo_path is not None:
        repo = Path(repo_path).resolve()
        candidates.extend([repo / ".venv", repo / "venv"])

    for base in candidates:
        if not base.exists():
            continue
        if base.name == "site-packages" and base.is_dir():
            roots.append(base)
            continue
        win_sp = base / "Lib" / "site-packages"
        if win_sp.is_dir():
            roots.append(win_sp)
        posix_lib = base / "lib"
        if posix_lib.is_dir():
            for child in sorted(posix_lib.glob("python*/site-packages")):
                if child.is_dir():
                    roots.append(child)

    deduped: list[Path] = []
    seen: set[Path] = set()
    for path in roots:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            deduped.append(resolved)
    return deduped


def _dotted_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _dotted_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    if isinstance(node, ast.Call):
        return _dotted_name(node.func)
    if isinstance(node, ast.Subscript):
        return _dotted_name(node.value)
    return ""


def _is_framework_decorator(dec: str) -> bool:
    if not dec:
        return False
    tail = dec.split(".")[-1]
    if dec in _NON_HOOK_DECORATORS or tail in _NON_HOOK_DECORATORS:
        return False
    for pattern in _FRAMEWORK_DECORATOR_PATTERNS:
        if dec == pattern or dec.endswith("." + pattern):
            return True
    return False


def _method_calls_super_same_name(
    fn_node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> bool:
    """Return True if `fn_node` directly calls `super().<fn_node.name>(...)`."""
    target_name = fn_node.name

    def _walk(node: ast.AST) -> bool:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute):
                if child.func.attr == target_name:
                    val = child.func.value
                    if isinstance(val, ast.Call) and _dotted_name(val.func) == "super":
                        return True
            if _walk(child):
                return True
        return False

    return _walk(fn_node)


def _extract_imports(
    tree: ast.Module,
    *,
    current_module_parts: list[str] | None = None,
) -> tuple[dict[str, tuple[str, str | None]], list[str]]:
    """Return (alias -> (module_dotted, symbol_or_None), star_import_modules)."""
    imports: dict[str, tuple[str, str | None]] = {}
    star_imports: list[str] = []
    mod_parts = current_module_parts or []

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name.split(".")[0]
                imports[local] = (alias.name, None)
        elif isinstance(node, ast.ImportFrom):
            base_mod = node.module or ""
            if node.level > 0:
                pkg_parts = mod_parts[:-node.level] if node.level <= len(mod_parts) else []
                resolved_mod = ".".join(pkg_parts + ([base_mod] if base_mod else []))
            else:
                resolved_mod = base_mod
            for alias in node.names:
                if alias.name == "*":
                    if resolved_mod:
                        star_imports.append(resolved_mod)
                    continue
                local = alias.asname or alias.name
                imports[local] = (resolved_mod, alias.name)
    return imports, star_imports


class _StaticBaseResolver:
    """Resolve base-class method sets purely via `ast.parse` without importing code."""

    def __init__(self, search_roots: list[Path]) -> None:
        self.search_roots = [p.resolve() for p in search_roots if p.is_dir()]
        self._ast_cache: dict[
            Path,
            tuple[
                ast.Module,
                dict[str, ast.ClassDef],
                dict[str, tuple[str, str | None]],
                list[str],
            ]
            | None,
        ] = {}
        self._class_methods_cache: dict[tuple[Path, str], tuple[dict[str, str], bool]] = {}

    def _locate_module_file(self, module_dotted: str) -> tuple[Path, list[str]] | None:
        if not module_dotted:
            return None
        parts = [p for p in module_dotted.split(".") if p]
        if not parts:
            return None
        rel = Path(*parts)
        for root in self.search_roots:
            py_file = root / rel.with_suffix(".py")
            if py_file.is_file():
                return py_file, parts
            init_file = root / rel / "__init__.py"
            if init_file.is_file():
                return init_file, parts + ["__init__"]
        return None

    def _parse_file(
        self, file_path: Path, module_parts: list[str]
    ) -> tuple[
        ast.Module,
        dict[str, ast.ClassDef],
        dict[str, tuple[str, str | None]],
        list[str],
    ] | None:
        resolved = file_path.resolve()
        if resolved in self._ast_cache:
            return self._ast_cache[resolved]
        try:
            text = resolved.read_text(encoding="utf-8")
            tree = ast.parse(text)
        except (OSError, SyntaxError, UnicodeError):
            self._ast_cache[resolved] = None
            return None
        classes = {
            node.name: node for node in tree.body if isinstance(node, ast.ClassDef)
        }
        imports, star_imports = _extract_imports(tree, current_module_parts=module_parts)
        parsed = (tree, classes, imports, star_imports)
        self._ast_cache[resolved] = parsed
        return parsed

    def _resolve_symbol_to_class(
        self,
        base_expr: str,
        local_classes: dict[str, ast.ClassDef],
        local_imports: dict[str, tuple[str, str | None]],
        current_file: Path | None,
        depth: int,
    ) -> tuple[Path | None, str, ast.ClassDef, dict[str, ast.ClassDef], dict[str, tuple[str, str | None]], list[str]] | None:
        if depth > 8 or not base_expr:
            return None
        if base_expr in local_classes:
            return (
                current_file,
                base_expr,
                local_classes[base_expr],
                local_classes,
                local_imports,
                [],
            )

        # Case 1: direct imported symbol `from pkg.mod import Base`
        if base_expr in local_imports:
            mod_name, sym_name = local_imports[base_expr]
            target_cls_name = sym_name or base_expr
            return self._find_class_in_module(mod_name, target_cls_name, depth + 1)

        # Case 2: dotted access `generic.IndexView` or `models.Model`
        if "." in base_expr:
            head, tail = base_expr.split(".", 1)
            if head in local_imports:
                mod_name, sym_name = local_imports[head]
                if sym_name is None:
                    full_parts = (mod_name + "." + tail).split(".")
                else:
                    full_parts = (mod_name + "." + sym_name + "." + tail).split(".")
                target_cls_name = full_parts[-1]
                target_mod = ".".join(full_parts[:-1])
                return self._find_class_in_module(target_mod, target_cls_name, depth + 1)
        return None

    def _find_class_in_module(
        self, module_dotted: str, class_name: str, depth: int
    ) -> tuple[Path | None, str, ast.ClassDef, dict[str, ast.ClassDef], dict[str, tuple[str, str | None]], list[str]] | None:
        if depth > 8 or not module_dotted:
            return None
        located = self._locate_module_file(module_dotted)
        if located is None:
            return None
        file_path, mod_parts = located
        parsed = self._parse_file(file_path, mod_parts)
        if parsed is None:
            return None
        _, classes, imports, star_imports = parsed
        if class_name in classes:
            return file_path, class_name, classes[class_name], classes, imports, mod_parts
        # Follow explicit re-export in __init__.py or wrapper module
        if class_name in imports:
            re_mod, re_sym = imports[class_name]
            if re_mod and re_mod != module_dotted:
                return self._find_class_in_module(re_mod, re_sym or class_name, depth + 1)
        # Follow star re-exports (`from .base import *`)
        for star_mod in star_imports:
            if star_mod and star_mod != module_dotted:
                found = self._find_class_in_module(star_mod, class_name, depth + 1)
                if found is not None:
                    return found
        return None

    def collect_base_methods(
        self,
        class_node: ast.ClassDef,
        local_classes: dict[str, ast.ClassDef],
        local_imports: dict[str, tuple[str, str | None]],
        *,
        current_file: Path | None = None,
        depth: int = 0,
        visited: set[tuple[str, str]] | None = None,
    ) -> tuple[dict[str, str], bool]:
        """Return (method_name -> defining_base_label, mro_complete)."""
        if visited is None:
            visited = set()
        methods: dict[str, str] = {}
        complete = True

        for base in class_node.bases:
            base_expr = _dotted_name(base)
            if not base_expr or base_expr in _PURE_TYPING_BASES:
                continue
            resolved = self._resolve_symbol_to_class(
                base_expr, local_classes, local_imports, current_file, depth
            )
            if resolved is None:
                complete = False
                continue

            b_file, b_name, b_node, b_classes, b_imports, _ = resolved
            visit_key = (str(b_file or "<local>"), b_name)
            if visit_key in visited:
                continue
            visited.add(visit_key)

            # Methods directly defined on this base class
            for stmt in b_node.body:
                if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    methods.setdefault(stmt.name, b_name)
                elif isinstance(stmt, ast.Assign):
                    for target in stmt.targets:
                        if isinstance(target, ast.Name):
                            methods.setdefault(target.id, b_name)

            # Recurse into ancestors of this base class
            if b_file is not None and (b_file, b_name) in self._class_methods_cache:
                anc_methods, anc_complete = self._class_methods_cache[(b_file, b_name)]
            else:
                anc_methods, anc_complete = self.collect_base_methods(
                    b_node,
                    b_classes,
                    b_imports,
                    current_file=b_file,
                    depth=depth + 1,
                    visited=visited,
                )
                if b_file is not None:
                    self._class_methods_cache[(b_file, b_name)] = (anc_methods, anc_complete)

            for m_name, m_origin in anc_methods.items():
                methods.setdefault(m_name, m_origin)
            if not anc_complete:
                complete = False

        return methods, complete


def _recommend_python_tag(
    *,
    name: str,
    class_name: str | None,
    bases: list[str],
    decorators: list[str],
    calls_super_same_name: bool,
    defined_in_base: str | None,
    mro_complete: bool,
) -> tuple[str, str, list[str]]:
    """Return (recommended_tag, confidence, evidence_list)."""
    evidence: list[str] = []

    if any(_is_framework_decorator(d) for d in decorators):
        matched = [d for d in decorators if _is_framework_decorator(d)]
        evidence.append(f"framework decorator: {', '.join(matched)}")
        return TAG_HOOK, "high", evidence

    if calls_super_same_name:
        evidence.append(f"calls super().{name}()")
        return TAG_OVERRIDE, "high", evidence

    if defined_in_base:
        evidence.append(f"defined in base class `{defined_in_base}`")
        return TAG_OVERRIDE, "high", evidence

    non_typing_bases = [b for b in bases if b and b not in _PURE_TYPING_BASES]
    is_form_subclass = any("Form" in b for b in non_typing_bases)
    if class_name and is_form_subclass and name.startswith("clean_") and len(name) > 6:
        evidence.append(f"Django Form `clean_<field>` convention for `{name[6:]}`")
        return TAG_CONVENTION, "high", evidence

    is_view_subclass = any("View" in b for b in non_typing_bases)
    if class_name and is_view_subclass and name in _HTTP_VIEW_METHODS:
        evidence.append(f"CBV HTTP method handler convention `{name}()`")
        return TAG_CONVENTION, "high", evidence

    if class_name and name in _PY_CONVENTION_DUNDERS:
        evidence.append(f"Python/framework special method `{name}`")
        return TAG_CONVENTION, "high", evidence

    if class_name and name == "__init__" and non_typing_bases:
        evidence.append(f"initializer on subclass of {', '.join(non_typing_bases)}")
        return TAG_OVERRIDE, "medium", evidence

    if not class_name:
        evidence.append("top-level function without framework registration decorator")
        return TAG_CUSTOM, "medium", evidence

    if not non_typing_bases:
        evidence.append("method on class with no external base class")
        return TAG_CUSTOM, "high", evidence

    if mro_complete:
        evidence.append(f"not defined in resolved base classes ({', '.join(non_typing_bases)})")
        return TAG_CUSTOM, "high", evidence

    evidence.append(
        f"subclass of {', '.join(non_typing_bases)} (base source not resolved; verify override vs custom)"
    )
    return TAG_CUSTOM, "low", evidence


def _extract_python_symbols(
    source_text: str,
    source_rel: str,
    *,
    repo_path: Path | None = None,
    python_env: Path | None = None,
) -> tuple[list[dict[str, Any]], bool]:
    """Return (symbols, has_framework_signals)."""
    try:
        tree = ast.parse(source_text)
    except SyntaxError:
        return [], False

    rel_norm = _normalize_rel_path(source_rel)
    mod_parts = list(Path(rel_norm).with_suffix("").parts)
    local_imports, _ = _extract_imports(tree, current_module_parts=mod_parts)
    local_classes = {
        node.name: node for node in tree.body if isinstance(node, ast.ClassDef)
    }

    search_roots: list[Path] = []
    if repo_path is not None and Path(repo_path).is_dir():
        search_roots.append(Path(repo_path).resolve())
    search_roots.extend(_discover_site_packages(repo_path=repo_path, python_env=python_env))
    resolver = _StaticBaseResolver(search_roots) if search_roots else None

    symbols: list[dict[str, Any]] = []
    has_framework_signals = False

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            decorators = [_dotted_name(d) for d in node.decorator_list]
            if any(_is_framework_decorator(d) for d in decorators):
                has_framework_signals = True
            rec_tag, conf, evidence = _recommend_python_tag(
                name=node.name,
                class_name=None,
                bases=[],
                decorators=decorators,
                calls_super_same_name=False,
                defined_in_base=None,
                mro_complete=True,
            )
            symbols.append(
                {
                    "qualname": node.name,
                    "name": node.name,
                    "class_name": None,
                    "bases": [],
                    "decorators": decorators,
                    "calls_super_same_name": False,
                    "defined_in_base": None,
                    "mro_complete": True,
                    "lineno": node.lineno,
                    "recommended_tag": rec_tag,
                    "confidence": conf,
                    "evidence": evidence,
                    "language": "python",
                }
            )
        elif isinstance(node, ast.ClassDef):
            bases = [_dotted_name(b) for b in node.bases]
            class_decorators = [_dotted_name(d) for d in node.decorator_list]
            non_typing_bases = [b for b in bases if b and b not in _PURE_TYPING_BASES]
            if non_typing_bases or any(_is_framework_decorator(d) for d in class_decorators):
                has_framework_signals = True

            base_methods: dict[str, str] = {}
            mro_complete = False
            if non_typing_bases and resolver is not None:
                base_methods, mro_complete = resolver.collect_base_methods(
                    node,
                    local_classes,
                    local_imports,
                    current_file=(Path(repo_path).resolve() / rel_norm) if repo_path else None,
                )
            elif not non_typing_bases:
                mro_complete = True

            for stmt in node.body:
                if not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                decorators = [_dotted_name(d) for d in stmt.decorator_list]
                calls_super = _method_calls_super_same_name(stmt)
                if calls_super or any(_is_framework_decorator(d) for d in decorators):
                    has_framework_signals = True
                defined_in_base = base_methods.get(stmt.name)
                rec_tag, conf, evidence = _recommend_python_tag(
                    name=stmt.name,
                    class_name=node.name,
                    bases=bases,
                    decorators=decorators,
                    calls_super_same_name=calls_super,
                    defined_in_base=defined_in_base,
                    mro_complete=mro_complete,
                )
                if rec_tag in {TAG_OVERRIDE, TAG_CONVENTION, TAG_HOOK}:
                    has_framework_signals = True
                symbols.append(
                    {
                        "qualname": f"{node.name}.{stmt.name}",
                        "name": stmt.name,
                        "class_name": node.name,
                        "bases": bases,
                        "decorators": decorators,
                        "calls_super_same_name": calls_super,
                        "defined_in_base": defined_in_base,
                        "mro_complete": mro_complete,
                        "lineno": stmt.lineno,
                        "recommended_tag": rec_tag,
                        "confidence": conf,
                        "evidence": evidence,
                        "language": "python",
                    }
                )

    return symbols, has_framework_signals


def _strip_js_comments_preserve_lines(source: str) -> str:
    """Replace JS comments with spaces while keeping newlines intact for line mapping."""
    out: list[str] = []
    i = 0
    n = len(source)
    in_str: str | None = None
    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""
        if in_str is not None:
            out.append(ch if ch == "\n" else " ")
            if ch == "\\" and i + 1 < n:
                out.append(source[i + 1] if source[i + 1] == "\n" else " ")
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            in_str = ch
            out.append(" ")
            i += 1
            continue
        if ch == "/" and nxt == "/":
            while i < n and source[i] != "\n":
                out.append(" ")
                i += 1
            continue
        if ch == "/" and nxt == "*":
            out.append("  ")
            i += 2
            while i < n:
                if source[i] == "*" and i + 1 < n and source[i + 1] == "/":
                    out.append("  ")
                    i += 2
                    break
                out.append("\n" if source[i] == "\n" else " ")
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _extract_js_symbols(source_text: str) -> tuple[list[dict[str, Any]], bool]:
    """Lightweight lexical extractor for JS/TS functions and class methods."""
    cleaned = _strip_js_comments_preserve_lines(source_text)
    lines = cleaned.splitlines()
    raw_lines = source_text.splitlines()
    symbols: list[dict[str, Any]] = []
    has_framework_signals = False

    class_stack: list[tuple[str, list[str], int]] = []  # (class_name, bases, body_depth)
    brace_depth = 0
    pending_class: tuple[str, list[str]] | None = None

    func_re = re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*\(")
    class_re = re.compile(
        r"^\s*(?:export\s+)?(?:default\s+)?class\s+([A-Za-z_$][A-Za-z0-9_$]*)(?:\s+extends\s+([A-Za-z0-9_$.]+))?"
    )
    method_re = re.compile(
        r"^\s*(?:public\s+|private\s+|protected\s+)?(?:static\s+)?(?:async\s+)?(?:get\s+|set\s+)?([A-Za-z_$][A-Za-z0-9_$]*)\s*\([^)]*\)\s*(?::\s*[^{]+)?\{"
    )

    for idx, line in enumerate(lines, start=1):
        # Pop exited classes
        while class_stack and brace_depth < class_stack[-1][2]:
            class_stack.pop()

        cls_match = class_re.match(line)
        if cls_match:
            c_name = cls_match.group(1)
            c_base = cls_match.group(2)
            bases = [c_base] if c_base else []
            if bases:
                has_framework_signals = True
            if "{" in line:
                class_stack.append((c_name, bases, brace_depth + 1))
            else:
                pending_class = (c_name, bases)
        elif pending_class is not None and "{" in line:
            class_stack.append((pending_class[0], pending_class[1], brace_depth + 1))
            pending_class = None

        if class_stack and brace_depth == class_stack[-1][2]:
            m_match = method_re.match(line)
            if m_match:
                m_name = m_match.group(1)
                if m_name not in _JS_KEYWORDS:
                    c_name, bases, _ = class_stack[-1]
                    # Check super.<m_name>( in upcoming method body
                    method_body = _slice_js_brace_block(lines, idx - 1)
                    calls_super = bool(
                        re.search(rf"\bsuper\.{re.escape(m_name)}\s*\(", method_body)
                    )
                    is_stimulus = any("Controller" in b for b in bases)
                    if calls_super:
                        rec_tag, conf, ev = TAG_OVERRIDE, "high", [f"calls super.{m_name}()"]
                        has_framework_signals = True
                    elif is_stimulus and m_name in _STIMULUS_LIFECYCLE:
                        rec_tag, conf, ev = (
                            TAG_CONVENTION,
                            "high",
                            [f"Stimulus controller lifecycle method `{m_name}`"],
                        )
                        has_framework_signals = True
                    elif m_name == "constructor" and bases:
                        rec_tag, conf, ev = TAG_OVERRIDE, "medium", ["subclass constructor"]
                        has_framework_signals = True
                    else:
                        rec_tag, conf, ev = (
                            TAG_CUSTOM,
                            "low" if bases else "medium",
                            ["class method (verify action binding vs custom)"] if bases else ["class method"],
                        )
                    symbols.append(
                        {
                            "qualname": f"{c_name}.{m_name}",
                            "name": m_name,
                            "class_name": c_name,
                            "bases": bases,
                            "decorators": [],
                            "calls_super_same_name": calls_super,
                            "defined_in_base": None,
                            "mro_complete": False,
                            "lineno": idx,
                            "recommended_tag": rec_tag,
                            "confidence": conf,
                            "evidence": ev,
                            "language": "javascript",
                        }
                    )
        else:
            f_match = func_re.match(line)
            if f_match:
                f_name = f_match.group(1)
                if f_name not in _JS_KEYWORDS:
                    symbols.append(
                        {
                            "qualname": f_name,
                            "name": f_name,
                            "class_name": None,
                            "bases": [],
                            "decorators": [],
                            "calls_super_same_name": False,
                            "defined_in_base": None,
                            "mro_complete": True,
                            "lineno": idx,
                            "recommended_tag": TAG_CUSTOM,
                            "confidence": "medium",
                            "evidence": ["standalone JS/TS function"],
                            "language": "javascript",
                        }
                    )

        # Detect Stimulus static values/targets/classes declarations as framework signal
        if class_stack and re.search(r"\bstatic\s+(values|targets|classes)\s*=", raw_lines[idx - 1]):
            has_framework_signals = True

        brace_depth += line.count("{") - line.count("}")

    return symbols, has_framework_signals


def _slice_js_brace_block(lines: list[str], start_idx: int) -> str:
    depth = 0
    started = False
    collected: list[str] = []
    for line in lines[start_idx:]:
        collected.append(line)
        opens = line.count("{")
        closes = line.count("}")
        if opens > 0:
            started = True
        depth += opens - closes
        if started and depth <= 0:
            break
    return "\n".join(collected)


def extract_source_symbols(
    source_text: str,
    source_rel: str,
    *,
    repo_path: Path | None = None,
    python_env: Path | None = None,
) -> dict[str, Any]:
    """Extract functions/methods and recommended provenance tags from raw source code."""
    ext = Path(source_rel).suffix.lower()
    if ext in _PY_EXTS:
        symbols, has_signals = _extract_python_symbols(
            source_text, source_rel, repo_path=repo_path, python_env=python_env
        )
        supported = True
    elif ext in _JS_EXTS:
        symbols, has_signals = _extract_js_symbols(source_text)
        supported = True
    else:
        symbols, has_signals = [], False
        supported = False

    return {
        "source": _normalize_rel_path(source_rel),
        "supported": supported,
        "has_framework_signals": has_signals,
        "pure_custom_eligible": supported and (not has_signals),
        "symbols": symbols,
    }


_CONTINUATION_PHASE_RE = re.compile(r"第\s*[2-9]\s*阶段|阶段\s*[2-9]")
_INTRO_LABEL_RE = re.compile(r"\*\*功能简介\*\*|功能简介\s*[：:]")
_RATIONALE_LABEL_RE = re.compile(r"\*\*存在必要性\*\*|存在必要性\s*[：:]")


def _parse_snapshot_blocks(
    snap_text: str,
) -> tuple[str, list[dict[str, Any]], str]:
    """Parse snapshot Markdown into (overview_text, blocks, concatenated_source).

    Each block contains:
      - `start_line`: 1-based line number in concatenated source
      - `end_line`: 1-based inclusive line number in concatenated source
      - `markdown_line`: 1-based line number of opening fence in snapshot `.md`
      - `is_skim`: True when under a `###` section containing `略读`
      - `preceding_prose`: non-fenced text from the nearest `###`/`####` heading to this fence
    """
    lines = snap_text.splitlines()
    overview_lines: list[str] = []
    in_overview = True

    blocks: list[dict[str, Any]] = []
    source_lines: list[str] = []

    fence_char: str | None = None
    fence_len = 0
    current_section_is_skim = False
    current_prose_lines: list[str] = []
    block_code_lines: list[str] = []
    block_md_line = 0

    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if fence_char is None:
            if stripped.startswith("### "):
                in_overview = False
                current_section_is_skim = "略读" in stripped
                current_prose_lines = [line]
                continue
            if stripped.startswith("#### "):
                in_overview = False
                current_prose_lines = [line]
                continue
            if stripped.startswith("## ") and not stripped.startswith("### "):
                if not in_overview:
                    current_section_is_skim = False
                    current_prose_lines = [line]
                else:
                    overview_lines.append(line)
                continue

            match = re.match(r"^(`{3,}|~{3,})", stripped)
            if match:
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                block_md_line = idx
                block_code_lines = []
                continue

            if in_overview:
                overview_lines.append(line)
            else:
                current_prose_lines.append(line)
        else:
            if re.match(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped):
                start_line = len(source_lines) + 1
                source_lines.extend(block_code_lines)
                end_line = len(source_lines)
                blocks.append(
                    {
                        "start_line": start_line,
                        "end_line": end_line,
                        "markdown_line": block_md_line,
                        "is_skim": current_section_is_skim,
                        "preceding_prose": "\n".join(current_prose_lines),
                        "code_lines": list(block_code_lines),
                    }
                )
                fence_char = None
                fence_len = 0
                current_prose_lines = []
            else:
                block_code_lines.append(line)

    return "\n".join(overview_lines), blocks, "\n".join(source_lines)


def _symbol_mentioned_in_text(sym: dict[str, Any], text: str) -> bool:
    name = sym["name"]
    qualname = sym["qualname"]
    for candidate in (qualname, name):
        if not candidate:
            continue
        # Match backticked or word-bounded identifier (allowing optional trailing `()`)
        if re.search(rf"(?<![A-Za-z0-9_]){re.escape(candidate)}(?:\(\))?(?![A-Za-z0-9_])", text):
            return True
    return False


def _extract_tags_for_block(
    preceding_prose: str, block_symbols: list[dict[str, Any]]
) -> dict[str, str]:
    """Map each symbol qualname in a code block to its annotated tag from `preceding_prose`."""
    if not block_symbols or not preceding_prose:
        return {}

    found_tags = list(_TAG_RE.finditer(preceding_prose))
    if not found_tags:
        return {}

    assigned: dict[str, str] = {}

    # Single-symbol block convenience: if there is only one unique tag in preceding_prose,
    # assign it directly even if the heading shortened the method name.
    unique_tags = {m.group(1) for m in found_tags}
    if len(block_symbols) == 1 and len(unique_tags) == 1:
        assigned[block_symbols[0]["qualname"]] = found_tags[0].group(1)
        return assigned

    # Parse line by line, and within each line split by clause/tag spans.
    for line in preceding_prose.splitlines():
        line_tags = list(_TAG_RE.finditer(line))
        if not line_tags:
            continue

        # Split line by semicolons first so `a() [自定义]；b() [框架覆写]` isolates cleanly
        clauses = re.split(r"[;；]", line)
        for clause in clauses:
            c_tags = list(_TAG_RE.finditer(clause))
            if not c_tags:
                continue
            if len(c_tags) == 1:
                tag_val = c_tags[0].group(1)
                for sym in block_symbols:
                    if sym["qualname"] not in assigned and _symbol_mentioned_in_text(sym, clause):
                        assigned[sym["qualname"]] = tag_val
            else:
                # Multiple tags in same clause: each tag governs the slice preceding it
                prev_end = 0
                for match in c_tags:
                    segment = clause[prev_end : match.start()]
                    tag_val = match.group(1)
                    for sym in block_symbols:
                        if sym["qualname"] not in assigned and _symbol_mentioned_in_text(
                            sym, segment
                        ):
                            assigned[sym["qualname"]] = tag_val
                    prev_end = match.end()

    return assigned


def _check_tag_mismatch(sym: dict[str, Any], actual_tag: str) -> dict[str, Any] | None:
    """Return a mismatch dict if `actual_tag` contradicts deterministic AST/MRO facts."""
    name = sym["name"]
    class_name = sym["class_name"]
    bases = sym["bases"]
    non_typing_bases = [b for b in bases if b and b not in _PURE_TYPING_BASES]
    decorators = sym["decorators"]

    if sym["calls_super_same_name"] and actual_tag == TAG_CUSTOM:
        return {
            "symbol": sym["qualname"],
            "actual_tag": actual_tag,
            "expected_tag": TAG_OVERRIDE,
            "reason": "super_call_marked_custom",
            "detail": f"`{sym['qualname']}` calls `super().{name}()` and must not be tagged `[{TAG_CUSTOM}]`.",
        }

    is_mixin = bool(class_name and "mixin" in class_name.lower())
    if actual_tag == TAG_OVERRIDE and (not class_name or (not non_typing_bases and not is_mixin)):
        return {
            "symbol": sym["qualname"],
            "actual_tag": actual_tag,
            "expected_tag": sym["recommended_tag"],
            "reason": "override_without_base_class",
            "detail": f"`{sym['qualname']}` is not on a subclass with an external base class and cannot be `[{TAG_OVERRIDE}]`.",
        }

    if any(_is_framework_decorator(d) for d in decorators) and actual_tag == TAG_CUSTOM:
        return {
            "symbol": sym["qualname"],
            "actual_tag": actual_tag,
            "expected_tag": TAG_HOOK,
            "reason": "framework_decorator_marked_custom",
            "detail": f"`{sym['qualname']}` has framework registration decorator(s) {decorators} and must not be `[{TAG_CUSTOM}]`.",
        }

    # Explicit framework naming conventions
    is_form_subclass = any("Form" in b for b in non_typing_bases)
    if (
        sym["language"] == "python"
        and class_name
        and is_form_subclass
        and name.startswith("clean_")
        and len(name) > 6
        and actual_tag == TAG_CUSTOM
    ):
        return {
            "symbol": sym["qualname"],
            "actual_tag": actual_tag,
            "expected_tag": TAG_CONVENTION,
            "reason": "framework_convention_marked_custom",
            "detail": f"`{sym['qualname']}` matches Django Form `clean_<field>` convention and must not be `[{TAG_CUSTOM}]`.",
        }

    if (
        sym["language"] == "javascript"
        and class_name
        and any("Controller" in b for b in non_typing_bases)
        and name in _STIMULUS_LIFECYCLE
        and actual_tag == TAG_CUSTOM
    ):
        return {
            "symbol": sym["qualname"],
            "actual_tag": actual_tag,
            "expected_tag": TAG_CONVENTION,
            "reason": "framework_convention_marked_custom",
            "detail": f"`{sym['qualname']}` is a Stimulus lifecycle method and must not be `[{TAG_CUSTOM}]`.",
        }

    # Static base-class MRO checks (only when resolved)
    if sym["defined_in_base"] and actual_tag == TAG_CUSTOM:
        return {
            "symbol": sym["qualname"],
            "actual_tag": actual_tag,
            "expected_tag": TAG_OVERRIDE,
            "reason": "base_method_marked_custom",
            "detail": f"`{sym['qualname']}` is defined in base class `{sym['defined_in_base']}` and must not be `[{TAG_CUSTOM}]`.",
        }

    if (
        sym["language"] == "python"
        and class_name
        and non_typing_bases
        and sym["mro_complete"]
        and not sym["defined_in_base"]
        and not sym["calls_super_same_name"]
        and actual_tag == TAG_OVERRIDE
    ):
        return {
            "symbol": sym["qualname"],
            "actual_tag": actual_tag,
            "expected_tag": sym["recommended_tag"],
            "reason": "non_base_method_marked_override",
            "detail": f"`{sym['qualname']}` was not found in resolved base classes {non_typing_bases} and should not be `[{TAG_OVERRIDE}]`.",
        }

    return None


def verify_snapshot_provenance(
    snap_text: str,
    source_rel: str,
    *,
    repo_path: Path | None = None,
    python_env: Path | None = None,
) -> dict[str, Any]:
    """Verify function provenance tags in a single Tier 1 snapshot Markdown file."""
    rel_norm = _normalize_rel_path(source_rel)
    ext = Path(rel_norm).suffix.lower()
    if ext not in _PY_EXTS and ext not in _JS_EXTS:
        return {
            "source": rel_norm,
            "untagged_functions": [],
            "mismatched_function_tags": [],
        }

    overview_text, blocks, full_source = _parse_snapshot_blocks(snap_text)
    if not blocks or not full_source.strip():
        return {
            "source": rel_norm,
            "untagged_functions": [],
            "mismatched_function_tags": [],
        }

    extracted = extract_source_symbols(
        full_source,
        rel_norm,
        repo_path=repo_path,
        python_env=python_env,
    )
    symbols = extracted["symbols"]
    if not symbols:
        return {
            "source": rel_norm,
            "untagged_functions": [],
            "mismatched_function_tags": [],
        }

    untagged: list[dict[str, Any]] = []
    mismatched: list[dict[str, Any]] = []

    declares_pure_custom = bool(_PURE_CUSTOM_RE.search(overview_text))
    if declares_pure_custom:
        if extracted["pure_custom_eligible"]:
            return {
                "source": rel_norm,
                "untagged_functions": [],
                "mismatched_function_tags": [],
            }
        mismatched.append(
            {
                "source": rel_norm,
                "symbol": "<file>",
                "actual_tag": TAG_CUSTOM,
                "expected_tag": "per-function tags",
                "reason": "invalid_pure_custom_exemption",
                "detail": (
                    "Snapshot overview declares pure-custom exemption, but source contains "
                    "external base classes, framework decorators, super() calls, or framework conventions."
                ),
            }
        )

    # Group symbols into their defining non-skim code fence
    block_to_symbols: dict[int, list[dict[str, Any]]] = {}
    for sym in symbols:
        lineno = sym["lineno"]
        for b_idx, blk in enumerate(blocks):
            if blk["start_line"] <= lineno <= blk["end_line"]:
                if not blk["is_skim"]:
                    block_to_symbols.setdefault(b_idx, []).append(sym)
                break

    for b_idx, b_symbols in block_to_symbols.items():
        blk = blocks[b_idx]
        assigned = _extract_tags_for_block(blk["preceding_prose"], b_symbols)
        for sym in b_symbols:
            qname = sym["qualname"]
            if qname not in assigned:
                untagged.append(
                    {
                        "source": rel_norm,
                        "symbol": qname,
                        "line": blk["markdown_line"],
                        "recommended_tag": sym["recommended_tag"],
                    }
                )
            else:
                mismatch = _check_tag_mismatch(sym, assigned[qname])
                if mismatch is not None:
                    mismatch["source"] = rel_norm
                    mismatch["line"] = blk["markdown_line"]
                    mismatched.append(mismatch)

    return {
        "source": rel_norm,
        "untagged_functions": untagged,
        "mismatched_function_tags": mismatched,
    }


def _is_pure_import_block(code_lines: list[str], ext: str) -> bool:
    """Return True if a fenced code block contains only import statements / docstrings."""
    non_empty = [line for line in code_lines if line.strip() and not line.lstrip().startswith("#")]
    if not non_empty:
        return True
    if ext in _PY_EXTS:
        try:
            tree = ast.parse("\n".join(code_lines))
        except SyntaxError:
            return False
        if not tree.body:
            return True
        for stmt in tree.body:
            if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                continue
            if (
                isinstance(stmt, ast.Expr)
                and isinstance(stmt.value, ast.Constant)
                and isinstance(stmt.value.value, str)
            ):
                continue
            return False
        return True
    return False


def _is_continuation_phase_block(blk: dict[str, Any], block_index: int) -> bool:
    """Return True if `blk` is a subsequent phase fence of a split complex function/block."""
    prose = blk.get("preceding_prose") or ""
    if _CONTINUATION_PHASE_RE.search(prose):
        return True
    if block_index > 0:
        first_prose_line = prose.lstrip().splitlines()[0] if prose.strip() else ""
        if not first_prose_line.startswith("### ") and not first_prose_line.startswith("#### "):
            for line in blk.get("code_lines") or []:
                stripped = line.strip()
                if stripped:
                    if not re.match(r"^(?:async\s+def|def|class|@|function|export\s+)\b", stripped):
                        if line.startswith("    ") or line.startswith("\t"):
                            return True
                    break
    return False


def verify_snapshot_block_intros(
    snap_text: str,
    source_rel: str,
) -> list[dict[str, Any]]:
    """Verify every non-skim, non-continuation code fence has both `功能简介` and `存在必要性`."""
    rel_norm = _normalize_rel_path(source_rel)
    ext = Path(rel_norm).suffix.lower()
    _, blocks, _ = _parse_snapshot_blocks(snap_text)
    if not blocks:
        return []

    missing: list[dict[str, Any]] = []
    for idx, blk in enumerate(blocks):
        if blk["is_skim"]:
            continue
        if _is_continuation_phase_block(blk, idx):
            continue
        if _is_pure_import_block(blk.get("code_lines") or [], ext):
            continue
        prose = blk.get("preceding_prose") or ""
        has_intro = bool(_INTRO_LABEL_RE.search(prose))
        has_rationale = bool(_RATIONALE_LABEL_RE.search(prose))
        if not has_intro or not has_rationale:
            missing.append(
                {
                    "source": rel_norm,
                    "line": blk["markdown_line"],
                    "missing_intro": not has_intro,
                    "missing_rationale": not has_rationale,
                }
            )
    return missing


_ENTITY_SECTION_RE = re.compile(r"^##\s+[34]\.\s+首次登场实体与前置概念")
_ENTITY_CARD_RE = re.compile(r"^-\s+\*\*([^*]+)\*\*")
_ENTITY_BASIC_FUNC_RE = re.compile(r"^\s+-\s+\*\*基本功能\*\*")
_ENTITY_PROJECT_PROBLEM_RE = re.compile(
    r"^\s+-\s+\*\*在本(?:项目|专项)中解决什么问题\*\*"
)
_INVOLVED_ENTITIES_RE = re.compile(
    r"^-\s+\*\*涉及的类/模块(?:与框架插槽)?\*\*\s*[：:](.*)$"
)
_BARE_BACKTICK_ITEM_RE = re.compile(
    r"^(?:以及|与|和)?\s*`[^`]+`(?:\s*(?:/|与|和)\s*`[^`]+`)*\s*[。.;；]?$"
)


def _split_top_level_entity_items(text: str) -> list[str]:
    """Split first-sentence entity list by `、` / `，` / `,` outside parens and backticks."""
    items: list[str] = []
    buf: list[str] = []
    paren_depth = 0
    in_backtick = False

    for ch in text:
        if ch == "`":
            in_backtick = not in_backtick
            buf.append(ch)
            continue
        if not in_backtick:
            if ch in "（(":
                paren_depth += 1
            elif ch in "）)" and paren_depth > 0:
                paren_depth -= 1
            elif paren_depth == 0 and ch == "。":
                # Stop at end of first sentence (entity list sentence)
                break
            elif paren_depth == 0 and ch in "、，,":
                piece = "".join(buf).strip()
                if piece:
                    items.append(piece)
                buf = []
                continue
        buf.append(ch)

    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return items


def verify_entity_project_grounding(
    readme_text: str,
    *,
    file_name: str = "README.md",
) -> list[dict[str, Any]]:
    """Verify every first-appearance entity card in README has `在本项目中解决什么问题`."""
    lines = readme_text.splitlines()
    in_section = False
    in_fence = False
    current_card: dict[str, Any] | None = None
    missing: list[dict[str, Any]] = []

    def _flush_card() -> None:
        nonlocal current_card
        if current_card is not None:
            if current_card["has_basic_func"] and not current_card["has_project_problem"]:
                missing.append(
                    {
                        "file": file_name,
                        "line": current_card["line"],
                        "entity": current_card["entity"],
                    }
                )
        current_card = None

    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        if not in_section:
            if _ENTITY_SECTION_RE.match(stripped):
                in_section = True
            continue

        # Next top-level `## ` ends the entity section
        if stripped.startswith("## ") and not stripped.startswith("### "):
            _flush_card()
            break

        if stripped.startswith("### "):
            _flush_card()
            continue

        card_match = _ENTITY_CARD_RE.match(line)
        if card_match:
            _flush_card()
            current_card = {
                "line": idx,
                "entity": card_match.group(1).strip(),
                "has_basic_func": False,
                "has_project_problem": False,
            }
            continue

        if current_card is not None:
            if _ENTITY_BASIC_FUNC_RE.match(line):
                current_card["has_basic_func"] = True
            elif _ENTITY_PROJECT_PROBLEM_RE.match(line):
                current_card["has_project_problem"] = True

    _flush_card()
    return missing


def verify_snapshot_entity_mentions(
    snap_text: str,
    source_rel: str,
) -> list[dict[str, Any]]:
    """Flag bare backticked class/module names with no explanation in `涉及的类/模块`."""
    rel_norm = _normalize_rel_path(source_rel)
    lines = snap_text.splitlines()
    in_fence = False
    bare_hits: list[dict[str, Any]] = []

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            i += 1
            continue
        if in_fence:
            i += 1
            continue

        match = _INVOLVED_ENTITIES_RE.match(stripped)
        if match:
            body = match.group(1).strip()
            if body:
                items = _split_top_level_entity_items(body)
                bare = [
                    it.rstrip("。.;；")
                    for it in items
                    if _BARE_BACKTICK_ITEM_RE.match(it)
                ]
                if bare:
                    bare_hits.append(
                        {
                            "source": rel_norm,
                            "line": i + 1,
                            "bare_entities": bare,
                        }
                    )
            else:
                # Multi-line sub-bullets
                j = i + 1
                bare_sub: list[str] = []
                while j < len(lines) and re.match(r"^\s{2,}-\s+", lines[j]):
                    sub_body = re.sub(r"^\s+-\s+", "", lines[j]).strip()
                    if _BARE_BACKTICK_ITEM_RE.match(sub_body):
                        bare_sub.append(sub_body.rstrip("。.;；"))
                    j += 1
                if bare_sub:
                    bare_hits.append(
                        {
                            "source": rel_norm,
                            "line": i + 1,
                            "bare_entities": bare_sub,
                        }
                    )
                i = j
                continue
        i += 1

    return bare_hits


def _read_source_for_cli(
    repo_path: Path, rel_posix: str, *, commit_ref: str | None, non_git: bool
) -> str | None:
    if not non_git and commit_ref:
        proc = subprocess.run(
            ["git", "-c", "core.quotepath=false", "show", f"{commit_ref}:{rel_posix}"],
            cwd=repo_path,
            capture_output=True,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.decode("utf-8", errors="replace")
    target = (repo_path / rel_posix).resolve()
    if target.is_file():
        return target.read_text(encoding="utf-8", errors="replace")
    return None


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Extract static function/method provenance facts before writing snapshot explanations."
    )
    parser.add_argument("repo_path", type=Path, help="Path to target repository root")
    parser.add_argument(
        "--files",
        nargs="+",
        required=True,
        help="Repo-relative source file paths to inspect",
    )
    parser.add_argument(
        "--commit",
        default="HEAD",
        help="Git commit reference to read source from (default: HEAD)",
    )
    parser.add_argument(
        "--non-git",
        action="store_true",
        help="Read files directly from workspace instead of git show",
    )
    parser.add_argument(
        "--python-env",
        type=Path,
        default=None,
        help="Optional virtualenv or site-packages path for static base-class AST resolution",
    )
    args = parser.parse_args(argv)

    repo = args.repo_path.resolve()
    if not repo.is_dir():
        print(f"Error: repo_path does not exist: {repo}", file=sys.stderr)
        return 1

    results: list[dict[str, Any]] = []
    for raw_path in args.files:
        rel = _normalize_rel_path(raw_path)
        src = _read_source_for_cli(repo, rel, commit_ref=args.commit, non_git=args.non_git)
        if src is None:
            results.append({"source": rel, "error": "File not found"})
            continue
        results.append(
            extract_source_symbols(
                src,
                rel,
                repo_path=repo,
                python_env=args.python_env,
            )
        )

    print(
        json.dumps(
            {
                "repo_path": str(repo),
                "commit": None if args.non_git else args.commit,
                "files": results,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
