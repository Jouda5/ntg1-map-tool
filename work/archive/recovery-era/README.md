# Retired recovery-era parsers

Archived September 17, 2026 during the [approach review](../../../docs/APPROACH-REVIEW.md). All four source files are byte-unchanged snapshots.

- `geometry_probe.py` opens the former root `ntg1.iso` at import time, uses hard-coded FLDB locations, infers extended coordinates by wrapping within bounds, and searches record words for reciprocal-looking descriptors.
- `topology_probe.py` builds on those old assumptions.
- `capture_counterexamples.py` records the historical link-framing failures using that parser and its original directory layout.
- `payload_probe.py` depends on the same parser and former root `ntg1.map`.

These are historical evidence, not supported entry points. Explicit signed extended coordinates, metadata lengths and payload framing in `explorer/Sources/Geometry.swift` supersede this parsing approach. Use the current Swift reader with strict verified-source admission for new fixtures.

Their original path/layout assumptions are deliberately preserved, including the old relative report paths; moving them here does not make them runnable against today's data layout. Reproducing that historical workflow requires its matching earlier checkout and recovery inputs. No current work script imports these four modules.
