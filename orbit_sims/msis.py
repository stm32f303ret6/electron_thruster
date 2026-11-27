r"""msis.py — NRLMSISE-00 number densities at the vehicle, for the dria_shape drag model.

WHY: Tudat's custom aerodynamic coefficients can take the species number
densities as independent variables, but in tudatpy 1.0 those are wrong after
the first call. AtmosphericFlightConditions::getCurrentNumberDensity
(tudat/astro/aerodynamics/flightConditions.h) fills `currentNumberDensities_`
on the first call and nothing clears it, so every later step gets the first
point's composition. Temperature and speed are refreshed every step. Found
2026-11-27: O density constant across 2 101 calls while T ran 880–1253 K.

WHAT: the same NRLMSISE-00 C library Tudat links (libnrlmsise00, gtd7d, the
anomalous-oxygen variant Tudat uses by default), called through ctypes with
Tudat's inputs:
  * the previous day's observed F10.7;
  * the observed 81-day centred F10.7;
  * the daily Ap (no storm 3-hourly array);
  * calendar day and second of the epoch converted to UTC (Tudat's
    NRLMSISE-00 default use_utc: TDB - UTC = 32.184 s + leap seconds; the
    TDB-TT term, under 2 ms, is left out);
  * the geodetic latitude, longitude and local solar time
    (UT hours + longitude/15).
Checks:
- On 40 random points (300–700 km, 2019–2033), its total mass density
  matches Tudat's `get_density` to 4e-11 relative. That call takes no UTC
  shift.
- Inside a propagation, it matches the flight conditions' density to 5e-9 at
  every call.
- A date the file lacks takes the nearest day, as Tudat does.
"""

import ctypes as C
import datetime as _dt
import math
import os
from pathlib import Path

LIB = Path(os.environ.get("CONDA_PREFIX", "")) / "lib" / "libnrlmsise00.so"
J2000_DATE = _dt.date(2000, 1, 1)          # epoch 0 = 2000-01-01T12:00:00
# TAI - UTC from these UTC dates (IERS Bulletin C; none announced after 2017)
_LEAP = [(_dt.date(2012, 7, 1), 35.0), (_dt.date(2015, 7, 1), 36.0), (_dt.date(2017, 1, 1), 37.0)]


def tdb_minus_utc(epoch_s):
    d = J2000_DATE + _dt.timedelta(seconds=epoch_s + 43200.0)
    if d < _LEAP[0][0]:
        raise ValueError("msis.py: leap-second table starts in 2012")
    return 32.184 + max(v for start, v in _LEAP if d >= start)


class _Ap(C.Structure):
    _fields_ = [("a", C.c_double * 7)]


class _Flags(C.Structure):
    _fields_ = [("switches", C.c_int * 24), ("sw", C.c_double * 24), ("swc", C.c_double * 24)]


class _Input(C.Structure):
    _fields_ = ([("year", C.c_int), ("doy", C.c_int)]
                + [(n, C.c_double) for n in ("sec", "alt", "g_lat", "g_long", "lst", "f107A", "f107", "ap")]
                + [("ap_a", C.POINTER(_Ap))])


class _Output(C.Structure):
    _fields_ = [("d", C.c_double * 9), ("t", C.c_double * 2)]


def _num(field):
    field = field.strip()
    return float(field) if field else 0.0          # Tudat reads a blank field as 0


def load_space_weather(path):
    """{date ordinal: (Ap daily, F10.7 observed, F10.7 observed 81-day centred)} from a CSSI file."""
    out = {}
    for line in open(path):
        line = line.rstrip("\r\n")
        if len(line) < 124 or not line[:4].isdigit():
            continue
        d = _dt.date(int(line[0:4]), int(line[4:7]), int(line[7:10]))
        out[d.toordinal()] = (_num(line[78:82]), _num(line[112:118]), _num(line[118:124]))
    return out


class Composition:
    """number_densities(alt_m, glat_rad, glon_rad, epoch_s) -> 8 species [m^-3] in Tudat's
    order (He, O, N2, O2, Ar, H, N, anomalous O); `.mass_density` holds the last total [kg/m^3]."""

    def __init__(self, space_weather_file):
        self.lib = C.CDLL(str(LIB))
        self.sw = load_space_weather(space_weather_file)
        self.days = sorted(self.sw)
        self.flags = _Flags()
        self.flags.switches[0] = 1                  # SI output (m^-3, kg/m^3)
        for i in range(1, 24):
            self.flags.switches[i] = 1
        self.lib.tselec(C.byref(self.flags))
        self.inp, self.out = _Input(), _Output()
        self.mass_density = None
        self._day = None
        self._dt_utc = None                         # constant across 2017-2036

    def _lookup(self, ordinal):
        if ordinal in self.sw:
            return self.sw[ordinal]
        near = min(self.days, key=lambda d: abs(d - ordinal))
        return self.sw[near]

    def number_densities(self, alt_m, glat_rad, glon_rad, epoch_s):
        if self._dt_utc is None:
            self._dt_utc = tdb_minus_utc(epoch_s)
        s = epoch_s - self._dt_utc + 43200.0
        k = math.floor(s / 86400.0)
        sec = s - 86400.0 * k
        if k != self._day:                          # day-level inputs change once a day
            date = J2000_DATE + _dt.timedelta(days=k)
            o = date.toordinal()
            ap, _, f107a = self._lookup(o)
            _, f107_prev, _ = self._lookup(o - 1)
            self.inp.doy = date.timetuple().tm_yday
            self.inp.year = date.year
            self.inp.f107A, self.inp.f107, self.inp.ap = f107a, f107_prev, ap
            self._day = k
        lon = math.degrees(glon_rad)
        i = self.inp
        i.sec, i.alt, i.g_lat, i.g_long = sec, alt_m / 1e3, math.degrees(glat_rad), lon
        i.lst = sec / 3600.0 + lon / 15.0
        self.lib.gtd7d(C.byref(i), C.byref(self.flags), C.byref(self.out))
        d = self.out.d
        self.mass_density = d[5]
        return (d[0], d[1], d[2], d[3], d[4], d[6], d[7], d[8])
