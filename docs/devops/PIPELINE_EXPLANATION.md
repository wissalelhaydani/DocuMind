# Les huit étapes Jenkins

| Étape | Objectif et commande | Entrée → sortie | Condition d'échec |
|---|---|---|---|
| Checkout | `checkout scm` récupère GitHub | SCM → révision et tag | SCM inaccessible ou paramètres invalides |
| Install Dependencies | `py -3.12 -m venv` puis `pip install` | Requirements → environnement de test | Python ou installation indisponible |
| Unit Tests | `python -m pytest` | Code → JUnit et couverture | Pytest renvoie un code non nul |
| Docker Build | `docker build` | Source + commit → image étiquetée | Construction ou inspection échouée |
| Docker Push | `docker login --password-stdin`, `docker push` | Credentials + image → tag du registre | Accès ou publication échouée |
| Docker Pull | `docker pull`, `docker image inspect` | Tag du registre → image locale vérifiée | Accès échoué ou ID différent |
| Deploy | `scripts/deploy.ps1` appelle `docker run` | Image vérifiée + volume → conteneur | Port occupé, nom incompatible ou lancement échoué |
| Health Check | `scripts/smoke_test.py`, `python -m app.rag_probe` | Conteneur → état HTTP, identité du build et test RAG selon configuration | Timeout, HTTP ou version incorrecte, Ollama configuré mais indisponible, réponse du probe invalide |

Les actions finales publient les rapports et suppriment la configuration Docker temporaire du build. Le travail de déploiement conserve un volume dédié et refuse le remplacement d'un conteneur qui ne porte pas le label DocuMind.

Les résultats réellement observés sont consignés dans la [matrice académique](../academic-compliance.md). Un build local et un smoke test manuel constituent des vérifications distinctes du pipeline Jenkins.
