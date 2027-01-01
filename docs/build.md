# Build and compatibility

| Component | Dependencies | Local evidence |
|---|---|---|
| Offline analysis and SQLite model | CPython 3.12 or 3.13 with sqlite3 | Tested on Windows with 3.12.14 and embedded 3.13.9 |
| Optional coupling regression | Git, .NET SDK 6.0.403, pinned LMP source | Both entry points tested with explicit dependency doubles |
| Optional server regression | Same SDK, stable server and test NuGet dependencies | Real queue, lock store and serialization, no game process |
| Upstream development tree | .NET 10 for current server projects at `8d5eab9` | ServerTest exercised separately on SDK 10.0.405. No full client build |
| Game integration | Privately held KSP 1.12.5.03190 and client references | Historical Windows experiments only. KSP 2 and mod packs unsupported |

### Offline checkout

Start at the checkout root. An isolated Windows embedded interpreter can omit the working directory from its module path. Use `python -B run.py` and `python -B run.py --test` there. These entry points add only the checkout root for this invocation. With a normal installation, the module commands also work. Run `python -B -m unittest discover -s tests -v` and `python -B -m flightlab`. There is no package installation step. To byte-compile the modules locally, use `python -m compileall -q flightlab tests tools`. CI only covers this game-independent Python path.

### Optional LMP regression replay

Use a trusted local Git checkout of [Luna Multiplayer](https://github.com/LunaMultiplayer/LunaMultiplayer) containing commit `60a2ed5dbfdddc08536a98b999c781e3c12b0649`. The public release tag is `0.29.2`. A source ZIP cannot supply the Git object. Use an isolated environment with Git and SDK 6.0.403 on PATH. [.NET 6 is out of support](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core). Use it for historical tests only. Review upstream build inputs first. NuGet restore may require network access unless you specify a complete local feed.

From the lab repository with the upstream checkout as a sibling, choose a **new** sibling output directory.

```sh
python tools/regress.py ../LunaMultiplayer ../replay-output
```

For an offline feed, append `--config ../NuGet.Config` with package sources restricted to that feed. A repeat needs a new destination name. The runner extracts only selected paths from the pinned object. It hashes selected production files and the test inputs, checks the expected failing cases by name, and compares all 105 server test package identities and NuGet-reported SHA-512 entries with the [reference manifest](../tools/nuget-sha512.json) after restore. It also computes SHA-512 over the actual .nupkg files and compares the [archive fingerprints](../tools/archive-sha512.json). These are separate from NuGet content hashes. Repackaged or re-signed archives may differ. A mismatch stops the replay before compilation. Use a trusted feed. The comparison does not authenticate a feed or audit package contents.

The runner never writes to the upstream checkout or loads game assemblies. LMP's updater project copies its vendored serialization library during the server build. Keep all scratch files private.

| Test | Before | After |
|---|---:|---:|
| Coupling component | 6 passed, 12 failed | 18 passed |
| Server including new handoff tests | 35 passed, 3 failed | 38 passed |

The two fixes touch independent projects. The runner installs the new tests first, checks the negative controls, then applies the production hunks. Inspect `coupling-before.txt`, `coupling-after.txt`, `before.trx` and `after.trx` privately. If restore fails, check the selected SDK and the feed. NU1701 warnings about framework fallback occur with legacy packages. A failed build or missing test report does not count as a reproduced defect.

### Game-dependent boundary

No Unity or KSP file is required by the released checks. To build the upstream client separately, consult the [LMP build guide](https://github.com/LunaMultiplayer/LunaMultiplayer/wiki/How-to-build-LMP) for its development branch. The stable [client project](https://github.com/LunaMultiplayer/LunaMultiplayer/blob/60a2ed5dbfdddc08536a98b999c781e3c12b0649/LmpClient/LmpClient.csproj) targets .NET Framework 4.7.2. In your own private scratch checkout, resolve only the references named under `External/KSPLibraries` from your licensed installation's `KSP_x64_Data/Managed`, as permitted by the applicable terms. Inspect the project's package references and disable deployment events before building Release. Never commit or upload those libraries. Each participant needs their own lawful game copy. There is no public live client or server bundle in this project.
