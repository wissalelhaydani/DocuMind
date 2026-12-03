# Démonstration et portfolio

## Démonstration de l'application

1. Initialiser le compte et le corpus via `python -m scripts.seed_demo`, ou créer un compte puis importer `data/demo_documents/remote-work.pdf`.
2. Se connecter, ouvrir **Overview** et **Knowledge Base**. Capturer la connexion, les KPI, le formulaire d'import, la ligne **Indexed** et l'aperçu des chunks.
3. Ouvrir **AI Assistant**, choisir la collection **Northline Systems** et demander « How many days per week can eligible staff work remotely? ». Après apparition de la réponse, cliquer sur sa référence et capturer la réponse, le panneau **Source inspector**, la page et le passage.
4. Demander « Quel est le plafond par repas en déplacement ? », puis « Can employees claim reimbursement for a second home office? ». Consigner le mode et la réponse observés. Cette dernière question a produit un refus lors de l'évaluation.
5. Lancer une évaluation avec `--record`, actualiser le navigateur et capturer **RAG Analytics** et **Evaluation**. Capturer le terminal Pytest et la sortie du smoke test en gardant les identifiants locaux hors champ.

## Démonstration Jenkins

Après autorisation de publier, pousser une petite modification validée dans GitHub et démarrer un build. Capturer les huit étapes, le détail JUnit, le tag sur Docker Hub, le **Docker Pull**, le conteneur DocuMind et le résultat du **Health Check**. Sur une branche de démonstration dédiée, ajouter temporairement un test avec `assert False`, lancer un job ciblant cette branche, puis capturer **Unit Tests** en échec et les étapes suivantes ignorées. Garder cette expérience isolée de la branche principale.

## Description GitHub

Local enterprise knowledge assistant built with Flask, multilingual Sentence Transformers, FAISS, Ollama, and an eight-stage Jenkins pipeline.

Topics proposés: `rag`, `flask`, `sentence-transformers`, `faiss`, `ollama`, `jenkins`, `docker`, `pytest`.

## CV

**FR** — Développé un assistant documentaire Flask avec recherche vectorielle multilingue FAISS, citations vérifiables, contrôle d'accès et suite Pytest. Décrit le déploiement Docker dans un pipeline Jenkins en huit étapes.

**EN** — Built a Flask knowledge assistant with multilingual FAISS retrieval, document citations, role-based access and a Pytest suite. Implemented an eight-stage Jenkins pipeline definition for Docker delivery.

## Publication LinkedIn proposée

I built DocuMind AI to explore how teams can find answers in their own documents and verify the evidence behind each response. The project combines a Flask application, multilingual embeddings, FAISS retrieval and a source inspector that links responses to the original page or section. I also built a synthetic bilingual evaluation set and defined an eight-stage Jenkins pipeline for the Docker delivery workflow. The demo makes it possible to compare retrieval quality and inspect how the assistant handles questions the documents cannot answer.

## Script vidéo d'environ 100 secondes

| Temps | À l'écran | Voix |
|---|---|---|
| 0–15 s | Connexion et dashboard | “Finding the right paragraph in a pile of internal policies takes time. DocuMind AI lets staff ask a question and inspect the original evidence.” |
| 15–35 s | Import et PDF indexé | “Here I upload a policy from a fictional technology company. The app extracts the text by page, splits it into passages and indexes multilingual embeddings.” |
| 35–60 s | Question, réponse et citation | “I ask how many remote work days are allowed. The assistant retrieves the relevant paragraph, and this citation opens the source inspector with the original page, text and similarity score.” |
| 60–78 s | Question sans réponse et évaluation | “The evaluation includes both answerable questions and questions the corpus cannot answer. I use it to compare lexical and semantic retrieval and review refusal behavior.” |
| 78–105 s | Pytest, Jenkins ou Jenkinsfile | “Pytest runs before any Docker publication. The Jenkins pipeline defines a versioned build, a registry push and pull, deployment and checks for the deployed build.” |
