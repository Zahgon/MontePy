# Copyright 2024-2025, Battelle Energy Alliance, LLC All Rights Reserved.
from __future__ import annotations
import copy
import itertools
from numbers import Integral, Real
import sly
from typing import Union
import collections.abc
import warnings

from montepy.cells import Cells
from montepy.data_inputs import importance, fill, lattice_input, universe_input, volume
from montepy.data_inputs.data_parser import PREFIX_MATCHES
from montepy.input_parser.cell_parser import CellParser
from montepy.input_parser import syntax_node
from montepy.exceptions import *
from montepy.numbered_mcnp_object import Numbered_MCNP_Object, InitInput
from montepy.data_inputs.material import Material
from montepy.geometry_operators import Operator
from montepy.surfaces.half_space import HalfSpace, UnitHalfSpace
from montepy.surfaces.surface import Surface
from montepy.surface_collection import Surfaces
from montepy.universe import Universe
from montepy.utilities import *
import montepy


def _link_geometry_to_cell(self, geom):
    pass


def _lattice_deprecation_warning():
    pass


class Cell(Numbered_MCNP_Object):
    """Object to represent a single MCNP cell defined in CSG.

    Examples
    ^^^^^^^^

    First the cell needs to be initialized.

    .. testcode:: python

        import montepy
        cell = montepy.Cell()

    Then a number can be set.
    By default the cell is voided:

    .. doctest:: python

        >>> cell.number = 5
        >>> print(cell.material)
        None
        >>> mat = montepy.Material()
        >>> mat.number = 20
        >>> mat.add_nuclide("1001.80c", 1.0)
        >>> cell.material = mat
        >>> # mass and atom density are different
        >>> cell.mass_density = 0.1

    Cells can be inverted with ``~`` to make a geometry definition that is a compliment of
    that cell.

    .. testcode:: python

        complement = ~cell

    See Also
    --------

    * :manual631sec:`5.2`
    * :manual63sec:`5.2`
    * :manual62:`55`


    .. versionchanged:: 1.0.0

        Added number parameter

    Parameters
    ----------
    input : Union[Input, str]
        The Input syntax object this will wrap and parse.
    number : int
        The number to set for this object.
    """

    _ALLOWED_KEYWORDS = {
        "IMP",
        "VOL",
        "PWT",
        "EXT",
        "FCL",
        "WWN",
        "DXC",
        "NONU",
        "PD",
        "TMP",
        "U",
        "TRCL",
        "LAT",
        "FILL",
        "ELPT",
        "COSY",
        "BFLCL",
        "UNC",
    }
    _INPUTS_TO_PROPERTY = {
        importance.Importance: ("_importance", False),
        volume.Volume: ("_volume", True),
        universe_input.UniverseInput: ("_universe", True),
        lattice_input.LatticeInput: ("_lattice", True),
        fill.Fill: ("_fill", True),
    }

    _parser = CellParser()

    def __init__(
        self,
        input: InitInput = None,
        number: int = None,
    ):
        self._BLOCK_TYPE = montepy.input_parser.block_type.BlockType.CELL
        self._CHILD_OBJ_MAP = {
            "material": Material,
            "surfaces": Surface,
            "complements": Cell,
            "_fill_transform": montepy.data_inputs.transform.Transform,
        }
        self._material = None
        self._old_number = self._generate_default_node(int, -1)
        self._load_blank_modifiers()
        self._old_mat_number = self._generate_default_node(int, -1)
        self._density_node = self._generate_default_node(float, None)
        self._surfaces = Surfaces()
        self._complements = Cells()
        try:
            super().__init__(input, self._parser, number)
        # Add more information to issue that parser can't access
        except UnsupportedFeature as e:
            base_mesage = e.message
            token = sly.lex.Token()
            token.value = ""
            lineno = 0
            index = 0
            for lineno, line in enumerate(input.input_lines):
                if "like" in line.lower():
                    index = line.lower().index("like")
                    # get real capitalization
                    token.value = line[index : index + 5]
                    break
            err = {"message": "", "token": token, "line": lineno + 1, "index": index}

            raise UnsupportedFeature(base_mesage, input, [err]) from e

        if not input:
            self._generate_default_tree(number)
        self._old_number = copy.deepcopy(self._tree["cell_num"])
        self._number = self._tree["cell_num"]
        mat_tree = self._tree["material"]
        self._old_mat_number = mat_tree["mat_number"]
        self._density_node = mat_tree["density"]
        self._density_node.is_negatable_float = True
        if self.old_mat_number != 0:
            self._is_atom_dens = not self._density_node.is_negative
        else:
            self._is_atom_dens = None
        self._parse_geometry()
        self._parse_keyword_modifiers()

    def _parse_geometry(self):
        """Parses the cell's geometry definition, and stores it"""
        pass

    def _parse_keyword_modifiers(self):
        """Parses the parameters to make the object and load as an attribute"""
        pass

    def _load_blank_modifiers(self):
        """Goes through and populates all the modifier attributes"""
        pass

    @property
    def importance(self):
        """The importances for this cell for various particle types.

        Each particle's importance is a property of Importance.
        e.g., ``cell.importance.photon = 1.0``.

        Deleting an importance resets it to the default value (1.0).
        e.g., ``del cell.importance.neutron``.

        .. versionchanged:: 1.2.0

            Default importance value changed from 0.0 to 1.0 to match MCNP defaults.

        Returns
        -------
        Importance
            the importance for the Cell.
        """
        return self._importance

    @property
    def universe(self):
        """The Universe that this cell is in.

        Returns
        -------
        Universe
            the Universe the cell is in.
        """
        pass

    @universe.setter
    def universe(self, value):
        pass

    @universe.deleter
    def universe(self):
        pass

    @property
    def fill(self):
        """the Fill object representing how this cell is filled.

        This not only describes the universe that is filling this,
        but more complex things like transformations, and matrix fills.

        Returns
        -------
        Fill
            The Fill object of how this cell is to be filled.
        """
        return self._fill

    @property
    def _fill_transform(self):
        """A simple wrapper to get the transform of the fill or None."""
        pass

    @property
    def not_truncated(self):
        """Indicates if this cell has been marked as not being truncated for optimization.

        See Note 1 from section 3.3.1.5.1 of the user manual (LA-UR-17-29981).

        Note this can be set to True iff that this cell is not in Universe 0.

            Note 1. A problem will run faster by preceding the U card entry with a minus sign for any
            cell that is not truncated by the boundary of any higher-level cell. (The minus sign indicates
            that calculating distances to boundary in higher-level cells can be omitted.) Use this
            capability with EXTREME CAUTION; MCNP6 cannot detect errors in this feature because
            the logic that enables detection is omitted by the presence of the negative universe. Extremely
            wrong answers can be quietly calculated. Plot several views of the geometry or run with the
            VOID card to check for errors.

            -- LA-UR-17-29981.

        Returns
        -------
        bool
            True if this cell has been marked as not being truncated by
            the parent filled cell.
        """
        pass

    @not_truncated.setter
    def not_truncated(self, value):
        pass

    @property
    def old_universe_number(self):
        """The original universe number read in from the input file.

        Returns
        -------
        int
            the number of the Universe for the cell in the input file.
        """
        pass

    @property
    def lattice_type(self):
        """The type of lattice being used by the cell.

        Returns
        -------
        LatticeType
            the type of lattice being used
        """
        pass

    @lattice_type.setter
    def lattice_type(self, value):
        pass

    @lattice_type.deleter
    def lattice_type(self):
        pass

    @property
    def lattice(self):
        """
        .. deprecated:: 1.0.0

            Use :func:`lattice_type` instead.
        """
        pass

    @lattice.setter
    def lattice(self, value):
        pass

    @lattice.deleter
    def lattice(self):
        pass

    @property
    def volume(self):
        """The volume for the cell.

        Will only return a number if the volume has been manually set.

        Returns
        -------
        float, None
            the volume that has been manually set or None.
        """
        return self._volume.volume

    @volume.setter
    def volume(self, value):
        self._volume.volume = value

    @volume.deleter
    def volume(self):
        del self._volume.volume

    @property
    def volume_mcnp_calc(self):
        """Indicates whether or not MCNP will attempt to calculate the cell volume.

        This can be disabled by either manually setting the volume or disabling
        this calculation globally.
        This does not guarantee that MCNP will able to calculate the volume.
        Complex geometries may make this impossible.

        See :attr:`~montepy.Cells.allow_mcnp_volume_calc`

        Returns
        -------
        bool
            True iff MCNP will try to calculate the volume for this
            cell.
        """
        pass

    @property
    def volume_is_set(self):
        """Whether or not the volume for this cell has been set.

        Returns
        -------
        bool
            true if the volume is manually set.
        """
        pass

    @make_prop_val_node("_old_number")
    def old_number(self):
        """The original cell number provided in the input file

        Returns
        -------
        int
        """
        pass

    @make_prop_pointer("_material", (Material, type(None)), deletable=True)
    def material(self):
        """The Material object for the cell.

        If the material is None this is considered to be voided.

        Returns
        -------
        Material
        """
        pass

    @make_prop_pointer("_geometry", HalfSpace, validator=_link_geometry_to_cell)
    def geometry(self):
        """The Geometry for this problem.

        The HalfSpace tree that is able to represent this cell's geometry.
        MontePy's geometry is based upon dividers, which includes both Surfaces, and cells.
        A half-space is created by choosing one side of the divider.
        A divider will always create two half-spaces; only one of which can be finite.

        For instance a plane creates two infinite half-spaces, one above and one below.
        A finite cell also creates two half-spaces; inside, and outside.

        These halfspaces can then be combined with set-logic to make a new half-space.

        To generate a halfspace from a surface you must specify the positive or negative side:

        .. code-block:: python

            half_space = +plane

        To complement a cell you must invert it:

        .. code-block:: python

           half_space = ~cell

        To create more complex geometry you can use binary and ``&`` as an intersection, and binary or ``|`` as a
        union:

        .. code-block:: python

            half_space = -cylinder & + bottom & - top

        For better documentation please refer to `OpenMC
        <https://docs.openmc.org/en/stable/usersguide/geometry.html>`_.

        Returns
        -------
        HalfSpace
            this cell's geometry
        """
        pass

    @make_prop_val_node(
        "_density_node", (float, int, type(None)), base_type=float, deletable=True
    )
    def _density(self):
        """This is a wrapper to allow using the prop_val_node with mass_density and atom_density."""
        pass

    @property
    def atom_density(self) -> float:
        """The atom density of the material in the cell, in a/b-cm.

        Returns
        -------
        float, None
            the atom density. If no density is set or it is in mass
            density will return None.
        """
        pass

    @atom_density.setter
    def atom_density(self, density: float):
        pass

    @atom_density.deleter
    def atom_density(self):
        pass

    @property
    def mass_density(self) -> float:
        """The mass density of the material in the cell, in g/cc.

        Returns
        -------
        float, None
            the mass density. If no density is set or it is in atom
            density will return None.
        """
        pass

    @mass_density.setter
    def mass_density(self, density: float):
        pass

    @mass_density.deleter
    def mass_density(self):
        pass

    @property
    def is_atom_dens(self):
        """Whether or not the density is in atom density [a/b-cm].

        True means it is in atom density, False means mass density [g/cc].

        Returns
        -------
        bool
        """
        pass

    @make_prop_val_node("_old_mat_number")
    def old_mat_number(self):
        """The material number provided in the original input file

        Returns
        -------
        int
        """
        pass

    @make_prop_pointer("_surfaces")
    def surfaces(self):
        """List of the Surface objects associated with this cell.

        This list does not convey any of the CGS Boolean logic

        Returns
        -------
        Surfaces
        """
        pass

    @property
    def parameters(self) -> dict[str, str]:
        """A dictionary of the additional parameters for the object.

        e.g.: ``1 0 -1 u=1 imp:n=0.5`` has the parameters
        ``{"U": "1", "IMP:N": "0.5"}``

        Returns
        -------
        dict[str, str]
            a dictionary of the key-value pairs of the parameters.
        """
        pass

    @parameters.setter
    def parameters(self, params):
        pass

    @property
    def complements(self):
        """The Cell objects that this cell is a complement of

        :rtype: :class:`montepy.Cells`
        """
        pass

    @property
    def cells_complementing_this(self):
        """The cells which are a complement of this cell.

        This returns a generator.

        Returns
        -------
        collections.abc.Generator[Cell, None, None]
        """
        pass

    def update_pointers(self, cells, materials, surfaces):
        """Attaches this object to the appropriate objects for surfaces and materials.

        Parameters
        ----------
        cells : Cells
            a Cells collection of the cells in the problem.
        materials : Materials
            a materials collection of the materials in the problem
        surfaces : Surfaces
            a surfaces collection of the surfaces in the problem
        """
        self._surfaces = Surfaces()
        self._complements = Cells()
        if self.old_mat_number is not None:
            if self.old_mat_number > 0:
                try:
                    self._material = materials[self.old_mat_number]
                except KeyError:
                    raise BrokenObjectLinkError(
                        "Cell", self.number, "Material", self.old_mat_number
                    )
            else:
                self._material = None
        self._geometry.update_pointers(cells, surfaces, self)

    def remove_duplicate_surfaces(self, deleting_dict):
        """Updates old surface numbers to prepare for deleting surfaces.

        .. versionchanged:: 1.0.0

            The form of the deleting_dict was changed as :class:`~montepy.Surface` is no longer hashable.

        Parameters
        ----------
        deleting_dict : dict[int, tuple[Surface, Surface]]
            a dict of the surfaces to delete, mapping the old surface to
            the new surface to replace it. The keys are the number of
            the old surface. The values are a tuple of the old surface,
            and then the new surface.
        """
        pass

    def _update_values(self):
        pass

    def _generate_default_tree(self, number: int = None):
        pass

    def validate(self):
        """Validates that the cell is in a usable state."""
        pass

    def link_to_problem(self, problem):
        super().link_to_problem(problem)
        self.complements.link_to_problem(problem)
        self.surfaces.link_to_problem(problem)
        for attr, _ in Cell._INPUTS_TO_PROPERTY.values():
            input = getattr(self, attr, None)
            if input:
                input.link_to_problem(problem)

    def __str__(self):
        if self.material:
            mat_num = self.material.number
        else:
            mat_num = 0
        if self._density:
            if self.is_atom_dens:
                units = "atom/b-cm"
            else:
                units = "g/cm3"
            dens_str = f"DENS: {self._density} {units}"
        else:
            dens_str = "DENS: None"
        ret = f"CELL: {self.number}, mat: {mat_num}, {dens_str}"
        if self.universe and self.universe.number != 0:
            ret += f", universe: {self.universe.number}"
        if self.fill.universe:
            ret += f", filled by: {self.fill.universe}"

        return ret

    def __repr__(self):
        ret = f"CELL: {self.number} \n"
        if self.material:
            ret += str(self.material) + "\n"
        else:
            ret += "Void material \n"
        if self._density:
            ret += f"density: {self._density} "
            if self._is_atom_dens:
                ret += "atom/b-cm\n"
            else:
                ret += "g/cc\n"
        ret += "\n".join([str(s) for s in self.surfaces])
        return ret

    def __lt__(self, other):
        return self.number < other.number

    def __invert__(self):
        if not self.number:
            raise IllegalState(
                f"Cell number must be set for a cell to be used in a geometry definition."
            )
        base_node = UnitHalfSpace(self, True, True)
        return HalfSpace(base_node, Operator.COMPLEMENT)

    def format_for_mcnp_input(self, mcnp_version):
        """Creates a string representation of this MCNP_Object that can be
        written to file.

        Parameters
        ----------
        mcnp_version : tuple
            The tuple for the MCNP version that must be exported to.

        Returns
        -------
        list
            a list of strings for the lines that this input will occupy.
        """
        pass

    def clone(
        self,
        clone_material=False,
        clone_region=False,
        starting_number=None,
        step=None,
        add_collect=True,
    ):
        """Create a new almost independent instance of this cell with a new number.

        This relies mostly on ``copy.deepcopy``.
        All properties and attributes will be a deep copy unless otherwise requested.
        The one exception is this will still be internally linked to the original problem.
        Even if ``clone_region`` is ``True`` the actual region object will be a copy.
        This means that changes to the new cell's geometry will be independent, but may or may not
        refer to the original surfaces.

        .. versionadded:: 0.5.0

        Parameters
        ----------
        clone_material : bool
            Whether to create a new clone of the material.
        clone_region : bool
            Whether to clone the underlying objects (Surfaces, Cells) of
            this cell's region.
        starting_number : int
            The starting number to request for a new cell number.
        step : int
            the step size to use to find a new valid number.

        Returns
        -------
        Cell
            a cloned copy of this cell.
        """
        pass
