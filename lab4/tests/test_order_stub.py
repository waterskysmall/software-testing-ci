"""Stub 版单测：自己写假实现，不依赖 unittest.mock，聚焦状态验证（R1-R6）。"""
import pytest

from app.order.service import OrderError, OrderService


class StubInventory:
    """只要能被 service 调用即可，不关心内部实现"""

    def __init__(self, ok=True):
        self.ok = ok
        self.called = False

    def reserve(self, sku, qty):
        self.called = True
        return self.ok


class StubNotify:
    def __init__(self, fail=False):
        self.fail = fail
        self.sent = []

    def send(self, user_id, text):
        if self.fail:
            raise ConnectionError("boom")
        self.sent.append((user_id, text))
        return True


def test_place_order_success():
    notify = StubNotify(False)
    svc = OrderService(StubInventory(True), notify)
    r = svc.place_order("u1", "SKU-1", 2, 10.0)
    assert r == {"status": "created", "notified": True, "total": 20.0}
    assert len(notify.sent) == 1


def test_out_of_stock():
    notify = StubNotify(False)
    svc = OrderService(StubInventory(False), notify)
    with pytest.raises(OrderError, match="out of stock"):
        svc.place_order("u1", "SKU-1", 1, 10.0)
    assert notify.sent == []


def test_notify_failure_does_not_block_order():
    req = StubNotify(fail=True)
    svc = OrderService(StubInventory(True), req)
    r = svc.place_order("u1", "SKU-1", 1, 10.0)
    assert r == {"status": "created", "notified": False, "total": 10.0}
    assert req.sent == []


def test_qty_must_be_positive():
    inv = StubInventory(True)
    notify = StubNotify(False)
    svc = OrderService(inv, notify)
    with pytest.raises(OrderError, match="qty must be positive"):
        svc.place_order("u1", "SKU-1", 0, 10.0)
    assert inv.called is False
    assert notify.sent == []


def test_negative_qty_rejected():
    inv = StubInventory(True)
    notify = StubNotify(False)
    svc = OrderService(inv, notify)
    with pytest.raises(OrderError, match="qty must be positive"):
        svc.place_order("u1", "SKU-1", -3, 10.0)
    assert inv.called is False
    assert notify.sent == []


def test_decimal_unit_price_total_calculation():
    notify = StubNotify(False)
    svc = OrderService(StubInventory(True), notify)
    r = svc.place_order("u2", "SKU-2", 3, 5.5)
    assert r == {"status": "created", "notified": True, "total": 16.5}
    assert len(notify.sent) == 1
    assert notify.sent[0][0] == "u2"
    assert "16.50" in notify.sent[0][1]


def test_zero_unit_price_order_created():
    notify = StubNotify(False)
    svc = OrderService(StubInventory(True), notify)
    r = svc.place_order("u3", "SKU-FREE", 2, 0.0)
    assert r == {"status": "created", "notified": True, "total": 0.0}
    assert len(notify.sent) == 1
    assert "0.00" in notify.sent[0][1]


def test_notify_failure_preserves_decimal_total():
    notify = StubNotify(fail=True)
    svc = OrderService(StubInventory(True), notify)
    r = svc.place_order("u4", "SKU-4", 4, 2.25)
    assert r == {"status": "created", "notified": False, "total": 9.0}
    assert notify.sent == []
