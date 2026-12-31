"""任务 4：审计修正后的 AI 测试（已剔除 3 条幻觉用例，并修正 1 条浮点精确相等断言）。

已剔除的幻觉用例及依据：
- test_ai_case_insensitive_category：SPEC §4 明确不校验 category 大小写，"General" 应抛 ValueError
- test_ai_discount_fifty_percent：SPEC §1 规定 rate 上限为 0.30，0.50 应抛 ValueError
- test_ai_coupon_stacking：SPEC §4 明确不做优惠券叠加，源码亦无 coupon 参数

已修正的断言：
- test_ai_float_exact_and_weak_type -> test_ai_decimal_boundary：移除仅判类型与 == 0.1+0.2，改用 pytest.approx(0.30)
"""
import pytest

from app.price import apply_discount, calc_tax, final_price


# 验证 SPEC §1：200 元打 20% 折 => 160.00
def test_ai_discount_regular():
    assert apply_discount(200, 0.20) == pytest.approx(160.00)


# 验证 SPEC §2：general 品类税率 0.13
def test_ai_tax_general():
    assert calc_tax(200, "general") == pytest.approx(26.00)


# 验证 SPEC §2：agri 品类税率 0.09
def test_ai_tax_agri():
    assert calc_tax(200, "agri") == pytest.approx(18.00)


# 验证 SPEC §3：非会员先折后税（200*0.9=180，税 180*0.09=16.20，总额 196.20）
def test_ai_final_price_agri():
    assert final_price(200, 0.10, "agri", is_member=False) == pytest.approx(196.20)


# 验证 SPEC §1：0.3 元无折扣应为 0.30（使用 pytest.approx 避免二进制浮点误差）
def test_ai_decimal_boundary():
    assert apply_discount(0.3, 0) == pytest.approx(0.30)
