# SPDX-PackageName: ggbuild
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright Vercel, Inc. and the contributors.

from __future__ import annotations

import unittest
from unittest import mock

import ggbuild.app  # ruff: ignore[unused-import]  # Initialize import graph.
from ggbuild.targets.linux.platform import (
    LinuxGenericTarget,
    LinuxPortableMuslTarget,
)


# @lat: [[packaging#Portable and Native Outputs#Hardened Code Generation]]
class LinuxHardeningTest(unittest.TestCase):
    def test_generic_linux_builds_hardened_position_independent_code(
        self,
    ) -> None:
        cases = {
            ("x86_64", "gnu"): ["-fcf-protection"],
            ("x86_64", "musl"): ["-fcf-protection"],
            ("aarch64", "gnu"): [],
            ("aarch64", "musl"): ["-mbranch-protection=standard"],
        }
        build = mock.Mock()
        for (arch, libc), control_flow in cases.items():
            with self.subTest(arch=arch, libc=libc):
                target = (
                    LinuxPortableMuslTarget(arch)
                    if libc == "musl"
                    else LinuxGenericTarget(arch, libc)
                )
                cflags = target.get_global_cflags(build)
                ldflags = target.get_global_ldflags(build)

                for flag in (
                    "-D_FORTIFY_SOURCE=2",
                    "-fstack-protector-strong",
                    "-fstack-clash-protection",
                    *control_flow,
                ):
                    self.assertIn(flag, cflags)
                self.assertEqual(
                    [
                        f
                        for f in cflags
                        if "protection" in f and "stack" not in f
                    ],
                    control_flow,
                )
                # PIE comes from the compiler's defaults, never the flags.
                self.assertNotIn("-fPIE", cflags)
                self.assertNotIn("-pie", ldflags)
                self.assertIn("-Wl,-znoexecstack", ldflags)
                self.assertTrue(any("-zrelro,-znow" in f for f in ldflags))


if __name__ == "__main__":
    unittest.main()
