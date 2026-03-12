from tests.conftest import auth_header


def _login(client, email: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/token",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_chat_thread_message_and_read_flow(client, admin_token):
    coach_payload = {
        "email": "chat-coach@example.com",
        "full_name": "Chat Coach",
        "password": "Coach123!",
        "role": "coach",
    }
    member_payload = {
        "email": "chat-member@example.com",
        "full_name": "Chat Member",
        "password": "Member123!",
        "role": "member",
    }
    coach_resp = client.post("/api/v1/users/", json=coach_payload, headers=auth_header(admin_token))
    member_resp = client.post("/api/v1/users/", json=member_payload, headers=auth_header(admin_token))
    assert coach_resp.status_code == 201, coach_resp.text
    assert member_resp.status_code == 201, member_resp.text
    coach = coach_resp.json()
    member = member_resp.json()

    coach_token = _login(client, coach_payload["email"], coach_payload["password"])
    member_token = _login(client, member_payload["email"], member_payload["password"])

    member_contacts = client.get("/api/v1/chat/contacts", headers=auth_header(member_token))
    assert member_contacts.status_code == 200, member_contacts.text
    contacts = member_contacts.json()
    assert any(user["id"] == coach["id"] for user in contacts)
    assert any(user["role"] == "admin" for user in contacts)
    assert all(user["id"] != member["id"] for user in contacts)

    thread_resp = client.post(
        "/api/v1/chat/threads",
        json={"participant_id": coach["id"]},
        headers=auth_header(member_token),
    )
    assert thread_resp.status_code == 200, thread_resp.text
    thread = thread_resp.json()
    assert {thread["participant_one"]["id"], thread["participant_two"]["id"]} == {coach["id"], member["id"]}

    send_resp = client.post(
        f"/api/v1/chat/threads/{thread['id']}/messages",
        json={"content": "Coach, vou chegar 18h para o treino."},
        headers=auth_header(member_token),
    )
    assert send_resp.status_code == 201, send_resp.text
    sent = send_resp.json()
    assert sent["sender"]["id"] == member["id"]

    coach_threads = client.get("/api/v1/chat/threads", headers=auth_header(coach_token))
    assert coach_threads.status_code == 200, coach_threads.text
    coach_thread = coach_threads.json()[0]
    assert coach_thread["unread_count"] == 1
    assert "18h" in coach_thread["last_message_content"]

    messages_resp = client.get(f"/api/v1/chat/threads/{thread['id']}/messages", headers=auth_header(coach_token))
    assert messages_resp.status_code == 200, messages_resp.text
    messages = messages_resp.json()
    assert len(messages) == 1
    assert messages[0]["content"] == "Coach, vou chegar 18h para o treino."

    read_resp = client.post(f"/api/v1/chat/threads/{thread['id']}/read", headers=auth_header(coach_token))
    assert read_resp.status_code == 200, read_resp.text
    assert read_resp.json()["updated"] == 1

    coach_threads_after = client.get("/api/v1/chat/threads", headers=auth_header(coach_token))
    assert coach_threads_after.status_code == 200, coach_threads_after.text
    assert coach_threads_after.json()[0]["unread_count"] == 0


def test_non_participant_cannot_read_thread_messages(client, admin_token):
    coach_payload = {
        "email": "chat-coach-2@example.com",
        "full_name": "Chat Coach 2",
        "password": "Coach123!",
        "role": "coach",
    }
    member_payload = {
        "email": "chat-member-2@example.com",
        "full_name": "Chat Member 2",
        "password": "Member123!",
        "role": "member",
    }
    coach_resp = client.post("/api/v1/users/", json=coach_payload, headers=auth_header(admin_token))
    member_resp = client.post("/api/v1/users/", json=member_payload, headers=auth_header(admin_token))
    assert coach_resp.status_code == 201, coach_resp.text
    assert member_resp.status_code == 201, member_resp.text
    coach = coach_resp.json()

    member_token = _login(client, member_payload["email"], member_payload["password"])
    thread_resp = client.post(
        "/api/v1/chat/threads",
        json={"participant_id": coach["id"]},
        headers=auth_header(member_token),
    )
    assert thread_resp.status_code == 200, thread_resp.text
    thread = thread_resp.json()

    forbidden = client.get(f"/api/v1/chat/threads/{thread['id']}/messages", headers=auth_header(admin_token))
    assert forbidden.status_code == 403
