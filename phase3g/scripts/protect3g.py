"""Phase 3G protected-input manifest = 3F set + release_candidate_3F. Read-only.   python protect3g.py start | check [name]

3G's start manifest was taken after the engine work (the engine never writes outside phase3g/work and its own output
folders); compare_3f compares the 3F set with phase3f/manifests/protected_final.json to cover the time before it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
for d in ("phase3f", "phase3e", "phase3d", "phase3c", "phase3b", "phase3a", "phase2f"):
    sys.path.insert(0, os.path.join(ROOT, d, "scripts"))
import protect3f  # noqa: E402,F401
import protect_manifest as pm  # noqa: E402

pm.DIRS["release_candidate_3F"] = os.path.join(ROOT, "release_candidate_3F")
pm.MAN = os.path.join(ROOT, "phase3g", "manifests")


def compare_3f():
    old = json.load(open(os.path.join(ROOT, "phase3f", "manifests", "protected_final.json")))
    old = old.get("files", old)
    cur = pm.collect()
    changed = sorted(k for k in old if old[k].get("sha256") != cur.get(k, {}).get("sha256"))
    out = {"compared_with": "phase3f/manifests/protected_final.json", "files_3f": len(old),
           "changed_or_missing": changed,
           "release_candidate_3F_files": sum(1 for k in cur if k.startswith("release_candidate_3F/"))}
    os.makedirs(pm.MAN, exist_ok=True)
    json.dump(out, open(os.path.join(pm.MAN, "compare_3f_final.json"), "w"), indent=1)
    print(f"{len(old)} files of 3F's final manifest: {len(changed)} changed or missing")
    for k in changed:
        print("  ", k)
    return 1 if changed else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["compare_3f"]:
        sys.exit(compare_3f())
    sys.exit(pm.main(sys.argv))
