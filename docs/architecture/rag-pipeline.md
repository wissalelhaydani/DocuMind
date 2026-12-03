# Pipeline RAG

1. L'API limite les formats, la taille et le nombre de fichiers. Le SHA-256 évite les doublons pour un même propriétaire.
2. Le parseur conserve les pages PDF et les titres Word. Les fichiers texte sont décodés en UTF-8. Les PDF sans texte signalent l'absence d'OCR.
3. Le tokenizer sélectionne des fenêtres chevauchantes avec priorité aux fins de paragraphes et de phrases. La taille réelle est plafonnée par le modèle et ses jetons spéciaux.
4. Sentence Transformers encode les lots sur CPU et normalise les vecteurs. La transaction SQLite enregistre ensemble les chunks et leurs vecteurs.
5. Les droits, la collection et les identifiants explicites réduisent le périmètre avant la recherche. FAISS utilise le produit scalaire de vecteurs normalisés. Le résidu d'index local est reconstruit en cas de changement de périmètre ou d'identifiants.
6. Ollama reçoit les extraits dans des données JSON délimitées et retourne une réponse structurée avec les rangs cités. L'application valide ces rangs avant d'afficher les références. Le fournisseur extractif restitue les passages avec leur numéro. Une réponse sans citation valide est remplacée par le message d'insuffisance.
7. L'application enregistre les sources, la configuration, le mode et les temps mesurés. L'inspecteur indique le rang et la similarité cosinus. Une similarité mesure une proximité sémantique.

Le changement du modèle d'embeddings nécessite la réindexation des documents. Les documents déjà indexés utilisent leurs chunks existants après un changement de taille ou de chevauchement jusqu'à leur réindexation.
