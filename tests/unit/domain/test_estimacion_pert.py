"""Tests PERT: tiempo_actividad = (O + 4*M + P) / 6."""

from src.domain.estimacion_pert import (
    pert_tiempo_esperado_horas,
    recompute_tiempo_actividad_row,
)


def test_pert_tiempo_esperado_formula():
    # (1 + 4*10 + 16) / 6 = 57/6 = 9.5
    assert pert_tiempo_esperado_horas(1.0, 10.0, 16.0) == 9.5


def test_recompute_tiempo_actividad_from_strings():
    # Alineado con _build_time_fields(base_hours=10): O=7, M=10, P=16 → (7+40+16)/6=10.5
    row = {
        "tiempo_optimista": "7 horas",
        "tiempo_probable": "10 horas",
        "tiempo_pesimista": "16 horas",
        "tiempo_actividad": "999 horas",
    }
    out = recompute_tiempo_actividad_row(row)
    assert out["tiempo_actividad"] == "10.5 horas"
