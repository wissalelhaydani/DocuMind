# Modèle relationnel

```mermaid
erDiagram
    roles ||--o{ users : grants
    users ||--o{ collections : owns
    collections ||--o{ collection_members : grants
    users ||--o{ collection_members : receives
    users ||--o{ documents : owns
    collections o|--o{ documents : contains
    documents ||--o{ document_chunks : contains
    users ||--o{ conversations : owns
    conversations ||--o{ messages : contains
    messages ||--o{ message_sources : cites
    documents o|--o{ message_sources : resolves
    messages ||--o| feedback : receives
    evaluation_runs ||--o{ evaluation_results : yields
    users o|--o{ audit_logs : acts
    rag_configurations {
        int id PK
        json values
        datetime created
    }
```

SQLite applique les clés étrangères à chaque connexion. Les couples propriétaire et nom de collection, propriétaire et SHA-256, ainsi que les adhésions sont uniques. La suppression d'un document supprime ses chunks et rend nul le lien des citations enregistrées. Les instantanés de preuves restent associés à la conversation privée. Un déploiement traitant des données sensibles doit définir comment supprimer ces instantanés lors d'une purge.
