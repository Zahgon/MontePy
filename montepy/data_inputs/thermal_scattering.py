# Copyright 2024, Battelle Energy Alliance, LLC All Rights Reserved.
from __future__ import annotations

import montepy
from montepy.data_inputs.data_input import DataInputAbstract, InitInput
from montepy.input_parser.thermal_parser import ThermalParser
from montepy import mcnp_object
from montepy.exceptions import *
from montepy.utilities import *


class ThermalScatteringLaw(DataInputAbstract):
    """Class to hold MT Inputs

    This is designed to be called two ways.
    The first is with a read input file using input_card, comment
    The second is after a read with a material and a comment (using named inputs)

    See Also
    --------

    * :manual63:`5.6.2`
    * :manual62:`110`

    Parameters
    ----------
    input : Union[Input, str]
        the Input object representing this data input
    material : Material
        the parent Material object that owns this
    """

    _parser = ThermalParser()

    def __init__(self, input: InitInput = "", material: montepy.Material = None):
        self._old_number = self._generate_default_node(int, -1)
        self._parent_material = None
        self._scattering_laws = []
        super().__init__(input)
        if input:
            self._old_number = self._input_number
            self._scattering_laws = self._tree["data"].nodes
        else:
            if material:
                self._parent_material = material

    @staticmethod
    def _class_prefix():
        return "mt"

    @staticmethod
    def _has_number():
        pass

    @staticmethod
    def _has_classifier():
        pass

    @make_prop_val_node("_old_number")
    def old_number(self):
        """The material number from the file

        Returns
        -------
        int
        """
        pass

    @property
    def parent_material(self):
        """The Material object this is tied to.

        Returns
        -------
        Material
        """
        pass

    @property
    def thermal_scattering_laws(self):
        """The thermal scattering laws to use for this material as strings.

        Returns
        -------
        list
        """
        pass

    @thermal_scattering_laws.setter
    def thermal_scattering_laws(self, laws):
        pass

    def add_scattering_law(self, law):
        """Adds the requested scattering law to this material

        Parameters
        ----------
        law : str
            the thermal scattering law to add.
        """
        pass

    def validate(self):
        pass

    def _update_values(self):
        pass

    def update_pointers(self, data_inputs):
        """Updates pointer to the thermal scattering data

        Parameters
        ----------
        data_inputs : list
            a list of the data inputs in the problem

        Returns
        -------
        bool
            True iff this input should be removed from
            ``problem.data_inputs``
        """
        # use caching first
        if self._problem:
            try:
                mat = self._problem.materials[self.old_number]
            except KeyError:
                raise MalformedInputError(
                    self._input, "MT input is detached from a parent material"
                )
        # brute force it
        found = False
        for data_input in data_inputs:
            if isinstance(data_input, montepy.data_inputs.material.Material):
                if data_input.number == self.old_number:
                    mat = data_input
                    found = True
                    break
        # actually update things
        if not found:
            raise MalformedInputError(
                self._input, "MT input is detached from a parent material"
            )

        if mat.thermal_scattering:
            raise MalformedInputError(
                self,
                f"Multiple MT inputs were specified for this material: {self.old_number}.",
            )
        mat.thermal_scattering = self
        self._parent_material = mat
        return True

    def __str__(self):
        return f"THERMAL SCATTER: {self.thermal_scattering_laws}"

    def __repr__(self):
        return f"THERMAL SCATTER: material: {self.parent_material}, old_num: {self.old_number}, scatter: {self.thermal_scattering_laws}"
