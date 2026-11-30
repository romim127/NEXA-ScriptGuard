"""Build unsigned candidates outside the checkout from an exact Git commit."""

import argparse
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile


def run(*args, cwd=None, env=None):
    subprocess.run(args, cwd=cwd, env=env, check=True)


def write_archive(destination, members, epoch):
    with destination.open("wb") as stream, gzip.GzipFile(
        fileobj=stream, filename="", mode="wb", mtime=epoch
    ) as compressed, tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for name, source in sorted(members):
            info = tarfile.TarInfo(name)
            info.size = source.stat().st_size
            info.mode = 0o644
            info.mtime = epoch
            with source.open("rb") as content:
                archive.addfile(info, content)


def checksums(output):
    candidates = sorted(path for path in output.iterdir() if path.is_file() and path.name != "SHA256SUMS")
    output.joinpath("SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in candidates
    ), encoding="ascii", newline="\n")


def build(output, commit):
    epoch = int(subprocess.check_output(["git", "show", "-s", "--format=%ct", commit], text=True))
    env = {**os.environ, "SOURCE_DATE_EPOCH": str(epoch), "PYTHONHASHSEED": "0", "TZ": "UTC"}
    npm = "npm.cmd" if os.name == "nt" else "npm"
    with tempfile.TemporaryDirectory(prefix="scriptguard-build-") as directory:
        work = Path(directory)
        snapshot = work / "source.tar"
        source = work / "source"
        source.mkdir()
        run("git", "archive", "--format=tar", f"--output={snapshot}", commit)
        # Input is an archive produced from the selected Git tree.
        with tarfile.open(snapshot) as archive:
            archive.extractall(source, filter="data")
        run(npm, "ci", cwd=source, env=env)
        run(npm, "run", "build", cwd=source, env=env)
        run(npm, "run", "build:demo", cwd=source, env=env)
        bundle = "nexa_scriptguard/gui_assets/modern"
        for path in sorted(source.joinpath(bundle).iterdir()):
            relative = f"{bundle}/{path.name}"
            expected = subprocess.check_output(["git", "show", f"{commit}:{relative}"])
            if path.read_bytes() != expected:
                raise ValueError(f"Built bundle differs from Git: {relative}")

        run(sys.executable, "-m", "build", "--sdist", "--no-isolation", "--outdir",
            str(work), cwd=source, env=env)
        raw, = work.glob("*.tar.gz")
        unpacked = work / "sdist"
        with tarfile.open(raw) as archive:
            archive.extractall(unpacked, filter="data")
        sdist = output / raw.name
        write_archive(sdist, ((p.relative_to(unpacked).as_posix(), p)
                             for p in unpacked.rglob("*") if p.is_file()), epoch)
        run(sys.executable, "-m", "pip", "wheel", "--no-deps", "--no-build-isolation",
            "--wheel-dir", str(output), str(sdist), cwd=work, env=env)
        demo = source / "frontend/demo/dist"
        write_archive(output / "scriptguard-demo.tar.gz", (
            (p.relative_to(demo).as_posix(), p) for p in demo.rglob("*") if p.is_file()
        ), epoch)
    output.joinpath("SOURCE_COMMIT").write_text(commit + "\n", encoding="ascii", newline="\n")
    checksums(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--commit", default="HEAD")
    args = parser.parse_args()
    commit = subprocess.check_output(["git", "rev-parse", "--verify", args.commit + "^{commit}"], text=True).strip()
    output = args.output.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Output directory must be empty.")
    output.mkdir(parents=True, exist_ok=True)
    build(output, commit)
