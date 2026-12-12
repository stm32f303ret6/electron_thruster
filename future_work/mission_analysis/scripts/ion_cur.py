import ion30 as X, re
from multiprocessing import Pool
S0, L0 = X.G.supply, X.G.law
def run(j):
    b, guns, x, conv, f = j
    X.G.supply = lambda b: S0(b, conv); X.G.law = lambda b, g: L0(b, g, f)
    r = X.run((b, guns, 500., x)); return j, r[2], re.findall(r'(19\d\d):(-?\d+)-', r[3])[3:]
a, d = (2., 6., 12.), (3., 10., 12.)
jobs = [(a, 1, .36, .7, 1.15), (a, 1, .36, .7, 1.3), (a, 1, .36, .7, 1.5), (a, 1, .36, .7, 2.3), (d, 2, .36, .7, 1.5), (d, 2, .36, .7, 2.3), (d, 2, .36, .8, 1.5), (d, 2, .36, .8, 2.3), ((3., 6., 12.), 2, .36, .8, 2.3)]
if __name__ == "__main__":
    with Pool(9) as p:
        for r in p.imap(run, jobs, chunksize=1): print(*r, flush=True)
