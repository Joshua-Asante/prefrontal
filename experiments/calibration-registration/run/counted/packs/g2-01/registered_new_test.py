# This file is dual licensed under the terms of the Apache License, Version
# 2.0, and the BSD License. See the LICENSE file in the root of this repository
# for complete details.
from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from packaging.dependency_groups import CyclicDependencyGroup, resolve_dependency_groups
from packaging.errors import ExceptionGroup

if TYPE_CHECKING:
    from typing import TypeAlias

    GroupsTable: TypeAlias = "dict[str, list[str | dict[str, str]]]"


def _group_contains(
    excinfo: pytest.ExceptionInfo[ExceptionGroup],
    exc_type: type[BaseException],
    *,
    match: str | re.Pattern[str] | None = None,
) -> bool:
    """
    pytest.raises().group_contains() cannot be used on ExceptionGroup
    because it doesn't inherit from `exceptiongroup.BaseExceptionGroup` on
    python versions < 3.11 .

    This is a similar helper, just for these tests.
    """
    exc_group = excinfo.value
    assert isinstance(exc_group, ExceptionGroup)

    for exc in exc_group.exceptions:
        if not isinstance(exc, exc_type):
            continue
        if match is not None and not re.search(match, str(exc)):
            continue
        return True

    return False


@pytest.mark.parametrize(
    ("group_name", "include_name", "normalized"),
    [
        ("group1", "group1", "group1"),
        ("group1", "Group1", "group1"),
        ("group1", "GROUP1", "group1"),
        ("a.b", "A_B", "a-b"),
        ("a_b", "A.B", "a-b"),
    ],
)
def test_cyclic_include_self_with_unnormalized_spelling(
    group_name: str, include_name: str, normalized: str
) -> None:
    # A self-include is a self-include regardless of how it is spelled: the
    # include name is normalized before the cycle check, so the diagnostic
    # must report self-inclusion rather than a cycle between two groups.
    groups: GroupsTable = {group_name: [{"include-group": include_name}]}

    with pytest.raises(
        ExceptionGroup,
        match=r"\[dependency-groups\] data for .* was malformed",
    ) as excinfo:
        resolve_dependency_groups(groups, group_name)

    assert _group_contains(
        excinfo,
        CyclicDependencyGroup,
        match=(
            "Cyclic dependency group include while resolving "
            f"{normalized}: {normalized} includes itself"
        ),
    )
