# Passive collector geometries for the winged can

## Does a perforated or slotted skin increase the current on a fixed-size wing?

### Takeaway

An intact conductive back is the reference to beat on the existing wing. Free-standing perforated samples improved current per unit metal area. The equal-width solid tape still collected more absolute current in the reported direct comparison. [Fuhrhop, Choinière and Gilchrist, AIAA 2009-6659, especially Table 4 and Fig. 6](https://citeseerx.ist.psu.edu/document?doi=7d489fac37c02cd1902307794a9a176511976edb&repid=rep1&type=pdf)

### Cited findings

- A 2009 chamber study used ~8 km/s unmagnetized flow, 2.89 mm-wide coupons, and 50% porous perforated samples. At the three sampled chamber locations the best perforated geometry exceeded solid tape by 10.8%, 19.4% and 11.7% in electron current per unit metal surface area with the tape parallel to flow. The slotted sample slightly outperformed the best perforated sample in this orientation, with two of the three differences within experimental noise. With the tape transverse to flow, the best perforated sample exceeded the slotted one by 7.0%, 14.1% and 7.7% per metal area. Orientation and normalization change the answer. [Original paper, Table 4, sections V–VI](https://citeseerx.ist.psu.edu/document?doi=7d489fac37c02cd1902307794a9a176511976edb&repid=rep1&type=pdf)
- An earlier peer-reviewed chamber study found lower current density per metal area for wider solid tapes and different behavior with slotted conductor spacing. Its solid tapes spanned 4.9–41.9 electron Debye lengths and its line spacings 1.4–13.2. The patch-to-patch differences matter when placing multiple collectors within a shared sheath. [Choinière et al., IEEE Transactions on Plasma Science, 2005](https://scholars.duke.edu/publication/1585160)
- T-REx provides suborbital deployment heritage for a conducting ribbon and reported a current signal. The team deployed 132.6 m and could not run its planned bias sweep because its battery had discharged. This hardware and the brief experiment do not establish a centimeter-scale I–V curve. [Fujii et al., original flight report, sections 3.1–3.2](https://www.jstage.jst.go.jp/article/jsts/26/1/26_1_14/_pdf)

### Inferences

- If metal mass or neutral drag limits a new free-standing appendage, try a sparse, longitudinally slotted extension on existing wing edges. If footprint is fixed and metal can be deposited without changing the wing outline, favour continuous metal as the control. An uncovered dielectric between printed stripes does not admit through-flow, unlike a free-standing perforation. A printed pattern and a through-slot need separate experimental arms. [Fuhrhop et al.](https://citeseerx.ist.psu.edu/document?doi=7d489fac37c02cd1902307794a9a176511976edb&repid=rep1&type=pdf)

### Gaps

- No measured gain from perforation versus a solid collector on this specific wing at +7 V is established. The chamber comparison involved free-standing guarded samples in a Hall source plume. [Fuhrhop et al.](https://citeseerx.ist.psu.edu/document?doi=7d489fac37c02cd1902307794a9a176511976edb&repid=rep1&type=pdf)

## Can isolated round fingers or separated wingtip collectors help?

### Takeaway

There is flight hardware precedent for short collecting cylinders at solar-panel tips. Two or four blunt, body-bonded fingers that project into free plasma are a credible next geometry beside a full backsheet. In simulation, compare current collected by the whole vehicle at a common potential. [PICASSO instrument paper](https://gi.copernicus.org/articles/12/1/2023/)

### Cited findings

- PICASSO flew near 540 km with four gold-coated Ti cylinders at the corners of its deployable solar panels. Each was 2 mm in diameter and 40 mm long on a 40 mm boom. In one grounded preflight chamber test at 650 K and 4.2 × 10¹⁰ electrons/m³, the measured current–bias exponent was 0.69. The infinite-cylinder value is 0.5. The flight data shown validate the instrument's sweep, while that exponent came from the chamber. Probes were used as individually biased diagnostics. [Ranvier and Lebreton, 2023, Figs. 3–4 and 9](https://gi.copernicus.org/articles/12/1/2023/)
- Finite-length kinetic simulations predict enhanced collection close to the exposed ends of a positive thin cylinder. For sufficiently long probes there are two current-density maxima, approximately one electron Debye length inward from either end. Giving many protrusions a common close base or enclosing them in a common sheath changes the potential distribution. [Marholm and Marchand, 2020](https://journals.aps.org/prresearch/abstract/10.1103/PhysRevResearch.2.023016) [Full paper, conclusion](https://pdfs.semanticscholar.org/e109/93ca7e2c85d828c312a7ad0531beca68d5ab.pdf)
- If a spherical alternative is desired, a published multi-meter grid-sphere proposal modeled a nominal 10 m radius at 100–1,000 V. That model includes interior ion production and an upper-bound treatment. It provides no direct current estimate for a few-millimeter airless wire cage at +7 V. [Khazanov et al., 2006, sections 3–4](https://science.gsfc.nasa.gov/673/staff/bios/cs/KhazanovGV/2005JA011100.pdf)

### Inferences

- A useful first cut for spheres is the isolated collisionless Maxwellian orbital-motion-limited reference, (I_e=4πr²j_{th}(1+eφ/kT_e)). For the repository anchor, (n_e=1.627 ×10^{12}) m⁻³, (T_e=1318.8) K and (j_{th}=0.01470) A/m². At +7 V one 1 mm-radius sphere gives 11.6 µA. Four give only 46 µA in the independent-sphere calculation. Four 2 mm-radius spheres yield 185 µA, but each radius is about one Debye length and independent, small-body collection is a poor design assumption. The repository’s isolated sphere of radius 0.75 mm measured 0.809 of OML at +10 V. The figures screen the order of magnitude and do not predict an array’s net return. [Spherical collection equation](https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/sheath-formation-time-for-spherical-langmuir-probes/425D888750971868C85F647AB9B9B44A) [Anchor plasma](../../concept/pic_sims/collection_model/can_10x90_curve/config.yaml) [Sphere PIC](../../concept/pic_sims/ladder/current_collection/3_biased_10v/README.md)
- Screen wire length before adding tiny needles merely to increase the count of ends. In the same anchor, using the long-thin-cylinder, high-bias estimate (I_e ≈ πdL j_{th}(2/√π)√{eφ/kT_e}), a free 2 × 40 mm cylinder corresponds to ~33 µA at +7 V, and a 2 × 90 mm rail to ~74 µA. Diameter precedes length in both cases. Four long rails would thus be in the ~0.3 mA range *if* the isolated-cylinder estimate applied. Nearby wings can change net current, and the specific finite/flowing geometry could raise or lower the estimate. Four rails at one potential represent a new design proposal. If tested, place them parallel to flight, exposed on both sides where possible, and compare whole-system current, added drag and the full backsheet control. [Current law and regime](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2020EA001344) [PICASSO test and its finite-length caveat](https://gi.copernicus.org/articles/12/1/2023/) [Anchor plasma](../../concept/pic_sims/collection_model/can_10x90_curve/config.yaml)

### Gaps

- No flight or chamber evidence found for a severalfold gain in whole-body DC ambient return from putting many sharp tips on an equipotential ChipSat. The near-end effect is an absorbed-current distribution along an exposed body and can extend onto the side. It is not a data-backed gain from microscopic roughness or sharpness alone. [Finite-length study](https://journals.aps.org/prresearch/abstract/10.1103/PhysRevResearch.2.023016)

## Which mechanisms can reverse a geometry ranking?

### Takeaway

The mutual sheath, support bias, approach flow, density, ion species and normalization influence transfer. A spacecraft model or plasma-chamber comparison should include all conductors at their real potentials. [Ranvier and Lebreton](https://gi.copernicus.org/articles/12/1/2023/) [Aggarwal et al., 2026](https://researchportalplus.anu.edu.au/en/publications/investigating-the-impact-of-different-ion-species-and-materials-o/)

### Cited findings

- A two-dimensional two-needle PIC study varied center spacing and the individual biases. Probe currents differed by more than 60% from a single-probe calculation in some close configurations. Both sign and size of a change depend on the bias combination. This does not specify a universal distance at which wires become independent. [Kjølerbakken et al., AIP Advances, 2021, Tables III–IV](https://doi.org/10.1063/5.0058540)
- January 2026 chamber work on Al, W and Aracon cylinders varied ion species across ionized H, O and air. Its plasma density ranged from 10¹⁴ to 10¹⁵ m⁻³ with temperatures of 2.5–4.3 eV. The ideal OML model overpredicted current in the cases the authors analyzed. It is a useful recent counterweight to extrapolating OML or quoting a universal material gain for a cooler, much thinner F-region plasma. [Aggarwal et al., ANU record and abstract](https://researchportalplus.anu.edu.au/en/publications/investigating-the-impact-of-different-ion-species-and-materials-o/)

### Inferences

- Suggested discriminating simulation is a bare-back or insulated-wing control, full solid back, then two or four round fingers spaced at outer edges. Hold total metal and projected drag fixed in a second comparison if comparing geometry efficiency. Compare port/starboard, front/aft current distribution and total return. Identify any gun electrons intercepted separately from newly captured ambient electrons. Start with fixed bias near +7 V, then float the winning system at fixed escaping beam current before claiming a reduced body potential. Repeat in depleted night plasma where a fixed spacing represents fewer Debye lengths. [PICASSO installation and wake rationale](https://gi.copernicus.org/articles/12/1/2023/) [Spacing sensitivity](https://doi.org/10.1063/5.0058540)

### Gaps

- An absolute 3D I–V curve of the proposed wing-plus-fingers in ram flow and transverse geomagnetic field remains to be measured for this spacecraft.
