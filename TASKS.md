# Suivi

- Flask, API, interface, modèle SQLite, contrôle d'accès, ingestion et pipeline RAG implémentés.
- Python 3.12.13 installé dans un environnement isolé. Pytest a exécuté 17 tests avec succès, 87 % de couverture globale, un test Ollama ignoré lors de cette exécution. Les rapports XML sont sous `reports/`.
- Flask vérifié sur `127.0.0.1:8092`. Le smoke test a validé health, readiness, le build attendu et le frontend. Le navigateur a vérifié la connexion et la navigation sur sept vues, puis la largeur mobile.
- Corpus synthétique créé et rendu pour vérification. Mesures lexicales enregistrées sur les 48 questions. Téléchargement du modèle sémantique en cours.
- Docker Desktop a répondu sur le moteur Linux. La roue PyTorch CPU Linux a été téléchargée et vérifiée. Construction de l'image complète en cours.
- Jenkins 2.580.2 répond sur le port 8080. Le job `DocuMind-AI` est créé avec Pipeline script from SCM, branche `main` et chemin `Jenkinsfile`. Le premier build reste à lancer.
- Autorisation de publication reçue pour `wissalelhaydani/DocuMind` et `wissalhid/documind-ai`. Audit des fichiers Git avant le push.
