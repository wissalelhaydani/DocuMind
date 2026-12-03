# Suivi

- Flask, API, interface, modèle SQLite, contrôle d'accès, ingestion et pipeline RAG implémentés.
- Python 3.12.13 installé dans un environnement isolé. La dernière suite déterministe a réussi 17 tests, avec 86 % de couverture. Le test d'intégration bilingue réel a réussi séparément dans Docker. Les rapports XML locaux sont sous `reports/`.
- Le conteneur local DocuMind est sain sur `127.0.0.1:8092`. Le smoke test a vérifié health, readiness, le build local attendu et le frontend. Le navigateur a vérifié la connexion, la navigation, la largeur mobile, les documents indexés et l'aperçu d'une citation PDF.
- Corpus synthétique de 12 documents créé, rendu et indexé. Évaluations lexicale, sémantique, extractive et Qwen sur 48 questions. Le probe Docker et le contrôle navigateur ont réussi avec une citation Ollama. Le modèle a correctement refusé 9 des 12 questions sans réponse. Les erreurs restantes sont documentées dans le rapport.
- Image Docker locale `documind-ai:verified` construite. Audit effectué sans réseau ni volume monté. L'image s'exécute en UID 10001 et exclut les caches, clés, bases et modèles. Le déploiement local remplace uniquement le conteneur DocuMind et réutilise le volume `documind-ai-data`.
- Le code a été publié sur `main` dans `wissalelhaydani/DocuMind` après contrôle du contenu Git. Les environnements, secrets et données d'exécution sont ignorés.
- Jenkins 2.580.2 répond sur le port 8080. Le job `DocuMind-AI` utilise Pipeline script from SCM, branche `main` et chemin `Jenkinsfile`. Le build nº 4 a réussi Checkout, Install Dependencies, Unit Tests et Docker Build.
- Docker Push a reçu un refus d'authentification de Docker Hub au build nº 4. Docker Pull, Deploy et Health Check ont été ignorés par Jenkins. Le jeton actif Read & Write du compte `wissalhid` doit être mis à jour dans `dockerhub-credentials` avant de relancer. Le déploiement local sur 8092 a été vérifié séparément.
