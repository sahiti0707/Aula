"""R2 dependency-wiring regressions: the demo repository object (not its
internal dicts) and the real mock gateway must be wired into the R2 services."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.adapters.payments.mock_gateway import MockPaymentGateway
from app.modules.certificates.models import CertificateRecord
from app.modules.commerce.models import OrderItemRecord, OrderRecord
from app.modules.demo import constants as ids
from tests.conftest import issue_session

NOW = datetime(2026, 12, 11, 9, 0, tzinfo=UTC)


def test_container_wires_repository_and_gateway(app) -> None:
    c = app.state.container
    assert c.commerce.repository is c.repository
    assert c.commerce.access_repository is c.repository
    assert c.payments.repository is c.repository
    assert c.payments.access_repository is c.repository
    assert c.certificates.repository is c.repository
    assert c.billing.repository is c.repository
    assert isinstance(c.commerce.gateway, MockPaymentGateway)
    assert isinstance(c.payments.gateway, MockPaymentGateway)


def test_public_plans_endpoint(client: TestClient, workspace_url: str) -> None:
    response = client.get(f"{workspace_url}/public/plans")
    assert response.status_code == 200, response.text
    assert len(response.json()["items"]) == 3


def test_billing_subscribe_uses_wired_gateway(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    response = client.post(
        f"{workspace_url}/billing/subscribe",
        headers={**auth, "Idempotency-Key": "sub-wiring-1"},
        json={"plan_code": "growth", "interval": "monthly"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["plan_code"] == "growth"


def test_order_retrieval_uses_wired_repository(
    client: TestClient, auth: dict[str, str]
) -> None:
    repository = client.app.state.container.repository
    order = OrderRecord(
        id="order-wiring-1",
        workspace_id=ids.WORKSPACE_ALPHA,
        course_id=ids.COURSE_FOUNDATIONS,
        user_id=ids.USER_STUDENT,
        status="pending",
        amount_minor=1000,
        tax_minor=0,
        total_minor=1000,
        currency="INR",
        created_at=NOW,
        idempotency_key="seed-wiring-1",
    )
    item = OrderItemRecord(
        id="item-wiring-1",
        order_id=order.id,
        course_id=order.course_id,
        amount_minor=1000,
        currency="INR",
    )
    repository.create_order(order, item, "pay-wiring-1")

    response = client.get(
        f"/api/v1/public/orders/{order.id}?workspace_id={ids.WORKSPACE_ALPHA}",
        headers=auth,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == order.id
    assert "access_granted" in body


def test_certificate_verification_uses_wired_repository(
    client: TestClient, workspace_url: str
) -> None:
    repository = client.app.state.container.repository
    repository.create_certificate(
        CertificateRecord(
            id="cert-wiring-1",
            workspace_id=ids.WORKSPACE_ALPHA,
            course_id=ids.COURSE_FOUNDATIONS,
            user_id=ids.USER_STUDENT,
            learner_name="Sam Student",
            course_title="Product Engineering Foundations",
            serial="AULA-TEST-1",
            verification_code="verify-me-123",
            issued_at=NOW,
        )
    )
    response = client.get(f"{workspace_url}/public/certificates/verify/verify-me-123")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["valid"] is True
    assert body["learner_name"] == "Sam Student"


def test_certificate_list_requires_wired_repository(
    client: TestClient, workspace_url: str
) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    response = client.get(f"{workspace_url}/certificates", headers=owner)
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert isinstance(items, list)
    assert all("verification_code" in item for item in items)
