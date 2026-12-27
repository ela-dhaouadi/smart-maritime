"""Navire, ports et règle ECA : sources publiques (voir README). Routes, horaires, houle de référence : hypothèses."""
from math import radians, sin, cos, asin, sqrt
SHIP = {"name": "Costa Smeralda", "type": "paquebot", "imo": 9781889, "draft": 8.8, "length": 337,
        "pax": 6554, "vmin": 12, "vmax": 22, "max_wave": 4.0, "fuel": "GNL"}
PORTS = {
    "La Goulette": (36.82, 10.31), "Palerme": (38.13, 13.37), "Civitavecchia": (42.09, 11.79),
    "Marseille": (43.31, 5.34), "Barcelone": (41.35, 2.17)}

def V(nm, wave, *via):
    return {"nm": nm, "wave": wave, "via": list(via)}

# tronçon : départ, arrivée, heures disponibles (fenêtre d'escale), variantes (lat, lon)
LEGS = [
    {"id": "L1", "a": "La Goulette", "b": "Palerme", "hours": 14, "variants": {
        "Directe": V(175, 1.8, (37.2, 10.6), (38.25, 12.2)),
        "Abritée": V(195, 1.2, (37.3, 11.2), (37.9, 11.9), (38.3, 12.6))}},
    {"id": "L2", "a": "Palerme", "b": "Civitavecchia", "hours": 17, "variants": {
        "Directe": V(262, 2.3, (40.2, 12.6)),
        "Abritée": V(285, 1.6, (39.2, 14.0), (41.0, 12.7))}},
    {"id": "L3", "a": "Civitavecchia", "b": "Marseille", "hours": 24, "variants": {
        "Directe": V(335, 3.6, (42.4, 10.3), (43.15, 9.5)),
        "Abritée": V(375, 2.4, (42.4, 10.3), (43.2, 9.6), (44.0, 8.6), (43.2, 6.8), (42.95, 6.0))}},
    {"id": "L4", "a": "Marseille", "b": "Barcelone", "hours": 15, "variants": {
        "Directe": V(186, 4.3, (42.5, 3.9)),
        "Abritée": V(212, 2.9, (43.1, 4.2), (42.4, 3.4))}},
    {"id": "L5", "a": "Barcelone", "b": "La Goulette", "hours": 34, "variants": {
        "Directe": V(505, 2.6, (40.0, 4.8), (38.0, 8.6), (37.5, 10.2)),
        "Abritée": V(540, 1.9, (39.4, 3.6), (37.6, 7.8), (37.55, 10.0))}},
]
ZONES = {"Golfe du Lion": {"legs": ["L3", "L4"], "lat": 42.6, "lon": 4.6}}
REGS = [{"code": "MED-SOx-ECA", "label": "ECA Méditerranée (depuis le 01/05/2025) : soufre du carburant ≤ 0,10 %",
         "legs": ["L1", "L2", "L3", "L4", "L5"]}]

def distance(p, q):
    """Distance orthodromique en milles nautiques."""
    a, b, c, d = map(radians, (*p, *q))
    return 2 * 3440.065 * asin(sqrt(sin((c - a) / 2) ** 2 + cos(a) * cos(c) * sin((d - b) / 2) ** 2))

for leg in LEGS:
    for v in leg["variants"].values():
        pts = [PORTS[leg["a"]], *v["via"], PORTS[leg["b"]]]
        v["nm"] = sum(distance(p, q) for p, q in zip(pts, pts[1:]))
