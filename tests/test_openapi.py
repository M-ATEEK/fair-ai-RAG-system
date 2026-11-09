import json
from pathlib import Path

DOC = Path(__file__).resolve().parent.parent / "docs" / "openapi.json"


def test_spec_is_exported_and_matches(app):
    live = app.openapi()
    assert DOC.exists(), "run python scripts/export_openapi.py"
    assert json.loads(DOC.read_text()) == live


def test_every_endpoint_is_documented(app):
    spec = app.openapi()
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            assert op.get("summary"), f"{method} {path} has no summary"
            assert op.get("tags"), f"{method} {path} has no tag"
            if method == "post" and path in ("/ask", "/rank/preview"):
                body = op["requestBody"]["content"]["application/json"]
                assert "examples" in body, f"{path} has no request example"
    ask = spec["paths"]["/ask"]["post"]["responses"]
    assert {"422", "502", "504"} <= set(ask)
    config = spec["components"]["schemas"]["RunConfig"]["properties"]
    for name in ("alpha", "top_k", "strategy", "pool_size"):
        assert "description" in config[name]
