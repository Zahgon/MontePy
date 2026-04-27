# Copyright 2024, Battelle Energy Alliance, LLC All Rights Reserved.
from montepy.input_parser.data_parser import DataParser
from montepy.input_parser import syntax_node


class ThermalParser(DataParser):
    """A parser for thermal scattering law inputs.

    Returns
    -------
    SyntaxNode
    """

    debugfile = None

    @_("introduction thermal_law_sequence")
    def thermal_mat(self, p):
        pass

    @_("thermal_law", "thermal_law_sequence thermal_law")
    def thermal_law_sequence(self, p):
        pass

    @_("THERMAL_LAW", "THERMAL_LAW padding")
    def thermal_law(self, p):
        pass
