<h1 align="center">Rulepy<br><br><i>A simple and expressive python package for evaluating rules on data</i></h1>

> ⚠️ **Experimental Project**  
This project is in an early, experimental stage. The interface and functionality are subject to change, and current features are limited. Use at your own risk.

# Introduction
Rulepy is a simple and expressive Python package to create and evaluate rules 
on data. A `Rule` is instantiated by a callable that returns either True of False 
based on certain keyword arguments. Rules can be combined into 'composite' rules 
using logical operators. After creating a `Rule`, the rule can be evaluated 
on a variety of objects. The input parameters that are needed for a rule 
are automatically extracted and passed to the rule. 

# Installation
For now, python >= 3.11 is required. Clone the repository and from the root of the project execute:

```bash
pip install .
```

# Usage
Below some simple examples of using the package are given. It is not an exhaustive 
list of the options, but the examples give some idea of what is possible. 

## Creating and evaluating a simple rule
Creating a rule is simple. Let's start by defining a function that returns True or 
False based on some arguments. 

```python
from rulepy.rule import Rule

def x_plus_y_greater_z(x, y, z):
    return x + y > z

rule = Rule(x_plus_y_greater_z)
```
This rule can be evaluated on a variety of objects. Let's define some data.

```python
import pandas as pd

class Foo:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

dict_data = {"x": 1, "y": 1, "z": 1}
foo_instance = Foo(1, 2, 3)
list_of_dicts = [
    {"x": 1, "y": 1, "z": 1}, {"x": 1, "y": 1, "z": 2}
]
df = pd.DataFrame(
    {"x": [1, 2, 3], "y": [1, 2, 3], "z": [2, 3, 4]}
)
combination_of_data = [
    dict_data, foo_instance, list_of_dicts, df
]
```

Evaluating the rule on the above is done like so:

```python
rule.evaluate(dict_data)
# Outputs True

rule.evaluate(foo_instance)
# Outputs False

rule.evaluate(list_of_dicts)
# Ouputs [True, False]

rule.evaluate(df)
# Outputs [False, True, True]

rule.evaluate(combination_of_data)
# Outputs [True, False, [True, False], [False, True, True]]
```

With respect to Pandas DataFrames, by default the rule is evaluated over the rows.
To switch to a column based evaluation, an axis argument can be provided. Note that 
in this case `x`, `y` and `z` will be passed as `pd.Series` and the rule function 
defined above must be able to handle this. Changing the axis allows for aggregate 
rules over columns (and in general using Pandas functionality in rule evaluation).

```python
# By default axis is set to 1, this uses axis 0
rule.evaluate(df, 0)
# Outputs 
# 0    False
# 1     True
# 2     True
# dtype: bool
```

The output changes to a `pd.Series` and the rule uses the `>` operator implemented by 
`pd.Series`.

### A note on named arguments in the evaluate method

One thing to be aware of is that the singledispatchmethod of 
functools (see [here](https://github.com/python/cpython/issues/85294), 
[here](https://bugs.python.org/issue45926) and 
[here](https://bugs.python.org/issue41122)) must receive at least one
positional argument (the one dispatched on). As a result, invoking the `evaluate` 
method of the `Rule` class like this with the `dict_data` from the previous example:

```python
rule.evaluate(data=dict_data)
```
will lead to an error that is not very obvious. Instead, use

```python
rule.evaluate(dict_data)
```
In principle, other arguments supported for evaluating on a specific type of data 
can be provided with named arguments. That is, the following, using the `df` from 
the previous example should work.

```python
rule.evaluate(df, axis=0)
```

### Keyword arguments are passed automatically

Notice that it is not necessary to specify the keyword arguments the rule should be 
evaluated on, the rule automatically infers the arguments from the data passed 
(if possible). In general, this is also the reason why a simple list of integers in 
the above example would throw an error in evaluation.

```python
rule.evaluate([1,2,3])
# Throws an error
```
Simply because from the context it is not clear (without assuming something about 
positions) which value corresponds to `x`, `y` and `z`.

In case a rule has to be evaluated directly on certain inputs, the `Rule` class
provides the following convenience method:

```python
rule.rule_func(x=1, y=2, z=3)
# Outputs False
```


## Aggregate and groupby rules

This section shows how to use aggregate rules and groupby rules on Pandas DataFrames.
The examples are quite simple and are just to illustrate the usage.

### Aggregate rules

With respect to Pandas DataFrames, aggregate and groupby rules are supported. Let's
start with an aggregate rule similar to the one defined earlier.

```python
def sum_col_x_col_y_greater_col_z(x, y, z):
    return x.sum() + y.sum() > z.sum()
```
This is using `pd.Series` functionality to check whether the sum of the column `x`
plus the sum of the column `y` is greater then the sum of the column `z`.

Let's create and evaluate this rule.

```python
aggregate_rule = Rule(sum_col_x_col_y_greater_col_z)
# Using axis 0
aggregate_rule.evaluate(df, 0)
# Outputs True
```
### Groupby rules
Rules can also be evaluated on Pandas groupby DataFrames. Let's use the same rule,
but add a grouping variable to the Pandas DataFrame defined earlier.

```python
df = pd.DataFrame(
    {"x": [1, 2, 3], "y": [1, 2, 3], "z": [2, 3, 4], "group": ["grp1", "grp1", "grp2"]}
)
```

Now let's evaluate the rule on a groupby DataFrame.

```python
aggregate_rule.evaluate(df.groupby("group"))
# Outputs
# group
# grp1    True
# grp2    True
# dtype: bool
```
And it outputs a `pd.Series` with the result of evaluating the rule per group.

## Creating composite rules

In the previous examples, a single `Rule` was instantiated and used. The package also
provides a simple way of creating "composite" rules, i.e. a rule that is created
based on other rules. 

Let's create some new rules and use those to create some composite rules. The below 
examples are just to illustrate the construction of composite rules, 
but the rules are in itself not very useful or interesting.

```python
def is_foo(a):
    return a == "foo"

def is_bar(b):
    return b == "bar"

a_is_foo = Rule(is_foo)
b_is_bar = Rule(is_bar)

# Create composite rules
a_is_foo_and_b_is_bar = a_is_foo & b_is_bar
a_is_foo_or_b_is_bar = a_is_foo | b_is_bar
a_is_not_foo = ~a_is_foo
```

Now, the composite rules can be evaluated as normal (simple) rules.

```python
data = [
    {"a": "foo", "b": "bar"},
    {"a": "foo", "b": "baz"},
    {"a": "bar", "b": "bar", "c": "baz"},
]
a_is_foo_and_b_is_bar.evaluate(data)
# Outputs [True, False, False]

a_is_foo_or_b_is_bar.evaluate(data)
# Outputs [True, True, True]

a_is_not_foo.evaluate(data)
# Outputs [False, False, True]
```
Notice that arguments that are not defined by the callable provided to the `Rule`
are not used (ignored), in this case `c`. The composite rules itself are of course just 
rules, which can be used for composite rule creation.