# Copyright 2024, Battelle Energy Alliance, LLC All Rights Reserved.
from __future__ import annotations
import copy
import numpy as np
import re
from typing import Union

import montepy
from montepy import mcnp_object
from montepy.data_inputs import data_input
from montepy.exceptions import *
from montepy.numbered_mcnp_object import Numbered_MCNP_Object, InitInput
from montepy.utilities import *


class Transform(data_input.DataInputAbstract, Numbered_MCNP_Object):
    """Input to represent a transform input (TR).

    .. versionchanged:: 1.0.0

        Added number parameter

    Parameters
    ----------
    input : Union[Input, str]
        The Input object representing the input
    number : int
        The number to set for this object.
    """

    def __init__(
        self,
        input: InitInput = None,
        pass_through: bool = False,
        number: int = None,
    ):
        self._pass_through = pass_through
        self._old_number = self._generate_default_node(int, -1)
        self._displacement_vector = np.array([])
        self._rotation_matrix = np.array([])
        self._is_in_degrees = False
        self._is_main_to_aux = True
        super().__init__(input)
        self._load_init_num(number)
        if input:
            words = self._tree["data"]
            i = 0
            if len(words) < 3:
                raise MalformedInputError(input, f"Not enough entries were provided")
            modifier = self._classifier.modifier
            if modifier and "*" in modifier.value:
                self._is_in_degrees = True
            else:
                self._is_in_degrees = False
            self._number = self._input_number
            self._old_number = copy.deepcopy(self._number)

            # parse displacement
            values = []
            for j, word in enumerate(words):
                values.append(word.value)
                i += 1
                if j >= 2:
                    break
            self._displacement_vector = np.array(values)

            # parse rotation
            values = []
            for j, word in enumerate(words.nodes[i:]):
                values.append(word.value)
                i += 1
                if j >= 8:
                    break
            self._rotation_matrix = np.array(values)

            self._is_main_to_aux = True
            if len(values) == 9:
                try:
                    word = words[i]
                    word.is_negatable_identifier = True
                    if word.value != 1:
                        raise MalformedInputError(
                            input, f"{word} can't be parsed as 1 or -1"
                        )
                    # negative means not main_to_aux
                    self._is_main_to_aux = not word.is_negative
                # if no more words remain don't worry
                except IndexError:
                    pass

    @staticmethod
    def _class_prefix():
        return "tr"

    @staticmethod
    def _has_number():
        pass

    @staticmethod
    def _has_classifier():
        pass

    @property
    def hidden_transform(self):
        """Whether or not this transform is "hidden" i.e., has no number.

        If True this transform was created from a fill card, and has no number.

        Returns
        -------
        bool
        """
        pass

    @make_prop_pointer("_is_in_degrees", bool)
    def is_in_degrees(self):
        """The rotation matrix is in degrees and not in cosines

        Returns
        -------
        bool
        """
        pass

    @make_prop_val_node("_old_number")
    def old_number(self):
        """The transform number used in the original file

        Returns
        -------
        int
        """
        pass

    @property
    def displacement_vector(self):
        """The transform displacement vector

        Returns
        -------
        numpy.ndarray
        """
        pass

    @displacement_vector.setter
    def displacement_vector(self, vector):
        pass

    @property
    def rotation_matrix(self):
        """The rotation matrix

        Returns
        -------
        numpy.ndarray
        """
        pass

    @rotation_matrix.setter
    def rotation_matrix(self, matrix):
        pass

    @make_prop_pointer("_is_main_to_aux", bool)
    def is_main_to_aux(self):
        """Whether or not the displacement vector points from the main origin to auxilary
        origin, or vice versa.

        Returns
        -------
        bool
        """
        pass

    def __str__(self):
        return f"TRANSFORM: {self.number}"

    def __repr__(self):
        ret = f"TRANSFORM: {self.number}\n"
        ret += f"DISPLACE: {self.displacement_vector}\n"
        ret += f"ROTATE: {self.rotation_matrix}\n"
        ret += f"MAIN_TO_AUX: {self.is_main_to_aux}\n"
        return ret

    def _update_values(self):
        # update in degrees
        pass

    def validate(self):
        pass

    def equivalent(self, other, tolerance):
        """Determines if this is effectively equivalent to another transformation

        Parameters
        ----------
        other : Transform
            The transform to compare self again.
        tolerance : float
            the allowable difference in any attribute to still be
            considered equivalent.

        Returns
        -------
        bool
            True iff all transform elements in both are within the
            tolerance of each other.
        """
        pass
