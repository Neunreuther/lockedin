# Plan : lockedin V1

Basé sur `SPEC.md`. Chaque étape finit par une vérification et un commit local ; aucun push sans ton accord.

## Étape 1 : préparer le repo
- Ajouter `data/` au `.gitignore`, avant toute photo.
- Créer le projet `uv` (Python 3.14) avec les dépendances de la spec, pytest et ruff.
- **Vérif :** l'installation passe, la webcam donne une image et Mirage se charge.

## Étape 2 : tester Mirage (décisif)
- Écrire `scripts/take_samples.py` (petit ajout à la spec) pour prendre les photos rangées par état.
- **À toi :** prendre les 40 photos, plus 8 d'essai, en variant lumière et posture.
- Trouver le bon formulaire Mirage sur les 8 photos d'essai : son format exact n'est pas documenté dans le paquet installé.
- Mesurer sur les 40 autres avec `scripts/try_mirage.py` : réussite par état, fausses alertes, temps par image.
- **Stop :** je te montre les résultats. Si un seuil de la spec est raté, on décide ensemble avant de continuer.

## Étape 3 : la logique, sans caméra
- `session.py` : transformer les états en décrochages (seuils, fusion, `unknown`).
- `scoring.py` : note, temps de concentration moyen, conseil de pause.
- `storage.py` : sauvegarder, relire et supprimer une session.
- **Vérif :** tests écrits d'abord, cas limites de la spec compris.

## Étape 4 : une vraie session
- `camera.py`, `detector.py` et la commande `start` : une image toutes les 2 s, une photo par décrochage.
- `Ctrl+C` ou une erreur libère la webcam et sauvegarde la session.
- **Vérif :** session de 5 min avec les trois décrochages provoqués.

## Étape 5 : le dashboard
- Note géante, frise cliquable, photos, conseil de pause ; commandes `show` et `delete`.
- **Stop :** tu valides le visuel, puisqu'il portera la vidéo.

## Étape 6 : valider la V1
- **À toi :** une session d'une heure, en notant tes décrochages à la main.
- Comparer avec la frise, ajuster les durées, puis refaire une session si elles ont changé.
- Vérifier le mode hors ligne et la suppression, puis compléter le README.

## Risques
- **Regard détourné :** c'est le signal le plus incertain, d'où le test en étape 2.
- **Python 3.14 :** récent ; si OpenCV bloque, je te propose une version antérieure.
- **PC ralenti :** je mesure la charge processeur en étape 4 ; si elle gêne, on espace les images.
