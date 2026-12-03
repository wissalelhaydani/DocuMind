# Évaluation RAG

Le corpus synthétique Northline Systems comprend 12 documents originaux et 48 questions, dont 36 avec réponse et 12 sans réponse. Les annotations indiquent le document pertinent et, quand le format le permet, la page ou la section.

La référence lexicale compte les termes communs entre la question et les chunks. La recherche sémantique compare les vecteurs normalisés avec FAISS. Recall@K, Precision@K et MRR sont calculés sur les 36 questions annotées pertinentes. La métrique de correspondance de phrase et l'identification des sources sont des vérifications déterministes. Une revue humaine distincte est nécessaire pour évaluer toutes les affirmations.

## Référence lexicale mesurée

| Mesure | Valeur |
|---|---:|
| Recall@1 | 86,11 % |
| Recall@3 | 94,44 % |
| Recall@5 | 97,22 % |
| Precision@1 | 86,11 % |
| Precision@3 | 31,48 % |
| Precision@5 | 19,44 % |
| MRR | 0,9123 |

Les valeurs brutes sont dans [results.json](results.json). Les questions et les politiques ont été conçues ensemble. Les résultats lexicaux peuvent donc refléter le recouvrement de vocabulaire du corpus fictif.
