"""实验 3：先用纸面算，再用本文件实测对账（本文件由你补充，可只保留骨架）"""
import pytest

from app.classify import classify_score


@pytest.mark.parametrize("score,expected", [(90, "A"), (89, "B"), (75, "B"), (74, "C"), (60, "C"), (59, "D")])
def test_boundaries(score, expected):
    assert classify_score(score) == expected


def test_retake_cap():
    assert classify_score(95, is_retake=True) == "B"


def test_appeal_upgrade():
    assert classify_score(50, has_appeal=True) == "C"


def test_invalid():
    with pytest.raises(ValueError):
        classify_score(101)


def test_invalid_negative():
    with pytest.raises(ValueError):
        classify_score(-1)


def test_retake_non_a_not_capped():
    assert classify_score(80, is_retake=True) == "B"


def test_appeal_at_max_level_a():
    assert classify_score(95, has_appeal=True) == "A"


def test_appeal_upgrade_b_to_a():
    assert classify_score(80, has_appeal=True) == "A"


def test_retake_and_appeal_combination():
    # 覆盖率 100% 仍易遗漏的跨判定组合：重修封顶(A->B)后叠加申诉上调(B->A)
    assert classify_score(95, is_retake=True, has_appeal=True) == "A"
