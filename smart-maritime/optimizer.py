"""Choix d'une variante et d'une vitesse par tronçon (programme en 0-1, OR-Tools CP-SAT)."""
from ortools.sat.python import cp_model
from data import SHIP, LEGS, REGS

CRIT = ["fuel", "hours", "co2", "risk", "discomfort"]

def options(leg, regs, max_wave, price):
    vmax = min([SHIP["vmax"]] + [r["vmax"] for r in REGS if r["code"] in regs and "vmax" in r])
    out = []
    for name, v in leg["variants"].items():
        if v["wave"] > max_wave:
            continue
        for tenth in range(SHIP["vmin"] * 2, int(vmax) * 2 + 1):
            speed = tenth / 2
            h = v["nm"] / speed
            if h > leg["hours"]:
                continue
            fuel = h * (5.7 * (speed / 21.5) ** 3 * (1 + 0.02 * v["wave"] ** 2) + 2.3)
            out.append({"leg": leg["id"], "variant": name, "speed": speed, "hours": h, "nm": v["nm"],
                        "wave": v["wave"], "fuel": fuel, "co2": fuel * 2.750, "cost": fuel * price,
                        "risk": h * (v["wave"] / SHIP["max_wave"]) ** 3,
                        "discomfort": h * (v["wave"] / 3) ** 2 + h * (speed / 22) ** 4})
    return out

def solve(constraints, weights, max_wave, price, co2_cap=None, legs=LEGS):
    """Retourne la liste des choix par tronçon, ou un message d'explication."""
    opts = []
    for leg in legs:
        o = options(leg, constraints[leg["id"]]["regs"], max_wave, price)
        if not o:
            return f"Aucune solution sur {leg['a']} → {leg['b']} : relevez le seuil de houle."
        opts.append(o)
    ref = {k: sum(max(o[k] for o in leg) for leg in opts) for k in CRIT}
    m = cp_model.CpModel()
    x = [[m.new_bool_var(f"x{i}_{j}") for j in range(len(o))] for i, o in enumerate(opts)]
    for row in x:
        m.add_exactly_one(row)
    pairs = [(x[i][j], o) for i, leg in enumerate(opts) for j, o in enumerate(leg)]
    if co2_cap:
        m.add(sum(v * round(o["co2"] * 100) for v, o in pairs) <= int(co2_cap * 100))
    m.minimize(sum(v * round(1e6 * sum(weights[k] * o[k] / ref[k] for k in CRIT)) for v, o in pairs))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = 10
    if s.solve(m) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return "Plafond de CO₂ trop bas pour respecter les horaires : relevez-le."
    return [next(o for j, o in enumerate(leg) if s.value(x[i][j])) for i, leg in enumerate(opts)]

def kpis(sol):
    t = {k: sum(o[k] for o in sol) for k in ["nm", "hours", "fuel", "co2", "cost", "risk", "discomfort"]}
    t["comfort"] = max(0, 100 - 40 * t["discomfort"] / t["hours"])
    return t
