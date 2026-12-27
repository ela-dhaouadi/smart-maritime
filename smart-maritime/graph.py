"""Graphe de connaissances : Neo4j si configuré, sinon NetworkX en mémoire."""
import networkx as nx
from data import SHIP, PORTS, LEGS, ZONES, REGS

QUERY = """
MATCH (l:Leg {id:$leg})
OPTIONAL MATCH (l)-[:CROSSES]->(z:WeatherZone)
OPTIONAL MATCH (l)-[:SUBJECT_TO]->(g:Regulation)-[:APPLIES_TO]->(:Ship {type:$type})
RETURN collect(DISTINCT z.name) AS zones, collect(DISTINCT g.code) AS regs
"""

def triples():
    """(label, clé, relation, label, clé)"""
    for l in LEGS:
        yield "Route", "Croisière", "HAS_LEG", "Leg", l["id"]
        yield "Leg", l["id"], "DEPARTS_FROM", "Port", l["a"]
        yield "Leg", l["id"], "ARRIVES_AT", "Port", l["b"]
    for z, d in ZONES.items():
        for i in d["legs"]:
            yield "Leg", i, "CROSSES", "WeatherZone", z
    for r in REGS:
        yield "Regulation", r["code"], "APPLIES_TO", "Ship", SHIP["name"]
        for i in r["legs"]:
            yield "Leg", i, "SUBJECT_TO", "Regulation", r["code"]

KEY = {"Leg": "id", "Regulation": "code"}

def nx_graph():
    g = nx.DiGraph()
    for a, x, rel, b, y in triples():
        g.add_node(x, kind=a); g.add_node(y, kind=b); g.add_edge(x, y, rel=rel)
    return g

def nx_constraints(leg):
    g = nx_graph()
    out = lambda n, rel: [v for _, v, d in g.out_edges(n, data=True) if d["rel"] == rel]
    return {"zones": out(leg, "CROSSES"),
            "regs": [r for r in out(leg, "SUBJECT_TO") if SHIP["name"] in out(r, "APPLIES_TO")]}

def load_constraints(cfg=None):
    """Retourne (contraintes par tronçon, source, message)."""
    if cfg:
        try:
            from neo4j import GraphDatabase
            with GraphDatabase.driver(cfg["uri"], auth=(cfg["user"], cfg["password"])) as drv:
                with drv.session() as s:
                    for a, x, rel, b, y in triples():
                        s.run(f"MERGE (a:{a} {{{KEY.get(a,'name')}:$x}}) MERGE (b:{b} {{{KEY.get(b,'name')}:$y}}) "
                              f"MERGE (a)-[:{rel}]->(b)", x=x, y=y).consume()
                    s.run("MATCH (s:Ship {name:$n}) SET s.type=$t", n=SHIP["name"], t=SHIP["type"]).consume()
                    res = {l["id"]: s.run(QUERY, leg=l["id"], type=SHIP["type"]).single().data() for l in LEGS}
            return res, "Neo4j", ""
        except Exception as e:
            msg = f"Connexion Neo4j impossible ({type(e).__name__}). Graphe local utilisé."
    else:
        msg = ""
    return {l["id"]: nx_constraints(l["id"]) for l in LEGS}, "NetworkX (local)", msg
