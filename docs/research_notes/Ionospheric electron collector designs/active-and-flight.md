# Active and flight-tested collectors

## Which flight measurements transfer to a small electron-emitting vehicle?

### Takeaway

JAXA’s KITE is the closest flight analogue I found for an electron emitter whose circuit closed through exposed surfaces on the same vehicle. PASP Plus supplies the complementary direct measurement of positive-biased solar-array current. Neither flight gives an incremental current or a floating voltage for the proposed ChipSat collector. [Ohkawa et al., 2018](https://www.jstage.jst.go.jp/article/tastj/16/1/16_63/_pdf) · [Guidice et al., PASP Plus](https://ntrs.nasa.gov/citations/19970018584)

### Cited Findings

- In January 2017, KITE operated eight cathodes on HTV-6 for 50 cumulative hours after its tether failed to deploy. The team measured emitter and gate currents and calculated a maximum of 5.8 mA leaving the cathode units. Two spacecraft-potential sensors and their correlation with emission indicated that the initially negative hull moved toward plasma potential. The investigators inferred that the positive exposed parts of the photovoltaic system returned electrons. The current to each collector was unmeasured. The spacecraft was about 10 m long and 4.4 m in diameter. [Cathode paper, Table 2 and §§5.3–5.5](https://www.jstage.jst.go.jp/article/tastj/16/1/16_63/_pdf) · [JAXA vehicle dimensions](https://iss.jaxa.jp/en/htv/overview/)
- PASP Plus measured leakage current to independently positively biased array samples during a year of operations in 1994–95. Its elliptical orbit reached 363 km perigee, and the flight team treated orientation, plasma density, and applied voltage as separate variables. This supports measuring the collector relative to ambient and monitoring the solar circuit separately. [Flight-team report](https://ntrs.nasa.gov/citations/19970018584)
- TSS-1R directly measured current at both ends of an insulated tether terminated by a conducting sphere 1.6 m in diameter. Current followed an approximate square-root dependence from below 10 to nearly 1,200 V, reaching two to three times the preflight Parker–Murphy estimate. The analysis inferred satellite potential by circuit balance. This is flight evidence for efficient positive end-body collection, and a caution about moving magnetized plasma models. [Thompson et al., 1998](https://doi.org/10.1029/97GL02958)
- T-REx deployed 132.6 m of bare tape on its 2010 sounding-rocket flight. The science team reports evidence of electron collection from the induced electromotive force, but a high-voltage power-supply fault prevented the intended driven tether/boom collection measurements. The E.T.PACK-F operator currently lists its demonstration for 2027. [Deployment paper](https://www.jstage.jst.go.jp/article/jsts/26/1/26_1_14/_article) · [Yamagiwa et al., 2012](https://www.jstage.jst.go.jp/article/astj/11/0/11_0_7/_pdf) · [Operator roadmap](https://www.perseispace.com/roadmap)

### Inferences

- KITE supports a deliberate two-potential experiment. Leave the gun cathode referenced as designed and electrically isolate one small outboard collector coupon from the chassis. Run it with a measured low positive offset, then short the same coupon to the chassis, measuring the potential of each relative to plasma. This measures whether a locally anodic surface can lower the chassis float while preserving beam escape. Directly measure the current reaching all electrodes. KITE shows why subtracting grid current from emission and monitoring hull potential are essential, though beam trajectories or chamber collection are still needed to establish escape. [Ohkawa et al., §§5.2–5.5](https://www.jstage.jst.go.jp/article/tastj/16/1/16_63/_pdf)
- Use a separate converted supply or instrument its equivalent power through a PV string. Harvesting voltage from existing solar wiring still costs bus energy or available PV output. Prefer the insulated, body-bonded option if it already meets the operating target. Include both day and eclipse if directly using panel voltage. [NASA’s array interaction handbook, §§5.2.1.3.1–4](https://standards.nasa.gov/sites/default/files/standards/NASA/A/0/NASA-HDBK-4006A-Revalidated-01-26-2024.pdf)

### Gaps

- No relevant flight of a roughly 10 × 90 mm conducting can with instrumented 60 cm² wing backs at +7 V and known escaped beam current was identified. MiTEE-1 had an excellent experiment design for small-body collection on a one-metre boom. I found a mission-team launch/lessons paper, but no published calibrated flight current–voltage curve for its end body. [MiTEE-1 team](https://digitalcommons.usu.edu/smallsat/2021/all2021/249/)

## Can a separately biased or RF-assisted collector save system power?

### Takeaway

Active drive can bring the spacecraft body closer to plasma potential while increasing local collector voltage. Demonstrating a battery-power benefit requires a comparison at equal escaped beam current and exhaust energy or at equal delivered thrust. RF enhancement has chamber and simulation evidence, with substantial differences from the flight plasma. [Choinière et al., 2001](https://pure.psu.edu/en/publications/enhancement-of-electro-dynamic-tether-electron-current-collection-2/) · [Project energy relation](../../../model/README.md)

### Cited Findings

- Choinière, Gilchrist and Bilén studied adding RF to a positively biased cylindrical collector. In 1D PIC the oscillatory field deflected some electrons previously passing the wire onto its surface. The authors report about nine percent current enhancement per W/m at 75 MHz for one simulated condition. The experimental sample showed enhancement, but RF power or voltage at the collector was not fully controlled in the cited tests. Their parameter sets included xenon at densities around 10¹⁴ m⁻³, DC biases around 120–140 V, and a collisionless numerical model without applied magnetic field or plasma drift. Choosing a drive frequency from the paper directly would be unjustified. [Author publication record](https://pure.psu.edu/en/publications/enhancement-of-electro-dynamic-tether-electron-current-collection-2/) · [Authors’ technical paper](https://citeseerx.ist.psu.edu/document?doi=b9d5c959e99a99463e197b033cf935710ffb8ab9&repid=rep1&type=pdf)
- Published PV-tether work offers a packaging precedent. A 2023 project fabricated photovoltaic tape segments up to 3 m and tested their electrical performance and environmental survivability. EU E.T.COMPACT is developing a metallic tether as both photovoltaic back contact and passive electron collector, aiming at TRL 4. These are development milestones for integrated multifunctional surfaces. [PV prototype study](https://www.mdpi.com/2226-4310/10/4/386) · [E.T.COMPACT public report](https://cordis.europa.eu/project/id/101161603/reporting)

### Inferences

- With equal exhaust energy, equal current, unchanged escape, and fixed beam geometry, lowering the body from +14 V to +7 V allows the gun supply to drop by 7 V at fixed cathode-to-plasma voltage. With 0.65 mA supplied and effectively escaping, the ideal beam-supply saving is 4.55 mW. In general the saved beam power is supplied beam current × voltage drop for fixed beam energy and unchanged losses. Feed a segmented DC collector through an offset ΔV and tally input power approximately I_coupon × ΔV / η_converter plus electronics overhead. If it intercepts the entire 0.65 mA at a +7 V offset, its ideal 4.55 mW draw consumes the whole electrical saving. If it carries only part of the collected current, its budget can be correspondingly lower. The actual comparison is the *difference in total bus draw* at fixed thrust across both configurations, including gun-converter efficiency, panel leakage, energy dissipated, and whether the gun can throttle continuously. [Project beam, thrust and operating-point equations](../../../model/README.md)
- Rank RF last as a flight-power idea. An isolated test coupon, passive control, DC-offset control at equal bus power, independent RF voltage/current/phase measurement at the electrode, and DC particle current averaged over complete cycles can screen it. Coil, generator, and matching dissipation enter the flight budget. Any high-frequency displacement current must average away and only added *net* ambient DC current counts. Use measured plasma frequency and sheath response, and repeat in flight-strength B and flow. [Choinière et al.](https://pure.psu.edu/en/publications/enhancement-of-electro-dynamic-tether-electron-current-collection-2/)

### Gaps

- The RF result supplies neither a justified frequency nor a power-per-current gain for low-bias, centimetre-size collectors in this ionospheric plasma. I found no flight demonstration proving watt-hour savings for this intervention. Existing dual-use tether development also establishes no ChipSat collector I–V.

## Do contactors or deliberate plasma production fit?

### Takeaway

Gas-fed plasma contactors have directly enhanced collection in flight. Their gas, power, and circuit make them a different spacecraft architecture. [PMG flight analysis](https://ntrs.nasa.gov/citations/19950046207) · [NASA charging handbook §7.2.2](https://standards.nasa.gov/sites/default/files/standards/NASA/A/0/NASA-HDBK-4006A-Revalidated-01-26-2024.pdf)

### Cited Findings

- Plasma Motor Generator flew in 1993 with two plasma contactors on a 500 m tether and carried up to 0.3 A steady current through an ionospheric loop. Katz et al. interpreted the measurements as consistent with space-charge neutralization and enhanced cross-field transport from plasma-wave scattering. The 0.3 A is system current. [Katz et al., 1995](https://ntrs.nasa.gov/citations/19950046207)
- ISS’s hollow-cathode contactor can **emit** up to 10 A continuous electron current to address negative charging from array electron collection. The cited number describes emission. The same handbook notes gas and associated hardware for hollow cathode systems. [NASA-HDBK-4006A §7.2.2](https://standards.nasa.gov/sites/default/files/standards/NASA/A/0/NASA-HDBK-4006A-Revalidated-01-26-2024.pdf)

### Inferences

- Use these missions as current-closure benchmarks for numerical models. They offer no favorable same-envelope comparison with a no-consumables collector expected to improve by fractions of a milliamp. A chamber discharge whose current comes from source gas or additional ionization cannot be counted as an increase in capture of the undisturbed ambient plasma. [PMG observations](https://ntrs.nasa.gov/citations/19950046207)

### Gaps

- A propellant-free small contactor that beats a passive backsheet in bus energy at equal beam thrust remains unverified in the sources reviewed.
