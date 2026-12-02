"""Exercise the installed entry points from an empty directory."""

import ctypes
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import sysconfig
import tempfile
import time
from urllib.parse import urlsplit


def interrupt(process):
    if os.name != "nt":
        process.send_signal(signal.SIGINT)
        return process.wait(timeout=10)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.FreeConsole()
    if not kernel.AttachConsole(process.pid):
        raise ctypes.WinError(ctypes.get_last_error())
    kernel.SetConsoleCtrlHandler(None, True)
    try:
        if not kernel.GenerateConsoleCtrlEvent(0, 0):
            raise ctypes.WinError(ctypes.get_last_error())
        return process.wait(timeout=10)
    finally:
        kernel.FreeConsole()
        kernel.SetConsoleCtrlHandler(None, False)


def request(port, method, path, headers=None, body=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request(method, path, body, headers or {})
        with connection.getresponse() as response:
            return response.status, response.getheader("X-Nexa-Result"), response.read()
    finally:
        connection.close()


def test_runtime(work):
    scripts = Path(sysconfig.get_path("scripts"))
    suffix = ".exe" if os.name == "nt" else ""
    env = {key: value for key, value in os.environ.items() if key.upper() not in {
        "PYTHONPATH", "PYTHONHOME", "PATH", "ALL_PROXY", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY"
    }}
    # Keep OS utilities available on macOS while excluding package-manager and
    # hosted-tool directories. A GUI handoff stays in the runner's login session.
    executable_paths = [str(scripts)]
    if sys.platform == "darwin":
        executable_paths.extend(("/usr/bin", "/bin", "/usr/sbin", "/sbin"))
    env.update(PATH=os.pathsep.join(executable_paths), PYTHONIOENCODING="utf-8", PYTHONUTF8="1",
               HTTP_PROXY="http://127.0.0.1:9", HTTPS_PROXY="http://127.0.0.1:9", NO_PROXY="127.0.0.1")
    assert not shutil.which("node", path=env["PATH"]) and not shutil.which("cargo", path=env["PATH"])
    installed = subprocess.check_output(
        [sys.executable, "-I", "-c", "import nexa_scriptguard; print(nexa_scriptguard.__file__)"],
        text=True, cwd=work, env=env,
    )
    assert Path(installed.strip()).resolve().is_relative_to(Path(sysconfig.get_path("purelib")).resolve())
    sample = work / "sample.py"
    sample.write_text('value = eval("1+1")\n', encoding="utf-8")
    cli = subprocess.check_output([str(scripts / ("nexa-scriptguard" + suffix)), str(sample), "--view", "plain"],
                                  cwd=work, env=env)
    assert b"PY-001" in cli
    unicode_summary = subprocess.check_output(
        [str(scripts / ("nexa-scriptguard" + suffix)), str(sample), "--inspect-source", "--unicode-summary"],
        cwd=work, env=env,
    )
    assert b"Unicode 16.0.0:" in unicode_summary and b"Latn:" in unicode_summary
    assert b"Syntax and rules: not evaluated" in unicode_summary and b'eval("1+1")' not in unicode_summary
    subprocess.run(
        [sys.executable, "-I", "-c",
         "from nexa_scriptguard.confusables import internal_skeleton; "
         "assert internal_skeleton('m') == internal_skeleton('rn')"],
        cwd=work, env=env, check=True,
    )
    capture = work / "browser.txt"
    probe = work / "probe.py"
    probe.write_text(f"#!{sys.executable}\nimport os,sys\nfrom pathlib import Path\n"
                     "Path(os.environ['NEXA_CAPTURE']).write_text(sys.argv[1], encoding='utf-8')\n",
                     encoding="utf-8")
    if os.name == "nt":
        env["BROWSER"] = f'"{Path(sys.executable).as_posix()}" "{probe.as_posix()}" %s'
        # Git Bash and other hosts can leave an inherited ignore-Ctrl+C bit.
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        if not kernel.SetConsoleCtrlHandler(None, False):
            raise ctypes.WinError(ctypes.get_last_error())
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        options = {"creationflags": subprocess.CREATE_NEW_CONSOLE, "startupinfo": startup}
    else:
        probe.chmod(0o700)
        env["BROWSER"] = str(probe)
        options = {}
    env["NEXA_CAPTURE"] = str(capture)
    with (work / "diagnostics").open("w+b") as logs:
        process = subprocess.Popen([str(scripts / ("RUN" + suffix)), "scriptguard"], cwd=work, env=env,
                                   stdin=subprocess.DEVNULL, stdout=logs, stderr=logs, **options)
        try:
            deadline = time.monotonic() + 60
            while (not capture.exists() or not capture.stat().st_size) and time.monotonic() < deadline:
                if process.poll() is not None:
                    break
                time.sleep(0.05)
            if not capture.exists() or not capture.stat().st_size:
                logs.seek(0)
                output = logs.read()
                raise AssertionError(f"Browser handoff missing: exit={process.poll()}, "
                                     f"boot={b'[OK] Proyecto localizado' in output}, "
                                     f"ready={b'[OK] Aplicaci' in output}, running={b'RUNNING' in output}, "
                                     f"startup_error={b'NEXA ScriptGuard:' in output}")
            url = urlsplit(capture.read_text(encoding="utf-8"))
            assert url.hostname == "127.0.0.1" and url.port and url.fragment
            for path in ("/", "/phase4.js", "/phase4.css", "/phase4-infinity-shield.svg"):
                assert request(url.port, "GET", path)[0] == 200
            origin = f"{url.scheme}://{url.netloc}"
            assert request(url.port, "POST", "/analyze", {"Origin": origin}, b"")[0] == 403
            headers = {"Origin": origin, "X-Nexa-Token": url.fragment}
            for name, source, rule in (
                ("sample.sh", b"chmod 777 ./artifact\n", "SG-003"), ("sample.py", sample.read_bytes(), "PY-001")
            ):
                status, result, content = request(url.port, "POST", "/analyze",
                                                   {**headers, "X-Nexa-Filename": name}, source)
                assert status == 200 and result
                assert any(f["rule_id"] == rule and f.get("impact_analysis")
                           for f in json.loads(content)["findings"])
                for kind in ("json", "html", "sarif"):
                    assert request(url.port, "GET", f"/export/{kind}", {**headers, "X-Nexa-Result": result})[0] == 200
            assert interrupt(process) == 0
            logs.seek(0)
            output = logs.read()
            assert b"Servidor detenido." in output and url.fragment.encode() not in output
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)


if __name__ == "__main__":
    print(platform.platform(), platform.machine(), sys.version, flush=True)
    subprocess.run([sys.executable, "-m", "pip", "list", "--format=freeze"], check=True)
    with tempfile.TemporaryDirectory(prefix="scriptguard-runtime-") as directory:
        test_runtime(Path(directory))
    print("Installed CLI, RUN, equivalent Bash/Python API, assets, export and Ctrl+C checks passed.")
