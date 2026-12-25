"""Gemeinsames: Importpfad und die Mini-Instanz „Dreieck“, an der von Hand nachgerechnet wird."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fwu_netz import netz_aus  # noqa: E402


@pytest.fixture
def dreieck():
    """Drei Stationen im Kreis. Von Hand, blind: nach jedem Zug steht der Jäger mit je 1/3 auf jeder Station, also auch auf der des Flüchtigen:
    erwartet 3 Runden. Ein fester Plan fängt nie (der Flüchtige nimmt die dritte Station)."""
    return netz_aus(3, [(0, 1), (1, 2), (0, 2)])
