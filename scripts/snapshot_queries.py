import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.retrieval import snapshots  # noqa: E402
from app.retrieval.upstream import UpstreamClient  # noqa: E402
from app.settings import settings  # noqa: E402

queries_file = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("app/eval/queries.yaml")
pool_size = int(sys.argv[2]) if len(sys.argv) > 2 else 100

client = UpstreamClient(settings.upstream_base_url, settings.upstream_timeout_s)
for query in yaml.safe_load(queries_file.read_text())["queries"]:
    chunks, papers, cached = snapshots.get_pool(query, pool_size, client)
    print(
        f"{'cached' if cached else 'fetched'}: {query!r} {len(chunks)} chunks, {len(papers)} papers"
    )
