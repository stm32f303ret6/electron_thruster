import pathlib
for n in ("s2_40V_B_box48", "s1_40V_B_box48_ppc2"):
    p = pathlib.Path("/content/runs") / (n + ".done")
    if not (pathlib.Path("/content/runs") / (n + ".log")).exists():
        p.write_text("moved to local GPU\n"); print("SKIP", n)
    else:
        print("ALREADY STARTED", n)
