# Matrice de conformité

| Exigence | Preuve dans le dépôt | Vérification |
|---|---|---|
| Application Flask, factory et blueprints | `app/__init__.py`, `app/api.py`, `wsgi.py` | Interface et endpoints vérifiés en local et via Docker |
| SQLite et permissions | `app/models.py`, `app/services.py` | Scénarios Pytest de partage et d'isolation réussis |
| Ingestion et sources | `app/rag.py`, `data/demo_documents/` | 12 documents indexés avec MiniLM. Citation et page PDF vérifiées dans le navigateur |
| Recherche multilingue et Ollama | `app/rag.py`, `tests/test_real_rag.py` | Test Docker bilingue réussi, Recall@5 de 97,22 % et 9 refus corrects sur 12 questions sans réponse |
| Pytest, JUnit et couverture | `tests/`, `pytest.ini`, `Jenkinsfile` | Jenkins a exécuté 17 tests avec succès et 86 % de couverture |
| Docker et persistance | `Dockerfile`, `compose.yaml`, `scripts/deploy.ps1` | Image locale construite. Volume initialisé puis réutilisé par le conteneur local |
| Git et GitHub | Dépôt Git local et distant | Branche `main` publiée après contrôle des fichiers et récupération réussie par Jenkins |
| Jenkins Checkout | `checkout scm` | Réussi au build nº 4 pour le commit `9a0c26c` |
| Jenkins Install Dependencies | Environnement Python 3.12 et `pip install` | Réussi au build nº 4 avec cache de roues Windows |
| Jenkins Unit Tests | Pytest arrête le pipeline en cas d'échec | Réussi au build nº 4 |
| Jenkins Docker Build | Construction avec version et commit | Réussi au build nº 4. Image locale `wissalhid/documind-ai:4-9a0c26c59f81` |
| Jenkins Docker Push | Jeton Docker Hub via Jenkins Credentials | Échec au build nº 4. Docker Hub a refusé l'authentification |
| Jenkins Docker Pull | Pull du tag publié et vérification de l'ID | Ignoré au build nº 4 après l'échec du push |
| Jenkins Deploy | Conteneur dédié et volume persistant | Ignoré au build nº 4. Le scénario de déploiement a été exécuté séparément en local |
| Jenkins Health Check | HTTP, identité du build, probe RAG selon configuration | Ignoré au build nº 4. Les contrôles HTTP ont réussi séparément sur le conteneur local |

La référence pour les commandes et conditions d'échec est le [guide du pipeline](devops/PIPELINE_EXPLANATION.md). Les preuves locales se trouvent dans le [suivi](../TASKS.md).
