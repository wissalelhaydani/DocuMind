# Matrice de conformité

| Exigence | Preuve dans le dépôt | Vérification |
|---|---|---|
| Application Flask, factory et blueprints | `app/__init__.py`, `app/api.py`, `wsgi.py` | Voir le smoke test dans le suivi |
| SQLite et permissions | `app/models.py`, `app/services.py` | Scénarios Pytest de partage et d'isolation |
| Ingestion et sources | `app/rag.py`, `data/demo_documents/` | Corpus généré, tests d'extraction et de citation |
| Recherche multilingue et Ollama | `app/rag.py`, `tests/test_real_rag.py` | Voir le rapport d'évaluation et le suivi |
| Pytest, JUnit et couverture | `tests/`, `pytest.ini`, `Jenkinsfile` | Voir le suivi |
| Docker et persistance | `Dockerfile`, `compose.yaml`, `scripts/deploy.ps1` | Voir le suivi |
| Git et GitHub | Dépôt Git local, guide Jenkins | Publication GitHub soumise à autorisation |
| Jenkins Checkout | `checkout scm` | Exécution Jenkins à effectuer après configuration SCM |
| Jenkins Install Dependencies | `py -3.12 -m venv`, `pip install` | Exécution Jenkins à effectuer |
| Jenkins Unit Tests | Pytest arrête le pipeline en cas d'échec | Exécution Jenkins à effectuer |
| Jenkins Docker Build | Construction avec version et commit | Exécution Jenkins à effectuer |
| Jenkins Docker Push | Jeton Docker Hub via Jenkins Credentials | Publication soumise à autorisation et credentials |
| Jenkins Docker Pull | Pull du tag publié et vérification de l'ID | Dépend de la publication |
| Jenkins Deploy | Conteneur dédié et volume persistant | Dépend du pull |
| Jenkins Health Check | HTTP, identité du build, probe RAG selon configuration | Dépend du déploiement |

La référence pour les commandes et conditions d'échec est le [guide du pipeline](devops/PIPELINE_EXPLANATION.md). Les preuves locales se trouvent dans le [suivi](../TASKS.md).
