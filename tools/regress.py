"""Replay both isolated LMP component regressions from a local Git object."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile

PIN = "60a2ed5dbfdddc08536a98b999c781e3c12b0649"
ROOT = Path(__file__).resolve().parents[1]
COUPLE = "LmpClient/Systems/VesselCoupleSys/VesselCouple.cs"
INPUTS = [COUPLE, "LICENSE", "global.json", "Server", "ServerTest", "LmpGlobal",
          "LmpCommon", "LmpUpdater", "Lidgren", "Lidgren.Core", "uhttpsharp",
          "External/Dependencies/System.Runtime.Serialization.dll"]


def run(repo, work, config):
    if work.is_relative_to(repo) or work.is_relative_to(ROOT):
        raise ValueError("Choose a new scratch directory outside both repositories")
    raw = subprocess.check_output(["git", "-C", repo, "archive", "--format=zip", PIN, "--", *INPUTS])
    work.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        archive.extractall(work)
    harness = work / "coupling"
    harness.mkdir()
    for name in ("Program.cs", "Stubs.cs", "CouplingRegression.csproj"):
        shutil.copyfile(ROOT / "coupling" / name, harness / name)
    # Keep the negative control test identical on both sides.
    server_patch = ROOT / "patches/0006.patch"
    test = "ServerTest/LockControlHandoffTest.cs"

    def apply(path, *filters):
        subprocess.run(["git", "apply", *filters, path], cwd=work, check=True)

    def invoke(label, *args, expected=0):
        log = work / (label + ".txt")
        with log.open("wb") as stream:
            result = subprocess.run(["dotnet", *args], cwd=work, stdout=stream,
                                    stderr=subprocess.STDOUT)
        if result.returncode != expected:
            raise RuntimeError(f"{label} exited {result.returncode}, see {log}")
        return log

    apply(server_patch, "--include=" + test)
    for project in ("ServerTest", "coupling"):
        restore = ["restore", project, "-m:1", *(["--configfile", config] if config else [])]
        invoke("restore-" + project, *restore)
    assets = json.loads((work / "ServerTest/obj/project.assets.json").read_bytes())
    packages = {key: meta["sha512"] for key, meta in assets["libraries"].items()
                if meta["type"] == "package"}
    if packages != json.loads((ROOT / "tools/nuget-sha512.json").read_bytes()):
        raise ValueError("Restored package identities differ from the reference environment")
    archives = json.loads((ROOT / "tools/archive-sha512.json").read_bytes())
    if packages.keys() != archives.keys():
        raise ValueError("Package set changed")
    for key in packages:
        relative = assets["libraries"][key]["path"]
        folder = next(Path(root) / relative for root in assets["packageFolders"]
                      if (Path(root) / relative).is_dir())
        package, = folder.glob("*.nupkg")
        digest = base64.b64encode(hashlib.sha512(package.read_bytes()).digest()).decode()
        if digest != archives[key]:
            raise ValueError(f"Different package archive for {key}")
    print(len(packages), "NuGet package entries match the reference")
    lock = "Server/System/LockSystem.cs"
    fingerprints = {
        "before": ("73c05c026658e4748fac46ec170d4bde45a54f8afbc12076709e177d29b4589c",
                   "f4d1a6ce893b05596e46e7e177da31bdde6ba20d128b378bf90ab4b1b10852f8"),
        "after": ("3c619cc3276c5e4aa6eed5e95bf56b8c2e178584e7e67a0cb92ecf13ebd8aa40",
                  "9a6f36d2be316bcbd7cfa088bc1c29ab9cea43681d74fda2f8e54a346c54f596"),
    }

    def fingerprint(path):
        return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()

    names = ("rejected-null-cache", "rejected-stale-cache", "rejected-active-weak",
             "missing-dominant", "missing-weak", "missing-part", "success-active-dominant",
             "success-active-weak", "success-no-active")
    failures = {"ImplicitControlReplacementBroadcastsReleaseToEveryClientBeforeAcquire",
                "ExplicitReleaseAndAcquireConvergeInEitherArrivalOrder (True)",
                "ForcedAcquirePreservesPolicyAndPublishesOnlyPreviousOwnControlRelease"}
    fixtures = {f: fingerprint(f) for f in harness.glob("*.cs")}
    fixtures[work / test] = "244cfedefe0ef8704a7d509228fe8fe229b7fc0ec8afff4856fbf8a37b50a5dd"
    for phase in ("before", "after"):
        if phase == "after":
            apply(server_patch, "--exclude=" + test)
            apply(ROOT / "patches/0003.patch")
        code = int(phase == "before")
        source = harness / "Production/VesselCouple.cs"
        source.parent.mkdir(exist_ok=True)
        shutil.copyfile(work / COUPLE, source)
        if (fingerprint(source), fingerprint(work / lock)) != fingerprints[phase]:
            raise ValueError("Production input differs from reference")
        if any(fingerprint(path) != value for path, value in fixtures.items()):
            raise ValueError("Test input changed")
        flags = ["-m:1", "-p:UseSharedCompilation=false", "--no-restore"]
        invoke("build-" + phase, "build", "coupling", "-c", "Release", *flags)
        report = invoke("coupling-" + phase, "coupling/bin/Release/net6.0/CouplingRegression.dll",
                        expected=code)
        cases = json.loads(report.read_bytes())
        print(phase, "coupling", cases["passed"], "passed,", cases["failed"], "failed")
        if cases["total"] != 18 or cases["failed"] != 12 * code:
            raise ValueError("Unexpected coupling result")
        expected = {(entry, name): "FAIL" if code and i < 6 else "PASS"
                    for entry in ("immediate", "queued") for i, name in enumerate(names)}
        measured = {(r["entrypoint"], r["name"]): r["status"] for r in cases["results"]}
        if len(cases["results"]) != 18 or measured != expected:
            raise ValueError("Unexpected coupling cases")
        invoke("server-" + phase, "test", "ServerTest", "-c", "Release", *flags,
               "--logger", f"trx;LogFileName={phase}.trx", "--results-directory", str(work),
               expected=code)
        trx = work / (phase + ".trx")
        if not trx.exists():
            raise RuntimeError(f"No test results, see server-{phase}.txt")
        root = ET.parse(trx)
        results = root.findall(".//{*}UnitTestResult")
        failed = [r for r in results if r.get("outcome") != "Passed"]
        print(phase, "server", len(results) - len(failed), "passed,", len(failed), "failed")
        if len(results) != 38 or len(failed) != 3 * code:
            raise ValueError("Unexpected server result, inspect TRX")
        suite = sorted(r.get("testName") for r in results)
        if code:
            original_suite = suite
        if suite != original_suite or {r.get("testName") for r in failed} != (failures if code else set()):
            raise ValueError("Server test selection or failures changed")
        if any(r.get("outcome") != "Failed" for r in failed):
            raise ValueError("Incomplete run")
        handoff = {r.get("id") for r in root.findall(".//{*}UnitTest")
                   if "LockControlHandoffTest" in r.find("{*}TestMethod").get("className")}
        if any(r.get("testId") not in handoff for r in failed):
            raise ValueError("Unrelated regression")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("--config", type=Path, help="Local NuGet configuration")
    opt = cli.parse_args()
    run(opt.repo.resolve(), opt.work.resolve(), opt.config.resolve() if opt.config else None)
