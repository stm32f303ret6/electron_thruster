# Capstone: the last two RZ steps

| folder | stage id | what it is |
|---|---|---|
| [`1_two_node_laplace`](1_two_node_laplace/README.md) | `capstone.two_node_laplace` | the chipsat's two voltages in vacuum, against an independent solver (seconds) |
| [`2_emission`](2_emission/README.md) | `capstone.emission` | the chipsat with its beam in plasma, against the thrust equation: 15.73 nN at 200 V, ratio to the equation 0.994 |

Both use the same body: a closed can, Ø10 × 30.5 mm, with a 1.5 mm gap between cathode and lid. `can_drawing.py` draws
it for both READMEs, the slides and the paper.

In `2_emission` the body is held at the voltage where it collects the beam's current. That voltage comes from
[`../../collection_model/`](../../collection_model/README.md). The separate
[transverse-field study](../../magnetized_3d/README.md) lets the earlier squat body charge freely
and prescribes its beam at the lid.

The earlier capstone, `capstone.floating_body` (squat can, 4.7 mm gap, free to charge, 13.65 nN at 200 V), is at the git
tag `old-gun-4.7mm`.
