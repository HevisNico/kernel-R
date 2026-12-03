# Clé reconfigurée par l'apprentissage : plan d'expériences (exploratoire)

Exploratoire, pas une campagne préenregistrée au sens du dépôt. Le code du dépôt kernel-R est importé tel quel ;
seul le calendrier d'entraînement (`noise2.train_and_test`) est remplacé, dans le processus du pilote.

## La quantité mesurée

Pour chaque cellule : **écart = u[port 1] − u[port 2]**, où u = v(vmem) − v(sum), la mémoire d'un port.
Le bit de clé est le signe de cet écart **à la fin de l'entraînement** (dernier slot de l'enregistrement).

## Modèle de prédiction (calibration seule)

    écart final = écart0 − n1·D1 + n2·D2

- écart0 : `scans.u0` de la calibration (D/record.json) ;
- D_p : dose par écriture du port p (`scans.D`) ;
- n_p : nombre de lectures silencieuses (`s`) des mots de calibration sur les unités d'entraînement qui écrivent le
  port p (`both` : les deux ports ; `either` : groupe 0 → port 1, groupe 1 → port 2 ; `copy` : port 1).

Sur les 492 cellules de la campagne v6, ce modèle reproduit l'écart final de la calibration à 1,2 µV près, sans
aucune erreur de signe.

## Variantes (même instance, donc même tirage de variations de fabrication)

| Variante | Ce qui change | Prédiction |
|---|---|---|
| `ref` | rien : rejoue le N0 de la campagne | identique au bit près au N0 de la campagne |
| `rev` | dans chaque couche, les unités d'entraînement en ordre inverse | mêmes mots, même signe final |
| `rr` | dans chaque couche, les unités entrelacées slot par slot | mêmes mots, même signe final |
| `xnor` | même circuit, entraîné pour x0 xnor x1 (`specs/xnor3.json`) | mêmes mots, même signe final que XOR3 |
| `mask_or_g1` | la cellule `or` n'est pas entraînée sur son groupe 1 (port 2 jamais écrit) | écart(or) diminué de n2·D2 |
| `mask_out` | la cellule `out` n'est pas entraînée | écart(out) = écart0 |

Les deux premières testent l'indépendance à l'ordre (le théorème réseau) sur la clé. `xnor` teste si la clé dépend
de la fonction apprise. Les masques testent une clé qui dépend de l'entraînement reçu (le « défi »).

## Instances (choisies sur la calibration seule, avant toute simulation)

Instances XOR3 réussies sans bruit (K0 held) dans la campagne v6 :

| Instance | Pourquoi | Bits dont l'inversion est prédite |
|---|---|---|
| XOR3_87342 | les deux masques inversent un bit | `mask_or_g1` : c2_0 (+4,55 → −3,57 mV) ; `mask_out` : c3_0 (−2,00 → +3,41 mV) |
| XOR3_63563 | marge sous bruit ; `mask_out` inverse un bit | `mask_out` : c3_0 (−2,74 → +2,68 mV) |
| XOR3_15785 | `mask_or_g1` inverse un bit | `mask_or_g1` : c2_0 (+4,23 → −3,86 mV) |
| XOR3_10738 | témoin, marge sous bruit | aucune |

Sur les 6 instances XOR3 qui ont de la marge sous bruit, les masques ne prédisent qu'une inversion sur 12 cellules
masquées. Sur les 37 instances réussies sans bruit, 17 ont au moins une inversion prédite.

## Sous bruit

Une passe bruitée (graine de bruit 10·graine + 4, différente des passes N1 à N3 de la campagne) pour `rr` et
`mask_out` sur XOR3_63563, `rr` et `xnor` sur XOR3_10738. Un signe n'est prédit que si |écart final| > 0,5 mV
(deux fois le plus grand écart bruité/non bruité observé dans la campagne, 0,23 mV) ; sinon abstention.

## Verdicts

Par passe : (1) les mémoires avant toute écriture sont celles du N0 de la campagne au bit près (même tirage de
fabrication) ; (2) les mots d'entraînement sont ceux prédits ; (3) le signe final de chaque cellule est celui prédit.
Une passe est **held** si tout est conforme, **refuted** sinon.

## Fichiers

- `PREDICTIONS.json` (sha256 dans `PREDICTIONS.sha256`, écrit avant le lancement ; heure dans
  `PREDICTIONS.written_at`) ; `calib/` : les fichiers de calibration copiés depuis les branches `evidence/`.
- `exp_driver.py` (une passe), `batch.py` (les 25 passes, 4 à la fois), `compare.py` (verdicts).
- `runs/` : une dossier par passe, son journal, `STATUS.json`.

## Reproduire

    python3 -I predict.py PREDICTIONS.json XOR3_87342 XOR3_63563 XOR3_15785 XOR3_10738
    python3 -I batch.py runs
    python3 -I compare.py runs RESULTS.json

Prérequis : ngspice 42 (sha256 820658…, le paquet Ubuntu 24.04 `42+ds-3build1`), Python 3.13.18, numpy 2.3.5,
le PDK SKY130 au commit 1232782c dans `research/circuit/pdk`, le dépôt kernel-R au commit 37bb119.

## Ce que ces expériences ne testent pas

Silicium ; température, tension et process (27 °C, typique) ; bruit des transistors (bruit injecté seulement) ;
la sécurité de la clé (sa prévisibilité à partir de la calibration est justement ce qu'on teste ici, et c'est aussi
une surface d'attaque).
