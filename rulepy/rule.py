import inspect
from functools import singledispatchmethod
from typing import Any, Callable, Union

import pandas as pd


def create_composite_rule(func) -> Callable:
    """Decorator that updates the keyword arguments of a `rule_func` used in a
    `Rule`, creates a new `Rule` object using the new `rule_func` returned by `func`
    and sets the new `Rule` keyword arguments attribute.
    """

    def wrapper(self, other=None):
        if other is not None:
            new_rule_kwargs = self._rule_kwargs | other._rule_kwargs
            new_rule_func = func(self, other)
        else:
            new_rule_kwargs = self._rule_kwargs
            new_rule_func = func(self)
        return self._rule_with_kwargs(new_rule_func, new_rule_kwargs)

    return wrapper


class Rule:
    """`Rule` that can be evaluated on data.

    Attributes
    ----------
    rule_func : Callable
        A callable with keyword arguments returning either True or False.

    """

    def __init__(self, rule_func: Callable) -> None:
        """Instantiates a new `Rule` object.

        Parameters
        ----------
        rule_func : Callable
            A callable that returns a boolean,
            that is a (boolean valued function/predicate) `rule_func` that
            can either evaluate to True or False.

        """
        self._rule_func = rule_func
        if not hasattr(self, "_rule_kwargs"):
            # For combined rules this will be defined already
            # via the `_rule_with_kwargs` class method
            self._rule_kwargs = self._extract_rule_func_arguments()

    def rule_func(self, **kwargs):
        """Convenience method to directly evaluate the `rule_func`
        of the `Rule` on `kwargs`."""
        return self._rule_func(**self._get_rule_kwargs(kwargs))

    def _extract_rule_func_arguments(self) -> set:
        """Extract the named arguments of the `rule_func`.
        Raises ValueError when *args or **kwargs are used, or when the `rule_func`
        does not have any arguments.
        """
        argument_specification = inspect.getfullargspec(self._rule_func)
        if argument_specification.varargs is not None:
            raise ValueError(
                "The `rule_func` passed uses *args. "
                "This is not supported, "
                "because arguments are matched to the "
                "`Rule` based on named arguments."
            )
        if argument_specification.varkw is not None:
            raise ValueError(
                "The `rule_func` passed uses **kwargs. "
                "This is not supported, because arguments "
                "are matched to the `Rule` based on explicitly named "
                "arguments."
            )
        rule_kwargs = set(argument_specification.args)
        if len(rule_kwargs) == 0:
            raise ValueError(
                "The `rule_func` passed does not have any "
                "arguments. These are needed to match values "
                "to a `Rule`."
            )
        return rule_kwargs

    @classmethod
    def _rule_with_kwargs(cls, rule_func, rule_kwargs) -> "Rule":
        """Allows for the instantiation of a `Rule` with certain `rule_func` keyword
        arguments. This is needed for composite rules to keep track of the
        `rule_func` kwargs.
        """
        new_rule = super().__new__(cls)
        new_rule._rule_kwargs = rule_kwargs
        new_rule.__init__(rule_func)
        return new_rule

    @singledispatchmethod
    def evaluate(self, data: Any) -> Any:
        """Evaluate the `Rule` on data.

        Parameters
        ----------
        data : Any
            `data` to evaluate the `Rule` on. A variety of objects are supported.
            Different types are handled as follows:

            evaluate(dict) :
                Evaluate the `Rule` directly on the dict. The dict should
                contain the structure {'keyword_argument': value}.
            evaluate(pd.Series) :
                Evaluate the `Rule` directly on the pd.Series by relying on indices
                matching the keyword arguments. That is, the pd.Series is converted
                to a dict representation using the to_dict() method of the `pd.Series`.
            evaluate(Lists/Tuple) :
                Iterate over `data` and evaluate the `Rule` per element.
                The elements in the Iterable should be one of the supported objects.
            evaluate(pd.DataFrame, axis=1) :
                Based on the `axis` parameter (default is 1), the `Rule` is evaluated
                over the rows or over the columns. When `axis=1` (evaluate over rows),
                the pd.DataFrame is converted to a list of dicts using the
                to_dict(orient="records") method of the DataFrame and the `Rule` is
                evaluated on the list of dicts containing one value per keyword argument
                (column names of the DataFrame). When `axis` is set to 0
                (evaluate over columns), to_dict(orient="series") is used, leading to a
                dict of `pd.Series` per keyword argument (column names of the DataFrame).
            evaluate(pd.core.groupby.generic.DataFrameGroupBy) :
                The `Rule` is evaluated on a Pandas GroupBy DataFrame by using the
                apply method of the GroupBy DataFrame and as such each group is
                evaluated by the `Rule`.

        Returns
        -------
        Any
            The evaluation of the `Rule` on `data`. Return type is a boolean, or
            in case of 'container' like objects a list/array/series of booleans.
        """
        if hasattr(data, "__dict__"):
            # In case data is an instance of an object other than the ones
            # explicitly dispatched on, try to use the attributes of the
            # instance to evaluate the rule
            return self.evaluate(data.__dict__)
        raise NotImplementedError(
            f"`Rule` cannot be evaluated on `data` of type {type(data)}"
        )

    @evaluate.register
    def _(self, data: Union[dict, pd.Series]) -> bool:
        """`Rule` evaluation for dict and pd.Series input."""
        return self._evaluate_item(item=data)

    @evaluate.register
    def _(self, data: Union[list, tuple]) -> bool:
        """`Rule` evaluation for list and tuple."""
        return [self.evaluate(item) for item in data]

    @evaluate.register
    def _(self, data: pd.DataFrame, axis=1) -> bool:
        """`Rule` evaluation for pd.DataFrame."""
        if axis == 1:
            return self.evaluate(data.to_dict(orient="records"))
        elif axis == 0:
            result = self.evaluate(data.to_dict(orient="series"))
            if not isinstance(result, pd.Series):
                # When an aggregate is computed, return is of type np.bool
                return bool(result)
            return result

    @evaluate.register
    def _(self, data: pd.core.groupby.generic.DataFrameGroupBy) -> bool:
        """`Rule` evaluation for a GroupBy pd.DataFrame"""
        return data.apply(self._evaluate_item, include_groups=False)

    @create_composite_rule
    def __and__(self, other) -> "Rule":
        """Allows for the creation of AND rules."""

        def new_rule_func(**kwargs):
            return self.rule_func(**kwargs) and other.rule_func(**kwargs)

        return new_rule_func

    @create_composite_rule
    def __or__(self, other) -> "Rule":
        """Allows for the creation of OR rules."""

        def new_rule_func(**kwargs):
            return self.rule_func(**kwargs) or other.rule_func(**kwargs)

        return new_rule_func

    @create_composite_rule
    def __invert__(self) -> "Rule":
        """Allows for the creation of NOT rules."""

        def new_rule_func(**kwargs):
            return not self.rule_func(**kwargs)

        return new_rule_func

    def _evaluate_item(self, item: Union[dict, pd.Series, pd.DataFrame]) -> bool:
        """Method that is used to evaluate the `Rule` on an `item`, which
        are dicts, pd.Series and pd.DataFrames.
        """
        item_kwargs = self._collect_kwargs_from_item(item)
        return self.rule_func(**item_kwargs)

    def _get_rule_kwargs(self, kwargs: dict) -> dict:
        """Method for getting all relevant kwargs for the `Rule`
        from a general kwargs dict.
        """
        return {key: value for key, value in kwargs.items() if key in self._rule_kwargs}

    def _collect_kwargs_from_item(self, item: Any) -> dict:
        """Collect the kwargs from an item to evaluate."""
        if isinstance(item, pd.Series):
            return item.to_dict()
        if isinstance(item, pd.DataFrame):
            return item.to_dict(orient="series")
        if isinstance(item, dict):
            return item
        # Should not get here, but to be sure
        raise ValueError(f"Cannot collect kwargs {self._rule_kwargs} from {item}.")
