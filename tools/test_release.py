import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from release import git, release


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.repo = root / "service"
        subprocess.run(["git", "init", "--bare", str(root / "remote")], check=True, capture_output=True)
        subprocess.run(["git", "init", "-b", "production", str(self.repo)], check=True, capture_output=True)
        self.run_git("config", "user.name", "Release test")
        self.run_git("config", "user.email", "release@example.test")
        self.run_git("config", "core.autocrlf", "false")
        self.run_git("remote", "add", "origin", str(root / "remote"))
        self.run_git("commit", "--allow-empty", "-m", "source")
        source = self.run_git("rev-parse", "HEAD")
        folder = self.repo / ".release"
        folder.mkdir()
        receipt = {"component": "app", "source": source, "checks": [{"command": "smoke", "passed": True}],
                   "artifactSha256": "a" * 64}
        blob = json.dumps(receipt).encode()
        (folder / "app.json").write_bytes(blob)
        self.manifest = {"schema": 1, "service": "example", "status": "verified", "components": [
            {"name": "app", "source": source, "receipt": ".release/app.json",
             "receiptSha256": hashlib.sha256(blob).hexdigest()}]}
        self.save_manifest()

    def run_git(self, *args):
        return git(self.repo, *args)

    def save_manifest(self):
        (self.repo / ".release/production.json").write_text(json.dumps(self.manifest))
        self.run_git("add", ".release")
        self.advance()

    def advance(self):
        self.run_git("commit", "--allow-empty", "-m", "verified composition")
        self.run_git("push", "origin", "production")
        self.head = self.run_git("rev-parse", "HEAD")

    def test_preview_publish_retry_and_increments(self):
        for increment, expected in [("patch", "v1.0.0"), ("patch", "v1.0.1"), ("minor", "v1.1.0"), ("major", "v2.0.0")]:
            self.advance()
            self.assertEqual(release(self.repo, increment), expected)
            self.assertEqual(self.run_git("tag", "-l", expected), "")
            self.assertEqual(release(self.repo, increment, self.head, True), expected)
            self.assertEqual(release(self.repo, increment, self.head, True), expected)
            self.assertEqual(self.run_git("cat-file", "-t", expected), "tag")

    def test_local_only_release(self):
        with self.assertRaises(ValueError):
            release(self.repo, "patch", self.head, True, local_only=True)
        self.run_git("remote", "remove", "origin")
        self.assertEqual(release(self.repo, "patch", local_only=True), "v1.0.0")
        self.assertEqual(release(self.repo, "patch", self.head, True, local_only=True), "v1.0.0")
        self.assertEqual(release(self.repo, "patch", self.head, True, local_only=True), "v1.0.0")
        self.assertEqual(self.run_git("cat-file", "-t", "v1.0.0"), "tag")

    def test_ref_disagreement(self):
        with self.assertRaises(ValueError):
            release(self.repo, "patch", "0" * 40, True)
        self.run_git("commit", "--allow-empty", "-m", "unpublished")
        with self.assertRaises(ValueError):
            release(self.repo, "patch")

    def test_application_change_invalidates_previous_evidence(self):
        (self.repo / "app.js").write_text("console.log(1)")
        self.run_git("add", "app.js")
        self.advance()
        with self.assertRaisesRegex(ValueError, "outside the verified"):
            release(self.repo, "patch")

    def test_existing_tag_collision(self):
        release(self.repo, "patch", self.head, True)
        self.run_git("tag", "-f", "v1.0.0", "HEAD~1")
        with self.assertRaises(ValueError):
            release(self.repo, "patch")

    def test_tampered_evidence_and_partial_composition(self):
        self.manifest["status"] = "pending"
        self.save_manifest()
        with self.assertRaises(ValueError):
            release(self.repo, "patch")
        self.manifest["status"] = "verified"
        self.manifest["components"][0]["receiptSha256"] = "0" * 64
        self.save_manifest()
        with self.assertRaises(ValueError):
            release(self.repo, "patch")


if __name__ == "__main__":
    unittest.main()

