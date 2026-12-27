# Smart Maritime Navigation
Projet de recherche opérationnelle (ESSAI, 2026/2027) : Ela Dhaouadi, encadrante Ines Abdeljaoued-Tej.

## Sources et fiabilité
- Navire : https://en.wikipedia.org/wiki/Costa_Smeralda_(ship) et https://www.meyerturku.fi/en/products/world-class-cruise-ships/costa-smeralda/
- ECA : https://environment.ec.europa.eu/news/stricter-air-water-pollution-limits-shipping-mediterranean-2025-04-30_en
- La Goulette : https://www.globalportsholding.com/our-ports/la-goulette-cruise-port/
- Houle : Open-Meteo (prévision). Distances : calculées à partir de points de passage choisis pour l’étude.
- Hypothèses : itinéraire (cas d’étude, pas une croisière commercialisée), horaires, prix du GNL, houle de référence, risque, confort.
- Consommation : estimation. Pour calibrer, chercher l’IMO 9781889 sur https://mrv.emsa.europa.eu/#public/emission-report
  (la moyenne MRV inclut la consommation au port).
- CO₂ : 2,75 t par tonne de GNL. Les fuites de méthane ne sont pas comptées.

## Lancer en local
    pip install -r requirements.txt
    streamlit run app.py

## Météo
Houle maximale prévue par [Open-Meteo](https://open-meteo.com/) le long de chaque variante (jour du départ du tronçon).
La bascule « Prévisions en temps réel » permet de revenir aux valeurs fictives, utile pour une démonstration stable.

## Modèle
Variable binaire x(t,o) : option o (variante, vitesse) choisie sur le tronçon t.
- Une seule option par tronçon.
- Contraintes dures : houle, vitesse, fenêtre horaire, tirant d’eau, plafond CO₂.
- Objectif : min Σ x(t,o) Σk wk · critère_k(t,o) / référence_k
- Carburant (t) = durée × (5,7 (v/21,5)³ (1 + 0,02 h²) + 2,3), h = houle en m.

Limite : le CO₂ est proportionnel au carburant, leurs deux poids mesurent donc la même chose.
Les variantes de route sont prédéfinies (pas de routage météo libre).

## Publier
1. Créer un dépôt vide `smart-maritime` sur github.com.
2. Dans ce dossier : `git remote add origin https://github.com/VOTRE_NOM/smart-maritime.git`
   puis `git push -u origin main`.
3. Sur share.streamlit.io : Create app, choisir le dépôt, branche `main`, fichier `app.py`, Deploy.

## Neo4j (facultatif)
Créer une base gratuite Neo4j Aura, puis dans Streamlit (Settings > Secrets) :

    [neo4j]
    uri = "neo4j+s://xxxx.databases.neo4j.io"
    user = "neo4j"
    password = "..."

Utiliser les identifiants fournis par Aura. Le graphe est créé automatiquement. Sans secrets, l’application utilise NetworkX.
