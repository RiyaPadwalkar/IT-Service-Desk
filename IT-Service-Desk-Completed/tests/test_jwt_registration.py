def test_jwt_login_returns_token_and_protects_api(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "employee@example.com", "password": "Employee@123"},
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["token_type"] == "Bearer"
    assert payload["access_token"]
    assert client.get("/api/auth/me").status_code == 200


def test_employee_registration_requires_admin_approval(client, admin_client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Pending Employee",
            "email": "pending@example.com",
            "password": "Pending@123",
        },
    )
    assert response.status_code == 201
    assert response.get_json()["user"]["approval_status"] == "pending"

    login = client.post(
        "/api/auth/login",
        json={"email": "pending@example.com", "password": "Pending@123"},
    )
    assert login.status_code == 403

    pending = admin_client.get("/api/admin/registrations/pending")
    assert pending.status_code == 200
    registrations = pending.get_json()["registrations"]
    user_id = next(item["id"] for item in registrations if item["email"] == "pending@example.com")

    approve = admin_client.patch(f"/api/admin/registrations/{user_id}/approve")
    assert approve.status_code == 200
    assert approve.get_json()["user"]["approval_status"] == "approved"

    login = client.post(
        "/api/auth/login",
        json={"email": "pending@example.com", "password": "Pending@123"},
    )
    assert login.status_code == 200
    assert login.get_json()["access_token"]


def test_admin_can_reject_registration(client, admin_client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Rejected Employee",
            "email": "rejected@example.com",
            "password": "Rejected@123",
        },
    )
    assert response.status_code == 201
    user_id = response.get_json()["user"]["id"]

    reject = admin_client.patch(f"/api/admin/registrations/{user_id}/reject")
    assert reject.status_code == 200
    assert reject.get_json()["user"]["approval_status"] == "rejected"

    login = client.post(
        "/api/auth/login",
        json={"email": "rejected@example.com", "password": "Rejected@123"},
    )
    assert login.status_code == 403
