"""Fail-closed checks for candidate provenance before requesting a signature."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tomllib

REPOSITORY = "romim127/NEXA-ScriptGuard"
MAIN = "refs/heads/main"
WORKFLOW = ".github/workflows/distribution-provenance.yml"
DIGEST = re.compile(r"[0-9a-f]{64}")
SHA = re.compile(r"[0-9a-f]{40}")
ARTIFACT_ID = re.compile(r"[1-9][0-9]*")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def context(env, source, checkout):
    for key, expected in {
        "GITHUB_REPOSITORY": REPOSITORY,
        "GITHUB_REF": MAIN,
        "GITHUB_EVENT_NAME": "push",
        "GITHUB_WORKFLOW_REF": f"{REPOSITORY}/{WORKFLOW}@{MAIN}",
    }.items():
        require(env.get(key) == expected, f"Unauthorized provenance context: {key}")
    require(SHA.fullmatch(source) and source == env.get("GITHUB_SHA") ==
            env.get("GITHUB_WORKFLOW_SHA") == checkout, "Source SHA does not match the trusted checkout")
    run, attempt = env["GITHUB_RUN_ID"], env["GITHUB_RUN_ATTEMPT"]
    require(ARTIFACT_ID.fullmatch(run) and ARTIFACT_ID.fullmatch(attempt), "Invalid run or attempt")
    return f"distribution-candidate-{run}-{attempt}"


def artifact_metadata(metadata, env, name, artifact_id, digest, source):
    require(ARTIFACT_ID.fullmatch(artifact_id) and DIGEST.fullmatch(digest), "Invalid artifact ID or digest")
    require(metadata.get("id") == int(artifact_id) and metadata.get("name") == name and
            metadata.get("expired") is False and metadata.get("digest") == f"sha256:{digest}",
            "Artifact metadata does not match the validation output")
    run = metadata.get("workflow_run") or {}
    require(run.get("id") == int(env["GITHUB_RUN_ID"]) and run.get("head_sha") == source and
            run.get("head_branch") == "main" and
            run.get("repository_id") == run.get("head_repository_id") == int(env["GITHUB_REPOSITORY_ID"]),
            "Artifact belongs to a different validation run or source")


def expected_files(version):
    return {
        f"nexa_scriptguard-{version}-py3-none-any.whl",
        f"nexa_scriptguard-{version}.tar.gz",
        "scriptguard-demo.tar.gz", "SOURCE_COMMIT",
        "python-runtime.cdx.json", "frontend-distributed.cdx.json",
        "npm-development-build.cdx.json", "rust-helper.cdx.json",
    }


def verify_candidate(directory, source, manifest_digest, version):
    required = expected_files(version)
    entries = {entry.name: entry for entry in directory.iterdir()}
    require(entries.keys() == required | {"SHA256SUMS"}, "Candidate has missing or unexpected files")
    require(all(entry.is_file() and not entry.is_symlink() for entry in entries.values()),
            "Candidate contains a non-regular file")
    require(SHA.fullmatch(source) and entries["SOURCE_COMMIT"].read_bytes() == (source + "\n").encode("ascii"),
            "SOURCE_COMMIT does not match the validated SHA")
    manifest = entries["SHA256SUMS"].read_bytes()
    require(hashlib.sha256(manifest).hexdigest() == manifest_digest, "Manifest digest does not match validation")
    data = manifest.decode("ascii")
    require(data.endswith("\n"), "Invalid SHA256SUMS termination")
    hashes = {}
    for line in data[:-1].split("\n"):
        digest, sep, name = line.partition("  ")
        require(sep and DIGEST.fullmatch(digest) and name in required and name not in hashes,
                "Malformed, duplicate or unexpected SHA256SUMS entry")
        hashes[name] = digest
    require(hashes.keys() == required, "SHA256SUMS does not cover the complete candidate")
    for name, digest in hashes.items():
        with entries[name].open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        require(actual == digest, f"Artifact checksum mismatch: {name}")


def cli_supported():
    help_text = subprocess.check_output(["gh", "attestation", "verify", "--help"], text=True)
    for flag in ("--repo", "--signer-workflow", "--source-digest", "--source-ref"):
        require(re.search(rf"(?<!\S){flag}(?![\w-])", help_text), f"GitHub CLI lacks {flag}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("metadata", "candidate"))
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        env = os.environ
        source = env["VALIDATED_SOURCE"]
        checkout = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        name = context(env, source, checkout)
        if args.stage == "metadata":
            cli_supported()
            artifact_metadata(json.loads(args.path.read_bytes()), env, name,
                              env["VALIDATED_ARTIFACT"], env["VALIDATED_ARCHIVE_DIGEST"], source)
        else:
            with Path("pyproject.toml").open("rb") as stream:
                release = tomllib.load(stream)["project"]["version"]
            verify_candidate(args.path, source, env["VALIDATED_MANIFEST"], release)
        print(f"Provenance {args.stage} verified.")
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Provenance rejected: {exc}\n")
