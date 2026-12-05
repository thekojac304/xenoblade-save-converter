"""Phase 3H protected-input manifest = 3G set + release_candidate_3G. Read-only.   python protect3h.py start | check [name]

The start manifest is taken before the engine patch; the engine never writes outside phase3h/work and its own output
folders.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
for d in ("phase3g", "phase3f", "phase3e", "phase3d", "phase3c", "phase3b", "phase3a", "phase2f"):
    sys.path.insert(0, os.path.join(ROOT, d, "scripts"))
import protect3g  # noqa: E402,F401
import protect_manifest as pm  # noqa: E402

pm.DIRS["release_candidate_3G"] = os.path.join(ROOT, "release_candidate_3G")
pm.MAN = os.path.join(ROOT, "phase3h", "manifests")

if __name__ == "__main__":
    sys.exit(pm.main(sys.argv))
