"""The command bar (apps/api/ask.py): the route keeps every ask with its answer; with no agent that can act through
tools it says so plainly; empty words are refused; Claude Code's stream is read for its answer and the tools it ran.
No real model is called.

    python3 -m unittest tests/app/test_ask.py -v
"""
import json  # the stream lines
import pathlib  # paths
import sys  # the import path
import time  # waiting for the task
import unittest  # the runner

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "app"))
from apps.api import ask as A  # noqa: E402
from test_panel import PanelCase  # noqa: E402


class TestReading(unittest.TestCase):
    def test_claude_stream(self):
        lines = [{"type": "system"}, {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "mcp__offerowl__list_jobs"}]}},
                 {"type": "assistant", "message": {"content": [{"type": "text", "text": "..."}]}},
                 {"type": "result", "result": "Two applications are at the interview.", "is_error": False}]
        answer, tools, failed = A.read_claude("\n".join(json.dumps(x) for x in lines))
        self.assertEqual("Two applications are at the interview.", answer)
        self.assertEqual(["list_jobs"], tools)   # the server's prefix taken off
        self.assertFalse(failed)

    def test_claude_command_keeps_to_offerowl(self):
        class Api: port = 8123
        with __import__("tempfile").TemporaryDirectory() as d:
            cmd = A.claude_command(Api(), pathlib.Path(d))
            cfg = json.loads((pathlib.Path(d) / "mcp.json").read_text())
        self.assertIn("--strict-mcp-config", cmd)   # none of the person's own servers
        self.assertEqual("", cmd[cmd.index("--tools") + 1])   # no built-in tools: no shell, no files, no web
        self.assertEqual("mcp__offerowl", cmd[cmd.index("--allowedTools") + 1])
        self.assertIn("http://127.0.0.1:8123", cfg["mcpServers"]["offerowl"]["args"])   # this panel


class TestRoute(PanelCase):
    def test_no_tool_agent_says_so(self):
        self.post("/api/v1/settings", {"backend": "none"})
        self.post("/api/v1/ask", {"text": "Mistral 통화 끝났어, 적어 줘"})
        end = time.time() + 20
        while time.time() < end and self.get("/api/v1/ask")["running"]:
            time.sleep(0.2)
        last = self.get("/api/v1/ask")["history"][-1]
        self.assertEqual("needs_tool_agent", last["answer"])   # said, not pretended
        self.assertEqual("Mistral 통화 끝났어, 적어 줘", last["text"])

    def test_empty_is_refused(self):
        self.post("/api/v1/ask", {"text": "   "}, expect=400)


if __name__ == "__main__":
    unittest.main()
