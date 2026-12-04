"""Check installed payload boundaries and the original shield before provenance."""

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile
import tomllib
import zipfile

from build import checksums
from provenance import verify_candidate


def inspect(output):
    wheel, = output.glob("*.whl")
    sdist, = output.glob("nexa_scriptguard-*.tar.gz")
    for line in output.joinpath("SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ", 1)
        assert Path(name).name == name
        assert hashlib.sha256(output.joinpath(name).read_bytes()).hexdigest() == digest
    commit = output.joinpath("SOURCE_COMMIT").read_text(encoding="ascii").strip()
    assert re.fullmatch(r"[0-9a-f]{40}", commit)
    shield = subprocess.check_output(["git", "show", f"{commit}:nexa_scriptguard/gui_assets/infinity-shield.svg"])
    required = {"analysis.py", "python_analysis.py", "bash.json", "python_rules.json", "impact.py",
                "source_inspection.py", "source_coordinates.py", "character_context.py", "unicode_properties.py",
                "confusables.py", "source_identity.py", "identity_evidence.py", "evidence_presentation.py",
                "gui_assets/infinity-shield.svg", "gui_assets/modern/phase4.js",
                "gui_assets/modern/phase4.css", "gui_assets/modern/THIRD_PARTY_LICENSES.md"}
    unicode_dir = "nexa_scriptguard/unicode_resources/16.0.0"
    unicode_files = {
        f"{unicode_dir}/{name}": subprocess.check_output(["git", "show", f"{commit}:{unicode_dir}/{name}"])
        for name in ("Scripts.txt", "ScriptExtensions.txt", "PropertyValueAliases.txt",
                     "PropList.txt", "DerivedCoreProperties.txt", "UnicodeData.txt", "confusables.txt", "LICENSE.txt")
    }
    with zipfile.ZipFile(wheel) as bundle:
        names = set(bundle.namelist())
        assert {"nexa_scriptguard/" + name for name in required} <= names
        assert bundle.read("nexa_scriptguard/gui_assets/infinity-shield.svg") == shield
        assert bundle.read("nexa_scriptguard/gui_assets/modern/phase4-infinity-shield.svg") == shield
        assert all(bundle.read(name) == data for name, data in unicode_files.items())
        metadata, = (name.split("/")[0] for name in names if name.endswith(".dist-info/METADATA"))
        assert metadata + "/licenses/LICENSE" in names
        points = bundle.read(metadata + "/entry_points.txt").decode()
        for entry in ("RUN", "nexa-scriptguard", "nexa-scriptguard-gui"):
            assert re.search(rf"^{entry} = nexa_scriptguard\.", points, re.MULTILINE)
        assert all(name.startswith(("nexa_scriptguard/", metadata + "/")) for name in names)
        payload = [bundle.read(name) for name in names]
        print(f"Wheel: {len(names)} entries, catalogs, SITA, GUI, shield, license and entry points verified.")
    with tarfile.open(sdist) as bundle:
        members = {PurePosixPath(member.name).parts[1:]: member for member in bundle if member.isfile()}
        names = set(members)
        roots = {"PKG-INFO", "LICENSE", "README.md", "README.en.md", "SECURITY.md", "CHANGELOG.md",
                 "setup.cfg", "pyproject.toml", "MANIFEST.in", "nexa_scriptguard",
                 "nexa_scriptguard.egg-info"}
        assert names and all(name and name[0] in roots for name in names)
        assert {("nexa_scriptguard", *PurePosixPath(name).parts) for name in required} <= set(names)
        assert all(bundle.extractfile(members[PurePosixPath(name).parts]).read() == data
                   for name, data in unicode_files.items())
        print(f"Sdist: {len(names)} files, no incomplete test tree.")
    with tarfile.open(output / "scriptguard-demo.tar.gz") as bundle:
        names = set(bundle.getnames())
        assert {"index.html", "THIRD_PARTY_LICENSES.md", "reports/synthetic.json",
                "reports/synthetic.html", "reports/synthetic.sarif"} <= names
        assets = [name for name in names if name.startswith("assets/")]
        assert sorted(PurePosixPath(name).suffix for name in assets) == [".css", ".js", ".svg"]
        assert len(names) == 8
        assert bundle.extractfile(next(name for name in assets if name.endswith(".svg"))).read() == shield
        assert json.load(bundle.extractfile("reports/synthetic.json"))["file"] == "synthetic.py"
        payload.extend(bundle.extractfile(name).read() for name in names)
        print("Demo: eight distribution files, synthetic fixtures and original shield verified.")
    sensitive = re.compile(rb"SITA_TEST\.py|(?:[A-Z]:[\\/](?:Users|Proyecto)[\\/])|"
                           rb"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16}")
    assert not any(sensitive.search(contents) for contents in payload), "Unexpected private marker in candidate"


if __name__ == "__main__":
    candidate = Path(sys.argv[1])
    if "--refresh-checksums" in sys.argv:
        checksums(candidate)
        with Path("pyproject.toml").open("rb") as stream:
            version = tomllib.load(stream)["project"]["version"]
        sha = candidate.joinpath("SOURCE_COMMIT").read_text(encoding="ascii").strip()
        manifest_digest = hashlib.sha256(candidate.joinpath("SHA256SUMS").read_bytes()).hexdigest()
        verify_candidate(candidate, sha, manifest_digest, version)
    inspect(candidate)
