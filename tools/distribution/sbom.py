"""Create CycloneDX 1.5 inventories and validate against pinned schemas."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile
from urllib.parse import quote
from urllib.request import urlopen

from jsonschema import Draft7Validator
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from referencing import Registry, Resource

SCHEMA_REV = "c320fc0f0b46873864927d9d5684eea7ba439728"
SCHEMA_DIGESTS = {
    "bom-1.5.schema.json": "067f7824b08653839ea050ae9e09ca48375eadc2652b0e2a299476e7db90335b",
    "spdx.schema.json": "4f6e2b05c05d26a4f2dc5879fbc2fca94b0a28db46289d0c51345621b71cfbfc",
    "jsf-0.82.schema.json": "8bae002c25e723db7ee1f26afde680ae1a2b1a8f6b4b4b0fd65dc3becb090aae",
}
BASE = "http://cyclonedx.org/schema/"
ROOT_SCHEMA = "bom-1.5.schema.json"


def capture(*command):
    return json.loads(subprocess.check_output(command, encoding="utf-8",
                                              env={**os.environ, "PYTHONIOENCODING": "utf-8"}))


def component(name, release, ecosystem, kind="library", license_id=None):
    purl = f"pkg:{ecosystem}/{quote(name, safe='')}@{quote(release, safe='')}"
    result = {"type": kind, "name": name, "version": release, "bom-ref": purl, "purl": purl}
    if license_id:
        result["licenses"] = [{"license": {"id": license_id}}]
    return result


def document(root, components, edges):
    return {
        "$schema": BASE + ROOT_SCHEMA, "bomFormat": "CycloneDX", "specVersion": "1.5",
        "version": 1, "metadata": {"component": root},
        "components": sorted(components, key=lambda item: item["bom-ref"]),
        "dependencies": [{"ref": source, "dependsOn": sorted(targets)}
                         for source, targets in sorted(edges.items())],
    }


def python_bom(python, output):
    inspection = capture(str(python), "-m", "pip", "inspect", "--local")
    installed = {canonicalize_name(item["metadata"]["name"]): item["metadata"]
                 for item in inspection["installed"]}
    root = "nexa-scriptguard"
    components, edges = {}, {}
    licenses = {"nexa-scriptguard": "MIT", "rich": "MIT", "tree-sitter": "MIT",
                "tree-sitter-bash": "MIT", "markdown-it-py": "MIT", "mdurl": "MIT",
                "pygments": "BSD-2-Clause"}
    pending = [root]
    while pending:
        name = pending.pop()
        if name in components:
            continue
        item = installed[name]
        components[name] = component(name, item["version"], "pypi",
                                     "application" if name == root else "library", licenses.get(name))
        requirements = (Requirement(value) for value in item.get("requires_dist", []))
        edges[name] = {canonicalize_name(req.name) for req in requirements
                       if req.marker is None or req.marker.evaluate({**inspection["environment"], "extra": ""})}
        pending.extend(edges[name])
    installed_components = [item for name, item in components.items() if name != root]
    references = {components[name]["bom-ref"]: [components[dep]["bom-ref"] for dep in deps]
                  for name, deps in edges.items()}
    wheel, = output.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        resource_paths = sorted(path for path in archive.namelist()
                                if path.startswith("nexa_scriptguard/unicode_resources/16.0.0/")
                                and path.endswith(".txt"))
        if len(resource_paths) != 8:
            raise ValueError("Missing or unexpected Unicode distribution resources")
        for path in resource_paths:
            installed_components.append({
                "type": "file", "name": Path(path).name, "version": "16.0.0",
                "bom-ref": path, "licenses": [{"license": {"name": "Unicode License V3"}}],
                "hashes": [{"alg": "SHA-256", "content": hashlib.sha256(archive.read(path)).hexdigest()}],
            })
        references[components[root]["bom-ref"]].extend(resource_paths)
    return document(components[root], installed_components, references)


def frontend_bom(build_inventory, licenses):
    distributed = {(name, release) for name, release in
                   re.findall(r"^## (\S+) - (\S+) \(", licenses, re.MULTILINE)}
    if not distributed:
        raise ValueError("Vite did not report any bundled library versions.")
    distributed.add(("@nextgenai/ui", json.loads(Path("packages/nextgenai-ui/package.json").read_text())["version"]))
    components = [item for item in build_inventory["components"]
                  if tuple(item["bom-ref"].rsplit("@", 1)) in distributed]
    if len(components) != len(distributed):
        raise ValueError("Vite bundle inventory does not match the lockfile.")
    frontend = json.loads(Path("frontend/package.json").read_text())
    root = component(frontend["name"], frontend["version"], "npm", "application")
    included = {item["bom-ref"] for item in components}
    edges = {item["ref"]: included.intersection(item.get("dependsOn", []))
             for item in build_inventory["dependencies"] if item["ref"] in included}
    edges[root["bom-ref"]] = [item["bom-ref"] for item in components
                             if item["bom-ref"].rsplit("@", 1)[0] in frontend["dependencies"]]
    return document(root, components, edges)


def rust_bom():
    metadata = capture("cargo", "metadata", "--locked", "--offline", "--format-version", "1",
                       "--manifest-path", "rust/nexa-scriptguard-helper/Cargo.toml")
    root_id = metadata["resolve"]["root"]
    components = {item["id"]: component(item["name"], item["version"], "cargo",
                                       "application" if item["id"] == root_id else "library", item["license"])
                  for item in metadata["packages"]}
    edges = {components[node["id"]]["bom-ref"]: [components[dep]["bom-ref"] for dep in node["dependencies"]]
             for node in metadata["resolve"]["nodes"]}
    return document(components[root_id], [item for key, item in components.items() if key != root_id], edges)


def verified_schema(name, content):
    if hashlib.sha256(content).hexdigest() != SCHEMA_DIGESTS[name]:
        raise ValueError(f"CycloneDX schema digest mismatch: {name}")
    return json.loads(content)


def validator():
    schemas = {}
    for name in SCHEMA_DIGESTS:
        url = f"https://raw.githubusercontent.com/CycloneDX/specification/{SCHEMA_REV}/schema/{name}"
        with urlopen(url, timeout=30) as response:
            schemas[name] = verified_schema(name, response.read(2 * 1024 * 1024 + 1))
    registry = Registry().with_resources(
        (scheme + "://cyclonedx.org/schema/" + name, Resource.from_contents(schema))
        for name, schema in schemas.items() for scheme in ("http", "https")
    )
    return Draft7Validator(schemas[ROOT_SCHEMA], registry=registry)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--python", type=Path, required=True, help="Interpreter with the installed wheel")
    args = parser.parse_args()
    npm = "npm.cmd" if os.name == "nt" else "npm"
    inventory = capture(npm, "sbom", "--package-lock-only", "--sbom-format", "cyclonedx")
    distribution = Path("nexa_scriptguard/gui_assets/modern/THIRD_PARTY_LICENSES.md").read_text(encoding="utf-8")
    validate = validator()
    for name, bom in {
        "python-runtime": python_bom(args.python, args.output),
        "frontend-distributed": frontend_bom(inventory, distribution),
        "npm-development-build": inventory, "rust-helper": rust_bom(),
    }.items():
        validate.validate(bom)
        args.output.joinpath(f"{name}.cdx.json").write_text(json.dumps(bom, indent=2) + "\n", encoding="utf-8")
        print(f"{name}: {len(bom.get('components', []))} dependencies, CycloneDX 1.5 validated")
