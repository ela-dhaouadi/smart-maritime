"""Houle prévue par Open-Meteo Marine (gratuit, sans clé pour un usage non commercial)."""
import copy, json
from urllib.request import urlopen
from data import LEGS, PORTS

def points(leg, v):
    pts = [PORTS[leg["a"]][:2], *v["via"], PORTS[leg["b"]][:2]]
    mids = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, pts[1:])]
    return mids + list(v["via"])

def live_legs(start_day):
    """Tronçon i : départ le jour start_day + i. Retient la houle maximale prévue sur chaque variante."""
    legs = copy.deepcopy(LEGS)
    keys = [(i, name, p) for i, l in enumerate(legs) for name, v in l["variants"].items() for p in points(l, v)]
    url = ("https://marine-api.open-meteo.com/v1/marine?hourly=wave_height&forecast_days=8"
           f"&latitude={','.join(f'{p[0]:.2f}' for *_, p in keys)}"
           f"&longitude={','.join(f'{p[1]:.2f}' for *_, p in keys)}")
    with urlopen(url, timeout=15) as r:
        data = json.load(r)
    waves = {}
    for (i, name, _), d in zip(keys, data):
        first = (start_day + i) * 24
        last = first + (48 if legs[i]["hours"] > 24 else 24)
        waves.setdefault((i, name), []).extend(h for h in d["hourly"]["wave_height"][first:last] if h is not None)
    for i, leg in enumerate(legs):
        for name, v in leg["variants"].items():
            if not waves.get((i, name)):
                raise ValueError("prévision incomplète")
            v["wave"] = round(max(waves[(i, name)]), 1)
    return legs
