"""Phase 3I protected-input manifest = 3H set + release_candidate_3H. Read-only.   python protect3i.py start | check [name]

The start manifest is taken at the start of the 3I release (the 3I engine fixes only changed tools/, tests and
phase3i); the release steps never write outside phase3i and release_candidate_3I.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
for d in ("phase3h", "phase3g", "phase3f", "phase3e", "phase3d", "phase3c", "phase3b", "phase3a", "phase2f"):
    sys.path.insert(0, os.path.join(ROOT, d, "scripts"))
import protect3h  # noqa: E402,F401
import protect_manifest as pm  # noqa: E402

pm.DIRS["release_candidate_3H"] = os.path.join(ROOT, "release_candidate_3H")
pm.MAN = os.path.join(ROOT, "phase3i", "manifests")

if __name__ == "__main__":
    sys.exit(pm.main(sys.argv))
