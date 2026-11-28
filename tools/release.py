"""Create an immutable annotated version for a verified production composition."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath


def git(repo, *args, binary=False):
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if proc.returncode:
        raise ValueError(proc.stderr.decode(errors="replace").strip() or "Git command failed")
    return proc.stdout if binary else proc.stdout.decode("utf-8").strip()


def verify_manifest(repo, head):
    base = ".release/production.json"
    manifest = json.loads(git(repo, "show", f"{head}:{base}"))
    components = manifest["components"]
    if manifest.get("status") != "verified" or not manifest.get("service") or manifest["schema"] != 1 or not isinstance(components, list) or not components:
        raise ValueError("Missing components in the production manifest")
    names = set()
    for component in components:
        name = component["name"]
        source = component["source"]
        if not name or name in names or not re.fullmatch("[a-f0-9]{40}", source):
            raise ValueError("Invalid component name or source commit")
        names.add(name)
        git(repo, "merge-base", "--is-ancestor", source, head)
        receipt = PurePosixPath(component["receipt"])
        if receipt.parent != PurePosixPath(".release") or receipt.name == "production.json":
            raise ValueError("Invalid receipt path")
        blob = git(repo, "show", f"{head}:{receipt}", binary=True)
        if hashlib.sha256(blob).hexdigest() != component["receiptSha256"]:
            raise ValueError(f"Receipt digest mismatch for {name}")
        evidence = json.loads(blob)
        if evidence["source"] != source or evidence["component"] != name or not evidence["checks"]:
            raise ValueError(f"Receipt does not identify the verified source for {name}")
        if not all(c.get("passed") is True and c.get("command") for c in evidence["checks"]):
            raise ValueError(f"Unverified checks for {name}")
        if not re.fullmatch("[a-f0-9]{64}", evidence["artifactSha256"]):
            raise ValueError(f"Missing artifact digest for {name}")
    # The checkout builds the primary variant. Other variants are checked out at
    # their immutable source commits recorded above.
    primary = manifest.get("primary", components[0]["name"])
    primary_source = next((c["source"] for c in components if c["name"] == primary), None)
    if not primary_source or git(repo, "diff", "--name-only", primary_source, head, "--", ".", ":(exclude).release"):
        raise ValueError("Production contains files outside the verified primary source")
    return manifest


VERSION = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


def remote_refs(repo):
    raw = git(repo, "ls-remote", "origin", "refs/heads/production", "refs/tags/v*")
    return {ref: sha for sha, ref in (row.split("\t") for row in raw.splitlines())}


def choose_version(repo, refs, head, increment):
    local = dict(row.split(" ", 1) for row in git(
        repo, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/tags/v*"
    ).splitlines())
    names = set(local) | {r.removeprefix("refs/tags/") for r in refs if r.startswith("refs/tags/")}
    versions = []
    current = []
    for name in sorted(names):
        match = VERSION.fullmatch(name)
        if not match:
            continue
        ref = f"refs/tags/{name}"
        if name in local and ref in refs and local[name] != refs[ref]:
            raise ValueError(f"Local and remote objects disagree for {name}")
        target = git(repo, "rev-parse", f"{ref}^{{commit}}") if name in local else refs.get(ref + "^{}", refs[ref])
        number = tuple(map(int, match.groups()))
        versions.append(number)
        if target == head:
            current.append((number, name))
    if current:
        if len(current) != 1 or current[0][0] != max(versions):
            raise ValueError("Production points to a historical or ambiguous version")
        return current[0][1]
    if not versions:
        return "v1.0.0"
    major, minor, patch = max(versions)
    version = {"major": (major + 1, 0, 0), "minor": (major, minor + 1, 0),
               "patch": (major, minor, patch + 1)}[increment]
    return "v%d.%d.%d" % version


def release(repo, increment, expect=None, publish=False, local_only=False):
    head = git(repo, "rev-parse", "--verify", "refs/heads/production^{commit}")
    if (publish or expect) and expect != head:
        raise ValueError("Supply the exact production SHA shown in the preview with --expect")
    manifest = verify_manifest(repo, head)
    if local_only and git(repo, "remote"):
        raise ValueError("Local-only releases require a repository without configured remotes")
    refs = {} if local_only else remote_refs(repo)
    if not local_only and refs.get("refs/heads/production") != head:
        raise ValueError("Local and remote production must already point to the verified commit")
    version = choose_version(repo, refs, head, increment)
    ref = f"refs/tags/{version}"
    print(f"{manifest['service']} {version} {head}", flush=True)
    if not publish:
        return version
    if ref not in refs:
        exists = git(repo, "tag", "--list", version)
        if not exists:
            git(repo, "tag", "-a", version, head, "-m", f"{manifest['service']} {version}")
        if git(repo, "cat-file", "-t", ref) != "tag" or git(repo, "rev-parse", ref + "^{commit}") != head:
            raise ValueError(f"Cannot reuse {version}")
        if local_only:
            return version
        git(repo, "-c", "push.followTags=false", "push", "--atomic", "origin",
            head + ":refs/heads/production", ref + ":" + ref)
    after = remote_refs(repo)
    if after.get(ref + "^{}") != head or after.get("refs/heads/production") != head:
        raise ValueError("Remote release verification failed; inspect the published refs before retrying")
    return version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("increment", choices=["major", "minor", "patch"])
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--expect", metavar="FULL_SHA")
    parser.add_argument("--publish", action="store_true", help="Create the version shown in the preview")
    parser.add_argument("--local-only", action="store_true", help="Version an explicitly local repository without a remote")
    args = parser.parse_args()
    try:
        release(args.repo, args.increment, args.expect, args.publish, args.local_only)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    main()

