# Assistant paie belge

Pose une question sur les salaires, les congés ou les préavis en Belgique. L'assistant répond à
partir des textes du SPF Emploi et affiche la ligne officielle qui sert de preuve. Sans preuve, il
est conçu pour refuser de répondre. Tout tourne en local, sans service payant.

> Information générale, pas un avis juridique. Seuls les textes légaux font foi.

## Exemple

> **On licencie un travailleur engagé le 1er septembre 2026 qui a 4 mois d'ancienneté. Quel préavis ?**
>
> En cas de licenciement, l'employeur doit respecter un préavis de 1 semaine.
>
> *Source : SPF Emploi, contrats dont l'exécution commence à partir du 1er août 2026, de 0 à moins
> de 6 mois.*

## Résultats

Contrôle sur 20 questions non utilisées pour les réglages, passées une seule fois :

| Mesure | Résultat |
|---|---:|
| Réponses justes | 13/16 |
| Bonne page citée | 16/16 |
| Questions hors sujet refusées | **2/4** |
| Temps médian par question (Mac, modèle 7B local) | 13 s |

Trois des 13 bonnes réponses sont des préavis calculés par le code. Avec le modèle de langage seul,
le score est de 10/13. Une réponse est « juste » si elle contient les chiffres ou les mots attendus.
Le détail est dans [`evals/results`](evals/results).

### Erreurs connues

- **Décès d'un enfant** : la bonne ligne (dix jours) est affichée, mais la réponse parle d'autre chose.
- **Certificat médical** : la réponse oublie la limite de deux fois par an.
- **Retenue sur salaire** : la réponse ne donne pas le maximum d'un cinquième.
- **Précompte sur le double pécule** : l'assistant donne un taux qui concerne les vacances seniors.
- **Âge de la pension** : il reprend « 65 ans », cité en passant dans une page sur le préavis, au
  lieu de refuser.
- **Date de paiement du salaire** (question de réglage) : comptée juste, car le bon chiffre est
  présent, mais la phrase mélange deux règles.

Il faut donc lire l'extrait affiché avant d'utiliser une réponse.

## Fonctionnement

1. **Textes** : 40 pages officielles converties en Markdown, tableaux compris.
2. **Recherche** : par mots et par sens, puis un second modèle classe les meilleurs passages.
3. **Réponse** : le modèle désigne des numéros de ligne. Le code affiche la ligne originale, donc
   une citation ne peut pas être déformée.
4. **Contrôle** : un chiffre absent des pages citées bloque la réponse.
5. **Préavis** : le code lit directement le bon tableau. S'il manque la date d'engagement, il la
   demande.

Les choix et les essais ratés sont expliqués dans [`docs/design.md`](docs/design.md).

## Lancer le projet

Il faut [uv](https://docs.astral.sh/uv/), [Ollama](https://ollama.com) et environ 6 Go de disque.

```bash
ollama pull qwen2.5-coder:7b
ollama create assistant-paie-belge -f Modelfile
uv sync
uv run python -m src.ingest
uv run uvicorn src.api:app
```

Ouvrir ensuite http://127.0.0.1:8000.

```bash
uv run pytest                                # tests, sans modèle de langage
uv run python -m evals.harness --split test  # mesure complète, environ 6 minutes
```

## Limites

- Les textes datent du 29 décembre 2026. `uv run python -m src.fetch` les met à jour.
- Pas de barèmes sectoriels, de calcul du net ni de précompte.
- Le calcul du préavis ne couvre pas les contrats commencés avant 2014.
- Les questions et réponses attendues viennent des textes officiels, mais aucun spécialiste de la
  paie ne les a encore validées.

## Sources

Textes : [SPF Emploi, Travail et Concertation sociale](https://emploi.belgique.be), réutilisés avec
mention de la source selon ses
[conditions d'utilisation](https://emploi.belgique.be/fr/conditions-dutilisation). L'adresse exacte
figure en tête de chaque fichier de `corpus/`. Ce projet n'est pas lié au SPF Emploi.

Projet d'Ilyas ([@ilyasvlr](https://github.com/ilyasvlr)), développé avec l'aide d'outils d'IA.
