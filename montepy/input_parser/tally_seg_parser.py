# Copyright 2024, Battelle Energy Alliance, LLC All Rights Reserved.
from montepy.input_parser.data_parser import DataParser
from montepy.input_parser import syntax_node


class TallySegmentParser(DataParser):
    """A barebone parser for parsing tally segment inputs before they are fully implemented.

    .. versionadded:: 0.2.10

    Returns
    -------
    SyntaxNode
        a syntax tree for the data input.
    """

    debugfile = None

    @_("introduction tally_specification")
    def tally(self, p):
        pass

    @_(
        "tally_numbers",
        "tally_numbers end_phrase",
        "tally_numbers end_phrase end_phrase",
    )
    def tally_specification(self, p):
        pass

    @_("PARTICLE", "PARTICLE padding", "TEXT", "TEXT padding")
    def end_phrase(self, p):
        """A non-zero number with or without padding.

        Returns
        -------
        ValueNode
            a float ValueNode
        """
        pass

    @_(
        "tally_numbers tally_numbers",
        "number_sequence",
        "tally_numbers padding",
    )
    def tally_numbers(self, p):
        pass
