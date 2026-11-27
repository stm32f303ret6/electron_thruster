import os
def GetDerivatives(s, t, d, o):
    with open(os.environ.get("ZF_LOG", "/dev/null"), "a") as f:
        f.write(f"{t} {s[0]}\n")
    return [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
