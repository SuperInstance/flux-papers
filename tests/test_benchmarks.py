"""Tests for the FLUX safe-TOPS/W benchmark scripts.

The benchmark only credits certified constraint checking: a chip without
constraint enforcement scores zero, no matter how many TOPS it has.
"""
import importlib.util
import os

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECS_DIR = os.path.join(REPO_ROOT, "specs")


def _load(module_name, filename):
    """Load a sibling module by path so the test works under any import mode."""
    path = os.path.join(SPECS_DIR, filename)
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bench = _load("flux_papers_benchmark_v1", "safe_tops_w_benchmark.py")
bench_v3 = _load("flux_papers_benchmark_v3", "safe_tops_w_benchmark_v3.py")


class TestChipScore:
    def test_safe_tops_w_combines_pass_rate_safety_and_power(self):
        chip = bench.ChipScore(
            name="X", raw_tops_w=100.0, safety_factor=0.5,
            pass_rate=0.8, power_overhead=2.0,
        )
        assert chip.safe_tops_w == pytest.approx((100.0 * 0.8 * 0.5) / 2.0)

    def test_uncertified_chip_scores_zero(self):
        chip = bench.ChipScore(
            name="X", raw_tops_w=100.0, safety_factor=0.0,
            pass_rate=0.0, power_overhead=1.0,
        )
        assert chip.safe_tops_w == 0.0

    def test_raw_tops_alone_do_not_count(self):
        chip = bench.ChipScore(
            name="X", raw_tops_w=1000.0, safety_factor=0.0,
            pass_rate=1.0, power_overhead=1.0,
        )
        assert chip.safe_tops_w == 0.0

    def test_lucid_chip_is_scored(self):
        lucid = [c for c in bench.chips if c.name == "FLUX-LUCID"][0]
        assert lucid.safe_tops_w > 0

    def test_uncertified_chips_in_the_table_score_zero(self):
        uncertified = [c for c in bench.chips if c.safety_factor == 0.0]
        assert uncertified
        assert all(c.safe_tops_w == 0.0 for c in uncertified)


class TestComparisonTable:
    def test_table_lists_every_chip(self, capsys):
        bench.print_comparison()
        out = capsys.readouterr().out
        assert "| Chip | Raw TOPS/W |" in out
        for chip in bench.chips:
            assert chip.name in out

    def test_table_marks_the_safe_score(self, capsys):
        bench.print_comparison()
        out = capsys.readouterr().out
        assert "Safe-TOPS/W" in out


class TestSafeTopsW:
    def test_certified_chip_is_scored(self):
        assert bench_v3.safe_tops_w(1000.0, 10.0, True) == pytest.approx(100.0)

    def test_uncertified_chip_scores_zero(self):
        assert bench_v3.safe_tops_w(1000.0, 10.0, False) == 0.0

    def test_zero_is_returned_for_uncertified_hardware(self):
        for name, checks, power, certified, _notes in bench_v3.CHIPS:
            if not certified:
                assert bench_v3.safe_tops_w(checks, power, certified) == 0.0

    def test_certified_hardware_scores_above_zero(self):
        certified = [c for c in bench_v3.CHIPS if c[3]]
        assert certified
        for name, checks, power, certified, _notes in certified:
            assert bench_v3.safe_tops_w(checks, power, certified) > 0.0

    def test_the_benchmark_table_has_certification_flags(self):
        for entry in bench_v3.CHIPS:
            assert isinstance(entry[3], bool)


class TestFormatTops:
    def test_billions(self):
        assert bench_v3.format_tops(1.5e9) == "1.5G"

    def test_millions(self):
        assert bench_v3.format_tops(2.5e6) == "2.5M"

    def test_thousands(self):
        assert bench_v3.format_tops(1500.0) == "1.5K"

    def test_plain_numbers(self):
        assert bench_v3.format_tops(12.5) == "12.5"

    def test_zero(self):
        assert bench_v3.format_tops(0.0) == "0.0"
