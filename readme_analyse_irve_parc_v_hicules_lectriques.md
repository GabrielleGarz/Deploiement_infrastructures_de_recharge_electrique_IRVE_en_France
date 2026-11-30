# Déploiement d'infrastructures de recharge électrique (IRVE) en France — Analyse territoriale & aide à la décision

## 1. Contexte et mission du projet

Le développement du véhicule électrique entraîne une augmentation progressive des besoins en infrastructures de recharge. Pourtant, la répartition des bornes reste inégale selon les territoires et ne correspond pas toujours au niveau de demande potentiel.

L'entreprise souhaite accélérer le déploiement de son réseau de bornes de recharge en France et doit identifier les communes dans lesquelles de nouvelles implantations seraient les plus pertinentes. Pour éclairer cette décision, l'analyse croise plusieurs sources de données publiques portant sur :

* les **infrastructures de recharge existantes** (`consolidation_transport_irve_statique`) ;
* le **parc de véhicules rechargeables** (`donnees_sur_le_parc_de_vehicules_au_niveau_communal` et `aaa_opendata_rechargeable_2026_09_30`) ;
* la **population et le maillage territorial** (`donnees_communes_insee_donnees_communes`, départements et arrondissements INSEE).

La restitution vise à permettre une compréhension rapide et orientée vers la prise de décision :

1. **Les principaux constats issus des données** ;
2. **La méthode utilisée pour comparer les communes** ;
3. **Les territoires recommandés** ;
4. **Les raisons justifiant ces choix** ;
5. **Les limites de la recommandation** ;
6. **La synthèse interactive via le lien dynamique** : <https://share.gemini.google/s6jLmABBdnRa>.

---

## 2. Sources des données

* **Infrastructures de recharge IRVE (`consolidation_transport_irve_statique`) :** Fichier consolidé national des points de charge pour véhicules électriques (schéma IRVE statique Etalab / *transport.data.gouv.fr* / *data.gouv.fr*, incluant des données d'opérateurs/organisations telles que Car2Plug).
* **Parc de véhicules au niveau communal (`donnees_sur_le_parc_de_vehicules_au_niveau_communal`) :** Données statistiques du parc de véhicules par commune, catégorie et carburant (`PARC_2011` à `PARC_2026`), issues des données publiques du parc automobile / ministère chargé des transports (SDES).
* **Parc des véhicules rechargeables (`aaa_opendata_rechargeable_2026_09_30`) :** Données open data des véhicules rechargeables par commune (`CODGEO`) et date d'arrêté (`DATE_ARRETE`) (773 782 lignes, 35 210 communes distinctes).
* **Référentiels géographiques et démographiques (`donnees_communes_insee_donnees_communes`, `donnees_communes_insee_donnees_departements`, `donnees_communes_insee_donnees_arrondissements`) :** Données de référence INSEE sur les communes (`COM`, `Commune`, `DEP`, `Région`, population totale `PTOT`), départements (`DEP`) et arrondissements (`ARR`).

---

## 3. Granularité, qualité des données et périmètre retenu

Avant de construire les indicateurs, chaque table a été contrôlée afin d'éviter les doublons, les erreurs de jointure ou les mauvaises interprétations de granularité :

* **Granularité et comptage des points de charge (IRVE) :** chaque ligne de `consolidation_transport_irve_statique` peut regrouper plusieurs points de charge (`nbre_pdc`), identifiés par `id_pdc_itinerance`. L'audit a identifié **2 doublons sur `id_pdc_itinerance`** (4 lignes : `FRC2AEDE0120B1GNAC00061K` à Tulle et `FRC2AEDE0240B1GP2C00058M` à Rodelle). Une déduplication via `ROW_NUMBER() OVER (PARTITION BY id_pdc_itinerance ORDER BY ctid)` a été effectuée avant agrégation.
* **Clés et jointures INSEE / véhicules :** 0 doublon sur `CODGEO`/`DATE_ARRETE` dans `aaa_opendata_rechargeable_2026_09_30` (773 782 lignes, 35 210 communes distinctes) et 0 doublon sur `COM`, `DEP` ou `(DEP, ARR)` dans les tables INSEE. Sur `donnees_sur_le_parc_de_vehicules_au_niveau_communal` (2 128 015 lignes, 47 280 548 véhicules en 2026), le formatage `LPAD("COMMUNE_CODE"::text, 5, '0')` est requis pour apparier les codes à 4 chiffres (ex. `00002` / `2` pour Zuani) et éviter de perdre 364 communes INSEE.
* **Périmètre retenu :** l'analyse porte sur les véhicules strictement électriques (`CARBURANT = 'Electrique'`), distincte du périmètre incluant les hybrides rechargeables.

---

## 4. Principaux constats issus des données

* **Forte croissance nationale du parc 100 % électrique :** le parc `CARBURANT = 'Electrique'` passe de **5 837 véhicules en 2011** à **183 595 en 2020**, pour atteindre **1 571 275 véhicules en 2026** (dont **1 412 828 VP**, **118 113 CAMTTE**, **32 196 DERIVP**, **3 330 BUS**), avec **+310 822 véhicules entre 2025 et 2026** (+24,66 %).
* **Concentration géographique et dynamique locale :** les plus grands volumes en 2026 se concentrent notamment à **Toulouse** (11 060), **Nice** (9 594), **Issy-les-Moulineaux** (9 086, +3 394,6 % vs 2020), **Poissy** (7 699, 20,24 % de part électrique) et **Courbevoie** (7 187).
* **Puissance des bornes IRVE :** sur **2 985 074 PDC analysés**, la puissance moyenne est de **42,38 kW** contre une **puissance médiane de 7,40 kW** (avec des extrêmes de `0.0001` à `16000` kW), révélant une prédominance des bornes de puissance lente/normale et une forte concentration du volume déclaré (Paris 8e, Colombier-Saugnieu, Bordeaux, Paris 17e).

---

## 5. Méthode de comparaison des communes (Score d'opportunité / 100)

Pour comparer objectivement les communes malgré des écarts de taille importants :

1. **Filtrage anti-bruit :** exclusion des très petites communes (ex. `PTOT < 1 000` habitants) pour limiter l'effet des petits effectifs sur les ratios et pourcentages.
2. **Normalisation par rang centile (`PERCENT_RANK()`) :** chaque indicateur est ramené sur une échelle de `0` à `1` selon le sens d'opportunité recherché.
3. **Pondération multi-critères (score final sur 100) :**
   * **Demande potentielle (30 %) :** parc électrique 2026 (`PARC_2026`) et densité (`VE / 1 000 hab.`).
   * **Niveau d'équipement actuel (25 %) :** tension `VE / PDC` et densité de bornes (`PDC / 1 000 hab.`).
   * **Croissance du parc électrique (20 %) :** gain net 2025–2026 et évolution 2020–2026 (%).
   * **Population (15 %) :** population totale (`PTOT`).
   * **Caractéristiques de l'infrastructure existante (10 %) :** part de bornes rapides (`>= 50 kW`), accès libre et horaires `24/7`.

---

## 6. Territoires recommandés et justification des choix

* **Pôles urbains / périurbains à forte adoption et tension :** communes alliant un parc électrique élevé, une dynamique soutenue et une tension `VE / PDC` marquée ou une offre majoritairement lente (ex. **Poissy**, **Issy-les-Moulineaux**, **Courbevoie**, **Toulouse**, **Nice** selon le périmètre).
* **Communes intermédiaires ou nœuds de mobilité sous-équipés :** territoires affichant un déficit d'offre ou de charge rapide (`>= 50 kW`) relativement à la diffusion des véhicules électriques et à leur bassin de population.
* **Justification :** croiser la demande (`PARC_2026`), la tension d'équipement (`VE / PDC`), l'historique de croissance (`2011–2026`) et la structure de puissance (médiane `7,40 kW` vs charge rapide `>= 50 kW`) permet d'orienter les implantations vers des besoins avérés (renforcement de capacité ou recharge rapide).

---

## 7. Limites de la recommandation

* **Données IRVE statiques et anomalies de saisie :** pas d'information sur la disponibilité temps réel ni l'utilisation effective des bornes ; présence de valeurs atypiques sur `puissance_nominale` (`0.0001` à `16000` kW) et de champs parfois incomplets (accessibilité, horaires, paiement).
* **Commune de rattachement vs flux réels :** les données communales rattachent les véhicules à une commune sans refléter le transit, les trajets domicile-travail ni l'attractivité économique (ex. cas atypiques à fort ratio `PDC / 1 000 hab.` comme Colombier-Saugnieu).
* **Recharge privée non couverte :** les bornes privées (domicile individuel, copropriétés, flottes d'entreprise) ne figurent pas dans l'open data public.

Ces analyses permettent d'identifier des **territoires prioritaires**, mais ne remplacent pas une étude terrain (capacité de raccordement réseau, foncier, fréquentation réelle et modèle économique) pour garantir la rentabilité d'un investissement.

---

## 8. Tableau de bord dynamique

* **Lien dynamique de restitution :** <https://share.gemini.google/s6jLmABBdnRa>