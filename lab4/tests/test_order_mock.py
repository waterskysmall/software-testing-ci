"""Mock 版：验证交互（调用次数与参数），并给出你识别出的"过度 Mock"。"""
from unittest.mock import Mock

import pytest

from app.order.service import OrderError, OrderService


def test_notify_called_once_with_amount():
    inv = Mock()
    inv.reserve.return_value = True
    notify = Mock()
    svc = OrderService(inv, notify)

    svc.place_order("u9", "SKU-2", 3, 5.5)

    inv.reserve.assert_called_once_with("SKU-2", 3)
    notify.send.assert_called_once()
    args, kwargs = notify.send.call_args
    assert args[0] == "u9"
    assert "16.50" in args[1]


def test_overmocked_example_documented():
    """这条不是有效测试，是反面例子：把被测对象自己 mock 掉，等于什么都没测。
    请在你的 overmock.md 里解释它错在哪，并写一条正确版本。
    """
    svc = Mock()
    svc.place_order.return_value = {"status": "created"}
    assert svc.place_order("u1", "S", 1, 1.0)["status"] == "created"


def test_place_order_correct_replacement_for_overmock():
    """对应 test_overmocked_example_documented 的正确写法：只 mock 外部依赖。"""
    inv = Mock()
    inv.reserve.return_value = True
    notify = Mock()
    svc = OrderService(inv, notify)

    r = svc.place_order("u1", "S", 1, 1.0)

    assert r == {"status": "created", "notified": True, "total": 1.0}
    inv.reserve.assert_called_once_with("S", 1)
    notify.send.assert_called_once()
    args, _ = notify.send.call_args
    assert args[0] == "u1"
    assert "1.00" in args[1]


def test_notify_text_formats_two_decimal_places():
    """验证整数单价在通知文案中仍按两位小数格式化（R3、R4）。"""
    inv = Mock()
    inv.reserve.return_value = True
    notify = Mock()
    svc = OrderService(inv, notify)

    svc.place_order("u3", "SKU-9", 2, 10)

    inv.reserve.assert_called_once_with("SKU-9", 2)
    notify.send.assert_called_once()
    args, _ = notify.send.call_args
    assert args[0] == "u3"
    assert "20.00" in args[1]


def test_invalid_qty_does_not_call_inventory_or_notify():
    """验证 qty <= 0 时不调用库存与通知（R1）。"""
    for bad_qty in (0, -5):
        inv = Mock()
        notify = Mock()
        svc = OrderService(inv, notify)
        with pytest.raises(OrderError, match="qty must be positive"):
            svc.place_order("u1", "SKU-1", bad_qty, 10.0)
        inv.reserve.assert_not_called()
        notify.send.assert_not_called()


def test_out_of_stock_does_not_call_notify():
    """验证库存不足时不发送通知（R2）。"""
    inv = Mock()
    inv.reserve.return_value = False
    notify = Mock()
    svc = OrderService(inv, notify)

    with pytest.raises(OrderError, match="out of stock"):
        svc.place_order("u5", "SKU-3", 2, 8.0)

    inv.reserve.assert_called_once_with("SKU-3", 2)
    notify.send.assert_not_called()


def test_notify_connection_error_called_once_no_retry():
    """验证通知超时抛 ConnectionError 时降级返回且不私自重试（R5、R7）。"""
    inv = Mock()
    inv.reserve.return_value = True
    notify = Mock()
    notify.send.side_effect = ConnectionError("sms gateway timeout")
    svc = OrderService(inv, notify)

    r = svc.place_order("u6", "SKU-4", 3, 5.0)

    assert r == {"status": "created", "notified": False, "total": 15.0}
    inv.reserve.assert_called_once_with("SKU-4", 3)
    notify.send.assert_called_once()
