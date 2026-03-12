def test_chat_webapp_route_serves_html(client):
    response = client.get("/app")
    assert response.status_code == 200, response.text
    assert "text/html" in response.headers.get("content-type", "")
    assert "Pulse Forge Frontend" in response.text
