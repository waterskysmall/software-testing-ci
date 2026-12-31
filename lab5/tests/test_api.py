"""实验 5：接口断言脚本（严格依据 facts.md / openapi.json 生成）

规则：
- 只断言 facts.md（来源于 openapi.json）中出现的字段；表外字段一律不出现
- 每条失败必须能归因到 用例 / 系统 / 环境 三类之一
- 不修改被测代码 app/api.py
"""
from decimal import Decimal, ROUND_HALF_UP

import pytest
import requests

BASE = "http://127.0.0.1:5050"

PRODUCT_KEYS = {"id", "name", "price", "stock", "status"}
ORDER_KEYS = {"order_id", "product_id", "quantity", "amount", "state"}
ERROR_KEYS = {"code", "message"}


def _is_strict_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _expected_amount(price, quantity):
    return float(
        (Decimal(str(price)) * Decimal(quantity)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    )


def _assert_product_schema(item):
    assert isinstance(item, dict)
    assert set(item.keys()) == PRODUCT_KEYS
    assert _is_strict_int(item["id"])
    assert isinstance(item["name"], str)
    assert _is_number(item["price"])
    assert _is_strict_int(item["stock"])
    assert item["status"] in ("on", "off")


def _assert_order_schema(order):
    assert isinstance(order, dict)
    assert set(order.keys()) == ORDER_KEYS
    assert _is_strict_int(order["order_id"])
    assert _is_strict_int(order["product_id"])
    assert _is_strict_int(order["quantity"])
    assert _is_number(order["amount"])
    assert order["state"] == "created"


def _assert_error_schema(body, expected_code):
    assert isinstance(body, dict)
    assert set(body.keys()) == ERROR_KEYS
    assert body["code"] == expected_code
    assert isinstance(body["message"], str) and len(body["message"]) > 0


@pytest.fixture(autouse=True)
def _reset_server_state():
    """每条用例前调用 /api/_reset 复位服务端库存/订单/自增 ID（依据 F21）。"""
    try:
        r = requests.post(BASE + "/api/_reset", timeout=5)
        assert r.status_code == 200 and r.json() == {"ok": True}
    except requests.RequestException as e:
        pytest.fail("被测服务未启动或 5050 不可达：%s" % e)


# 依据事实表：F02, F03, F04, F05, F06, F07, F08
def test_list_products_ok():
    r = requests.get(BASE + "/api/products", timeout=5)
    assert r.status_code == 200
    body = r.json()
    assert set(body.keys()) == {"total", "items"}
    assert _is_strict_int(body["total"])
    assert isinstance(body["items"], list)
    assert body["total"] == len(body["items"])
    assert body["total"] > 0
    for item in body["items"]:
        _assert_product_schema(item)


# 依据事实表：F01, F02, F03, F08
def test_list_products_filter_status_on():
    r = requests.get(BASE + "/api/products", params={"status": "on"}, timeout=5)
    assert r.status_code == 200
    body = r.json()
    assert set(body.keys()) == {"total", "items"}
    assert body["total"] == len(body["items"])
    assert body["total"] >= 1
    for item in body["items"]:
        _assert_product_schema(item)
        assert item["status"] == "on"


# 依据事实表：F01, F02, F03, F08
def test_list_products_filter_status_off():
    r = requests.get(BASE + "/api/products", params={"status": "off"}, timeout=5)
    assert r.status_code == 200
    body = r.json()
    assert set(body.keys()) == {"total", "items"}
    assert body["total"] == len(body["items"])
    assert body["total"] >= 1
    for item in body["items"]:
        _assert_product_schema(item)
        assert item["status"] == "off"


# 依据事实表：F01, F19, F20
def test_list_products_filter_status_invalid():
    r = requests.get(BASE + "/api/products", params={"status": "unknown"}, timeout=5)
    assert r.status_code == 400
    _assert_error_schema(r.json(), "E_PARAM")


# 依据事实表：F04, F05, F06, F07, F08, F09
def test_product_detail_ok():
    r = requests.get(BASE + "/api/products/1", timeout=5)
    assert r.status_code == 200
    body = r.json()
    _assert_product_schema(body)
    assert body["id"] == 1


# 依据事实表：F09, F19, F20
def test_product_detail_404():
    r = requests.get(BASE + "/api/products/999", timeout=5)
    assert r.status_code == 404
    _assert_error_schema(r.json(), "E_NOT_FOUND")


# 依据事实表：F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18
def test_create_order_happy_path_and_get_order():
    prod = requests.get(BASE + "/api/products/1", timeout=5).json()
    initial_stock = prod["stock"]
    price = prod["price"]

    r = requests.post(BASE + "/api/orders", json={"product_id": 1, "quantity": 2}, timeout=5)
    assert r.status_code == 200
    order = r.json()
    _assert_order_schema(order)
    assert order["product_id"] == 1
    assert order["quantity"] == 2
    assert order["amount"] == _expected_amount(price, 2)
    assert order["state"] == "created"

    get_r = requests.get(f"{BASE}/api/orders/{order['order_id']}", timeout=5)
    assert get_r.status_code == 200
    fetched = get_r.json()
    _assert_order_schema(fetched)
    assert fetched == order

    prod_after = requests.get(BASE + "/api/products/1", timeout=5).json()
    assert prod_after["stock"] == initial_stock - 2


# 依据事实表：F10, F11, F12, F13, F14, F15, F16
def test_create_order_quantity_boundary_1():
    prod = requests.get(BASE + "/api/products/1", timeout=5).json()
    r = requests.post(BASE + "/api/orders", json={"product_id": 1, "quantity": 1}, timeout=5)
    assert r.status_code == 200
    order = r.json()
    _assert_order_schema(order)
    assert order["quantity"] == 1
    assert order["amount"] == _expected_amount(prod["price"], 1)


# 依据事实表：F10, F11, F12, F13, F14, F15, F16
def test_create_order_quantity_boundary_99():
    # 选用库存 100 的商品 4（price=0.125）测试合法上边界 quantity=99
    prod = requests.get(BASE + "/api/products/4", timeout=5).json()
    r = requests.post(BASE + "/api/orders", json={"product_id": 4, "quantity": 99}, timeout=5)
    assert r.status_code == 200
    order = r.json()
    _assert_order_schema(order)
    assert order["quantity"] == 99
    assert order["amount"] == _expected_amount(prod["price"], 99)


# 依据事实表：F11, F19, F20
def test_create_order_quantity_below_min_0():
    r = requests.post(BASE + "/api/orders", json={"product_id": 1, "quantity": 0}, timeout=5)
    assert r.status_code == 400
    _assert_error_schema(r.json(), "E_PARAM")


# 依据事实表：F11, F19, F20
def test_create_order_quantity_above_max_100():
    r = requests.post(BASE + "/api/orders", json={"product_id": 1, "quantity": 100}, timeout=5)
    assert r.status_code == 400
    _assert_error_schema(r.json(), "E_PARAM")


# 依据事实表：F10, F11, F19, F20
def test_create_order_missing_required_field():
    r = requests.post(BASE + "/api/orders", json={"product_id": 1}, timeout=5)
    assert r.status_code == 400
    _assert_error_schema(r.json(), "E_PARAM")


# 依据事实表：F10, F11, F19, F20
def test_create_order_invalid_param_type_str():
    r = requests.post(BASE + "/api/orders", json={"product_id": 1, "quantity": "2"}, timeout=5)
    assert r.status_code == 400
    _assert_error_schema(r.json(), "E_PARAM")


# 依据事实表：F10, F11, F19, F20
def test_create_order_invalid_param_type_bool():
    r = requests.post(BASE + "/api/orders", json={"product_id": True, "quantity": 1}, timeout=5)
    assert r.status_code == 400
    _assert_error_schema(r.json(), "E_PARAM")


# 依据事实表：F10, F19, F20
def test_create_order_product_not_found_404():
    r = requests.post(BASE + "/api/orders", json={"product_id": 999, "quantity": 1}, timeout=5)
    assert r.status_code == 404
    _assert_error_schema(r.json(), "E_NOT_FOUND")


# 依据事实表：F08, F10, F19, F20
def test_create_order_off_shelf_409():
    r = requests.post(BASE + "/api/orders", json={"product_id": 3, "quantity": 1}, timeout=5)
    assert r.status_code == 409
    _assert_error_schema(r.json(), "E_OFF_SHELF")


# 依据事实表：F07, F11, F19, F20
def test_create_order_insufficient_stock_409():
    r = requests.post(BASE + "/api/orders", json={"product_id": 2, "quantity": 1}, timeout=5)
    assert r.status_code == 409
    _assert_error_schema(r.json(), "E_NO_STOCK")


# 依据事实表：F17, F19, F20
def test_get_order_not_found_404():
    r = requests.get(BASE + "/api/orders/99999", timeout=5)
    assert r.status_code == 404
    _assert_error_schema(r.json(), "E_NOT_FOUND")


# 依据事实表：F06, F10, F11, F15, F18（缺陷捕获用例：验证 ROUND_HALF_UP 舍入规则）
def test_create_order_amount_round_half_up():
    prod = requests.get(BASE + "/api/products/4", timeout=5).json()
    expected = _expected_amount(prod["price"], 1)  # 0.125 * 1 -> ROUND_HALF_UP -> 0.13
    r = requests.post(BASE + "/api/orders", json={"product_id": 4, "quantity": 1}, timeout=5)
    assert r.status_code == 200
    order = r.json()
    _assert_order_schema(order)
    assert order["amount"] == expected, (
        f"按 openapi ROUND_HALF_UP 规格期望 {expected}，实际返回 {order['amount']}"
    )
