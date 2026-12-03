# Architecture système

Le navigateur charge une interface Jinja2 et communique avec Flask via Fetch. Les blueprints séparent les routes de service des routes métier. La session signée identifie le compte. Les mutations exigent un jeton CSRF et les droits sont vérifiés dans l'API.

SQLite conserve les originaux, les métadonnées, les vecteurs, les conversations et la configuration. Un volume Docker conserve ces données, l'index FAISS et le cache de modèles. Un seul processus Gunicorn sert quatre threads avec SQLite en mode WAL. Les accès à l'index FAISS sont synchronisés dans ce processus.

La recherche traite uniquement les documents sélectionnés après contrôle d'accès. Ollama reçoit les passages retenus, la question et le prompt de génération. Le fournisseur extractif fonctionne sans serveur LLM. Le pipeline Jenkins déploie une image vérifiée par identifiant et interroge le conteneur sur son port hôte.
