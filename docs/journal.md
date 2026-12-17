# Journal de lockedin

Les étapes du projet, échecs compris, pour préparer la vidéo YouTube.

## L'idée

L'Apple Watch analyse mon sommeil. Et si ma webcam analysait mon deep work ? Je lance une session, elle m'observe en silence, et à la fin j'ai une note de focus sur 100, avec une photo de chaque décrochage.

Règle de départ : tout tourne sur mon PC, aucune image n'en sort.

## Épisode 1 : Mirage, 22 Mo, seul contre tous (17 décembre 2026)

**Le pari :** Mirage, de Cactus Compute, est un modèle de vision de 22 Mo qui décrit des images, détecte des objets et répond à des questions à choix. Peut-il me surveiller à lui seul ?

**Le test :** 48 photos prises avec ma webcam dans quatre situations : concentré, téléphone en main, regard ailleurs, absent. 8 servent aux réglages, 40 à la mesure. Les seuils de réussite étaient écrits avant le test.

**Le résultat :**

| Signal | Résultat sur les 40 photos | Verdict |
|---|---|---|
| Absent | 8/10 reconnues, 0 fausse absence sur 30 | OK, de justesse |
| Téléphone | objet « phone » cité sur 1 photo sur 10 | Raté |
| Regard ailleurs | aucun signal exploitable | Raté |
| Temps par image | 3,5 s en médiane, pour une limite de 2 s | Raté |

**Le moment drôle :** à la question « que fait cette personne ? », Mirage a répondu « elle regarde ailleurs » aux 40 photos. Même quand il n'y avait plus personne sur la chaise.

**Ce qui a été essayé :**
- 12 formulations de la question : les réponses changent à peine d'une photo à l'autre ;
- un seuil de détection plus bas et des images recadrées sur la personne : toujours pas de téléphone sur les photos d'essai ;
- la taille de la personne détectée : c'est ce qui marche pour l'absence.

**Pourquoi, probablement :** Mirage est un généraliste. Il voit ce qui est gros et évident, pas un téléphone dans une main ou une tête un peu tournée. Les photos en 640 × 480 n'aident pas non plus. C'est une hypothèse, pas une preuve.

**La leçon :** tester le point le plus risqué avant de construire l'app. L'échec n'a coûté que deux petits scripts et quelques minutes de photos.

## Épisode 2 : une équipe de spécialistes (17 décembre 2026, en cours)

**L'équipe :** YOLOX (36 Mo) cherche les personnes et les téléphones. YuNet (0,23 Mo) trouve le visage, et la position du nez par rapport aux yeux indique si la tête est tournée. Mêmes 40 photos, règles fixées avant la mesure.

| Signal | Mirage | YOLOX + YuNet |
|---|---|---|
| Regard ailleurs | aucun signal exploitable | 10/10, 0 fausse alerte en « concentré » |
| Absent | 8/10 | 8/10 |
| Téléphone | 1/10 | 0/10 |
| Temps par image | environ 3,4 s | environ 0,1 s |

**La surprise :** le plus petit modèle, environ 100 fois plus léger que Mirage, règle le problème du regard. Il suit l'orientation de la tête, pas les yeux seuls.

**Le mystère :** YOLOX a appris à reconnaître les téléphones, mais n'en voit aucun avec assez de certitude. Téléphone hors champ, trop petit, ou vu de dos dans la main ? À vérifier.

## Épisode 3 : et si le téléphone était un regard vers le bas ? (17 décembre 2026)

**L'idée :** souvent, la webcam ne voit même pas le téléphone. Mais elle voit les yeux se baisser.

**Le modèle :** Face Landmarker, de Google (3,8 Mo). Il mesure à quel point les yeux regardent vers le bas. Sur les photos : tête tournée 10/10, absence 9/10. Pour le regard baissé, avec un seuil de 0,30, il trouve 4 des 8 photos « téléphone » valables, mais aussi 3 photos « concentré » sur 10.

**Le piège :** la bibliothèque MediaPipe envoie des statistiques d'utilisation à Google (pas les images). Repéré après un premier essai, pas avant. Solution : faire tourner les mêmes fichiers avec OpenCV. Les résultats sont presque identiques (0,06 d'écart moyen pour les yeux, 2° pour la tête), et plus rien ne sort du PC.

**La suite :** une photo ne distingue pas un clignement d'un regard baissé. On passe donc à des séquences d'une minute, à 4 mesures par seconde : lecture, clavier, téléphone visible, téléphone caché. Le script n'enregistre que des chiffres.

## Épisode 4 : quatre minutes qui changent tout (17 décembre 2026)

**Le test :** quatre scènes d'une minute devant la webcam, en 1280 × 720 : lire à l'écran, taper un texte, scroller avec le téléphone visible, scroller avec le téléphone caché. Environ 3 mesures par seconde, uniquement des chiffres.

| Scène | Téléphone vu par YOLOX | Paupières, médiane sur 8 s (min à max) |
|---|---|---|
| Lecture | 0/54 | 0,10 à 0,21 |
| Clavier | 0/52 | 0,10 à 0,26 |
| Téléphone visible | **56/58** | 0,12 à 0,17 |
| Téléphone caché | 0/59 | **0,33 à 0,43** |

**Premier retournement :** YOLOX, à 0/10 sur les photos, voit le téléphone 56 fois sur 58. Peut-être grâce à la résolution, ou parce que le téléphone était cette fois bien dans le champ. Les deux ont changé en même temps, donc on ne sait pas.

**Deuxième retournement :** le signal prévu, « yeux baissés », ne sépare rien. C'est le signal « clignement » qui marche : quand on regarde ses genoux, les paupières restent à moitié fermées.

**Pourquoi la durée compte :** un vrai clignement passe vite. La médiane sur 8 secondes l'efface et ne garde que les paupières baissées longtemps. Avec un seuil de 0,30, toutes les fenêtres « téléphone caché » ressortent, et aucune des trois autres scènes.

**À ne pas survendre :**
- une seule minute par scène, une seule personne, un seul éclairage ;
- le signal et son seuil ont été choisis après avoir vu les chiffres. Seules de nouvelles sessions prouveront que ça marche ;
- lire une feuille ou un livre posé devant soi donnerait sans doute le même signal. L'app dira donc « regard baissé », et « téléphone » seulement quand elle le voit.

## Benchmark des modèles

| Modèle | Taille | Temps par image | Absent | Tête tournée | Téléphone visible | Téléphone caché |
|---|---|---|---|---|---|---|
| Mirage | 21,6 Mo | environ 3,4 s | 8/10 | raté | 1/10 (photos) | non testé |
| YOLOX | 35,9 Mo | environ 0,1 s | 8/10 | non prévu pour | 0/10 (photos), **56/58** (scène) | 0/59 |
| YuNet | 0,23 Mo | environ 0,01 s | non mesuré | **10/10** | non prévu pour | non prévu pour |
| Face Landmarker | 3,8 Mo | environ 0,06 s | **9/10** | **10/10** | non prévu pour | **toute la scène** (paupières) |

- Absent et tête tournée : 10 photos chacun. Téléphone : 10 photos, dont 2 à écarter après vérification, puis des scènes d'une minute.
- Mirage n'a pas été testé sur les scènes : la comparaison sur le téléphone n'est donc équitable que sur les photos.
- Le temps de Face Landmarker comprend YuNet, qui lui trouve le visage. Son 9/10 en absence a été mesuré avec la bibliothèque MediaPipe, pas encore avec la version OpenCV.

## Plans à filmer

- La prise des photos de test, avec les bips.
- Le tableau de résultats où tout tombe dans la colonne « away ».
- La comparaison des tailles et des résultats des quatre modèles.
- Les quatre scènes, avec les courbes des paupières côte à côte.
