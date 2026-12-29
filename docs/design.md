# Choix techniques

| Problème rencontré | Choix |
|---|---|
| Trois tableaux de préavis presque identiques, seul le titre change | Le titre et l'en-tête sont répétés dans chaque morceau de tableau |
| Le modèle a donné 13 semaines au lieu de 9 pour une démission | `src/preavis.py` lit le tableau sans modèle |
| Le modèle a remplacé « ouvrier » par « employé » dans une citation | Il donne un numéro de ligne, le code recopie la ligne |
| Un chiffre de la réponse n'était pas dans l'extrait affiché | Chaque chiffre doit figurer dans une ligne affichée, sinon refus |
| Le modèle ignore parfois la fin d'un long contexte | Fenêtre de 8 192 jetons dans le `Modelfile`, 4 résultats au maximum |

## Recherche

Bonne page trouvée en premier, sur les 16 questions de contrôle :

| Méthode | En premier | Parmi les résultats |
|---|---:|---:|
| Sens seul | 13/16 | 16/16 |
| Sens et mots | 14/16 | 16/16 |
| Sens, mots et reclassement | **16/16** | 16/16 |

SQLite suffit pour environ 400 morceaux : aucun serveur de base de données à gérer.

## Refuser au bon moment

Au premier contrôle, l'assistant a donné un taux de précompte tiré d'une page sur un autre congé.
Le chiffre existait, mais pas pour cette question. Deux solutions ont été comparées sur les
questions de réglage, où trois réponses étaient hors sujet :

| Solution | Bloquées | Bonnes réponses perdues | Temps |
|---|---:|---:|---:|
| Le modèle de langage relit sa réponse | 1/3 | 0 | 3 à 8 s |
| Le modèle de recherche note les lignes citées | **3/3** | 1 | presque nul |

La seconde est retenue : en paie, se taire vaut mieux que se tromper. Le seuil est fixe et choisi
sur peu d'exemples. Au contrôle, il provoque aussi des refus en trop.

Limite : la règle vérifie que les lignes citées concernent la question, pas que la phrase les
résume bien.

## Mesure

| Jeu | Questions | Rôle |
|---|---:|---|
| D et R | 28 | Réglages |
| T | 20 | Premier contrôle. Déjà vu, il sert à repérer les régressions |
| C | 20 | Second contrôle, passé après la règle des refus |

Après le premier passage du jeu T, une relecture a corrigé cinq questions : D07, T05, T09, T10 et
T18. Le résultat d'origine est conservé dans `evals/results/test-premier-passage.md`.

Prochaine étape utile : un modèle de langage plus grand, mesuré sur un nouveau jeu de questions.
