# Évaluation RAG

Le corpus synthétique Northline Systems comprend 12 documents originaux et 48 questions, dont 36 avec réponse et 12 sans réponse. Les annotations indiquent le document pertinent et, quand le format le permet, la page ou la section.

La référence lexicale compte les termes communs entre la question et les chunks. La recherche sémantique compare les vecteurs normalisés avec FAISS. Recall@K, Precision@K et MRR sont calculés sur les 36 questions annotées pertinentes. La métrique de correspondance de phrase et l'identification des sources sont des vérifications déterministes. Une revue humaine distincte est nécessaire pour évaluer toutes les affirmations.

## Recherche mesurée

| Mesure | Lexicale | FAISS et MiniLM multilingue |
|---|---:|---:|
| Recall@1 | 86,11 % | 83,33 % |
| Recall@3 | 94,44 % | 97,22 % |
| Recall@5 | 97,22 % | 97,22 % |
| Precision@1 | 86,11 % | 83,33 % |
| Precision@3 | 31,48 % | 32,41 % |
| Precision@5 | 19,44 % | 19,44 % |
| MRR | 0,9123 | 0,8970 |

## Mode extractif mesuré

Les paramètres sont Top-K 4 et un seuil de similarité de 0,42. Les 48 réponses ont utilisé le mode extractif. Sur les 36 questions avec réponse, 31 contiennent la phrase attendue et 32 citent un passage annoté pertinent. Les références numérotées détectées sont valides. Le système s'abstient sur 8 questions sans réponse sur 12. Le temps moyen de réponse de ce run est de 25,37 ms. Ce temps est mesuré après le chargement du modèle.

## Génération avec Qwen2.5 1.5B

Ollama 0.12.6 a exécuté les 48 questions sur CPU avec le prompt v2. Il n'y a eu aucun recours au fournisseur extractif pendant ce run.

| Mesure | Valeur |
|---|---:|
| Réponses contenant la phrase attendue | 32/36 (88,89 %) |
| Questions avec une citation de la source annotée | 32/36 (88,89 %) |
| Validité formelle des références sur les réponses produites | 100 % |
| Refus sur les questions sans réponse | 9/12 (75 %) |
| Latence moyenne | 2,53 s |

La revue de trois cas confirme les limites de la vérification par identifiant. La réponse « Two days per week » reprend le quota présent à la page 1 de la politique de télétravail. La réponse française sur les repas reprend le plafond de 180 MAD présent à la page 2 de la politique de remboursement. En revanche, à une question sur le solde individuel de congés, le modèle a affirmé que le solde était nul. La politique fictive donne des règles générales et ne fournit aucun solde personnel. Ce cas et deux autres questions sans réponse ont produit une réponse au lieu d'un refus.

Les données de Qwen sont dans [results.json](results.json) et celles du fournisseur extractif dans [extractive.json](extractive.json). Les questions et les politiques ont été conçues ensemble. Les résultats lexicaux peuvent donc refléter le recouvrement de vocabulaire du corpus fictif.
