import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import checksums
from provenance import MAIN, REPOSITORY, WORKFLOW, artifact_metadata, context, expected_files, verify_candidate
from sbom import ROOT_SCHEMA, SCHEMA_DIGESTS, verified_schema


SOURCE = "a" * 40
VERSION = "0.5.0a1"
ARCHIVE = "b" * 64
ENV = {
    "GITHUB_REPOSITORY": REPOSITORY, "GITHUB_REF": MAIN, "GITHUB_EVENT_NAME": "push",
    "GITHUB_WORKFLOW_REF": f"{REPOSITORY}/{WORKFLOW}@{MAIN}", "GITHUB_SHA": SOURCE,
    "GITHUB_WORKFLOW_SHA": SOURCE, "GITHUB_RUN_ID": "100", "GITHUB_RUN_ATTEMPT": "2",
    "GITHUB_REPOSITORY_ID": "99",
}


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.wheel = self.path / f"nexa_scriptguard-{VERSION}-py3-none-any.whl"
        for name in expected_files(VERSION):
            (self.path / name).write_bytes((SOURCE + "\n").encode() if name == "SOURCE_COMMIT" else name.encode())
        checksums(self.path)
        self.manifest = self.path / "SHA256SUMS"
        self.digest = self.manifest_digest()

    def manifest_digest(self):
        return hashlib.sha256(self.manifest.read_bytes()).hexdigest()

    def test_valid_inventory(self):
        verify_candidate(self.path, SOURCE, self.digest, VERSION)

    def test_wrong_source(self):
        with self.assertRaisesRegex(ValueError, "^SOURCE_COMMIT"):
            verify_candidate(self.path, "b" * 40, self.digest, VERSION)

    def test_modified_artifact(self):
        self.wheel.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "^Artifact checksum"):
            verify_candidate(self.path, SOURCE, self.digest, VERSION)

    def test_wrong_checksum(self):
        self.manifest.write_bytes(self.manifest.read_bytes().replace(
            hashlib.sha256(self.wheel.read_bytes()).hexdigest().encode(), b"0" * 64))
        with self.assertRaisesRegex(ValueError, "^Manifest digest"):
            verify_candidate(self.path, SOURCE, self.digest, VERSION)
        with self.assertRaisesRegex(ValueError, "^Artifact checksum"):
            verify_candidate(self.path, SOURCE, self.manifest_digest(), VERSION)

    def test_missing_file(self):
        self.wheel.unlink()
        with self.assertRaisesRegex(ValueError, "missing or unexpected"):
            verify_candidate(self.path, SOURCE, self.digest, VERSION)

    def test_unexpected_file_even_if_manifested(self):
        (self.path / "other.txt").touch()
        checksums(self.path)
        with self.assertRaisesRegex(ValueError, "missing or unexpected"):
            verify_candidate(self.path, SOURCE, self.manifest_digest(), VERSION)

    def test_unlisted_file(self):
        self.manifest.write_bytes(b"".join(
            line for line in self.manifest.read_bytes().splitlines(keepends=True)
            if not line.endswith(b"rust-helper.cdx.json\n")
        ))
        with self.assertRaisesRegex(ValueError, "does not cover"):
            verify_candidate(self.path, SOURCE, self.manifest_digest(), VERSION)

    def test_modified_schema(self):
        original = b'{"type":"object"}'
        with patch.dict(SCHEMA_DIGESTS, {ROOT_SCHEMA: hashlib.sha256(original).hexdigest()}):
            self.assertEqual(verified_schema(ROOT_SCHEMA, original), {"type": "object"})
            with self.assertRaisesRegex(ValueError, "schema digest mismatch"):
                verified_schema(ROOT_SCHEMA, b'{"type":"array"}')

    def test_unauthorized_context(self):
        self.assertEqual(context(ENV, SOURCE, SOURCE), "distribution-candidate-100-2")
        for key, value in {
            "GITHUB_REPOSITORY": "fork/NEXA-ScriptGuard", "GITHUB_REF": "refs/heads/topic",
            "GITHUB_EVENT_NAME": "pull_request", "GITHUB_WORKFLOW_REF": "other.yml",
        }.items():
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Unauthorized"):
                context({**ENV, key: value}, SOURCE, SOURCE)
        with self.assertRaisesRegex(ValueError, "Source SHA"):
            context(ENV, SOURCE, "b" * 40)

    def test_artifact_must_belong_to_validated_run(self):
        name = context(ENV, SOURCE, SOURCE)
        run = {"id": 100, "head_sha": SOURCE, "head_branch": "main", "repository_id": 99, "head_repository_id": 99}
        metadata = {"id": 42, "name": name, "expired": False, "digest": f"sha256:{ARCHIVE}", "workflow_run": run}
        artifact_metadata(metadata, ENV, name, "42", ARCHIVE, SOURCE)
        with self.assertRaisesRegex(ValueError, "different validation run"):
            artifact_metadata({**metadata, "workflow_run": {**run, "id": 101}}, ENV, name, "42", ARCHIVE, SOURCE)
