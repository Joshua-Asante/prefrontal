from __future__ import annotations

import unittest

from packaging.dependency_groups import (
    CyclicDependencyGroup,
    DependencyGroupInclude,
    DependencyGroupResolver,
    resolve_dependency_groups,
)
from packaging.errors import ExceptionGroup


class TestGroupNames(unittest.TestCase):
    def test_nested_self_include(self) -> None:
        groups = {
            "Build.All": [{"include-group": "Lint_Tools"}],
            "lint-tools": [{"include-group": "LINT.._Tools"}],
        }
        with self.assertRaises(ExceptionGroup) as caught:
            resolve_dependency_groups(groups, "BUILD_all")

        (error,) = caught.exception.exceptions
        self.assertIsInstance(error, CyclicDependencyGroup)
        self.assertEqual(
            str(error),
            "Cyclic dependency group include while resolving build-all: "
            "lint-tools includes itself",
        )
        self.assertEqual(
            (error.requested_group, error.group, error.include_group),
            ("build-all", "lint-tools", "lint-tools"),
        )

    def test_cycle_below_requested_group(self) -> None:
        groups = {
            "All": [{"include-group": "Test.Doc"}],
            "test_doc": [{"include-group": "Dev-Libs"}],
            "dev.libs": [{"include-group": "TEST_-Doc"}],
        }
        resolver = DependencyGroupResolver(groups)
        with self.assertRaises(ExceptionGroup) as caught:
            resolver.resolve("ALL")

        (error,) = caught.exception.exceptions
        self.assertIsInstance(error, CyclicDependencyGroup)
        self.assertEqual(
            str(error),
            "Cyclic dependency group include while resolving all: "
            "test-doc -> dev-libs, dev-libs -> test-doc",
        )
        self.assertEqual(
            (error.requested_group, error.group, error.include_group),
            ("all", "dev-libs", "test-doc"),
        )

    def test_cycle_with_normalized_target(self) -> None:
        groups = {
            "Dev.Tools": [{"include-group": "CI"}],
            "ci": [{"include-group": "dev-tools"}],
        }
        with self.assertRaises(ExceptionGroup) as caught:
            resolve_dependency_groups(groups, "DEV_TOOLS")

        (error,) = caught.exception.exceptions
        self.assertIsInstance(error, CyclicDependencyGroup)
        self.assertEqual(
            (error.requested_group, error.group, error.include_group),
            ("dev-tools", "ci", "dev-tools"),
        )
        self.assertEqual(
            str(error),
            "Cyclic dependency group include while resolving dev-tools: "
            "dev-tools -> ci, ci -> dev-tools",
        )

    def test_lookup_and_resolution(self) -> None:
        groups = {
            "Compile": [{"include-group": "Build.Tools"}],
            "build_tools": ["wheel"],
        }
        resolver = DependencyGroupResolver(groups)
        (item,) = resolver.lookup("COMPILE")
        self.assertIsInstance(item, DependencyGroupInclude)
        self.assertEqual(item.include_group, "Build.Tools")
        self.assertEqual(tuple(map(str, resolver.resolve("compile"))), ("wheel",))
