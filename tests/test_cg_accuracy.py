"""Regression checks for coincident weights and CGs at the tube ends."""
import csv
import io
import math
from pathlib import Path
import sys

from field_checks import enter, shown, numeric_fields
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tube_cg_calculator import Tube, Weight, export_csv, make_distribution, solve_cg, tube_svg


def test_coincident_points_total_on_chart_and_remain_distinct_in_records():
    solution = solve_cg(Tube(100, 100), [
        Weight("Part A", "point", 35, 20),
        Weight("Part B", "point", 35, 20),
    ])
    assert solution.total_weight == 170
    assert solution.cg == 6400 / 170
    fig = make_distribution(solution)
    points = [trace for trace in fig.data if trace.yaxis == "y"]
    assert len(points) == 1
    trace = points[0]
    assert tuple(trace.x) == (20, 20)
    assert tuple(trace.y) == (0, 70)
    assert trace.marker.symbol == "diamond"
    assert any(a.text == "2 parts" and a.x == 20 and a.y == 70 for a in fig.layout.annotations)
    assert all(name in trace.text[-1] for name in ("Part A", "Part B"))
    rows = list(csv.reader(io.StringIO(export_csv(solution))))
    assert [(r[0], float(r[2])) for r in rows[2:4]] == [("Part A", 35), ("Part B", 35)]
    assert all(name in tube_svg(solution) for name in ("Part A", "Part B"))


def test_negative_coincident_points_exclude_zero_weights_and_keep_neighbours():
    solution = solve_cg(Tube(10), [
        Weight("First", "point", 25, -5),
        Weight("Second", "point", 40, -5),
        Weight("Zero", "point", 0, -5),
        Weight("Nearby", "point", 30, -4.99999),
        Weight("Uniform", "uniform", 60, -5, 10),
    ])
    fig = make_distribution(solution)
    points = {t.x[-1]: t for t in fig.data if t.yaxis == "y"}
    assert {x: t.y[-1] for x, t in points.items()} == {-5: 65, -4.99999: 30}
    assert points[-5].name == "2 parts"
    assert "Zero" not in points[-5].text[-1]
    assert max(next(t for t in fig.data if t.yaxis == "y2").y) == 4


def test_right_endpoint_balances_in_metrics_schematic_and_csv():
    solution = solve_cg(Tube(100.01), [Weight("At end", "point", 115, 100.01)])
    assert solution.cg == 100.01
    assert solution.location == "Within tube length"
    assert "Within tube length" in tube_svg(solution)
    rows = list(csv.reader(io.StringIO(export_csv(solution))))
    assert float(next(r[1] for r in rows if r and "CG from right end" in r[0])) == 0
    app = AppTest.from_file(str(ROOT / "tube_cg_calculator.py"), default_timeout=40).run()
    app.button(key="cg_add_weight").click().run()
    enter(app,"cg_tube_length",100.01)
    enter(app,"cg_weight_1_magnitude",115.)
    enter(app,"cg_weight_1_position",100.01)
    app.run()
    assert not app.exception
    assert [m.value for m in app.metric[2:]] == ["100.01 in", "0 in"]
    assert any("within the tube" in s.value for s in app.success)


def test_decimal_first_moments_can_cancel_at_left_end():
    # 0.3 * 1 - 0.1 * 3 is slightly negative in binary floating point.
    solution = solve_cg(Tube(20), [
        Weight("Left", "point", 3, -0.1),
        Weight("Right", "uniform", 1, 0.1, 0.5),
    ])
    assert solution.cg == solution.first_moment == 0
    assert solution.location == "Within tube length"
    assert abs(solution.balance_residual) <= solution.balance_tolerance


def test_real_overhangs_survive_the_end_balance_recheck():
    length = 100.01
    right = math.nextafter(length, math.inf)
    solution = solve_cg(Tube(length), [Weight("Overhang", "point", 115, right)])
    assert solution.cg == right
    assert solution.location == "Beyond right end"
    left = solve_cg(Tube(length), [
        Weight("Left", "point", 3, -0.1),
        Weight("Right", "point", 1, 0.2999999999999999),
    ])
    assert left.cg == -2.5e-17
    assert left.location == "Beyond left end"
