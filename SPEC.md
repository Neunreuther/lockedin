# Spec : lockedin (V1)

Statut : validée

## Objectif

Une app locale qui fait pour le deep work ce que l'Apple Watch fait pour le sommeil : tu lances une session, la webcam t'observe en silence, tu arrêtes, et tu découvres ton analyse.

- **Utilisateur :** Alex d'abord, puis les spectateurs d'une vidéo YouTube et de shorts.
- **Pourquoi :** un projet fun à présenter, qui montre ce que de petits modèles de vision savent faire en local.

### Parcours

1. Je lance une session avec une commande.
2. Je travaille. L'app ne me dérange jamais.
3. J'arrête avec `Ctrl+C`. Le dashboard s'ouvre dans mon navigateur.
4. Je comprends en 5 secondes quand j'ai décroché, et à cause de quoi.

## Fonctionnement

### Détection

L'app lit le visage environ 3 fois par seconde et cherche un téléphone une fois par seconde. Elle en tire un seul état. Si plusieurs s'appliquent, le premier de ce tableau l'emporte.

| État | Signification | Comment | Devient un décrochage après |
|---|---|---|---|
| `absent` | personne sur le siège | aucun visage ni personne assez grands | 15 s |
| `phone` | téléphone visible | YOLOX, score ≥ 0,25 | 4 s |
| `away` | tête tournée | angle de plus de 20° | 10 s |
| `down` | regard baissé (téléphone caché, feuille…) | paupières, médiane sur 8 s ≥ 0,30 | 8 s |
| `focused` | aucun des cas ci-dessus | | jamais |
| `unknown` | caméra ou analyse en échec, PC en veille | | jamais |

- Le dashboard n'affiche « téléphone » que si l'app l'a vu. Sinon, il affiche « regard baissé ».
- Un décrochage commence à la première image concernée, pas au moment où le seuil est franchi.
- Deux décrochages de même type séparés de moins de 5 s n'en font qu'un.
- Un écart trop court pour devenir un décrochage compte comme du focus.
- Sans mesure pendant plus de 5 s (PC en veille, par exemple), le temps passe en `unknown`.
- Ces durées sont des valeurs de départ, regroupées dans `config.py`. On les ajustera après de vraies sessions.

### Photos

Une seule photo est gardée par décrochage, prise au moment où le seuil est franchi. Toutes les autres images restent en mémoire le temps de l'analyse, puis sont jetées.

### Note sur 100

`note = 100 × temps de focus ÷ (durée de la session − temps unknown)`, arrondie à l'entier.

Exemple : 60 min de session, 6 min de téléphone et 3 min d'absence donnent 85.

S'il n'y a aucun temps exploitable, le dashboard affiche « pas assez de données » au lieu d'une note.

### Conseil de pause

- Une **période de focus** est le temps entre deux décrochages, ou entre un décrochage et le début ou la fin de la session. Celles de moins de 5 min sont ignorées. Un trou `unknown` de 5 s ou plus coupe aussi une période.
- Le **temps de concentration moyen** est la moyenne de ces périodes sur les 10 dernières sessions, celle-ci comprise.
- Le conseil propose une pause 5 min avant cette moyenne, avec un minimum de 15 min. Exemple : « Tu tiens environ 35 min. Prévois une pause à 30 min. »
- Sans période de 5 min ou plus, le dashboard indique qu'il manque de données.

### Dashboard

Une page HTML locale, en français, qui affiche dans cet ordre :

1. la note sur 100, en très gros ;
2. la frise de la session, une couleur par état, avec une légende ;
3. la photo, l'heure, la durée et la cause d'un décrochage quand on clique sur son bloc ;
4. le conseil de pause et le temps de concentration moyen.

## Stack technique

- **Python 3.14**, géré avec `uv` (tous deux déjà installés)
- **opencv-python** : lecture de la webcam et exécution des modèles
- **Modèles** (dans `models/`, hors de Git) : YOLOX (36 Mo, personne et téléphone), YuNet (0,23 Mo, visage) et Face Landmarker (3,8 Mo, paupières et tête)
- **cactus-compute 4.3.1** : Mirage, gardé **provisoirement** pour filmer les tests de la vidéo. L'app ne l'utilise pas, et il sera retiré de la version finale.
- **Jinja2** : génération du dashboard, avec du CSS et du JavaScript sans framework ni CDN
- **pytest** et **ruff** : tests et qualité du code

Pas de serveur ni de base de données : chaque session est un dossier contenant un fichier JSON et ses photos.

## Commandes

Elles seront créées pendant l'implémentation.

```bash
uv sync                                  # installer
uv run lockedin start                    # lancer une session (Ctrl+C pour arrêter)
uv run lockedin show                     # rouvrir le dernier dashboard
uv run lockedin delete <session-id>      # supprimer une session et ses photos
uv run python scripts/take_samples.py     # prendre les photos de test
uv run python scripts/try_mirage.py data/samples   # tester Mirage sur des photos
uv run pytest                            # tests
uv run ruff check .                      # lint
uv run ruff format .                     # format
```

## Structure du projet

```
src/lockedin/
  cli.py          → commandes start, show, delete
  config.py       → durées et réglages
  camera.py       → lecture de la webcam
  gaze.py         → visage : paupières et orientation de la tête
  detector.py     → les signaux des modèles donnent un état
  session.py      → les états deviennent des décrochages
  scoring.py      → note, temps moyen, conseil de pause
  storage.py      → lecture et écriture des sessions
  dashboard.py    → génération de la page HTML
  templates/      → modèle du dashboard
scripts/          → prise des photos de test et test de Mirage
tests/            → tests automatiques
data/             → sessions, photos et échantillons (jamais sur Git)
```

Seuls `gaze.py` et `detector.py` connaissent les modèles. On pourra donc en changer sans toucher au reste.

## Style de code

Code et noms en anglais, textes affichés en français. Types partout, fonctions courtes, calculs séparés de la caméra et des fichiers.

```python
@dataclass(frozen=True)
class Distraction:
    kind: State
    start_s: float
    end_s: float


def focus_score(session: Session) -> int | None:
    """Return the share of observed time spent focused, from 0 to 100."""
    observed_s = session.duration_s - sum(u.end_s - u.start_s for u in session.unknown)
    if observed_s <= 0:
        return None
    distracted_s = sum(d.end_s - d.start_s for d in session.distractions)
    return round(100 * (observed_s - distracted_s) / observed_s)
```

## Tests

- **Automatiques (pytest) :** `session.py`, `scoring.py` et `storage.py`, y compris les cas limites (session vide, seuil exact, décrochage en cours à l'arrêt, caméra perdue). Ils tournent sans webcam ni Mirage, avec un faux détecteur.
- **Dashboard :** un test génère la page à partir d'une session d'exemple et vérifie la note, les blocs et l'absence d'URL externe.
- **Modèles :** mesurés à part avec les scripts `try_*.py` sur de vraies photos, et `record_scenes.py` sur des scènes filmées.
- **Manuel :** une vraie session d'une heure avant de déclarer la V1 terminée.

## Choix des modèles

Mirage seul n'a pas atteint les seuils fixés (téléphone et regard ratés, trop lent). Les tests et leurs limites sont racontés dans `docs/journal.md`.

Les seuils actuels viennent de quelques photos et d'une minute par scène. Ils restent à confirmer sur de nouvelles sessions.

## Limites

**Toujours**
- Garder les images sur le PC. Le seul accès réseau de l'app est le téléchargement initial des modèles.
- Ignorer `data/` dans Git avant de prendre la moindre photo.
- Libérer la webcam et sauvegarder la session à l'arrêt, même après une erreur.
- Lancer les tests et le lint avant chaque commit.

**Demander avant**
- Ajouter une dépendance ou un deuxième modèle.
- Changer la formule de la note ou le format des sessions.
- Rendre le repo public ou choisir une licence.

**Jamais**
- Envoyer une image, une note ou une statistique à un service externe, même par une bibliothèque (c'est pourquoi `mediapipe` est exclu).
- Enregistrer la vidéo en continu.
- Mettre sur Git des photos ou des données de session.

## Critères de succès

- [ ] Sur une vraie session d'une heure, les quatre types de décrochage, provoqués volontairement et notés à la main, apparaissent dans la frise à 10 s près.
- [ ] Sur cette session, il y a au plus 2 faux décrochages.
- [ ] Alex trouve la note juste en revoyant les photos.
- [ ] Le dashboard s'ouvre moins de 5 s après l'arrêt.
- [ ] Chaque décrochage a exactement une photo, et aucune autre image n'est écrite sur le disque.
- [ ] Une fois les modèles téléchargés, une session complète fonctionne sans Internet.
- [ ] Supprimer une session efface aussi ses photos.
- [ ] Une fois les plans de la vidéo tournés, Mirage est retiré : dépendance `cactus-compute`, code et scripts `try_mirage.py` et `try_presence.py`. Le journal et l'historique Git en gardent la trace.

## Hors périmètre (plus tard)

- **Réactions en direct quand le téléphone sort :** la V1 observe en silence.
- **Analyse des clics et de l'activité à l'écran :** la V1 se limite à la caméra.
- **Notifications de pause pendant la session :** même raison, le conseil arrive à la fin.
- **Écran de progression entre sessions :** la V1 n'affiche que le temps moyen.
- **Bouton pause :** viendra avec une vraie interface. En V1, toute absence de plus de 15 s baisse la note ; pour une vraie pause, on arrête la session et on en relance une.
- **Deuxième écran ou carnet :** la V1 suppose un seul écran. Regarder ailleurs plus de 10 s compte comme un regard détourné.
- **Comptes et multi-utilisateur :** inutile pour un usage personnel.

La production de la vidéo elle-même ne fait pas partie de ce projet logiciel.

## Questions ouvertes

Aucune pour l'instant.
