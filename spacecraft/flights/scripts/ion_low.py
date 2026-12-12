import ion_cur as C
from multiprocessing import Pool
a = (2., 6., 12.)
jobs = [(a, 1, .36, .8, f) for f in (0.85, 0.7, 0.5)] + [(a, 1, .36, .7, f) for f in (0.85, 0.7)] + \
       [(a, 1, 0., .8, f) for f in (0.7, 0.5)] + [(a, 1, 0., .7, f) for f in (0.85, 0.7)]
if __name__ == "__main__":
    with Pool(9) as p:
        for r in p.imap(C.run, jobs, chunksize=1): print(*r, flush=True)
