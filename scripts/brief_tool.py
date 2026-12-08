#!/usr/bin/env python3
"""Lightweight stdlib-only validator and freeze-diff guard for Visual Brief JSON.

Author: elvis
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REQUIRED_STR_FIELDS = ("goal", "subject")
WORD_SOUP_RE = re.compile(
    r"\b(masterpiece|best quality|8k|4k ultra|ultra[- ]?detailed|"
    r"hyper[- ]?realistic|photorealistic|trending on artstation|award[- ]?winning)\b",
    re.IGNORECASE,
)
NEGATIVE_PHRASE_RE = re.compile(
    r"(\b(?:no|without|don't|do not)\s+[a-z][a-z0-9_-]*|不要|别画|不能有|禁止出现)",
    re.IGNORECASE,
)
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def _load_json_dict(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not path.is_file():
        return None, f"file not found: {path}"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON in {path}: {exc}"
    if not isinstance(data, dict):
        return None, f"root of {path} must be a JSON object"
    return data, None


def _is_non_empty_str_list(val: Any) -> bool:
    return isinstance(val, list) and bool(val) and all(isinstance(x, str) and x.strip() for x in val)


def _flatten(obj: Any, prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    if isinstance(obj, dict):
        if not obj and prefix:
            out[prefix] = {}
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict):
                out.update(_flatten(v, key))
            else:
                out[key] = v
    elif prefix:
        out[prefix] = obj
    return out


def validate_brief(data: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    for field in REQUIRED_STR_FIELDS:
        val = data.get(field)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"missing or empty required string field: '{field}'")

    layout = data.get("layout")
    if not ((isinstance(layout, str) and layout.strip()) or _is_non_empty_str_list(layout)):
        errors.append("missing or invalid 'layout' (must be non-empty string or list of strings)")

    style_stack = data.get("style_stack")
    if not ((isinstance(style_stack, str) and style_stack.strip()) or _is_non_empty_str_list(style_stack)):
        errors.append("missing or invalid 'style_stack' (must be non-empty string or list of strings)")

    locks = data.get("locks")
    if not _is_non_empty_str_list(locks):
        errors.append("missing or invalid 'locks' (must be non-empty list of strings to prevent drift)")

    for opt_list in ("exact_text", "palette", "avoid"):
        if opt_list in data and data[opt_list] is not None:
            val = data[opt_list]
            if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                errors.append(f"optional field '{opt_list}' must be a list of strings")

    # Anti-pattern warnings tailored for Gemini / Nano Banana image prompting
    positive_parts: list[str] = []
    for k in ("goal", "subject", "layout", "style_stack"):
        v = data.get(k)
        if isinstance(v, str):
            positive_parts.append(v)
        elif isinstance(v, list):
            positive_parts.extend(x for x in v if isinstance(x, str))
    positive_blob = "\n".join(positive_parts)

    soup_hits = sorted({m.group(0) for m in WORD_SOUP_RE.finditer(positive_blob)})
    if soup_hits:
        warnings.append(
            f"word-soup modifiers detected ({', '.join(soup_hits)}); replace with concrete camera/lighting/material specs"
        )

    neg_hits = sorted({m.group(0) for m in NEGATIVE_PHRASE_RE.finditer(positive_blob)})
    if neg_hits:
        warnings.append(
            f"negative phrasing in positive fields ({', '.join(neg_hits)}); prefer positive visual phrasing or move to 'avoid'"
        )

    exact_text = data.get("exact_text")
    if isinstance(exact_text, list) and all(isinstance(x, str) for x in exact_text):
        total_chars = sum(len(x.strip()) for x in exact_text)
        for item in exact_text:
            cjk_count = len(CJK_RE.findall(item))
            if cjk_count > 12:
                warnings.append(
                    f"exact_text item has {cjk_count} CJK chars ('{item[:16]}...'); >12 chars increases Gemini typography errors"
                )
        if total_chars > 40:
            warnings.append(
                f"total exact_text length is {total_chars} chars (>40); consider text-free base image + SVG/HTML overlay"
            )

    palette = data.get("palette")
    if isinstance(palette, list) and len(palette) > 4:
        warnings.append(f"palette has {len(palette)} colors (>4); trim to <=4 colors to keep visual hierarchy clean")

    return {"ok": not errors, "errors": errors, "warnings": warnings}


def diff_freeze(old_data: dict[str, Any], new_data: dict[str, Any], allowed: list[str]) -> dict[str, Any]:
    old_flat = _flatten(old_data)
    new_flat = _flatten(new_data)
    all_keys = sorted(set(old_flat) | set(new_flat))

    missing = object()
    changed_paths = [k for k in all_keys if old_flat.get(k, missing) != new_flat.get(k, missing)]
    allowed_set = [a.strip() for a in allowed if a.strip()]

    def is_allowed(path: str) -> bool:
        return any(path == rule or path.startswith(rule + ".") for rule in allowed_set)

    violations = [p for p in changed_paths if not is_allowed(p)]
    warnings: list[str] = []

    old_locks = old_data.get("locks")
    new_locks = new_data.get("locks")
    if isinstance(old_locks, list) and isinstance(new_locks, list):
        removed_locks = [x for x in old_locks if x not in new_locks]
        if removed_locks:
            warnings.append(f"lock_removed: {len(removed_locks)} previous lock(s) were removed ({removed_locks})")

    return {
        "ok": not violations,
        "allowed": allowed_set,
        "changed_paths": changed_paths,
        "violations": violations,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Visual Brief JSON and enforce edit freeze discipline.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate", help="Validate a Visual Brief JSON file")
    p_val.add_argument("brief", type=Path, help="Path to brief JSON file")
    p_val.add_argument("--strict", action="store_true", help="Fail with exit code 1 when warnings are present")

    p_diff = sub.add_parser("diff-freeze", help="Check that only allowed fields changed between two briefs")
    p_diff.add_argument("old_brief", type=Path, help="Previous accepted brief JSON")
    p_diff.add_argument("new_brief", type=Path, help="Modified brief JSON")
    p_diff.add_argument("--allow", required=True, help="Comma-separated field paths allowed to change")

    args = parser.parse_args(argv)

    if args.cmd == "validate":
        data, err = _load_json_dict(args.brief)
        if err or data is None:
            print(json.dumps({"ok": False, "errors": [err], "warnings": []}, ensure_ascii=False, indent=2))
            return 1
        res = validate_brief(data)
        if args.strict and res["warnings"]:
            res["ok"] = False
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1

    old_data, old_err = _load_json_dict(args.old_brief)
    new_data, new_err = _load_json_dict(args.new_brief)
    errs = [e for e in (old_err, new_err) if e]
    if errs or old_data is None or new_data is None:
        print(json.dumps({"ok": False, "errors": errs, "violations": []}, ensure_ascii=False, indent=2))
        return 1

    allowed = [x.strip() for x in args.allow.split(",") if x.strip()]
    res = diff_freeze(old_data, new_data, allowed)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
