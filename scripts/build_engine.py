#!/usr/bin/env python3
"""Build the engine with PyInstaller (one-folder) and write the Tauri bundle config.

Outputs, under ``app/src-tauri/binaries/``:
- ``engine/`` — the PyInstaller folder (``tonalia-engine[.exe]`` + ``_internal/``),
  bundled as the ``engine/`` resource and launched by ``engine.rs``;
- ``tauri.bundle.conf.json`` — merged into ``tauri build --config`` with the
  ``externalBin`` sidecars (ffmpeg, rubberband) and resources for this target;
- ``licenses/`` — third-party attributions (``third_party.py``), bundled as ``licenses/``.

Run ``fetch_binaries.py`` first. Usage: python scripts/build_engine.py [--target TRIPLE]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_binaries import DEFAULT_OUT, host_triple, output_name
from third_party import generate as generate_third_party

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engine"
LOCK = Path(__file__).resolve().parent / "binaries.lock.json"
ENTITLEMENTS = ROOT / "app" / "src-tauri" / "Entitlements.plist"


def bundle_config(
    triple: str,
    bins: Path,
    macos_minimum: str | None = None,
    signing_identity: str | None = None,
) -> dict[str, object]:
    entries = json.loads(LOCK.read_text(encoding="utf-8"))[triple]
    missing = [
        output_name(e, triple) for e in entries if not (bins / output_name(e, triple)).exists()
    ]
    if missing:
        raise SystemExit(f"missing binaries {missing}: run scripts/fetch-binaries first")
    external = [f"binaries/{e['name']}" for e in entries if e.get("sidecar")]
    resources = {"binaries/engine/": "engine/", "binaries/licenses/": "licenses/"}
    for e in entries:
        if not e.get("sidecar"):
            resources[f"binaries/{e['name']}"] = str(e["name"])
    bundle: dict[str, object] = {
        "externalBin": external,
        "resources": resources,
        **release_options(),
    }
    macos: dict[str, object] = {}
    if macos_minimum:
        macos["minimumSystemVersion"] = macos_minimum
    if signing_identity:
        # Developer ID (docs/signing.md): Tauri signs the app the same way as the engine.
        macos.update(
            signingIdentity=signing_identity,
            hardenedRuntime=True,
            entitlements=ENTITLEMENTS.name,
        )
    if macos:
        bundle["macOS"] = macos
    return {"bundle": bundle}


# ---- macOS (SPEC 10.3): signature of every binary and the real minimum version ----

MACHO_MAGICS = {
    bytes.fromhex(m)
    for m in ("feedface", "feedfacf", "cefaedfe", "cffaedfe", "cafebabe", "bebafeca")
}


def is_macho(path: Path) -> bool:
    if path.is_symlink() or not path.is_file():
        return False
    with path.open("rb") as f:
        return f.read(4) in MACHO_MAGICS


def macho_files(root: Path) -> list[Path]:
    """Mach-O executables and libraries under ``root`` (symlinks skipped)."""
    return [path for path in sorted(root.rglob("*")) if is_macho(path)]


def parse_minos(otool_output: str) -> tuple[int, ...] | None:
    """The minimum macOS in ``otool -l`` output (LC_BUILD_VERSION or LC_VERSION_MIN_MACOSX)."""
    match = re.search(r"^\s*(?:minos|version)\s+(\d+(?:\.\d+)*)\s*$", otool_output, re.M)
    return tuple(int(x) for x in match.group(1).split(".")) if match else None


def format_version(version: tuple[int, ...]) -> str:
    return ".".join(str(x) for x in (*version, 0)[: max(2, len(version))])


def macos_minimum(files: list[Path]) -> str | None:
    """The highest minimum macOS among ``files``: the app cannot run below it."""
    versions = []
    for path in files:
        out = subprocess.run(["otool", "-l", str(path)], capture_output=True, text=True)
        version = parse_minos(out.stdout)
        if version:
            versions.append(version)
    return format_version(max(versions)) if versions else None


def macho_files_of_sidecars(bins: Path, triple: str) -> list[Path]:
    entries = json.loads(LOCK.read_text(encoding="utf-8"))[triple]
    return [p for e in entries if is_macho(p := bins / output_name(e, triple))]


def signing_identity() -> str | None:
    """The Developer ID to sign with (release workflow), or None for an ad-hoc signature."""
    return os.environ.get("APPLE_SIGNING_IDENTITY", "").strip() or None


def sign_command(path: Path, identity: str | None) -> list[str]:
    if identity is None:
        # Ad-hoc (no Apple certificate): Apple Silicon refuses unsigned code.
        return ["codesign", "--force", "--sign", "-", "--timestamp=none", str(path)]
    # Notarization needs the hardened runtime and a secure timestamp on every binary.
    return [
        "codesign", "--force", "--sign", identity, "--timestamp", "--options", "runtime",
        "--entitlements", str(ENTITLEMENTS), str(path),
    ]  # fmt: skip


def sign(files: list[Path], identity: str | None) -> None:
    for path in files:
        subprocess.run(sign_command(path, identity), check=True, capture_output=True)


def adhoc_sign(files: list[Path]) -> None:
    sign(files, None)


def check_notarizable(engine_dir: Path) -> None:
    """A framework Python (python.org installer) lands in the engine as Python.framework, whose
    binary cannot be signed file by file: Apple rejects it as an invalid signature."""
    frameworks = sorted(p.name for p in engine_dir.rglob("*.framework") if p.is_dir())
    if frameworks:
        raise SystemExit(
            f"cannot sign {frameworks} for notarization: build with uv's own Python "
            "(UV_PYTHON_PREFERENCE=only-managed)"
        )


def release_options() -> dict[str, object]:
    """Signed updater bundles (SPEC 10.2) only in the release workflow, which sets the flag
    (and gives the signing key to the ``tauri build`` step alone)."""
    return {"createUpdaterArtifacts": True} if os.environ.get("TONALIA_UPDATER_ARTIFACTS") else {}


# ---- Windows: version resource of the engine executable ----
# SignPath (docs/signing.md) signs only files whose product name and version match the
# release, so tonalia-engine.exe carries them like the app's own tonalia.exe does.


def app_version() -> str:
    conf = ROOT / "app" / "src-tauri" / "tauri.conf.json"
    return str(json.loads(conf.read_text(encoding="utf-8"))["version"])


def windows_version_info(version: str) -> str:
    """PyInstaller ``--version-file`` contents for tonalia-engine.exe."""
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        raise ValueError(f"expected a MAJOR.MINOR.PATCH version, got {version!r}")
    numbers = (*(int(g) for g in match.groups()), 0)
    strings = {
        "CompanyName": "Tonalia",
        "FileDescription": "Tonalia analysis engine",
        "FileVersion": version,
        "InternalName": "tonalia-engine",
        "LegalCopyright": "AGPL-3.0-or-later",
        "OriginalFilename": "tonalia-engine.exe",
        "ProductName": "Tonalia",
        "ProductVersion": version,
    }
    table = ",\n          ".join(f"StringStruct({k!r}, {v!r})" for k, v in strings.items())
    return f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=0x3f, flags=0x0,
                    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
          {table}])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def build(triple: str, out: Path) -> Path:
    work = ROOT / ".cache" / "pyinstaller"
    dist = work / "dist"
    work.mkdir(parents=True, exist_ok=True)
    version_args: list[str] = []
    if "windows" in triple:
        version_file = work / "version_info.txt"
        version_file.write_text(windows_version_info(app_version()), encoding="utf-8")
        version_args = ["--version-file", str(version_file)]
    cmd = [
        "uv", "run", "--project", str(ENGINE), "--group", "build",
        "pyinstaller", "--noconfirm", "--clean", "--onedir",
        "--name", "tonalia-engine",
        "--distpath", str(dist), "--workpath", str(work / "build"), "--specpath", str(work),
        "--paths", str(ENGINE),
        "--collect-data", "tonalia_engine",  # analysis config (key_weights.json, ...)
        *version_args,
        str(ENGINE / "packaging" / "entry.py"),
    ]  # fmt: skip
    subprocess.run(cmd, check=True)
    target = out / "engine"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(dist / "tonalia-engine", target, symlinks=True)
    return target


def smoke_test(engine_dir: Path, triple: str) -> None:
    exe = engine_dir / ("tonalia-engine.exe" if "windows" in triple else "tonalia-engine")
    req = '{"jsonrpc":"2.0","id":1,"method":"engine.ping"}\n'
    # Use a throwaway data dir so the smoke test never creates a database in the user's
    # real application data folder.
    with tempfile.TemporaryDirectory() as data:
        env = {**os.environ, "TONALIA_DATA_DIR": data}
        proc = subprocess.run(
            [str(exe)], input=req, capture_output=True, text=True, timeout=60, env=env
        )
    lines = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    if not any(m.get("result") == {"pong": True} for m in lines):
        raise SystemExit(f"engine smoke test failed:\n{proc.stdout}\n{proc.stderr}")
    print(f"  smoke test OK ({exe.name} answered engine.ping)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", default=None)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    triple = args.target or host_triple()
    bundle_config(triple, args.out)  # fail early when the sidecars are missing
    # Attributions for Settings → About; also fails early on a license that needs review.
    notices = generate_third_party(triple, args.out)
    engine_dir = build(triple, args.out)
    minimum = identity = None
    if "apple-darwin" in triple:
        identity = signing_identity()
        if identity:
            check_notarizable(engine_dir)
        binaries = macho_files(engine_dir) + macho_files_of_sidecars(args.out, triple)
        sign(binaries, identity)
        minimum = macos_minimum(binaries)
        print(f"  signed {len(binaries)} binaries ({identity or 'ad-hoc'})")
    smoke_test(engine_dir, triple)
    config = bundle_config(triple, args.out, macos_minimum=minimum, signing_identity=identity)
    conf_path = args.out / "tauri.bundle.conf.json"
    conf_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print(f"Engine built for {triple}: {engine_dir}\nBundle config: {conf_path}")
    print(f"Third-party notices: {notices}")
    if minimum:
        print(f"macOS minimum (from the bundled binaries): {minimum}")


if __name__ == "__main__":
    main()
