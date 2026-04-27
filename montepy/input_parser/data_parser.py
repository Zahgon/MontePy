# Copyright 2024, Battelle Energy Alliance, LLC All Rights Reserved.
from montepy.exceptions import *
from montepy.input_parser.tokens import DataLexer
from montepy.input_parser.parser_base import MCNP_Parser, MetaBuilder
from montepy.input_parser import syntax_node


class DataParser(MCNP_Parser):
    """A parser for almost all data inputs.

    Returns
    -------
    SyntaxNode
        a syntax tree for the data input.
    """

    debugfile = None

    @_(
        "introduction",
        "introduction data",
        "introduction data parameters",
        "introduction parameters",
    )
    def data_input(self, p):
        ret = {}
        for key, node in p.introduction.nodes.items():
            ret[key] = node
        if hasattr(p, "data"):
            ret["data"] = p.data
        else:
            ret["data"] = syntax_node.ListNode("empty data")
        if hasattr(p, "parameters"):
            ret["parameters"] = p.parameters
        return syntax_node.SyntaxNode("data", ret)

    @_(
        "classifier_phrase",
        "classifier_phrase MODIFIER padding",
        "padding classifier_phrase",
        "padding classifier_phrase MODIFIER padding",
    )
    def introduction(self, p):
        pass

    @_(
        "number_sequence",
        "isotope_fractions",
        "particle_sequence",
        "text_sequence",
        "kitchen_sink",
    )
    def data(self, p):
        pass

    @_("zaid_phrase number_phrase")
    def isotope_fraction(self, p):
        pass

    @_("isotope_fraction", "isotope_fractions isotope_fraction")
    def isotope_fractions(self, p):
        pass

    @_("ZAID", "ZAID padding")
    def zaid_phrase(self, p):
        pass

    @_("particle_phrase", "particle_sequence particle_phrase")
    def particle_sequence(self, p):
        pass

    @_("PARTICLE", "SURFACE_TYPE", "PARTICLE_SPECIAL")
    def particle_text(self, p):
        pass

    @_("particle_text padding", "particle_text")
    def particle_phrase(self, p):
        pass

    # Manually specifying because more levels break SLY. Might be hitting some hard coded limit.
    @_(
        "NUMBER_WORD",
        "NUM_MULTIPLY",
        "NUMBER_WORD padding ",
        "NUM_MULTIPLY padding",
    )
    def text_phrase(self, p):
        pass

    @_("text_phrase", "text_sequence text_phrase")
    def text_sequence(self, p):
        pass

    @_("kitchen_junk", "kitchen_sink kitchen_junk")
    def kitchen_sink(self, p):
        pass

    @_("number_sequence", "text_sequence", "particle_sequence")
    def kitchen_junk(self, p):
        pass

    @_("classifier param_seperator NUMBER text_phrase")
    def parameter(self, p):
        pass


class ClassifierParser(DataParser):
    """A parser for parsing the first word or classifier of a data input.

    Returns
    -------
    montepy.input_parser.syntax_node.ClassifierNode
        the classifier of the data input.
    """

    debugfile = None

    @_("classifier", "padding classifier")
    def data_classifier(self, p):
        pass


class ParamOnlyDataParser(DataParser):
    """A parser for parsing parameter (key-value pair) only data inputs.

    .e.g., SDEF

    .. versionadded:: 0.3.0

    Returns
    -------
    SyntaxNode
        a syntax tree for the data input.
    """

    debugfile = None

    @_(
        "param_introduction",
        "param_introduction spec_parameters",
    )
    def param_data_input(self, p):
        pass

    @_(
        "classifier_phrase",
        "padding classifier_phrase",
    )
    def param_introduction(self, p):
        pass

    @_("spec_parameter", "spec_parameters spec_parameter")
    def spec_parameters(self, p):
        """A list of the parameters (key, value pairs) for this input.

        Returns
        -------
        ParametersNode
            all parameters
        """
        pass

    @_("spec_classifier param_seperator data")
    def spec_parameter(self, p):
        pass

    @_(
        "KEYWORD",
    )
    def spec_data_prefix(self, p):
        pass

    @_(
        "modifier spec_data_prefix",
        "spec_data_prefix",
        "spec_classifier NUMBER",
        "spec_classifier particle_type",
    )
    def spec_classifier(self, p):
        """The classifier of a data input.

        This represents the first word of the data input.
        E.g.: ``M4``, `IMP:N`, ``F104:p``

        Returns
        -------
        montepy.input_parser.syntax_node.ClassifierNode
        """
        pass
