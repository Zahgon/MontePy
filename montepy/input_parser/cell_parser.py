# Copyright 2024, Battelle Energy Alliance, LLC All Rights Reserved.
from montepy.exceptions import *
from montepy.input_parser.parser_base import MCNP_Parser
from montepy.input_parser import syntax_node


class CellParser(MCNP_Parser):
    """The parser for parsing a Cell input.

    Returns
    -------
    SyntaxNode
        a syntax tree of the cell.
    """

    debugfile = None

    @_(
        "identifier_phrase material geometry_expr cell_parameters",
        "identifier_phrase material geometry_expr",
        "padding identifier_phrase material geometry_expr cell_parameters",
        "padding identifier_phrase material geometry_expr",
    )
    def cell(self, p):
        pass

    @_("number_phrase KEYWORD")
    def cell(self, p):
        pass

    @_(
        "null_ident_phrase",
        "identifier_phrase number_phrase",
        "identifier_phrase null_phrase",
    )
    def material(self, p):
        if len(p) == 1:
            ret_dict = {
                "mat_number": p.null_ident_phrase,
                "density": syntax_node.ValueNode(None, float),
            }
        else:
            ret_dict = {"mat_number": p[0], "density": p[1]}
        return syntax_node.SyntaxNode("material", ret_dict)

    @_('":"')
    def union(self, p):
        return syntax_node.PaddingNode(p[0])

    @_("union padding")
    def union(self, p):
        ret = p.union
        for node in p.padding.nodes:
            is_comment = isinstance(node, syntax_node.CommentNode)
            ret.append(node, is_comment)
        return ret

    @_("geometry_expr union geometry_term")
    def geometry_expr(self, p):
        pass

    @_("geometry_term")
    def geometry_expr(self, p):
        pass

    # handle intersection
    @_("geometry_term padding geometry_factor")
    def geometry_term(self, p):
        pass

    # handle implicit intersection of: ( )( )
    @_("geometry_term geometry_factory")
    def geometry_term(self, p):
        pass

    @_(
        "geometry_term NUM_REPEAT",
        "geometry_term REPEAT",
        "geometry_term NUM_MULTIPLY",
        "geometry_term MULTIPLY",
        "geometry_term NUM_INTERPOLATE padding number_phrase",
        "geometry_term INTERPOLATE padding number_phrase",
        "geometry_term NUM_LOG_INTERPOLATE padding number_phrase",
        "geometry_term LOG_INTERPOLATE padding number_phrase",
    )
    def geometry_term(self, p):
        pass

    @_("geometry_term padding")
    def geometry_term(self, p):
        pass

    @_("geometry_factor")
    def geometry_term(self, p):
        pass

    @_("geometry_factory")
    def geometry_factor(self, p):
        pass

    @_("COMPLEMENT geometry_factory")
    def geometry_factor(self, p):
        pass

    @_("NUMBER")
    def geometry_factory(self, p):
        pass

    @_('"(" geometry_expr ")"', '"(" padding geometry_expr ")"')
    def geometry_factory(self, p):
        pass

    @_(
        "parameter",
        "cell_param",
        "cell_parameters parameter",
        "cell_parameters cell_param",
    )
    def cell_parameters(self, p):
        """A list of the parameters (key, value pairs) for this input.

        Returns
        -------
        ParametersNode
            all parameters
        """
        pass

    @_(
        "classifier param_seperator cell_param_data",
    )
    def cell_param(self, p):
        """A singular Key-value pair.

        Returns
        -------
        SyntaxNode
            the parameter.
        """
        pass

    @_("cell_fill", "transform")
    def cell_param_data(self, p):
        pass

    @_(
        "numerical_phrase transform",
        "indices number_sequence",
        "indices number_sequence transform",
    )
    def cell_fill(self, p):
        """
        A fill parameter data in a cell.
        """
        pass

    @_("index_pair index_pair index_pair")
    def indices(self, p):
        pass

    @_('numerical_phrase ":" numerical_phrase')
    def index_pair(self, p):
        pass

    @_("lparen_phrase number_sequence rparen_phrase")
    def transform(self, p):
        ret = syntax_node.ListNode("cell transform")
        for node in p:
            if isinstance(node, syntax_node.ListNode):
                for n in node.nodes:
                    ret.append(n)
            else:
                ret.append(node)
        return ret
