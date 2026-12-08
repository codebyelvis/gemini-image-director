import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPT_PATH = SKILL_DIR / "scripts" / "brief_tool.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("brief_tool", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


BRIEF_TOOL = _load_module()


def _valid_brief() -> dict:
    return {
        "goal": "16:9 技术专栏概念封面图",
        "subject": "三层半透明磨砂玻璃模块连接成清晰数据通路",
        "layout": "右侧 60% 放置等距主体，左侧 40% 保持深蓝纯色留白安全区",
        "style_stack": [
            "isometric editorial technical illustration",
            "matte glass and brushed slate materials",
            "soft top-left directional light",
        ],
        "exact_text": ["高可靠检索架构"],
        "palette": ["#0F172A", "#F8FAFC", "#06B6D4"],
        "locks": [
            "左侧 40% 保持干净留白",
            "模块层数严格为 3 层",
        ],
        "avoid": ["杂乱密集小字"],
    }


class TestBriefTool(unittest.TestCase):
    def test_validate_clean_brief_passes_without_warnings(self):
        res = BRIEF_TOOL.validate_brief(_valid_brief())
        self.assertTrue(res["ok"])
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["warnings"], [])

    def test_validate_missing_required_and_bad_types_fails(self):
        bad = {
            "goal": "  ",
            "subject": "一只橘猫",
            "layout": "",
            "style_stack": [],
            "locks": [],
            "palette": "red",
        }
        res = BRIEF_TOOL.validate_brief(bad)
        self.assertFalse(res["ok"])
        self.assertGreaterEqual(len(res["errors"]), 5)

    def test_validate_detects_gemini_antipattern_warnings_and_strict_mode(self):
        noisy = _valid_brief()
        noisy["style_stack"].append("masterpiece, 8k, photorealistic")
        noisy["layout"] = "clean desk with no clutter and 不要画杂物"
        noisy["exact_text"] = ["这是一段超过十二个汉字而且非常容易导致像素模型拼写崩坏的超长标题文案"]
        noisy["palette"] = ["#111", "#222", "#333", "#444", "#555"]

        res = BRIEF_TOOL.validate_brief(noisy)
        self.assertTrue(res["ok"])
        self.assertEqual(len(res["warnings"]), 4)

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "noisy.json"
            p.write_text(json.dumps(noisy, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "validate", str(p), "--strict"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            payload = json.loads(proc.stdout)
            self.assertFalse(payload["ok"])

    def test_diff_freeze_allows_whitelisted_delta_and_blocks_drift(self):
        old = _valid_brief()
        ok_new = _valid_brief()
        ok_new["palette"] = ["#0F172A", "#F8FAFC", "#F59E0B"]
        ok_res = BRIEF_TOOL.diff_freeze(old, ok_new, ["palette"])
        self.assertTrue(ok_res["ok"])
        self.assertEqual(ok_res["changed_paths"], ["palette"])
        self.assertEqual(ok_res["violations"], [])

        drifted = _valid_brief()
        drifted["palette"] = ["#0F172A", "#F8FAFC", "#F59E0B"]
        drifted["subject"] = "擅自改成了赛博朋克城市"
        drifted["extra_nested"] = {"mood": "chaos"}
        drifted["added_null"] = None
        fail_res = BRIEF_TOOL.diff_freeze(old, drifted, ["palette"])
        self.assertFalse(fail_res["ok"])
        self.assertIn("subject", fail_res["violations"])
        self.assertIn("extra_nested.mood", fail_res["violations"])
        self.assertIn("added_null", fail_res["violations"])

    def test_diff_freeze_warns_when_previous_lock_removed(self):
        old = _valid_brief()
        new = _valid_brief()
        new["locks"] = ["左侧 40% 保持干净留白"]
        res = BRIEF_TOOL.diff_freeze(old, new, ["locks"])
        self.assertTrue(res["ok"])
        self.assertTrue(any("lock_removed" in w for w in res["warnings"]))

    def test_cli_diff_freeze_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_p = Path(tmp) / "old.json"
            new_p = Path(tmp) / "new.json"
            old_data = _valid_brief()
            new_data = _valid_brief()
            new_data["exact_text"] = ["多路召回引擎"]
            old_p.write_text(json.dumps(old_data, ensure_ascii=False), encoding="utf-8")
            new_p.write_text(json.dumps(new_data, ensure_ascii=False), encoding="utf-8")

            ok_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "diff-freeze", str(old_p), str(new_p), "--allow", "exact_text"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok_proc.returncode, 0)

            bad_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "diff-freeze", str(old_p), str(new_p), "--allow", "palette"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad_proc.returncode, 1)

    def test_cli_validate_handles_utf8_bom_and_non_utf8_gracefully(self):
        with tempfile.TemporaryDirectory() as tmp:
            bom_p = Path(tmp) / "bom.json"
            bom_p.write_bytes(json.dumps(_valid_brief(), ensure_ascii=False).encode("utf-8-sig"))
            bom_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "validate", str(bom_p)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bom_proc.returncode, 0)
            self.assertTrue(json.loads(bom_proc.stdout)["ok"])

            gbk_p = Path(tmp) / "gbk.json"
            gbk_p.write_bytes('{"goal": "中文测试"}'.encode("gbk"))
            gbk_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "validate", str(gbk_p)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(gbk_proc.returncode, 1)
            payload = json.loads(gbk_proc.stdout)
            self.assertFalse(payload["ok"])
            self.assertTrue(payload["errors"])

    def test_reference_example_brief_passes_strict_validation(self):
        ref_md = (SKILL_DIR / "references" / "prompt-rules-and-templates.md").read_text(encoding="utf-8")
        match = re.search(r"```json\s*(\{.*?\})\s*```", ref_md, re.DOTALL)
        self.assertIsNotNone(match, "expected sample JSON brief in prompt-rules-and-templates.md")
        sample = json.loads(match.group(1))
        res = BRIEF_TOOL.validate_brief(sample)
        self.assertTrue(res["ok"], f"sample brief errors: {res['errors']}")
        self.assertEqual(res["warnings"], [], f"sample brief warnings: {res['warnings']}")

    def test_skill_package_integrity_and_no_local_path_leak(self):
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        ref_md = (SKILL_DIR / "references" / "prompt-rules-and-templates.md").read_text(encoding="utf-8")
        gem_md = (SKILL_DIR / "references" / "gemini-app-gem-instructions.md").read_text(encoding="utf-8")
        readme_md = (SKILL_DIR / "README.md").read_text(encoding="utf-8")
        script_src = SCRIPT_PATH.read_text(encoding="utf-8")

        self.assertTrue(skill_md.startswith("---\nname: gemini-image-director\n"))
        for marker in ("image-generator", "generate_image", "read_file", "Preserve first, Change second", "brief_tool.py"):
            self.assertIn(marker, skill_md)
        for marker in ("技术架构", "知识卡片", "商业活动", "电商产品", "P0"):
            self.assertIn(marker, ref_md)
        for marker in ("Custom Gem", "gemini.google.com", "Preserve first"):
            self.assertIn(marker, gem_md)
        self.assertIn("gemini-app-gem-instructions.md", readme_md)
        for forbidden in ("urllib", "requests", "OPENAI_API_KEY", "GEMINI_API_KEY"):
            self.assertNotIn(forbidden, script_src)
        for name, content in (
            ("SKILL.md", skill_md),
            ("prompt-rules-and-templates.md", ref_md),
            ("gemini-app-gem-instructions.md", gem_md),
            ("README.md", readme_md),
            ("brief_tool.py", script_src),
        ):
            self.assertNotIn("/Users/", content, f"local absolute path leaked in {name}")


if __name__ == "__main__":
    unittest.main()
