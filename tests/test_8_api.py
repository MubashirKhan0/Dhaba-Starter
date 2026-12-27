import asyncio

import httpx2

from dhaba import accounts, kitchen, orders, services
from dhaba.api import app

SARA = ("sara", "chai-lover-99")


def call(method: str, url: str, **kwargs) -> httpx2.Response:
    """Send one request to the FastAPI app without opening a port."""

    async def ask() -> httpx2.Response:
        transport = httpx2.ASGITransport(app=app)
        async with httpx2.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            return await client.request(method, url, **kwargs)

    return asyncio.run(ask())


def test_root_serves_the_test_ui():
    response = call("GET", "/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    for marker in [
        'id="auth-form"',
        'id="order-form"',
        'id="my-orders-btn"',
        'id="cook-btn"',
        'id="report-btn"',
        'id="log"',
        "/health",
    ]:
        assert marker in html


def test_api_info_and_docs_still_work():
    info = call("GET", "/api")
    assert info.status_code == 200
    assert info.json()["docs"] == "/docs"
    assert info.json()["ui"] == "/"
    assert call("GET", "/docs").status_code == 200


def test_health_and_menu():
    assert call("GET", "/health").json() == {"status": "ok"}
    response = call("GET", "/menu")
    assert response.status_code == 200
    dishes = {dish["name"]: dish for dish in response.json()}
    assert dishes["chai"]["price"] == 80
    assert len(dishes) == 4


def test_register_rules():
    created = call(
        "POST", "/register", json={"username": "sara", "password": "chai-lover-99"}
    )
    assert created.status_code == 201
    assert created.json() == {"id": 1, "username": "sara"}

    duplicate = call(
        "POST", "/register", json={"username": "sara", "password": "chai-lover-99"}
    )
    assert duplicate.status_code == 409

    short = call("POST", "/register", json={"username": "ali", "password": "123"})
    assert short.status_code == 400


def test_orders_need_a_login():
    assert call("GET", "/my-orders").status_code == 401
    accounts.register(*SARA)
    wrong = call(
        "POST", "/orders", json={"dish": "chai", "quantity": 2}, auth=("sara", "nope-nope")
    )
    assert wrong.status_code == 401


def test_order_and_my_orders():
    accounts.register(*SARA)
    created = call("POST", "/orders", json={"dish": "chai", "quantity": 2}, auth=SARA)
    assert created.status_code == 201
    assert created.json()["total"] == 160
    assert created.json()["status"] == "placed"

    mine = call("GET", "/my-orders", auth=SARA)
    assert mine.status_code == 200
    assert [(o["dish"], o["quantity"]) for o in mine.json()] == [("chai", 2)]

    unknown = call("POST", "/orders", json={"dish": "pizza"}, auth=SARA)
    assert unknown.status_code == 400
    too_many = call("POST", "/orders", json={"dish": "chai", "quantity": 21}, auth=SARA)
    assert too_many.status_code == 400


def test_cook_and_report(monkeypatch):
    sara = accounts.register(*SARA)
    orders.place_order(sara, "chai", 2)

    async def good_payment(order):
        await asyncio.sleep(0)

    async def always_30(client):
        return 30

    monkeypatch.setattr(services, "call_payment_company", good_payment)
    monkeypatch.setattr(kitchen, "delivery_minutes", always_30)

    cooked = call("POST", "/cook", auth=SARA)
    assert cooked.status_code == 200
    body = cooked.json()
    assert body["delivery_minutes"] == 30
    assert [o["status"] for o in body["orders"]] == ["delivered"]

    report = call("GET", "/report", auth=SARA)
    assert report.status_code == 200
    assert report.json()["revenue"] == 160
    assert report.json()["best_seller"] == "chai"
    assert report.json()["orders"] == 1
