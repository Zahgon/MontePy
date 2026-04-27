# Copyright 2024 - 2025, Battelle Energy Alliance, LLC All Rights Reserved.
import itertools as it
from numbers import Integral, Real
import numpy as np

from montepy.data_inputs.cell_modifier import CellModifierInput, InitInput
from montepy.data_inputs.transform import Transform
from montepy.exceptions import *
from montepy.input_parser.block_type import BlockType
from montepy.input_parser.mcnp_input import Input, Jump
from montepy.input_parser import syntax_node
from montepy.mcnp_object import MCNP_Object
from montepy.universe import Universe
from montepy.utilities import *


def _verify_3d_index(self, indices):
    pass


class Fill(CellModifierInput):
    """Object to handle the ``FILL`` input in cell and data blocks.

    Parameters
    ----------
    input : Union[Input, str]
        the Input object representing this data input
    in_cell_block : bool
        if this card came from the cell block of an input file.
    key : str
        the key from the key-value pair in a cell
    value : SyntaxNode
        the value syntax tree from the key-value pair in a cell
    """

    DIMENSIONS = {"i": 0, "j": 1, "k": 2}
    """Maps the dimension to its axis number"""

    def __init__(
        self,
        input: InitInput = None,
        in_cell_block: bool = False,
        key: str = None,
        value: syntax_node.SyntaxNode = None,
    ):
        self._old_number = self._generate_default_node(int, None)
        self._old_numbers = None
        self._universe = None
        self._universes = None
        self._transform = None
        self._hidden_transform = None
        self._old_transform_number = None
        self._multi_universe = False
        self._min_index = None
        self._max_index = None
        super().__init__(input, in_cell_block, key, value)
        if self.in_cell_block:
            if key:
                self._parse_cell_input(key, value)
        elif input:
            self._old_numbers = []
            values = self.data
            for value in values:
                try:
                    value.convert_to_int()
                    if value.value is not None:
                        assert value.value >= 0
                        self._old_numbers.append(value)
                    else:
                        self._old_numbers.append(value)
                except (ValueError, AssertionError) as e:
                    raise MalformedInputError(
                        input,
                        f"Cell fill must be set to a valid universe, {value} was given",
                    )

    def _generate_default_cell_tree(self):
        pass

    @staticmethod
    def _generate_cell_data_tree():
        """
        Generates a default syntax tree for the data of a cell fill (indices, universes, transform).
        """
        pass

    def _precondition_tree(self, data):
        """
        Converts a listNode payload (if only one universe is given) to the proper syntax tree.
        """
        pass

    def _parse_cell_input(self, key, value):
        """Parses the information provided in the cell input.

        Parameters
        ----------
        key : str
            The key given in the cell
        value : str
            the value given in the cell
        """
        pass

    def _parse_matrix(self, value):
        """Parses a matrix fill of universes.

        Parameters
        ----------
        value : SyntaxNode
            the value in the cell
        """
        pass

    @staticmethod
    def _class_prefix():
        return "fill"

    @staticmethod
    def _has_number():
        pass

    @staticmethod
    def _has_classifier():
        pass

    @property
    def universe(self):
        """The universe that this cell will be filled with.

        Only returns a value when :func:`multiple_universes` is False, otherwise none.

        Returns
        -------
        Universe
            the universe that the cell will be filled with, or None
        """
        pass

    @universe.setter
    def universe(self, value):
        pass

    @universe.deleter
    def universe(self):
        pass

    @property
    def universes(self):
        """The universes that this cell will be filled with in a lattice.

        Only returns a value when :func:`multiple_universes` is true, otherwise none.

        Arrays with fewer than 3 dimensions are automatically expanded to 3D by adding dimensions at the end (e.g., a 1D array of shape (N,) becomes (N, 1, 1) and a 0D array becomes (1, 1, 1)).


        Returns
        -------
        numpy.ndarray
            the universes that the cell will be filled with as a 3-D
            array.


        See Also
        --------

        * :manual631sub:`5.5.5.3`
        * :manual63sub:`5.5.5.3`
        * :manual62:`87`


        .. versionchanged:: 1.2.0

            * Now supports setting the universes with a numpy array of up to 3-dimensional universe IDs.
            * Automatic expansion of lower-dimensional arrays to 3D



        Examples
        --------
        Setting the universes with a numpy array of universe IDs:

        >>> import montepy
        >>> import numpy as np
        >>> problem = montepy.MCNP_Problem("")
        >>> cell = montepy.Cell()
        >>> cell.number = 1
        >>> problem.cells.append(cell)
        >>> u1 = montepy.Universe(number=1)
        >>> u2 = montepy.Universe(number=2)
        >>> problem.universes.append(u1)
        >>> problem.universes.append(u2)
        >>> cell.fill.universes = np.array([[[1, 2, 0]]])
        >>> cell.fill.universes[0, 0, 0]
        Universe: Number: 1 Problem: set, Cells: []
        >>> cell.fill.universes[0, 0, 1]
        Universe: Number: 2 Problem: set, Cells: []
        >>> print(cell.fill.universes[0, 0, 2])
        None

        Arrays with fewer than 3 dimensions are expanded to 3D:

        >>> cell.fill.universes = np.array([1, 2])  # 1D array
        >>> cell.fill.universes.shape
        (2, 1, 1)
        >>> cell.fill.universes = np.array([[1, 2]])  # 2D array
        >>> cell.fill.universes.shape
        (1, 2, 1)
        >>> cell.fill.universes = np.array(1)  # 0D array
        >>> cell.fill.universes.shape
        (1, 1, 1)




        Parameters
        ----------
        value : numpy.ndarray or None
            A 3D numpy array of :class:`~montepy.Universe` objects,
            a 3D numpy array of integer universe IDs, or None to clear the
            universes. Arrays with 0, 1, or 2 dimensions are automatically
            expanded to 3D by adding dimensions at the end.
        """
        pass

    @universes.setter
    def universes(self, value):
        pass

    @universes.deleter
    def universes(self):
        pass

    @make_prop_pointer(
        "_min_index",
        (list, np.ndarray),
        validator=_verify_3d_index,
        deletable=True,
    )
    def min_index(self):
        """The minimum indices of the matrix in each dimension.

        For the order of the indices see: ``DIMENSIONS``.

        Returns
        -------
        :class:`numpy.ndarray`
            the minimum indices of the matrix for complex fills
        """
        pass

    @make_prop_pointer(
        "_max_index",
        (list, np.ndarray),
        validator=_verify_3d_index,
        deletable=True,
    )
    def max_index(self):
        """The maximum indices of the matrix in each dimension.

        For the order of the indices see: ``DIMENSIONS``.

        Returns
        -------
        :class:`numpy.ndarray`
            the maximum indices of the matrix for complex fills
        """
        pass

    @property
    def multiple_universes(self):
        """Whether or not this cell is filled with multiple universes in a matrix.

        Returns
        -------
        bool
            True if this cell contains multiple universes
        """
        pass

    @multiple_universes.setter
    def multiple_universes(self, value):
        pass

    @make_prop_val_node("_old_number")
    def old_universe_number(self):
        """The number of the universe that this is filled by taken from the input.

        Returns
        -------
        int
            the old universe number
        """
        pass

    @property
    def old_universe_numbers(self):
        """The numbers of the universes that this is filled by taken from the input.

        Returns
        -------
        :class:`numpy.ndarray`
            the old universe numbers
        """
        pass

    @property
    def hidden_transform(self):
        """Whether or not the transform used is hidden.

        This is true when an unnumbered transform is used
        e.g., ``FILL=1 (1.0 2.0 3.0)``.

        Returns
        -------
        bool
            True iff the transform used is hidden
        """
        pass

    @property
    def has_information(self):
        pass

    @property
    def _tree_value(self):
        pass

    @property
    def transform(self):
        """The transform for this fill (if any).

        Returns
        -------
        Transform
            the transform for the filling universe for this cell.
        """
        return self._transform

    @transform.setter
    def transform(self, value):
        if not isinstance(value, (Transform, type(None))):
            raise TypeError("Transform must be set to a Transform.")
        self._transform = value
        if value is not None:
            self._hidden_transform = value.hidden_transform
        else:
            self._hidden_transform = False

    @transform.deleter
    def transform(self):
        self._transform = None

    @make_prop_val_node("_old_transform_number")
    def old_transform_number(self):
        """The number of the transform specified in the input.

        Returns
        -------
        int
            the original number for the transform from the input.
        """
        pass

    def merge(self, other):
        raise MalformedInputError(
            other._input, "Cannot have two lattice inputs for the problem"
        )

    def push_to_cells(self):
        def get_universe(number):
            return self._problem.universes[number]

        if self.in_cell_block:
            if self.old_transform_number:
                self._transform = self._problem.transforms[self.old_transform_number]
            if (
                self.old_universe_number is not None
                or self.old_universe_numbers is not None
            ):
                if isinstance(self.old_universe_numbers, np.ndarray):
                    self._universes = np.empty_like(
                        self.old_universe_numbers, dtype="O"
                    )
                    for i in self._axis_range(0):
                        for j in self._axis_range(1):
                            for k in self._axis_range(2):
                                self._universes[i][j][k] = get_universe(
                                    self.old_universe_numbers[i][j][k].item()
                                )
                else:
                    self._universe = get_universe(self.old_universe_number)
        else:
            if not self.set_in_cell_block and self.old_universe_numbers:
                for cell, old_number in zip(self._problem.cells, self._old_numbers):
                    if not isinstance(old_number, Jump):
                        cell._fill._old_number = old_number
            for cell in self._problem.cells:
                cell._fill.push_to_cells()

    def _clear_data(self):
        self._old_number = None
        self._universe = None

    def _axis_range(self, axis):
        """Returns an iterator for iterating over the given axis.

        Parameters
        ----------
        axis : int
            the number of the axis to iterate over

        Returns
        -------
        range
            range
        """
        return range(self._axis_size(axis))

    def _axis_size(self, axis):
        """Get the length of the given axis.

        Parameters
        ----------
        axis : int
            the axis to probe into.

        Returns
        -------
        int
            the length of the given axis of the universe matrix.
        """
        return int(self.max_index[axis] - self.min_index[axis]) + 1

    @property
    def _sizes(self):
        """The axis sizes of the matrix.

        Returns
        -------
        tuple
            a tuple of the matrix shape.
        """
        pass

    def __str__(self):
        return f"Fill: Universe: {self.universe}, transform: {self.transform}"

    def __repr__(self):
        return (
            f"Fill: set_in_cell: {self.set_in_cell_block}, in_cell: {self.in_cell_block} "
            f"old_number: {self.old_universe_number}, old_transform: {self._old_transform_number} "
            f"old_numbers: {self.old_universe_numbers} "
            f"Universe: {self.universe}, universes: {self.universes}, transform: {self.transform} "
            f"Multi_universe: {self._multi_universe} hidden_transform: {self.hidden_transform} "
            f"Min/Max: {str(self.min_index) + ' ' +str(self.max_index) if self._multi_universe == True  else 'None'}"
        )

    def _update_cell_values(self):
        pass

    def _update_cell_transform_values(self):
        """
        Updates cell fill tree with the new transform data.
        """
        pass

    def _update_cell_universes(self):
        """
        Updates cell fill tree with the universe(s) data.
        """
        pass

    def _update_multi_index_limits(self):
        """
        Updates cell fill tree with the indices limit for a multi-universe fill.
        """
        pass
