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

| Mesure | Premier contrôle, avant correction | Même jeu, après | Second contrôle, questions neuves |
|---|---:|---:|---:|
| Réponses justes | 13/16 | 11/16 | 10/10 |
| Questions sans réponse refusées | 2/4 | 4/4 | 10/10 |
| Réponses fausses ou incomplètes affichées | 5/20 | 2/20 | 0/20 |

Temps médian : 11 à 13 s par question, avec un modèle 7B local sur Mac.

**Comment lire ce tableau**

- Le premier contrôle a révélé un défaut : l'assistant répondait parfois à côté au lieu de refuser.
  Une règle a été ajoutée, réglée sur d'autres questions.
- L'assistant est devenu plus prudent. Il affiche moins d'erreurs, mais refuse aussi quelques
  questions dont il a la réponse.
- Les deux premières colonnes ne sont pas strictement comparables : quatre questions de ce jeu ont
  été précisées, durcies ou remplacées entre les deux passages.
- Le second contrôle a été passé une seule fois. Ses questions sont plus simples, souvent un seul
  chiffre à trouver : **10/10 ne veut pas dire que l'assistant est fiable à 100 %**. Sur ses 10
  refus, 2 viennent de la nouvelle règle.
- Une réponse est « juste » si elle contient les chiffres ou les mots attendus.

Le détail de chaque réponse est dans [`evals/results`](evals/results).

### Erreurs connues

- **Décès d'un enfant** : la bonne ligne (dix jours) est affichée, mais la réponse parle d'autre chose.
- **Heures complémentaires** : la réponse oublie les 12 premières heures du mois, sans sursalaire.
- **Congé de maternité pour des jumeaux** : la réponse donne le maximum (19 semaines) sans la règle
  de base (17).
- **Date de paiement du salaire** : comptée juste, car le bon chiffre est présent, mais la phrase
  mélange deux règles.
- **Refus en trop** : chèques-repas périmés, certificat médical, retenue pour une avance, salaire
  garanti en cas de maladie.

Il faut donc lire l'extrait affiché avant d'utiliser une réponse.

## Fonctionnement

1. **Textes** : 40 pages officielles converties en Markdown, tableaux compris.
2. **Recherche** : par mots et par sens, puis un second modèle classe les meilleurs passages.
3. **Réponse** : le modèle désigne des numéros de ligne. Le code affiche la ligne originale, donc
   une citation ne peut pas être déformée.
4. **Contrôle** : la réponse est bloquée si un chiffre est absent des pages citées, ou si les lignes
   citées parlent d'un autre sujet que la question.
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
uv run python -m evals.harness --split controle  # 20 questions, environ 5 minutes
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
