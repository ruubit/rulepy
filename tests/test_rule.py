import pandas as pd
import pytest

from rulepy.rule import Rule


def improper_rule_func_no_args():
    pass


def improper_rule_func_var_args_only(*args):
    pass


def improper_rule_func_with_var_args(a, b, *args, c):
    pass


def improper_rule_func_var_kwargs_only(**kwargs):
    pass


def improper_rule_func_with_var_kwargs(c, **kwargs):
    pass


def improper_rule_func_var_args_var_kwargs(*args, **kwargs):
    pass


def improper_rule_func_with_var_args_var_kwargs(a, b, *args, c, **kwargs):
    pass


def rule_func_x_plus_y_positive(x, y):
    """dummy rule func for testing purposes, the actual rule is not important"""
    return x + y > 0


def rule_func_x_times_z_positive(x, z):
    """dummy rule func for testing purposes, the actual rule is not important"""
    return x * z > 0


@pytest.fixture
def x_plus_y_positive_rule():
    return Rule(rule_func_x_plus_y_positive)


@pytest.fixture
def x_plus_y_and_x_times_z_positive_rule():
    return Rule(rule_func_x_plus_y_positive) & Rule(rule_func_x_times_z_positive)


class DummyClass:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z


@pytest.mark.parametrize(
    "improper_rule_func",
    [
        improper_rule_func_no_args,
        improper_rule_func_var_args_only,
        improper_rule_func_with_var_args,
        improper_rule_func_var_kwargs_only,
        improper_rule_func_with_var_kwargs,
        improper_rule_func_var_args_var_kwargs,
        improper_rule_func_with_var_args_var_kwargs,
    ],
)
def test_initialize_rule_improper_rule_func(improper_rule_func):
    with pytest.raises(ValueError):
        Rule(improper_rule_func)


@pytest.mark.parametrize(
    "rule, kwargs, expected",
    [
        (Rule(lambda x: x), {"x": 1}, {"x": 1}),
        (Rule(lambda x, y: None), {"x": 1, "y": 2, "z": 3}, {"x": 1, "y": 2}),
        # Missing kwargs are not handled by the _get_rule_kwargs method
        (Rule(lambda x, y: None), {"x": 1}, {"x": 1}),
        (Rule(lambda x, y: None), {"x": 1, "y": 2}, {"x": 1, "y": 2}),
    ],
)
def test_get_rule_kwargs(rule, kwargs, expected):
    assert rule._get_rule_kwargs(kwargs=kwargs) == expected


@pytest.mark.parametrize(
    "rule, item, expected",
    [
        (Rule(lambda x: None), pd.Series({"x": 1, "y": 2}), {"x": 1, "y": 2}),
        (
            Rule(lambda x, y: None),
            pd.DataFrame({"x": [1, 2, 3], "y": [4, 5, 6]}),
            {"x": pd.Series([1, 2, 3]), "y": pd.Series([4, 5, 6])},
        ),
        (Rule(lambda x, y: None), {"x": 1, "y": 2}, {"x": 1, "y": 2}),
    ],
)
def test_collect_kwargs_from_item(rule, item, expected):
    result = rule._collect_kwargs_from_item(item)
    if isinstance(item, pd.DataFrame):
        assert result.keys() == expected.keys()
        for key in result:
            assert (result[key] == expected[key]).all()
    else:
        assert result == expected


@pytest.mark.parametrize(
    "rule, item", [(Rule(lambda x: None), [1, 2, 3]), (Rule(lambda x: None), (1, 2, 3))]
)
def test_collect_kwargs_from_item_raises(rule, item):
    with pytest.raises(ValueError):
        rule._collect_kwargs_from_item(item=item)


@pytest.mark.parametrize(
    "data, expected",
    [
        ({"x": 1, "y": 1}, True),
        ({"x": 1, "y": -1}, False),
        (
            [{"x": 1, "y": 1}, {"x": 1, "y": -1}],
            [True, False],
        ),
        (
            [[{"x": 1, "y": 1}, {"x": 1, "y": -1}]],
            [[True, False]],
        ),
        (
            ({"x": 1, "y": 1}, {"x": 1, "y": -1}),
            [True, False],
        ),
        (
            [
                {"x": 1, "y": 1},
                ({"x": 1, "y": -1}, {"x": 10, "y": 10}),
                DummyClass(x=10, y=-20, z=100),
            ],
            [True, [False, True], False],
        ),
        (
            pd.DataFrame({"x": [1, 2, 3], "y": [-1, -1, 2]}),
            [False, True, True],
        ),
        (pd.Series({"x": 10, "y": -10}), False),
    ],
)
def test_evaluate(x_plus_y_positive_rule, data, expected):
    assert x_plus_y_positive_rule.evaluate(data) == expected


@pytest.mark.parametrize(
    "data, expected",
    [
        ({"x": 1, "y": 1, "z": -1}, False),
        ({"x": 1, "y": -1, "z": 1}, False),
        ({"x": 1, "y": 1, "z": 1}, True),
        ({"x": 1, "y": -1, "z": -1}, False),
        (
            [{"x": 10, "y": 1, "z": 1}, {"x": -1, "y": -1, "z": 1}],
            [True, False],
        ),
        (
            [[{"x": 1, "y": 1, "z": 1}, {"x": 1, "y": -1, "z": 1}]],
            [[True, False]],
        ),
        (
            ({"x": 1, "y": 1, "z": 1}, {"x": 1, "y": -1, "z": 1}),
            [True, False],
        ),
        (
            [
                {"x": 1, "y": 1, "z": 100},
                ({"x": 1, "y": -1, "z": 100}, {"x": 10, "y": 10, "z": 10}),
                DummyClass(x=10, y=-20, z=5),
            ],
            [True, [False, True], False],
        ),
        (
            pd.DataFrame({"x": [1, 2, 3], "y": [-1, -1, 2], "z": [1, 1, -1]}),
            [False, True, False],
        ),
        (pd.Series({"x": 10, "y": -10, "z": 2}), False),
    ],
)
def test_evaluate_composite_rule(x_plus_y_and_x_times_z_positive_rule, data, expected):
    assert x_plus_y_and_x_times_z_positive_rule.evaluate(data) == expected


@pytest.mark.parametrize(
    "rule, data, axis, expected",
    [
        (
            Rule(lambda x, y: x > y),
            pd.DataFrame({"x": [1, 2, 3], "y": [-1, -1, 2]}),
            1,  # Computed as a loop over rows
            [True, True, True],
        ),
        (
            Rule(lambda x, y: x > y),
            pd.DataFrame({"x": [1, 2, 3], "y": [-1, -1, 4]}),
            0,  # Computed over columns using Pandas functionality
            pd.Series([True, True, False]),
        ),
        (
            Rule(lambda x, y: x.sum() > y.sum()),
            pd.DataFrame({"x": [5, -5, 10], "y": [0, 20, -9]}),
            0,
            False,
        ),
        (
            Rule(lambda x: 0 <= x <= 10),
            pd.DataFrame({"x": range(21)}),
            1,
            [True] * 11 + [False] * 10,
        ),
        (
            # Same as previous case, but now using pd Series operations
            Rule(lambda x: (x >= 0) & (x <= 10)),
            pd.DataFrame({"x": range(21)}),
            0,
            pd.Series([True] * 11 + [False] * 10, name="x"),
        ),
        # Composite rule case
        (
            Rule(lambda x: x.sum() > 0) | Rule(lambda y: y.sum() > 0),
            pd.DataFrame({"x": [10, -10, -5], "y": [10, 20, 30]}),
            0,
            True,
        ),
    ],
)
def test_evaluate_df_axis(rule, data, axis, expected):
    result = rule.evaluate(data, axis)
    if isinstance(result, (list, bool)):
        assert result == expected
    else:
        pd.testing.assert_series_equal(result, expected)


@pytest.mark.parametrize(
    "rule, data, expected",
    [
        (
            Rule(lambda x: x.sum() > 100),
            pd.DataFrame(
                {
                    "x": [50, 40, 50, 50, 20],
                    "group": ["grp_1", "grp_1", "grp_2", "grp_2", "grp_1"],
                }
            ).groupby("group"),
            pd.Series(
                data=[True, False], index=pd.Index(["grp_1", "grp_2"], name="group")
            ),
        ),
        (
            Rule(lambda x, y: x.sum() > y.sum()),
            pd.DataFrame(
                {
                    "x": [50, 40, 50, 50, 20],
                    "y": [51, 41, 49, 49, 18],
                    "group": ["grp_1", "grp_1", "grp_2", "grp_2", "grp_1"],
                }
            ).groupby("group"),
            pd.Series(
                data=[False, True], index=pd.Index(["grp_1", "grp_2"], name="group")
            ),
        ),
        # Multi-groupby test
        (
            Rule(lambda x: x.str.contains("baz").sum() > 1),
            pd.DataFrame(
                {
                    "x": ["foo", "baz", "bar", "foo", "bar", "baz"],
                    "group": ["grp_1", "grp_1", "grp_2", "grp_2", "grp_2", "grp_1"],
                    "category": ["A", "B", "C", "A", "C", "B"],
                }
            ).groupby(["group", "category"]),
            pd.Series(
                data=[False, True, False, False],
                index=pd.MultiIndex.from_tuples(
                    [("grp_1", "A"), ("grp_1", "B"), ("grp_2", "A"), ("grp_2", "C")],
                    names=["group", "category"],
                ),
            ),
        ),
        # Composite rule case
        (
            Rule(lambda x: x.sum() > 0) & Rule(lambda y: y.max() > 50),
            pd.DataFrame(
                {
                    "x": [50, 40, 50, 50, 20],
                    "y": [51, 41, 49, 49, 18],
                    "group": ["grp_1", "grp_1", "grp_2", "grp_2", "grp_1"],
                }
            ).groupby("group"),
            pd.Series(
                data=[True, False], index=pd.Index(["grp_1", "grp_2"], name="group")
            ),
        ),
    ],
)
def test_evaluate_groupby_df(rule, data, expected):
    pd.testing.assert_series_equal(rule.evaluate(data), expected)
