"""Zufallsquelle: `efg_rng.py` ist die unveränderte Vorlage, `efg_block.py` die gekürzte Kopie aus `abb_block.py` der Demo `ausbruch-bleibt-aus-demo`
und gibt dieselben Zahlen wie die skalare Folge."""

import ast
from pathlib import Path

import numpy as np
import pytest

import efg_block as B
import efg_rng as R

ROOT = Path(__file__).resolve().parent.parent
VORLAGE = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
QUELLE = ROOT.parent / "ausbruch-bleibt-aus-demo" / "abb_block.py"


def test_splitmix64_bekannte_folge_zum_zufalls_seed_null():
    r = R.SplitMix64(0)
    assert [r.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_efg_rng_gleicht_der_vorlage_wenn_sie_erreichbar_ist():
    if not VORLAGE.exists():
        pytest.skip("Vorlage nicht erreichbar (eigenständiges Repository)")
    assert (ROOT / "efg_rng.py").read_bytes() == VORLAGE.read_bytes()


def _funktionen(pfad: Path) -> dict:
    baum = ast.parse(pfad.read_text(encoding="utf-8"))
    return {f.name: ast.dump(f) for f in baum.body if isinstance(f, ast.FunctionDef)}


def test_block_funktionen_gleichen_der_herkunft_wenn_sie_erreichbar_ist():
    if not QUELLE.exists():
        pytest.skip("Herkunft nicht erreichbar (eigenständiges Repository)")
    quelle, kopie = _funktionen(QUELLE), _funktionen(ROOT / "efg_block.py")
    assert set(kopie) == {"mix64", "uniform", "zell_seed"}
    for name, dump in kopie.items():
        assert dump == quelle[name], name


def test_uniform_ist_der_zaehler_te_aufruf_der_skalaren_folge():
    for seed in (0, 1, 123456789, 0x1F83D9ABFB41BD6B):
        g = R.SplitMix64(seed)
        skalar = np.array([g.random() for _ in range(500)])
        assert np.array_equal(skalar, B.uniform(seed, np.arange(1, 501)))


def test_uniform_in_null_bis_eins_und_zell_seed_trennt_die_marken():
    u = B.uniform(7, np.arange(1, 100001))
    assert u.min() >= 0.0 and u.max() < 1.0 and abs(u.mean() - 0.5) < 0.005
    assert B.zell_seed(5, 1, 2) == B.zell_seed(5, 1, 2)
    assert len({B.zell_seed(5, m) for m in range(50)}) == 50 and B.zell_seed(5, 1) != B.zell_seed(6, 1)
