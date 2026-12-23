"""Copy the parts of Shashank's repositories that this site runs in the browser.

    python tools/vendor.py /path/to/folder/with/his/repos

Files are copied unmodified. Only the modules the site needs are taken: command
lines, web servers and benchmarks stay behind. PROVENANCE.json records the
commit each package came from.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PACKAGES = {
    # package: (repository, path inside it, files to leave behind)
    "agent_orchestration": ("agent-orchestration-system", "src/agent_orchestration", {"cli.py", "demo.py"}),
    "rag_hybrid": ("rag-hybrid-search-pipeline", "src/rag_hybrid", {"cli.py", "api.py", "evaluation.py"}),
    "hnsw_vector_db": ("hnsw-vector-database", "src/hnsw_vector_db", {"cli.py", "api.py"}),
    "llm_gateway": ("llm-gateway-fallback-routing", "src/llm_gateway", {"app.py", "demo.py"}),
    "field_dispatch": ("field-service-dispatch-optimizer", "src/field_dispatch", {"cli.py"}),
    "ml_drift_monitor": ("ml-drift-detection-monitor", "ml_drift_monitor", {"cli.py"}),
    "chip_floorplan": ("chip-floorplan-placer", "src/chip_floorplan", {"cli.py"}),
}


def main(repos: Path) -> None:
    target, provenance = HERE / "runtime" / "packages", {}
    for package, (repo, inner, skip) in PACKAGES.items():
        source = repos / repo / inner
        kept = []
        for path in sorted(source.rglob("*.py")):
            if path.name in skip:
                continue
            out = target / package / path.relative_to(source)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, out)
            kept.append(str(path.relative_to(source)))
        licence = repos / repo / "LICENSE"
        if licence.is_file():
            shutil.copyfile(licence, target / package / "LICENSE")
        commit = subprocess.run(["git", "-C", str(repos / repo), "rev-parse", "HEAD"],
                                capture_output=True, text=True).stdout.strip()
        provenance[package] = {"repo": repo, "commit": commit, "files": len(kept), "left_behind": sorted(skip)}
        print(f"{package:22} {len(kept):3} files from {repo}@{commit[:7]}")
    (target / "PROVENANCE.json").write_text(json.dumps(provenance, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
