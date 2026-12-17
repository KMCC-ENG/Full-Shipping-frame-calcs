"""Regressions for the tube accuracy review, T1–T4."""
from csv import DictReader
from dataclasses import replace
from io import StringIO
from pathlib import Path
import math
import re
import sys
import unittest
from unittest.mock import patch

import numpy as np
from numpy.polynomial import Polynomial

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import beam_stress_calculator as tube


class TubeAccuracyTests(unittest.TestCase):
    def test_t1_exact_decimal_clamp_location_has_no_shear_interval(self):
        # The subtraction and the typed load position differ by one float.
        beam = tube.Beam(100.1, 5., 100.1 - 10.2, 4., 3., 29e6)
        sol = tube.solve_beam(beam, [tube.Load("B", "point", -1000., 89.9)])
        self.assertEqual((sol.ra, sol.rb, sol.ca, sol.cb), (0., 1000., 0., 0.))
        self.assertEqual(len(sol.pieces), 3)
        for field in ("moment", "shear", "stress", "deflection"):
            self.assertEqual(tube.peak(sol, field).value, 0.)
            self.assertEqual(tube.critical_points(sol, field), [])
        rows = list(DictReader(StringIO(tube.export_csv(sol))))
        self.assertTrue(rows)
        self.assertTrue(all(float(row["shear_lbf"]) == 0 for row in rows))

    def test_t1_a_real_distinct_load_keeps_its_short_lever_arm(self):
        beam = tube.Beam(100.1, 5., 100.1 - 10.2, 4., 3., 29e6)
        sol = tube.solve_beam(beam, [tube.Load("off clamp", "point", -1000., 89.90001)])
        self.assertAlmostEqual(sol.at(89.9, "shear", "left"), 0., places=9)
        self.assertAlmostEqual(sol.at(89.9, "shear", "right"), 1000., places=9)
        self.assertAlmostEqual(abs(tube.peak(sol, "moment").value), .01, places=9)
        self.assertAlmostEqual(sol.at(89.90001, "shear", "right"), 0., places=9)

    def test_t2_printed_polynomial_reconstructs_fixed_span_deflection(self):
        beam = tube.Beam(300., 0., 300., 12., 10., 29e6)
        sol = tube.solve_beam(beam, [tube.Load("W", "uniform", -100., 0., 300.)])
        curve = sol.pieces[0].polynomials["deflection"](Polynomial([0., 1/beam.length]))
        latex = tube.polynomial_latex(curve)
        coefficients = {
            int(power): float(f"{c}e{e}")
            for c, e, power in re.findall(r"([+-]?[\d.]+)\\times10\^\{(-?\d+)\}u\^\{(\d+)\}", latex)
        }
        self.assertEqual(set(coefficients), {2, 3, 4})
        self.assertAlmostEqual(coefficients[4], -100/(300*24*beam.ei), delta=1e-23)
        for x, expected in [(150., -100*beam.length**3/(384*beam.ei)), (300., 0.)]:
            printed = sum(c*x**p for p, c in coefficients.items())
            self.assertAlmostEqual(printed, expected, delta=1e-12)
            self.assertAlmostEqual(sol.at(x, "deflection"), expected, delta=1e-12)
        self.assertIn(r"10^{-14}u^{4}", tube.polynomial_latex(Polynomial([1., 0., 0., 0., 2e-14])))

    def test_t3_narrow_loaded_patch_gives_compatible_clamp_displacements(self):
        beam = tube.Beam(600., 150., 450., 4., 3., 29e6, 15000.)
        sol = tube.solve_beam(beam, [tube.Load("patch", "uniform", -250., 10., 10.00001)])
        self.assertAlmostEqual(sol.ca, -250*(150-10.000005), places=8)
        self.assertAlmostEqual(tube.peak(sol, "stress").value, 34999.99875/beam.modulus, places=8)
        self.assertTrue(all(row["Pass"] for row in tube.check_equilibrium(sol)))
        # A failed left-hand limit must withhold CSV even if the right side is zero.
        left_of_b = next(p for p in sol.pieces if p.right == .75)
        left_of_b.polynomials["deflection"] += .01
        with self.assertRaisesRegex(ValueError, "Numerical verification failed"):
            tube.export_csv(sol)

    def test_t3_failed_check_blocks_solver_and_allowable_message(self):
        from field_checks import enter, shown, numeric_fields
        from streamlit.testing.v1 import AppTest

        beam = tube.Beam(300., 0., 300., 12., 10., 29e6, 15000.)
        loads = [tube.Load("W", "uniform", -100., 0., 300.)]
        app = AppTest.from_string("import beam_stress_calculator as tube\ntube.render_app()",
                                  default_timeout=40).run()
        for key, value in (("tube_length", 300.), ("support_a", 0.), ("support_b_offset", 0.),
                           ("tube_od", 12.), ("tube_id", 10.), ("tube_weight", 100.),
                           ("allowable_stress", 15000.)):
            enter(app,key,value)
        app.run()
        self.assertTrue(any("within" in e.value for e in app.success))
        failed = [{"Pass": False, "Residual": .0001, "Check": "B: vertical displacement"}]
        with patch.object(tube, "check_equilibrium", return_value=failed):
            with self.assertRaisesRegex(ValueError, "Numerical verification failed"):
                tube.solve_beam(beam, loads)
            app.run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Numerical verification failed" in e.value for e in app.error))
        self.assertFalse(app.metric)
        self.assertFalse(app.success)
        self.assertFalse(app.get("download_button"))

    def test_t4_close_clamps_with_left_and_right_overhang_patches(self):
        for a, b, start, end, expected in [
            (120., 120.1, 30., 30.00001, [100., 0., -8999.9995, 0.]),
            (179.9, 180., 269.99999, 270., [0., 100., 0., 8999.9995]),
        ]:
            beam = tube.Beam(300., a, b, 4., 3., 29e6)
            sol = tube.solve_beam(beam, [tube.Load("patch", "uniform", -100., start, end)])
            np.testing.assert_allclose([sol.ra, sol.rb, sol.ca, sol.cb], expected, atol=1e-10, rtol=0)
            self.assertAlmostEqual(sol.at((a+b)/2, "moment"), 0., places=10)
            self.assertAlmostEqual(sol.at((a+b)/2, "shear"), 0., places=10)
            self.assertAlmostEqual(abs(tube.peak(sol, "shear").value), 100., places=10)
            np.testing.assert_allclose(sol.matrix @ sol.unknowns, sol.rhs, atol=1e-9, rtol=0)

    def test_t4_patch_inside_short_fixed_span_against_integrated_point_loads(self):
        # Simpson quadrature is exact for the cubic point-reaction formulas.
        beam = tube.Beam(300., 120., 120.1, 4., 3., 29e6)
        sol = tube.solve_beam(beam, [tube.Load("patch", "uniform", -100., 120.07, 120.07001)])
        expected = np.zeros(4)
        for u, weight in [(.7, 1.), (.70005, 4.), (.7001, 1.)]:
            v = 1 - u
            expected += 100*weight/6*np.array([v*v*(1+2*u), u*u*(1+2*v),
                                                .1*u*v*v, -.1*u*u*v])
        np.testing.assert_allclose([sol.ra, sol.rb, sol.ca, sol.cb], expected, rtol=0, atol=1e-10)
        self.assertTrue(all(r["Pass"] for r in tube.check_equilibrium(sol)))

    def test_unresolvable_spacing_fails_before_returning_results(self):
        beam = tube.Beam(300., 120., 120.1, 4., 3., 29e6)
        with self.assertRaisesRegex(ValueError, "too narrow"):
            tube.solve_beam(beam, [tube.Load("patch", "uniform", -100., 30., math.nextafter(30., 31.))])
        with self.assertRaisesRegex(ValueError, "support spacing"):
            tube.solve_beam(replace(beam, b=120.001), [tube.Load("tip", "point", -100., 30.)])


if __name__ == "__main__":
    unittest.main()
