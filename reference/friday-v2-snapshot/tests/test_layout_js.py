import json
import shutil
import subprocess
from pathlib import Path

import pytest

from backend.viz import graph_model
try:
    from tests.test_core import make_friday
except ModuleNotFoundError:
    from test_core import make_friday

ROOT = Path(__file__).resolve().parent


def _node_runs_typescript() -> bool:
    """layout_check.mjs imports the TypeScript layout directly; Node strips types by default from 22.18."""
    if shutil.which("node") is None:
        return False
    v = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip().lstrip("v").split(".")
    return (int(v[0]), int(v[1])) >= (22, 18)


@pytest.mark.skipif(not _node_runs_typescript(), reason="needs Node.js 22.18+ to run the TypeScript layout")
@pytest.mark.parametrize("query", ["Compare IS 269 and IS 1489", "Compare IS 269, IS 1489, IS 455 and IS 12330",
                                   "Compare Fe 500 and Fe 500D TMT bars",
                                   "What does the steel Quality Control Order 2024 require?",
                                   "Which steel standards had QCO enforcement deferred?",
                                   "How does a manufacturer get an ISI mark licence and what are the fees?",
                                   "Penalty for selling covered products without the ISI mark"])
def test_graph_layout_has_no_overlaps(query):
    ans = make_friday().ask(query)
    model = graph_model(ans.graph, ans.std_ids[:2])
    out = subprocess.run(["node", str(ROOT / "layout_check.mjs")], input=json.dumps(model),
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr + out.stdout
