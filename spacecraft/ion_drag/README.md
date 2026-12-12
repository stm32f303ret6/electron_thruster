# Ion drag of a positive can (2D)

Exploratory, not a registered stage. The positive craft deflects ions that would have missed it, and that slows it
down. `ion_drag_rz.py` measures this in 2D (RZ, no wings, no magnetic field) for the Ø20 × 120 mm can.

**Result:** 7.4 ± 0.4 nN of drag at 40 V (last half crossing), an area of 34 cm². Tracing ions through the potential
map of a run *without* flow gives 105 cm², so that shortcut overestimates the drag about three times.

- **The flights use 0.36× the shortcut** (38 cm²), about 12 % more than these runs give: on the safe side.
- **In 3D the drag is larger:** the winged can at 14 V
  ([`../collection/wings_flow_field/`](../collection/wings_flow_field/README.md)) measured 1.9× what the flights assumed.

| Run in `reference_results/` | What it is |
|---|---|
| `d20_0V_m400`, `d20_40V_m400` | the can at 0 and 40 V, ions of 400 electron masses |
| `d20_40V_m1836` | the same at 40 V with heavier ions: the current changes by 0.2 % |
| `iss_s1_40V_flow`, `iss_s2_40V_flow`, `iss_s1_40V_noflow_m25` | the ISS probe as a sphere, used by [`../collection/iss_probe/`](../collection/iss_probe/README.md) |

- `trace.py` is the shortcut that traces ions through a saved potential map. It needs the maps, which are too large
  for git: they are in `outputs/` and in the outputs of the Ø20 collection curve, on the machine that ran them.
- The flights that use this drag are in [`../flights/ION_DRAG_FLIGHTS.md`](../flights/ION_DRAG_FLIGHTS.md).
