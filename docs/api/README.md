# REST API

The namespace is `/api/v1`. Health and readiness are available at `/api/health` and `/api/ready`.

| Area | Paths |
|---|---|
| Session | GET `/auth/session`, POST `/auth/login`, POST `/auth/logout`, GET `/auth/me` |
| Documents | GET `/documents`, POST `/documents/upload`, GET or DELETE `/documents/{id}`, GET `/documents/{id}/download`, POST `/documents/{id}/reindex` |
| Collections | GET or POST `/collections`, POST `/collections/{id}/members` |
| Conversations | GET or POST `/conversations`, PATCH or DELETE `/conversations/{id}`, GET `/conversations/{id}/messages` |
| Assistant | POST `/chat`, POST `/feedback` |
| Metrics | GET `/dashboard/kpis`, GET `/analytics`, GET `/system` |
| Administration | GET or POST `/users`, PATCH `/users/{id}`, GET or PUT `/settings` |

Obtain the session cookie and CSRF token through `GET /auth/session`. Include the cookie and `X-CSRF-Token` in mutations. Login accepts JSON `email` and `password` and rotates the token. Upload sends repeated multipart `files` and optional `category`, `tags`, and `collection_id`. Chat takes `conversation_id`, `question` and optional `collection_id` and `document_ids`. Feedback uses `message_id` and `value` (`1` or `-1`).

Standard failures return `{"error":{"code":403,"message":"..."}}`. Batch upload returns per-file errors alongside documents so one invalid file does not discard successful imports.
