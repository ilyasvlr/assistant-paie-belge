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

## Ce que le contrôle ne détecte pas

Il vérifie que les chiffres existent dans les pages citées, pas que la phrase a le bon sens. Un
chiffre exact tiré d'une page voisine peut donc passer. C'est la cause des deux refus manqués.

## Mesure

Dix questions ont servi aux réglages et vingt au contrôle. Le système n'a pas été modifié pour
corriger les erreurs vues au contrôle. Une seule règle a été ajoutée ensuite : les préavis spéciaux
(contre-préavis, pension, motif grave) ne passent plus par le calcul général. Elle ne concerne
aucune des trente questions.

Si le projet continue, il faudra écrire de nouvelles questions de contrôle, puis essayer un modèle
de langage plus grand. La recherche trouve déjà la bonne page.
