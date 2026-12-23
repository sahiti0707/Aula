"""End-to-end R2 checkout and demo-payment workflow tests."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.adapters.payments.mock_gateway import MockPaymentGateway
from app.modules.demo import constants as ids
from tests.conftest import issue_session

WS = ids.WORKSPACE_ALPHA
COURSE = ids.COURSE_FOUNDATIONS
STUDENT = ids.USER_STUDENT


def _checkout(client: TestClient, auth: dict[str, str], key: str = "ck-1") -> dict:
    response = client.post(
        f"/api/v1/public/checkout?workspace_id={WS}",
        headers={**auth, "Idempotency-Key": key},
        json={"course_id": COURSE},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _pay(client: TestClient, auth: dict[str, str], order_id: str) -> dict:
    response = client.post(
        f"/api/v1/public/orders/{order_id}/demo-pay?workspace_id={WS}", headers=auth
    )
    assert response.status_code == 200, response.text
    return response.json()


def _post_event(client: TestClient, event: dict) -> object:
    raw = json.dumps(event, separators=(",", ":")).encode()
    signature = MockPaymentGateway().sign(raw)
    return client.post(
        "/api/v1/public/payments/webhook",
        headers={"X-Webhook-Signature": signature},
        content=raw,
    )


def _purchase_grants(client: TestClient) -> list:
    repository = client.app.state.container.repository
    return [
        grant
        for grant in repository.access_grants.values()
        if grant.source_type == "purchase"
        and grant.course_id == COURSE
        and grant.user_id == STUDENT
    ]


def test_checkout_creates_order(client: TestClient, auth: dict[str, str]) -> None:
    order = _checkout(client, auth)
    assert order["id"]
    assert order["status"] == "pending"
    repository = client.app.state.container.repository
    stored = repository.get_order(order["id"])
    assert stored is not None
    assert stored.course_id == COURSE
    assert stored.workspace_id == WS


def test_checkout_is_idempotent(client: TestClient, auth: dict[str, str]) -> None:
    first = _checkout(client, auth, "same-key")
    second = _checkout(client, auth, "same-key")
    assert first["id"] == second["id"]
    repository = client.app.state.container.repository
    assert len(repository.orders) == 1


def test_demo_payment_processes_valid_event(
    client: TestClient, auth: dict[str, str]
) -> None:
    order = _checkout(client, auth)
    result = _pay(client, auth, order["id"])
    assert result["eventId"]
    assert result["order"]["status"] == "paid"


def test_successful_payment_grants_access(
    client: TestClient, auth: dict[str, str]
) -> None:
    order = _checkout(client, auth)
    result = _pay(client, auth, order["id"])
    assert result["order"]["access_granted"] is True
    repository = client.app.state.container.repository
    grants = _purchase_grants(client)
    assert len(grants) == 1
    assert grants[0].status == "active"
    assert repository.find_access_grant(WS, COURSE, STUDENT, repository.clock.now()) is not None


def test_duplicate_payment_event_does_not_duplicate_grant(
    client: TestClient, auth: dict[str, str]
) -> None:
    order = _checkout(client, auth)
    event = {
        "event_id": "evt-dup-1",
        "type": "payment.captured",
        "payment_id": "pay-dup-1",
        "order_id": order["id"],
        "status": "captured",
    }
    first = _post_event(client, event)
    assert first.status_code == 200, first.text
    assert first.json()["duplicate"] is False

    second = _post_event(client, event)
    assert second.status_code == 200, second.text
    assert second.json()["duplicate"] is True

    assert len(_purchase_grants(client)) == 1


def test_invalid_webhook_signature_does_not_grant_access(
    client: TestClient, auth: dict[str, str]
) -> None:
    order = _checkout(client, auth)
    event = {
        "event_id": "evt-bad-sig",
        "type": "payment.captured",
        "payment_id": "pay-bad-sig",
        "order_id": order["id"],
        "status": "captured",
    }
    raw = json.dumps(event, separators=(",", ":")).encode()
    response = client.post(
        "/api/v1/public/payments/webhook",
        headers={"X-Webhook-Signature": "not-a-valid-signature"},
        content=raw,
    )
    assert response.status_code == 401
    assert _purchase_grants(client) == []


def test_refund_webhook_revokes_purchase_grant(
    client: TestClient, auth: dict[str, str]
) -> None:
    order = _checkout(client, auth)
    _pay(client, auth, order["id"])

    repository = client.app.state.container.repository
    paid = repository.get_order(order["id"])
    assert paid is not None and paid.payment_id
    assert _purchase_grants(client)[0].status == "active"

    refund_event = {
        "event_id": "evt-refund-1",
        "type": "payment.refunded",
        "payment_id": paid.payment_id,
        "order_id": order["id"],
        "status": "refunded",
    }
    response = _post_event(client, refund_event)
    assert response.status_code == 200, response.text

    assert repository.get_order(order["id"]).status == "refunded"
    assert _purchase_grants(client)[0].status == "revoked"


def _refund(client: TestClient, headers: dict[str, str], order_id: str) -> object:
    return client.post(
        f"/api/v1/public/orders/{order_id}/refund?workspace_id={WS}", headers=headers
    )


def test_direct_refund_revokes_access(client: TestClient, auth: dict[str, str]) -> None:
    order = _checkout(client, auth)
    _pay(client, auth, order["id"])
    assert _purchase_grants(client)[0].status == "active"

    response = _refund(client, auth, order["id"])
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "refunded"

    repository = client.app.state.container.repository
    assert repository.get_order(order["id"]).status == "refunded"
    assert _purchase_grants(client)[0].status == "revoked"


def test_direct_refund_rejects_other_student(
    client: TestClient, auth: dict[str, str]
) -> None:
    order = _checkout(client, auth)
    other = issue_session(client, ids.USER_SECOND_STUDENT)
    response = _refund(client, other, order["id"])
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"


def test_direct_refund_is_not_repeatable(
    client: TestClient, auth: dict[str, str]
) -> None:
    order = _checkout(client, auth)
    _pay(client, auth, order["id"])
    first = _refund(client, auth, order["id"])
    assert first.status_code == 200, first.text
    second = _refund(client, auth, order["id"])
    assert second.status_code == 409


def test_direct_refund_requires_paid_order(
    client: TestClient, auth: dict[str, str]
) -> None:
    order = _checkout(client, auth)
    response = _refund(client, auth, order["id"])
    assert response.status_code == 409
