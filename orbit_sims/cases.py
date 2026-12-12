"""Where the orbit cases live: ROOT/<geometry>/<case>/inputs/config.yaml.

Case names are `<geometry>/<case>` whatever the root, so a geometry folder must not
appear under two roots.
"""

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOTS = (
    REPO / "orbit_sims" / "validation_cases",   # bare can
    REPO / "spacecraft" / "orbit_cases",        # winged cans
)


def geometries():
    """Sorted geometry folder names under every root."""
    return sorted(p.name for root in ROOTS if root.is_dir() for p in root.iterdir() if p.is_dir())


def geometry_dir(geometry):
    found = [root / geometry for root in ROOTS if (root / geometry).is_dir()]
    if len(found) != 1:
        raise SystemExit(f"geometry {geometry!r}: {len(found)} folders under "
                         + ", ".join(str(r) for r in ROOTS))
    return found[0]


def available_cases(geometry=None):
    """Sorted `<geometry>/<case>` names, of one geometry or of all."""
    return sorted(f"{g}/{p.name}" for g in geometries() if geometry in (None, g)
                  for p in geometry_dir(g).iterdir() if (p / "inputs" / "config.yaml").is_file())


def resolve_case(name):
    """Folder of the case `<geometry>/<case>`."""
    names = available_cases()
    if name not in names:
        listing = "\n".join(f"  {c}" for c in names) or "  (none found)"
        raise SystemExit(f"unknown case {name!r}. Available cases:\n{listing}")
    geometry, case = name.split("/")
    return geometry_dir(geometry) / case
