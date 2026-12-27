from datetime import date, timedelta
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from data import SHIP, PORTS, LEGS, ZONES, REGS
from graph import load_constraints, nx_graph, QUERY
from optimizer import solve, kpis
from weather import live_legs

st.set_page_config("Smart Maritime Navigation", "🚢", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;700&display=swap');
h1,h2,h3{font-family:'Sora',sans-serif}
.hero{position:relative;overflow:hidden;padding:26px 28px 70px;border-radius:18px;background:linear-gradient(#0B2F55,#104A73)}
.hero h1{margin:0;color:#fff}.hero p{margin:4px 0;color:#BFE8E4}
.sea{position:absolute;left:0;bottom:-8px;width:200%;height:48px;animation:wave 9s linear infinite;
 background:radial-gradient(circle at 25px -12px,transparent 34px,#2EC4B6 35px) 0 0/50px 48px}
.boat{position:absolute;bottom:30px;font-size:42px;animation:sail 22s linear infinite}
@keyframes wave{to{transform:translateX(-50%)}}
@keyframes sail{from{left:105%}to{left:-8%}}
@media (prefers-reduced-motion:reduce){.sea,.boat{animation:none}.boat{right:20px}}
[data-testid="stMetric"]{background:#0D3054;border-left:4px solid #FF6B4A;border-radius:8px;padding:12px}
</style>
<div class="hero"><h1>Smart Maritime Navigation</h1>
<p>Graphe de connaissances et optimisation multi-objectif pour la route d’un paquebot</p>
<p>Ela Dhaouadi · ESSAI · Encadrante : Ines Abdeljaoued-Tej · 2026/2027</p>
<div class="boat">🚢</div><div class="sea"></div></div>""", unsafe_allow_html=True)
st.caption("Navire, ports et règle ECA issus de sources publiques. Consommation, horaires et routes sont estimés. Outil d’étude, pas de navigation.")

with st.sidebar:
    st.header("Priorités")
    w = {k: st.slider(label, 0, 10, d) for k, label, d in [
        ("fuel", "Carburant", 6), ("hours", "Durée", 3), ("co2", "CO₂", 5),
        ("risk", "Risque météo", 7), ("discomfort", "Confort", 5)]}
    st.header("Météo")
    live = st.toggle("Prévisions en temps réel", True)
    start = st.date_input("Départ de la croisière", date.today(), date.today(), date.today() + timedelta(2))
    st.header("Contraintes")
    max_wave = st.slider("Houle maximale (m)", 2.0, 5.0, SHIP["max_wave"], 0.1)
    price = st.number_input("Prix du GNL (€/t, hypothèse)", 300, 2000, 750)
    cap = st.number_input("Plafond CO₂ (t), 0 = aucun", 0, 3000, 0, 25)
    st.header("Calibrage")
    mrv = st.number_input("Consommation MRV (kg/nm), 0 = modèle", 0.0, 1000.0, 0.0, 10.0)

@st.cache_data(ttl=600)
def get_constraints():
    cfg = None
    try:
        cfg = dict(st.secrets["neo4j"])
    except Exception:
        pass
    return load_constraints(cfg)

cons, source, warn = get_constraints()
if warn:
    st.warning(warn)

@st.cache_data(ttl=3600, show_spinner="Chargement de la météo marine…")
def get_weather(start_day, today):
    return live_legs(start_day)

legs = LEGS
if live:
    try:
        legs = get_weather((start - date.today()).days, date.today())
        st.success("Houle : prévisions Open-Meteo, actualisées au plus une fois par heure.")
    except Exception as e:
        st.warning(f"Météo indisponible ({type(e).__name__}). Houle de référence (hypothèse) utilisée.")
else:
    st.info("Houle de référence (hypothèse, mode démonstration).")

fast = {"fuel": 0, "hours": 1, "co2": 0, "risk": 0, "discomfort": 0}
eco = {"fuel": 1, "hours": 0, "co2": 1, "risk": 0, "discomfort": 0}
sols = {n: solve(cons, wt, max_wave, price, None, legs)
        for n, wt in [("Votre compromis", w), ("Le plus rapide", fast), ("Le plus sobre", eco)]}
sol = sols["Votre compromis"]
scale = 1.0
if mrv and not isinstance(sol, str):
    scale = mrv * sum(o["nm"] for o in sol) / (1000 * sum(o["fuel"] for o in sol))
if cap:
    sol = sols["Votre compromis"] = solve(cons, w, max_wave, price, cap / scale, legs)
for s in sols.values():
    if not isinstance(s, str):
        for o in s:
            for key in ("fuel", "co2", "cost"):
                o[key] = o.get("raw_" + key, o[key])
                o["raw_" + key] = o[key]
                o[key] *= scale
if isinstance(sol, str):
    st.error(sol)
    st.stop()

k, ref = kpis(sol), kpis(sols["Le plus rapide"])
delta = lambda key: f"{100 * (k[key] / ref[key] - 1):+.0f} % / rapide"
cols = st.columns(5)
for c, (label, key, unit) in zip(cols, [("Durée en mer", "hours", "h"), ("Carburant", "fuel", "t"),
        ("CO₂", "co2", "t"), ("Coût carburant", "cost", "€"), ("Risque météo", "risk", "pts")]):
    c.metric(label, f"{k[key]:,.0f} {unit}".replace(",", " "), delta(key), delta_color="inverse")

t_map, t_cmp, t_graph, t_ship = st.tabs(["Carte animée", "Scénarios", "Graphe", "Navire et alertes"])

def path(leg, o):
    pts = [PORTS[leg["a"]][:2], *leg["variants"][o["variant"]]["via"], PORTS[leg["b"]][:2]]
    return [(a[0] + (b[0] - a[0]) * i / 12, a[1] + (b[1] - a[1]) * i / 12)
            for a, b in zip(pts, pts[1:]) for i in range(13)]

with t_map:
    route = [p for leg, o in zip(LEGS, sol) for p in path(leg, o)]
    lat, lon = [p[0] for p in route], [p[1] for p in route]
    ship = lambda i: go.Scattergeo(lat=[lat[i]], lon=[lon[i]], mode="text", text=["🚢"], textfont_size=30)
    fig = go.Figure([
        go.Scattergeo(lat=lat, lon=lon, mode="lines", line=dict(width=3, color="#2EC4B6"), hoverinfo="skip"),
        go.Scattergeo(lat=[p[0] for p in PORTS.values()], lon=[p[1] for p in PORTS.values()], text=list(PORTS),
                      mode="markers+text", textposition="top center", marker=dict(size=10, color="#FFD166")),
        go.Scattergeo(lat=[z["lat"] for z in ZONES.values()], lon=[z["lon"] for z in ZONES.values()],
                      text=list(ZONES), mode="markers+text", textposition="bottom center",
                      marker=dict(size=70, color="#FF6B4A", opacity=0.35)),
        ship(0)])
    fig.frames = [go.Frame(data=[ship(i)], traces=[3]) for i in range(0, len(route), 2)]
    fig.update_geos(resolution=50, lataxis_range=[35, 45.5], lonaxis_range=[0, 16], showland=True,
                    landcolor="#1D4E68", showocean=True, oceancolor="#07213A", coastlinecolor="#8FD3CC",
                    showcountries=True, bgcolor="rgba(0,0,0,0)", projection_type="mercator")
    fig.update_layout(height=560, showlegend=False, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
        updatemenus=[dict(type="buttons", x=0.02, y=0.98, bgcolor="#FF6B4A", buttons=[dict(
            label="▶ Lancer la croisière", method="animate",
            args=[None, {"frame": {"duration": 90, "redraw": True}, "fromcurrent": True,
                         "transition": {"duration": 0}}])])])
    st.plotly_chart(fig, use_container_width=True)
    table = pd.DataFrame([{"Tronçon": f"{l['a']} → {l['b']}", "Variante": o["variant"],
        "Vitesse (nœuds)": o["speed"], "Durée (h)": round(o["hours"], 1), "Fenêtre (h)": l["hours"],
        "Houle (m)": o["wave"], "CO₂ (t)": round(o["co2"], 1)} for l, o in zip(LEGS, sol)])
    st.dataframe(table, hide_index=True, use_container_width=True)
    st.download_button("Télécharger l’itinéraire (CSV)", table.to_csv(index=False), "itineraire.csv")

with t_cmp:
    res = {n: kpis(s) for n, s in sols.items() if not isinstance(s, str)}
    axes = [("Durée", "hours"), ("Carburant", "fuel"), ("CO₂", "co2"), ("Risque", "risk"), ("Confort", "comfort")]
    bar = go.Figure([go.Bar(name=n, x=[a for a, _ in axes], marker_color=c,
                            y=[100 * r[key] / ref[key] for _, key in axes])
                     for (n, r), c in zip(res.items(), ["#2EC4B6", "#FF6B4A", "#FFD166"])])
    bar.update_layout(barmode="group", yaxis_title="Indice (plus rapide = 100)", paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font_color="#EAF6F6")
    st.plotly_chart(bar, use_container_width=True)

with t_graph:
    st.caption(f"Source des contraintes : {source}")
    dot = "digraph{rankdir=LR;bgcolor=transparent;node[style=filled,fillcolor=\"#2EC4B6\"];edge[color=white,fontcolor=white,fontsize=9];"
    dot += "".join(f'"{a}"->"{b}"[label="{d["rel"]}"];' for a, b, d in nx_graph().edges(data=True)) + "}"
    st.graphviz_chart(dot, use_container_width=True)
    st.code(QUERY, language="cypher")

with t_ship:
    st.subheader(f"{SHIP['name']} (IMO {SHIP['imo']}, {SHIP['fuel']}, {SHIP['length']} m)")
    st.error("La Goulette : l’exploitant du terminal affiche un tirant d’eau maximal de 8,4 m, inférieur aux 8,8 m "
             "du navire. D’autres sources donnent 9 m. Escale à confirmer auprès du port.")
    st.write(f"Paquebot de {SHIP['pax']} passagers, tirant d’eau {SHIP['draft']} m, "
             f"vitesse {SHIP['vmin']} à {SHIP['vmax']} nœuds.")
    for leg, o in zip(LEGS, sol):
        c = cons[leg["id"]]
        st.markdown(f"**{leg['a']} → {leg['b']}**")
        if o["wave"] >= 2.5:
            st.warning(f"Houle de {o['wave']} m sur la variante retenue")
        if c["zones"]:
            st.caption(f"Zone sensible du graphe : {', '.join(c['zones'])}")
        for r in REGS:
            if r["code"] in c["regs"]:
                st.info(r["label"])
