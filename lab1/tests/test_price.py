"""实验 1：基于 SPEC.md 编写的单元测试（共 16 条有效断言，每条都可能因实现缺陷而失败）。

判定有效的三条标准：
1) 断言基于 SPEC.md，不是基于代码实现；
2) 断言能因为某处缺陷而失败（写 assert True / 只判类型都不算）；
3) 断言包含预期值，不是只判"不抛异常"。
"""
import pytest

from app.price import apply_discount, calc_tax, final_price


class TestApplyDiscount:
    def test_regular(self):
        # SPEC §1: rate 是折扣力度而非折后价，100 元打 10% 折 => 100 * (1 - 0.10) = 90.00
        assert apply_discount(100, 0.10) == pytest.approx(90.00)

    def test_boundary_rate_zero(self):
        # SPEC §1: rate=0 合法端点，等于原价（同时覆盖整数输入）
        assert apply_discount(100, 0) == pytest.approx(100.00)

    def test_boundary_rate_max(self):
        # SPEC §1: rate=0.30 合法上限，100 * (1 - 0.30) = 70.00
        assert apply_discount(100, 0.30) == pytest.approx(70.00)

    def test_invalid_rate_over_max(self):
        # SPEC §1: rate > 0.30 必须抛 ValueError
        with pytest.raises(ValueError):
            apply_discount(100, 0.31)

    def test_invalid_amount_negative(self):
        # SPEC §1: amount < 0 必须抛 ValueError
        with pytest.raises(ValueError):
            apply_discount(-1, 0.1)
        with pytest.raises(ValueError):
            apply_discount(-0.01, 0)

    def test_rounding_half_up(self):
        # SPEC §1: 0.125 按 ROUND_HALF_UP 四舍五入保留 2 位小数 => 0.13（可暴露截断或银行家舍入）
        assert apply_discount(0.125, 0) == pytest.approx(0.13)

    def test_boundary_amount_zero(self):
        # SPEC §1: 边界示例 0 元 => 0.0
        assert apply_discount(0, 0.10) == pytest.approx(0.0)

    def test_invalid_rate_negative(self):
        # SPEC §1: rate < 0 必须抛 ValueError
        with pytest.raises(ValueError):
            apply_discount(100, -0.01)


class TestCalcTax:
    def test_general(self):
        # SPEC §2: general 税率 0.13，100 * 0.13 = 13.00
        assert calc_tax(100, "general") == pytest.approx(13.00)

    def test_agri(self):
        # SPEC §2: agri 税率 0.09，100 * 0.09 = 9.00
        assert calc_tax(100, "agri") == pytest.approx(9.00)

    def test_service(self):
        # SPEC §2: service 税率 0.06，20 * 0.06 = 1.20
        assert calc_tax(20, "service") == pytest.approx(1.20)

    def test_unknown_category(self):
        # SPEC §2 & §4: 未知品类及大小写不匹配均抛 ValueError，错误信息含 "unknown category"
        with pytest.raises(ValueError, match="unknown category"):
            calc_tax(100, "luxury")
        with pytest.raises(ValueError, match="unknown category"):
            calc_tax(100, "General")

    def test_invalid_amount_negative(self):
        # SPEC §2: calc_tax 中 amount < 0 必须抛 ValueError
        with pytest.raises(ValueError):
            calc_tax(-1, "general")


class TestFinalPrice:
    def test_member_minus_five(self):
        # SPEC §3: 先折后税再减 5 元：100*(1-0.10)=90.00，税 90*0.13=11.70，90+11.70-5=96.70
        assert final_price(100, 0.10, "general", is_member=True) == pytest.approx(96.70)

    def test_member_not_below_zero(self):
        # SPEC §3: 会员减 5 元后若为负按 0 计：3 + 3*0.06 - 5 = -1.82 => 0.0
        assert final_price(3, 0.0, "service", is_member=True) == pytest.approx(0.0)

    def test_tax_is_on_discounted_price(self):
        # SPEC §3: 先打折再计税：80 + 80*0.13 = 90.40（若先税后折得 100*0.13+80=93.00）
        assert final_price(100, 0.20, "general", is_member=False) == pytest.approx(90.40)
