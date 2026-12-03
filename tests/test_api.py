from io import BytesIO

from app.rag import REFUSAL

ROOT = "/api/v1"


def upload(client, headers, content=b"Remote work policy permits two days remotely.", filename="policy.txt", **fields):
    return client.post(ROOT + "/documents/upload", headers=headers,
                       data={"files": (BytesIO(content), filename), **fields})


def test_health_and_errors(app):
    client = app.test_client()
    assert client.get("/api/health").json["status"] == "ok"
    assert client.get("/api/ready").json["status"] == "ready"
    assert b"DocuMind AI" in client.get("/").data
    assert client.get(ROOT + "/documents").status_code == 401
    assert client.post(ROOT + "/auth/login", json={}).status_code == 403
    token = client.get(ROOT + "/auth/session").json["csrf"]
    assert client.post(ROOT + "/auth/login", headers={"X-CSRF-Token": token}, json={}).status_code == 400
    response = client.post(ROOT + "/auth/login", headers={"X-CSRF-Token": token},
                           json={"email": "admin@example.test", "password": "incorrect"})
    assert response.status_code == 401
    assert "script-src 'self'" in client.get("/").headers["Content-Security-Policy"]
    assert b".innerHTML" not in client.get("/static/app.js").data


def test_ingestion_chat_and_analytics(authenticate):
    client, headers = authenticate()
    response = upload(client, headers, filename="../../policy.txt")
    assert response.status_code == 201
    document = response.json["documents"][0]
    assert document["status"] == "Indexed"
    assert document["filename"] == "policy.txt"
    doc_id = document["id"]
    assert upload(client, headers).status_code == 400
    assert upload(client, headers, filename="policy.html").status_code == 400
    assert upload(client, headers, content=b"x" * 1025).status_code == 400
    assert client.get(f"{ROOT}/documents/{doc_id}/download").headers["Content-Disposition"].startswith("attachment")
    assert client.post(f"{ROOT}/documents/{doc_id}/reindex", headers=headers).status_code == 200
    conversation = client.post(ROOT + "/conversations", headers=headers, json={"title": "Remote work"}).json
    path = f"{ROOT}/conversations/{conversation['id']}"
    assert client.patch(path, headers=headers, json={"title": "Policies"}).json["title"] == "Policies"
    question = {"conversation_id": conversation["id"], "question": "Remote work policy"}
    response = client.post(ROOT + "/chat", headers=headers, json=question)
    assert response.status_code == 201
    answer = response.json
    assert "two days" in answer["answer"] and answer["sources"][0]["document_id"] == doc_id
    assert client.post(ROOT + "/feedback", headers=headers, json={"message_id": answer["id"], "value": 1}).status_code == 204
    dashboard = client.get(ROOT + "/analytics").json
    assert dashboard["indexed"] == dashboard["answered"] == dashboard["positive_feedback"] == 1
    assert client.delete(f"{ROOT}/documents/{doc_id}", headers=headers).status_code == 204
    assert client.get(ROOT + "/documents").json == []
    assert client.get(path + "/messages").json[0]["sources"][0]["document_id"] is None
    assert client.post(ROOT + "/chat", headers=headers, json=question).json["answer"] == REFUSAL
    assert client.delete(path, headers=headers).status_code == 204
    assert client.post(ROOT + "/auth/logout", headers=headers).status_code == 204
    assert client.get(ROOT + "/auth/me").status_code == 401


def test_collection_and_conversation_isolation(authenticate):
    admin, ah = authenticate()
    member, mh = authenticate("MEMBER")
    viewer, vh = authenticate("VIEWER")
    collection = member.post(ROOT + "/collections", headers=mh, json={"name": "Private"}).json["id"]
    document = upload(member, mh, collection_id=str(collection)).json["documents"][0]["id"]
    conversation = member.post(ROOT + "/conversations", headers=mh, json={"title": "Private notes"}).json["id"]
    assert viewer.get(ROOT + "/documents").json == []
    assert viewer.get(f"{ROOT}/documents/{document}").status_code == 404
    assert admin.get(f"{ROOT}/conversations/{conversation}/messages").status_code == 404
    assert upload(viewer, vh).status_code == 403
    assert viewer.get(ROOT + "/settings").status_code == 403
    user_id = viewer.get(ROOT + "/auth/me").json["id"]
    assert admin.post(f"{ROOT}/collections/{collection}/members", headers=ah, json={"user_id": user_id}).status_code == 204
    assert viewer.get(f"{ROOT}/documents/{document}").status_code == 200
    assert viewer.delete(f"{ROOT}/documents/{document}", headers=vh).status_code == 404
    chat = viewer.post(ROOT + "/conversations", headers=vh, json={"title": "Shared docs"}).json["id"]
    result = viewer.post(ROOT + "/chat", headers=vh, json={"conversation_id": chat, "question": "Remote work policy",
                                                         "collection_id": collection + 1}).json
    assert result["answer"] == REFUSAL


def test_settings_and_user_admin(authenticate):
    client, headers = authenticate()
    initial = client.get(ROOT + "/settings").json
    assert client.put(ROOT + "/settings", headers=headers, json={**initial, "overlap": 120}).status_code == 400
    assert client.put(ROOT + "/settings", headers=headers, json={**initial, "top_k": 5}).json["top_k"] == 5
    payload = {"email": "other@example.test", "password": "another-test-password", "role": "VIEWER"}
    created = client.post(ROOT + "/users", headers=headers, json=payload)
    assert created.status_code == 201
    assert client.post(ROOT + "/users", headers=headers, json=payload).status_code == 409
    updated = client.patch(f"{ROOT}/users/{created.json['id']}", headers=headers, json={"role": "MEMBER"})
    assert updated.status_code == 200 and updated.json["role"] == "MEMBER"
