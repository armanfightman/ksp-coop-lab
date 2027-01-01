# Credits and source history

[armanfightman](https://github.com/armanfightman) maintains this independent research project. The 2026 credit covers the original lab work. The curated import, standalone analysis tools and regression packaging date to 2027. The MIT grant covers only material the respective contributors have the right to license.

KSP-Coop-Lab contributors developed the experiment coordination, measurement and regression work represented here. This source selection preserves the original project copyright line. The first public import is a curated snapshot. Private history contains machine-specific evidence and is excluded.

| Material | Origin and adaptation |
|---|---|
| Motion and identity checks | Research revision `09947eef4090c8e65a03191582debc4dbb0cad7b`, orbital profile and motion validator. Removed local imports, game fixtures and server startup. Added input guards. |
| Relative frames and summaries | Research integration `f4b4e8922dff9585a6fe34d13aebb21ca8dcf253` and its closed measurements. Selected numeric fields and shifted timestamps. Private revision IDs identify sources, not public Git objects. |
| Replay, capture comparison, charts, tests and SQLite example | Standalone adaptations for this source edition. The journal implements a subset of the room policy. |
| Coupling and control patches, component tests | Lab snapshot `01d224a0c2284d64cefcc6c077ce6af347ccb87c` against [LMP 0.29.2](https://github.com/LunaMultiplayer/LunaMultiplayer/tree/60a2ed5dbfdddc08536a98b999c781e3c12b0649). Patch headers removed, lock test names and fixture IDs replaced. Upstream code and context remain under the [LMP license](licenses/LunaMultiplayer.txt). |

Earlier work matters. Fierce-Cat supplied the upstream UTF-8 byte-count fix in [PR 656](https://github.com/LunaMultiplayer/LunaMultiplayer/pull/656). The lab reproduced it on stable, backported equivalent behavior and added tests. AdmiralRadish supplied the launch-site guards in [PR 627](https://github.com/LunaMultiplayer/LunaMultiplayer/pull/627). Neither backport is included here.

The rejected-coupling patch addresses both entry points and preserves cleanup for admitted failures. Compare Fierce-Cat's related [PR 660](https://github.com/LunaMultiplayer/LunaMultiplayer/pull/660). See also AdmiralRadish's docking recovery work in [PR 639](https://github.com/LunaMultiplayer/LunaMultiplayer/pull/639) and [PR 687](https://github.com/LunaMultiplayer/LunaMultiplayer/pull/687). No upstream role or endorsement is implied.
