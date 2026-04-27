# Copyright 2024 - 2025, Battelle Energy Alliance, LLC All Rights Reserved.
from enum import Enum
from warnings import warn


class LatticeType(Enum):
    """Represents the options for the lattice ``LAT``."""

    RECTANGULAR = 1
    """Rectangular hexahedral lattice type (a solid with six faces)."""
    HEXAHEDRAL = RECTANGULAR
    """Alias for :attr:`RECTANGULAR`; hexahedra are solids with six faces."""
    HEXAGONAL = 2
    """Hexagonal prisms are solids with eight faces."""


class __DeprecatedLattice:
    """Helper for deprecated Enum behavior"""

    @property
    def HEXAHEDRA(self):
        pass

    @property
    def HEXAGONAL(self):
        pass


Lattice = __DeprecatedLattice()
