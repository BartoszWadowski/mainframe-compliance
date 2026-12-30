"""Recompute the audit trail and produce a self-contained offline dashboard."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def render(snapshot):
    def asset(filename):
        return (ROOT / "ui" / filename).read_text(encoding="utf-8")

    # Prevent any data string from closing the script element.
    payload = json.dumps(snapshot, ensure_ascii=False).replace("<", r"\u003c")
    return (asset("template.html")
            .replace("__STYLE__", asset("style.css"))
            .replace("__SCRIPT__", asset("app.js"))
            .replace("__DATA__", payload))


if __name__ == "__main__":
    subprocess.run([sys.executable, "-B", str(ROOT / "review.py")], check=True)
    data = json.loads((ROOT / "reports" / "review.json").read_text(encoding="utf-8"))
    (ROOT / "index.html").write_text(render(data), encoding="utf-8")
    print("Regenerated index.html")
