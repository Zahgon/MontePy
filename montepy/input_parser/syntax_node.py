# Copyright 2024-2025, Battelle Energy Alliance, LLC All Rights Reserved.
from abc import ABC, abstractmethod
import re
import warnings
import collections
import copy
import itertools as it
import enum
import math
from numbers import Integral, Real

from montepy import input_parser
from montepy import constants
from montepy.constants import rel_tol, abs_tol
from montepy.exceptions import *
from montepy.input_parser.shortcuts import Shortcuts
from montepy.geometry_operators import Operator
from montepy.particle import Particle
from montepy.utilities import fortran_float


class SyntaxNodeBase(ABC):
    """A base class for all syntax nodes.

    A syntax node is any component of the syntax tree
    for a parsed input.

    Parameters
    ----------
    name : str
        a name for labeling this node.
    """

    def __init__(self, name):
        self._name = name
        self._nodes = []

    def append(self, node):
        """Append the node to this node.

        Parameters
        ----------
        node : SyntaxNodeBase, str, None
            node
        """
        self._nodes.append(node)

    @property
    def nodes(self):
        """The children nodes of this node.

        Returns
        -------
        list
            a list of the nodes.
        """
        pass

    def __len__(self):
        return len(self.nodes)

    @property
    def name(self):
        """The name for the node.

        Returns
        -------
        str
            the node's name.
        """
        pass

    @name.setter
    def name(self, name):
        pass

    @abstractmethod
    def format(self):
        """Generate a string representing the tree's current state.

        Returns
        -------
        str
            the MCNP representation of the tree's current state.
        """
        pass

    @property
    @abstractmethod
    def comments(self):
        """A generator of all comments contained in this tree.

        Returns
        -------
        Generator
            the comments in the tree.
        """
        pass

    def get_trailing_comment(self):
        """Get the trailing ``c`` style  comments if any.

        Returns
        -------
        list
            The trailing comments of this tree.
        """
        if len(self.nodes) == 0:
            return
        tail = self.nodes[-1]
        if isinstance(tail, SyntaxNodeBase):
            return tail.get_trailing_comment()

    def _delete_trailing_comment(self):
        """Deletes the trailing comment if any."""
        if len(self.nodes) == 0:
            return
        tail = self.nodes[-1]
        if isinstance(tail, SyntaxNodeBase):
            tail._delete_trailing_comment()

    def _grab_beginning_comment(self, extra_padding):
        """Consumes the provided comment, and moves it to the beginning of this node.

        Parameters
        ----------
        extra_padding : list
            the padding comment to add to the beginning of this padding.
        """
        if len(self.nodes) == 0 or extra_padding is None:
            return
        head = self.nodes[0]
        if isinstance(head, SyntaxNodeBase):
            head._grab_beginning_comment(extra_padding)

    def check_for_graveyard_comments(self, has_following_input=False):
        """Checks if there is a graveyard comment that is preventing information from being part of the tree, and handles
        them.

        A graveyard comment is one that accidentally suppresses important information in the syntax tree.

        For example::

            imp:n=1 $ grave yard Vol=1

        Should be::

            imp:n=1 $ grave yard
            Vol=1

        These graveyards are handled by appending a new line, and the required number of continue spaces to the
        comment.

        .. versionadded:: 0.4.0

        Parameters
        ----------
        has_following_input : bool
            Whether there is another input (cell modifier) after this
            tree that should be continued.

        Returns
        -------
        None
        """
        flatpack = self.flatten()
        if len(flatpack) == 0:
            return
        first = flatpack[0]
        if has_following_input:
            flatpack.append("")
        for second in flatpack[1:]:
            if isinstance(first, ValueNode):
                padding = first.padding
            elif isinstance(first, PaddingNode):
                padding = first
            else:
                padding = None
            if padding:
                if padding.has_graveyard_comment() and not isinstance(
                    second, PaddingNode
                ):
                    padding.append("\n")
                    padding.append(" " * constants.BLANK_SPACE_CONTINUE)
            first = second

    def flatten(self):
        """Flattens this tree structure into a list of leaves.

        .. versionadded:: 0.4.0

        Returns
        -------
        list
            a list of ValueNode and PaddingNode objects from this tree.
        """
        ret = []
        for node in self.nodes:
            if node is None:
                continue
            if isinstance(node, (ValueNode, PaddingNode, CommentNode, str)):
                ret.append(node)
            else:
                ret += node.flatten()
        return ret

    def _pretty_str(self):
        pass


class SyntaxNode(SyntaxNodeBase):
    """A general syntax node for handling inner tree nodes.

    This is a generalized wrapper for a dictionary.
    The order of the dictionary is significant.

    This does behave like a dict for collecting items. e.g.,

    .. code-block:: python

        value = syntax_node["start_pad"]
        if key in syntax_node:
            pass

    Parameters
    ----------
    name : str
        a name for labeling this node.
    parse_dict : dict
        the dictionary of the syntax tree nodes.
    """

    def __init__(self, name, parse_dict):
        super().__init__(name)
        self._name = name
        self._nodes = parse_dict

    def __getitem__(self, key):
        return self.nodes[key]

    def __contains__(self, key):
        return key in self.nodes

    def get_value(self, key):
        """Get a value from the syntax tree.

        Parameters
        ----------
        key : str
            the key for the item to get.

        Returns
        -------
        SyntaxNodeBase
            the node in the syntax tree.

        Raises
        ------
        KeyError
            if key is not in SyntaxNode
        """
        pass

    def __str__(self):
        return f"<Node: {self.name}: {self.nodes}>"

    def __repr__(self):
        return str(self)

    def format(self):
        pass

    @property
    def comments(self):
        pass

    def get_trailing_comment(self):
        node = self._get_trailing_node()
        if node:
            return node.get_trailing_comment()

    def _grab_beginning_comment(self, extra_padding):
        """Consumes the provided comment, and moves it to the beginning of this node.

        Parameters
        ----------
        extra_padding : list
            the padding comment to add to the beginning of this padding.
        """
        if len(self.nodes) == 0 or extra_padding is None:
            return
        head = next(iter(self.nodes.values()))
        if isinstance(head, SyntaxNodeBase):
            head._grab_beginning_comment(extra_padding)

    def _get_trailing_node(self):
        if len(self.nodes) == 0:
            return
        for node in reversed(self.nodes.values()):
            if node is not None:
                if isinstance(node, ValueNode):
                    if node.value is not None:
                        return node
                elif len(node) > 0:
                    return node

    def _delete_trailing_comment(self):
        node = self._get_trailing_node()
        node._delete_trailing_comment()

    def flatten(self):
        ret = []
        for node in self.nodes.values():
            if isinstance(node, (ValueNode, PaddingNode)):
                ret.append(node)
            else:
                ret += node.flatten()
        return ret

    def _pretty_str(self):
        pass


class GeometryTree(SyntaxNodeBase):
    """A syntax tree that is a binary tree for representing CSG geometry logic.

    .. versionchanged:: 0.4.1
        Added left/right_short_type

    Parameters
    ----------
    name : str
        a name for labeling this node.
    tokens : dict
        The nodes that are in the tree.
    op : str
        The string representation of the Operator to use.
    left : GeometryTree, ValueNode
        the node of the left side of the binary tree.
    right : GeometryTree, ValueNode
        the node of the right side of the binary tree.
    left_short_type : Shortcuts
        The type of Shortcut that right left leaf is involved in.
    right_short_type : Shortcuts
        The type of Shortcut that the right leaf is involved in.
    """

    def __init__(
        self,
        name,
        tokens,
        op,
        left,
        right=None,
        left_short_type=None,
        right_short_type=None,
    ):
        super().__init__(name)
        assert all(list(map(lambda v: isinstance(v, SyntaxNodeBase), tokens.values())))
        self._nodes = tokens
        self._operator = Operator(op)
        self._left_side = left
        self._right_side = right
        self._left_short_type = left_short_type
        self._right_short_type = right_short_type

    def __str__(self):
        return (
            f"Geometry: < {self._left_side}"
            f" {f'Short:{self._left_short_type.value}' if self._left_short_type else ''}"
            f" {self._operator} {self._right_side} "
            f"{f'Short:{self._right_short_type.value}' if self._right_short_type else ''}>"
        )

    def _pretty_str(self):
        pass

    def __repr__(self):
        return str(self)

    def format(self):
        pass

    def mark_last_leaf_shortcut(self, short_type):
        """Mark the final (rightmost) leaf node in this tree as being a shortcut.

        Parameters
        ----------
        short_type : Shortcuts
            the type of shortcut that this leaf is.
        """
        pass

    def _flatten_shortcut(self):
        """Flattens this tree into a ListNode.

        This will add ShortcutNodes as well.

        Returns
        -------
        montepy.input_parser.syntax_node.ListNode
        """
        pass

    def _format_shortcut(self):
        """Handles formatting a subset of tree that has shortcuts in it."""
        pass

    @property
    def comments(self):
        pass

    @property
    def left(self):
        """The left side of the binary tree.

        Returns
        -------
        GeometryTree, ValueNode
            the left node of the syntax tree.
        """
        pass

    @property
    def right(self):
        """The right side of the binary tree.

        Returns
        -------
        GeometryTree, ValueNode
            the right node of the syntax tree.
        """
        pass

    @property
    def operator(self):
        """The operator used for the binary tree.

        Returns
        -------
        Operator
            the operator used.
        """
        return self._operator

    def __iter__(self):
        """Iterates over the leafs"""
        self._iter_l_r = False
        self._iter_complete = False
        self._sub_iter = None
        return self

    def __next__(self):
        if self._iter_complete:
            raise StopIteration
        if not self._iter_l_r:
            node = self.left
        if self._iter_l_r and self.right is not None:
            node = self.right
        if isinstance(node, ValueNode):
            if not self._iter_l_r:
                if self.right is not None:
                    self._iter_l_r = True
                else:
                    self._iter_complete = True
            else:
                self._iter_complete = True
            return node
        if self._sub_iter is None:
            self._sub_iter = iter(node)
        try:
            return next(self._sub_iter)
        except StopIteration:
            self._sub_iter = None
            if not self._iter_l_r:
                if self.right is not None:
                    self._iter_l_r = True
                else:
                    self._iter_complete = True
            else:
                raise StopIteration
            return next(self)

    def flatten(self):
        ret = []
        for node in self.nodes.values():
            if isinstance(node, (ValueNode, PaddingNode)):
                ret.append(node)
            else:
                ret += node.flatten()
        return ret


class PaddingNode(SyntaxNodeBase):
    """A syntax tree node to represent a collection of sequential padding elements.

    Parameters
    ----------
    token : str
        The first padding token for this node.
    is_comment : bool
        If the token provided is a comment.
    """

    def __init__(self, token=None, is_comment=False):
        super().__init__("padding")
        if token is not None:
            self.append(token, is_comment)

    def __str__(self):
        return f"<Padding, {self._nodes}>"

    def __repr__(self):
        return str(self)

    def __iadd__(self, other):
        if not isinstance(other, type(self)):
            raise TypeError(f"Can only combine with PaddingNodes. {other} given.")
        self._nodes += other.nodes
        return self

    @property
    def value(self):
        """A string representation of the contents of this node.

        All of the padding will be combined into a single string.

        Returns
        -------
        str
            a string sequence of the padding.
        """
        pass

    def is_space(self, i):
        """Determine if the value at i is a space or not.

        Notes
        -----
        the newline, ``\\n``, by itself is not considered a space.

        Parameters
        ----------
        i : int
            the index of the element to check.

        Returns
        -------
        bool
            true iff the padding at that node is only spaces that are
            not ``\\n``.

        Raises
        ------
        IndexError
            if the index i is not in ``self.nodes``.
        """
        pass

    def has_space(self):
        """Determines if there is syntactically significant space anywhere in this node.

        Returns
        -------
        bool
            True if there is syntactically significant (not in a
            comment) space.
        """
        pass

    def append(self, val, is_comment=False):
        """Append the node to this node.

        Parameters
        ----------
        node : str, CommentNode
            node
        is_comment : bool
            whether or not the node is a comment.
        """
        if is_comment and not isinstance(val, CommentNode):
            val = CommentNode(val)
        if isinstance(val, CommentNode):
            self.nodes.append(val)
            return
        parts = val.split("\n")
        if len(parts) > 1:
            for part in parts[:-1]:
                if part:
                    self._nodes += [part, "\n"]
                else:
                    self._nodes.append("\n")
            if parts[-1]:
                self._nodes.append(parts[-1])
        else:
            self._nodes.append(val)

    def format(self):
        pass

    @property
    def comments(self):
        pass

    def _get_first_comment(self):
        """Get the first index that is a ``c`` style comment.

        Returns
        -------
        int, None
            the index of the first comment, if there is no comment then
            None.
        """
        for i, item in enumerate(self.nodes):
            if isinstance(item, CommentNode) and not item.is_dollar:
                return i
        return None

    def get_trailing_comment(self):
        i = self._get_first_comment()
        if i is not None:
            return self.nodes[i:]
        return None

    def _delete_trailing_comment(self):
        i = self._get_first_comment()
        if i is not None:
            del self._nodes[i:]

    def _grab_beginning_comment(self, extra_padding):
        """Consumes the provided comment, and moves it to the beginning of this node.

        Parameters
        ----------
        extra_padding : list
            the padding comment to add to the beginning of this padding.
        """
        if extra_padding[-1] != "\n":
            extra_padding.append("\n")
        self._nodes = extra_padding + self.nodes

    def __eq__(self, other):
        if not isinstance(other, (type(self), str)):
            return False
        if isinstance(other, type(self)):
            other = other.format()
        return self.format() == other

    def has_graveyard_comment(self):
        """Checks if there is a graveyard comment that is preventing information from being part of the tree.

        A graveyard comment is one that accidentally suppresses important information in the syntax tree.

        For example::

            imp:n=1 $ grave yard Vol=1

        Should be::

            imp:n=1 $ grave yard
            Vol=1

        .. versionadded:: 0.4.0

        Returns
        -------
        bool
            True if this PaddingNode contains a graveyard comment.
        """
        found = False
        for i, item in reversed(list(enumerate(self.nodes))):
            if isinstance(item, CommentNode):
                found = True
                break
        if not found:
            return False
        trail = self.nodes[i:]
        if len(trail) == 1:
            if trail[0].format().endswith("\n"):
                return False
            return True
        for node in trail[1:]:
            if node == "\n":
                return False
        return True


class CommentNode(SyntaxNodeBase):
    """Object to represent a comment in an MCNP problem.

    Parameters
    ----------
    input : sly.lex.Token
        the token from the lexer
    """

    _MATCHER = re.compile(
        rf"""(?P<delim>
                (\s{{0,{constants.BLANK_SPACE_CONTINUE-1}}}C\s?)
                |(\$\s?)
             )
            (?P<contents>.*)""",
        re.I | re.VERBOSE,
    )
    """A re matcher to confirm this is a C style comment."""

    def __init__(self, input):
        super().__init__("comment")
        is_dollar, node = self._convert_to_node(input)
        self._is_dollar = is_dollar
        self._nodes = [node]

    def _convert_to_node(self, token):
        """Converts the token to a Syntax Node to store.

        Parameters
        ----------
        token : str
            the token to convert.

        Returns
        -------
        SyntaxNode
            the SyntaxNode of the Comment.
        """
        if match := self._MATCHER.match(token):
            start = match["delim"]
            comment_line = match["contents"]
            is_dollar = "$" in start
        else:
            start = token
            comment_line = ""
            is_dollar = "$" in start
        return (
            is_dollar,
            SyntaxNode(
                "comment",
                {
                    "delimiter": ValueNode(start, str),
                    "data": ValueNode(comment_line, str),
                },
            ),
        )

    def append(self, token):
        """Append the comment token to this node.

        Parameters
        ----------
        token : str
            the comment token
        """
        is_dollar, node = self._convert_to_node(token)
        if is_dollar or self._is_dollar:
            raise TypeError(
                f"Cannot append multiple comments to a dollar comment. {token} given."
            )
        self._nodes.append(node)

    @property
    def is_dollar(self):
        """Whether or not this CommentNode is a dollar sign ($) comment.

        Returns
        -------
        bool
            True iff this is a dollar sign comment.
        """
        pass

    @property
    def contents(self):
        """The contents of the comments without delimiters (i.e., $/C).

        Returns
        -------
        str
            String of the contents
        """
        pass

    def format(self):
        pass

    @property
    def comments(self):
        pass

    def __str__(self):
        return self.format()

    def _pretty_str(self):
        pass

    def __repr__(self):
        ret = f"COMMENT: "
        for node in self.nodes:
            ret += node.format()
        return ret

    def __eq__(self, other):
        return str(self) == str(other)


class ValueNode(SyntaxNodeBase):
    """A syntax node to represent the leaf node.

    This stores the original input token, the current value,
    and the possible associated padding.

    Parameters
    ----------
    token : str
        the original token for the ValueNode.
    token_type : type
        the type for the ValueNode.
    padding : PaddingNode
        the padding for this node.
    never_pad : bool
        If true an ending space will never be added to this.
    """

    _FORMATTERS = {
        float: {
            "value_length": 0,
            "precision": 5,
            "zero_padding": 0,
            "sign": "-",
            "divider": "e",
            "exponent_length": 0,
            "exponent_zero_pad": 0,
            "as_int": False,
            "int_tolerance": 1e-6,
            "is_scientific": True,
            "rel_eps": 1e-6,
            "abs_eps": 1e-9,
        },
        int: {"value_length": 0, "zero_padding": 0, "sign": "-"},
        str: {"value_length": 0},
    }
    """The default formatters for each type."""

    _SCIENTIFIC_FINDER = re.compile(
        r"""
            [+\-]?                      # leading sign if any
            (?P<significand>\d+\.*\d*)  # the actual number
            ((?P<e>[eE])                 # non-optional e with +/-
            [+\-]?|
            [+\-])                  #non-optional +/- if fortran float is used
            (?P<exponent>\d+)                    #exponent
        """,
        re.VERBOSE,
    )
    """A regex for finding scientific notation."""

    def __init__(self, token, token_type, padding=None, never_pad=False):
        super().__init__("")
        self._token = token
        self._type = token_type
        self._formatter = self._FORMATTERS[token_type].copy()
        self._is_neg_id = False
        self._is_neg_val = False
        self._og_value = None
        self._never_pad = never_pad
        if token is None:
            self._value = None
        elif isinstance(token, input_parser.mcnp_input.Jump):
            self._value = None
        elif token_type == float:
            self._value = fortran_float(token)
        elif token_type == int:
            self._value = int(token)
        else:
            self._value = token
        self._og_value = self.value
        self._padding = padding
        self._nodes = [self]
        self._is_reversed = False

    def convert_to_int(self):
        """Converts a float ValueNode to an int ValueNode."""
        pass

    def convert_to_enum(
        self, enum_class, allow_none=False, format_type=str, switch_to_upper=False
    ):
        """Converts the ValueNode to an Enum for allowed values.

        Parameters
        ----------
        enum_class : type
            the class for the enum to use.
        allow_none : bool
            Whether or not to allow None as a value.
        format_type : type
            the base data type to format this ValueNode as.
        switch_to_upper : bool
            Whether or not to convert a string to upper case before
            convert to enum.
        """
        pass

    def convert_to_str(self):
        """Converts this ValueNode to being a string type.

        .. versionadded:: 1.0.0

        """
        pass

    @property
    def is_negatable_identifier(self):
        """Whether or not this value is a negatable identifier.

        Example use: the surface transform or periodic surface is switched based on positive
        or negative.

        This means:
            1. the ValueNode is an int.
            2. The ``value`` will always be positive.
            3. The ``is_negative`` property will be available.

        Returns
        -------
        bool
            the state of this marker.
        """
        pass

    @is_negatable_identifier.setter
    def is_negatable_identifier(self, val):
        pass

    @property
    def is_negatable_float(self):
        """Whether or not this value is a negatable float.

        Example use: cell density.

        This means:
            1. the ValueNode is an int.
            2. The ``value`` will always be positive.
            3. The ``is_negative`` property will be available.

        Returns
        -------
        bool
            the state of this marker.
        """
        pass

    @is_negatable_float.setter
    def is_negatable_float(self, val):
        pass

    @property
    def is_negative(self):
        """Whether or not this value is negative.

        If neither :func:`is_negatable_float` or :func:`is_negatable_identifier` is true
        then this will return ``None``.

        Returns
        -------
        bool, None
            true if this value is negative (either in input or through
            state).
        """
        pass

    @is_negative.setter
    def is_negative(self, val):
        pass

    def _reverse_engineer_formatting(self):
        """Tries its best to figure out and update the formatter based on the token's format."""
        pass

    def _reverse_engineer_float(self):
        pass

    def _can_float_to_int_happen(self):
        """Checks if you can format a floating point as an int.

        E.g., 1.0 -> 1

        Considers if this was done in the input, and if the value is close to the int value.

        Returns
        -------
        bool.
        """
        pass

    @property
    def _print_value(self):
        """The print version of the value.

        This takes a float/int that is negatable, and negates it
        based on the ``is_negative`` value.

        Returns
        -------
        int, float
        """
        pass

    @property
    def _value_changed(self):
        """Checks if the value has changed at all from first parsing.

        Used to shortcut formatting and reverse engineering.

        Returns
        -------
        bool
        """
        pass

    def _avoid_rounding_truncation(self):
        """
        Detects when not enough digits are in original input to preserve precision.

        This will update the precision in the formatter to the necessary
        value to preserve the precision.
        """
        pass

    def format(self):
        pass

    @property
    def comments(self):
        pass

    def get_trailing_comment(self):
        if self.padding is None:
            return
        return self.padding.get_trailing_comment()

    def _delete_trailing_comment(self):
        if self.padding is None:
            return
        self.padding._delete_trailing_comment()

    @property
    def padding(self):
        """The padding if any for this ValueNode.

        Returns
        -------
        PaddingNode
            the padding if any.
        """
        pass

    @padding.setter
    def padding(self, pad):
        pass

    @property
    def type(self):
        """The data type for this ValueNode.

        Examples: float, int, str, Lattice

        Returns
        -------
        type
            the class for the value of this node.
        """
        pass

    @property
    def token(self):
        """The original text (token) for this ValueNode.

        Returns
        -------
        str
            the original input.
        """
        pass

    def __str__(self):
        return f"<Value, {self._value}, padding: {self._padding}>"

    def _pretty_str(self):
        pass

    def __repr__(self):
        return str(self)

    @property
    def value(self):
        """The current semantic value of this ValueNode.

        This is the parsed meaning in the type of ``self.type``,
        that can be updated. When this value is updated, next time format()
        is ran this value will be used.

        Returns
        -------
        float, int, str, enum.Enum
            the node's value in type ``type``.
        """
        pass

    @property
    def never_pad(self):
        """Whether or not this value node will not have extra spaces added.

        Returns
        -------
        bool
            true if extra padding is not adding at the end if missing.
        """
        pass

    @never_pad.setter
    def never_pad(self, never_pad):
        pass

    @value.setter
    def value(self, value):
        pass

    def _check_if_needs_end_padding(self, value):
        pass

    def __eq__(self, other):
        if not isinstance(other, (type(self), str, Real)):
            return False
        if isinstance(other, ValueNode):
            other_val = other.value
            if self.type != other.type:
                return False
        else:
            other_val = other
            if self.type != type(other):
                return False

        if self.type == float and self.value is not None and other_val is not None:
            return math.isclose(self.value, other_val, rel_tol=rel_tol, abs_tol=abs_tol)
        return self.value == other_val


class ParticleNode(SyntaxNodeBase):
    """A node to hold particles information in a :class:`~montepy.input_parser.syntax_node.ClassifierNode`.

    Parameters
    ----------
    name : str
        the name for the node.
    token : str
        the original token from parsing
    """

    _letter_finder = re.compile(r"([a-zA-Z])")

    def __init__(self, name, token):
        super().__init__(name)
        self._nodes = [self]
        self._token = token
        self._order = []
        classifier_chunks = token.replace(":", "").split(",")
        self._particles = set()
        self._formatter = {"upper": False}
        for chunk in classifier_chunks:
            part = Particle(chunk.upper())
            self._particles.add(part)
            self._order.append(part)

    @property
    def token(self):
        """The original text (token) for this ParticleNode.

        Returns
        -------
        str
            the original input.
        """
        pass

    @property
    def particles(self):
        """The particles included in this node.

        Returns
        -------
        set
            a set of the particles being used.
        """
        pass

    @particles.setter
    def particles(self, values):
        pass

    def add(self, value):
        """Add a particle to this node.

        Parameters
        ----------
        value : Particle
            the particle to add.
        """
        if not isinstance(value, Particle):
            raise TypeError(f"All particles must be a Particle. {value} given")
        self._order.append(value)
        self._particles.add(value)

    def remove(self, value):
        """Remove a particle from this node.

        Parameters
        ----------
        value : Particle
            the particle to remove.
        """
        if not isinstance(value, Particle):
            raise TypeError(f"All particles must be a Particle. {value} given")
        self._particles.remove(value)
        self._order.remove(value)

    @property
    def _particles_sorted(self):
        """The particles in this node ordered in a nice-ish way.

        Ordering:
            1. User input.
            2. Order of particles appended
            3. randomly at the end if all else fails.

        Returns
        -------
        list
        """
        pass

    def format(self):
        pass

    def _reverse_engineer_format(self):
        pass

    @property
    def comments(self):
        pass

    def __repr__(self):
        return self.format()

    def __iter__(self):
        return iter(self.particles)


class ListNode(SyntaxNodeBase):
    """A node to represent a list of values.

    Parameters
    ----------
    name : str
        the name of this node.
    """

    def __init__(self, name):
        super().__init__(name)
        self._shortcuts = []

    def __repr__(self):
        return f"(list: {self.name}, {self.nodes})"

    def update_with_new_values(self, new_vals):
        """Update this list node with new values.

        This will first try to find if any shortcuts in the original input match up with
        the new values. If so it will then "zip" out those shortcuts to consume
        as many neighbor nodes as possible.
        Finally, the internal shortcuts, and list will be updated to reflect the new state.

        Parameters
        ----------
        new_vals : list
            the new values (a list of ValueNodes)
        """
        pass

    def _expand_shortcuts(self, new_vals, new_vals_cache):
        """Expands the existing shortcuts, and tries to "zip out" and consume their neighbors.

        Parameters
        ----------
        new_vals : list
            the new values.
        new_vals_cache : dict
            a dictionary mapping the id of the ValueNode to the
            ValueNode or ShortcutNode. This is ordered the same as
            ``new_vals``.
        """
        pass

    def append(self, val, from_parsing=False):
        """Append the node to this node.

        Parameters
        ----------
        node : ValueNode, ShortcutNode
            node
        from_parsing : bool
            If this is being append from the parsers, and not elsewhere.
        """
        if isinstance(val, ShortcutNode):
            self._shortcuts.append(val)
        if len(self) > 0 and from_parsing:
            last = self[-1]
            if isinstance(last, ValueNode) and (
                (last.padding and not last.padding.has_space) or last.padding is None
            ):
                self[-1].never_pad = True
        super().append(val)

    @property
    def comments(self):
        pass

    def format(self):
        pass

    def __iter__(self):
        for node in self.nodes:
            if isinstance(node, ShortcutNode):
                yield from node.nodes
            else:
                yield node

    def __contains__(self, value):
        for node in self:
            if node == value:
                return True
        return False

    def __getitem__(self, indx):
        if isinstance(indx, slice):
            return self.__get_slice(indx)
        if indx >= 0:
            for i, item in enumerate(self):
                if i == indx:
                    return item
        else:
            items = list(self)
            return items[indx]
        raise IndexError(f"{indx} not in ListNode")

    def __get_slice(self, i: slice):
        """Helper function for __getitem__ with slices."""
        pass

    def remove(self, obj):
        """Removes the given object from this list.

        Parameters
        ----------
        obj : ValueNode
            the object to remove.
        """
        self.nodes.remove(obj)

    def __eq__(self, other):
        if not isinstance(other, (type(self), list)):
            return False
        if len(self) != len(other):
            return False
        for lhs, rhs in zip(self, other):
            if lhs != rhs:
                return False
        return True


class MaterialsNode(SyntaxNodeBase):
    """A node for representing isotopes and their concentration,
    and the material parameters.

    This stores a list of tuples of ZAIDs and concentrations,
    or a tuple of a parameter.

    .. versionadded:: 1.0.0

        This was added as a more general version of ``IsotopesNodes``.

    Parameters
    ----------
    name : str
        a name for labeling this node.
    """

    def __init__(self, name):
        super().__init__(name)

    def append_nuclide(self, isotope_fraction):
        """Append the isotope fraction to this node.

        .. versionadded:: 1.0.0

            Added to replace ``append``

        Parameters
        ----------
        isotope_fraction : tuple
            the isotope_fraction to add. This must be a tuple from A
            Yacc production. This will consist of: the string
            identifying the Yacc production, a ValueNode that is the
            ZAID, and a ValueNode of the concentration.
        """
        isotope, concentration = isotope_fraction[1:3]
        self._nodes.append((isotope, concentration))

    def append(self):  # pragma: no cover
        raise DeprecationWarning("Deprecated. Use append_param or append_nuclide")

    def append_param(self, param):
        """Append the parameter to this node.

        .. versionadded:: 1.0.0

            Added to replace ``append``

        Parameters
        ----------
        param : ParametersNode
            the parameter to add to this node.
        """
        pass

    def format(self):
        pass

    def __repr__(self):
        return f"(Materials: {self.nodes})"

    def _pretty_str(self):
        pass

    def __iter__(self):
        return iter(self.nodes)

    @property
    def comments(self):
        pass

    def get_trailing_comment(self):
        tail = self.nodes[-1]
        tail = tail[-1]
        return tail.get_trailing_comment()

    def _delete_trailing_comment(self):
        tail = self.nodes[-1]
        tail = tail[-1]
        tail._delete_trailing_comment()

    def flatten(self):
        ret = []
        for node_group in self.nodes:
            ret += node_group
        return ret


class ShortcutNode(ListNode):
    """A node that pretends to be a :class:`~montepy.input_parser.syntax_node.ListNode` but is actually representing a shortcut.

    This takes the shortcut tokens, and expands it into their "virtual" values.

    Parameters
    ----------
    p : sly.yacc.YaccProduction
        the parsing object to parse.
    short_type : Shortcuts
        the type of the shortcut.
    """

    _shortcut_names = {
        ("REPEAT", "NUM_REPEAT"): Shortcuts.REPEAT,
        ("JUMP", "NUM_JUMP"): Shortcuts.JUMP,
        ("INTERPOLATE", "NUM_INTERPOLATE"): Shortcuts.INTERPOLATE,
        ("LOG_INTERPOLATE", "NUM_LOG_INTERPOLATE"): Shortcuts.LOG_INTERPOLATE,
        ("MULTIPLY", "NUM_MULTIPLY"): Shortcuts.MULTIPLY,
    }
    _num_finder = re.compile(r"\d+")

    def __init__(self, p=None, short_type=None, data_type=float):
        self._type = None
        self._end_pad = None
        self._nodes = collections.deque()
        self._original = []
        self._full = False
        self._num_node = ValueNode(None, float, never_pad=True)
        self._data_type = data_type
        if p is not None:
            for search_strs, shortcut in self._shortcut_names.items():
                for search_str in search_strs:
                    if hasattr(p, search_str):
                        super().__init__(search_str.lower())
                        self._type = shortcut
            if self._type is None:
                raise ValueError("must use a valid shortcut")
            self._original = list(p)
            if self._type == Shortcuts.REPEAT:
                self._expand_repeat(p)
            elif self._type == Shortcuts.MULTIPLY:
                self._expand_multiply(p)
            elif self._type == Shortcuts.JUMP:
                self._expand_jump(p)
            elif self._type in {Shortcuts.INTERPOLATE, Shortcuts.LOG_INTERPOLATE}:
                self._expand_interpolate(p)
        elif short_type is not None:
            if not isinstance(short_type, Shortcuts):
                raise TypeError(f"Shortcut type must be Shortcuts. {short_type} given.")
            self._type = short_type
            if self._type in {
                Shortcuts.INTERPOLATE,
                Shortcuts.LOG_INTERPOLATE,
                Shortcuts.JUMP,
                Shortcuts.JUMP,
            }:
                self._num_node = ValueNode(None, int, never_pad=True)
            self._end_pad = PaddingNode(" ")

    def load_nodes(self, nodes):
        """Loads the given nodes into this shortcut, and update needed information.

        For interpolate nodes should start and end with the beginning/end of
        the interpolation.

        Parameters
        ----------
        nodes : list
            the nodes to be loaded.
        """
        pass

    @property
    def end_padding(self):
        """The padding at the end of this shortcut.

        Returns
        -------
        PaddingNode
        """
        pass

    @end_padding.setter
    def end_padding(self, padding):
        pass

    @property
    def type(self):
        """The Type of shortcut this ShortcutNode represents.

        Returns
        -------
        Shortcuts
        """
        pass

    def __repr__(self):
        return f"(shortcut:{self._type}: {self.nodes})"

    def _get_last_node(self, p):
        pass

    def _expand_repeat(self, p):
        pass

    def _expand_multiply(self, p):
        pass

    def _expand_jump(self, p):
        pass

    def _expand_interpolate(self, p):
        pass

    def _can_consume_node(self, node, direction, last_edge_shortcut=False):
        """If it's possible to consume this node.

        Parameters
        ----------
        node : ValueNode
            the node to consume
        direction : int
            the direct to go in. Must be in {-1, 1}
        last_edge_shortcut : bool
            Whether the previous node in the list was part of a
            different shortcut

        Returns
        -------
        bool
            true it can be consumed.
        """
        pass

    def _is_valid_interpolate_edge(self, node, direction):
        """Is a valid interpolation edge.

        Parameters
        ----------
        node : ValueNode
            the node to consume
        direction : int
            the direct to go in. Must be in {-1, 1}

        Returns
        -------
        bool
            true it can be consumed.
        """
        pass

    def consume_edge_node(self, node, direction, last_edge_shortcut=False):
        """Tries to consume the given edge.

        If it can be consumed the node is appended to the internal nodes.

        Parameters
        ----------
        node : ValueNode
            the node to consume
        direction : int
            the direct to go in. Must be in {-1, 1}
        last_edge_shortcut : bool
            Whether or the previous node in the list was part of a
            different shortcut

        Returns
        -------
        bool
            True if the node was consumed.
        """
        pass

    def format(self, leading_node=None):
        pass

    def _format_jump(self):
        pass

    def _can_use_last_node(self, node, start=None):
        """Determine if the previous node can be used as the start to this node
        (and therefore skip the start of this one).

        Last node can be used if
        - it's a basic ValueNode that matches this repeat
        - it's also a shortcut, with the same edge values.

        Parameters
        ----------
        node : ValueNode, ShortcutNode
            the previous node to test.
        start : float
            the starting value for this node (specifically for
            interpolation)

        Returns
        -------
        bool
            True if the node given can be used.
        """
        pass

    def _format_repeat(self, leading_node=None):

        pass

    def _format_multiply(self, leading_node=None):
        # Multiply doesn't usually consume other nodes
        pass

    def _format_interpolate(self, leading_node=None):
        pass


class ClassifierNode(SyntaxNodeBase):
    """A node to represent the classifier for a :class:`~montepy.data_inputs.data_input.DataInput`

    e.g., represents ``M4``, ``F104:n,p``, ``IMP:n,e``.
    """

    def __init__(self):
        super().__init__("classifier")
        self._prefix = None
        self._number = None
        self._particles = None
        self._modifier = None
        self._padding = None
        self._nodes = []

    @property
    def prefix(self):
        """The prefix for the classifier.

        That is the string that tells what type of input this is.

        E.g.: ``M`` in ``M4`` or ``IMP`` in ``IMP:n``.

        Returns
        -------
        ValueNode
            the prefix
        """
        pass

    @prefix.setter
    def prefix(self, pref):
        pass

    @property
    def number(self):
        """The number if any for the classifier.

        Returns
        -------
        ValueNode
            the number holder for this classifier.
        """
        pass

    @number.setter
    def number(self, number):
        pass

    @property
    def particles(self):
        """The particles if any tied to this classifier.

        Returns
        -------
        ParticleNode
            the particles used.
        """
        pass

    @particles.setter
    def particles(self, part):
        pass

    @property
    def modifier(self):
        """The modifier for this classifier if any.

        A modifier is a prefix character that changes the inputs behavior,
        e.g.: ``*`` or ``+``.

        Returns
        -------
        ValueNode
            the modifier
        """
        pass

    @modifier.setter
    def modifier(self, mod):
        pass

    @property
    def padding(self):
        """The padding for this classifier.

        .. Note::
            None of the ValueNodes in this object should have padding.

        Returns
        -------
        PaddingNode
            the padding after the classifier.
        """
        pass

    @padding.setter
    def padding(self, val):
        pass

    def format(self):
        pass

    def __str__(self):
        return self.format()

    def __repr__(self):
        return (
            f"(Classifier: mod: {self.modifier}, prefix: {self.prefix}, "
            f"number: {self.number}, particles: {self.particles},"
            f" padding: {self.padding})"
        )

    def _pretty_str(self):
        pass

    @property
    def comments(self):
        pass

    def get_trailing_comment(self):
        if self.padding:
            return self.padding.get_trailing_comment()

    def _delete_trailing_comment(self):
        if self.padding:
            self.padding._delete_trailing_comment()

    def flatten(self):
        ret = []
        if self.modifier:
            ret.append(self.modifier)
        ret.append(self.prefix)
        if self.number:
            ret.append(self.number)
        if self.particles:
            ret.append(self.particles)
        if self.padding:
            ret.append(self.padding)
        return ret


class ParametersNode(SyntaxNodeBase):
    """A node to hold the parameters, key-value pairs, for this input.

    This behaves like a dictionary and is accessible by their key*

    .. Note::
        How to access values.

        The internal dictionary doesn't use the full classifier directly,
        because some parameters should not be both allowed: e.g., ``fill`` and ``*fill``.
        The key is a string that is all lower case, and only uses the classifiers prefix,
        and particles.

        So to access a cell's fill information you would run:

        .. code-block:: python

            parameters["fill"]

        And to access the n,p importance:

        .. code-block:: python

            parameters["imp:n,p"]
    """

    def __init__(self):
        super().__init__("parameters")
        self._nodes = {}

    def append(self, val, is_default=False):
        """Append the node to this node.

        This takes a syntax node, which requires the keys:
            ``["classifier", "seperator", "data"]``

        Parameters
        ----------
        val : SyntaxNode
            the parameter to append.
        is_default : bool
            whether this parameter was added as a default tree not from
            the user.
        """
        classifier = val["classifier"]
        key = (
            classifier.prefix.value
            + (str(classifier.particles) if classifier.particles else "")
        ).lower()
        if key in self._nodes:
            raise RedundantParameterSpecification(key, val)
        if is_default:
            val._is_default = True
        self._nodes[key] = val

    def __str__(self):
        return f"<Parameters, {self.nodes}>"

    def __repr__(self):
        return str(self)

    def _pretty_str(self):
        pass

    def __getitem__(self, key):
        return self.nodes[key.lower()]

    def __contains__(self, key):
        return key.lower() in self.nodes

    def format(self):
        pass

    def get_trailing_comment(self):
        for node in reversed(self.nodes.values()):
            if hasattr(node, "_is_default"):
                continue
            return node.get_trailing_comment()

    def _delete_trailing_comment(self):
        for node in reversed(self.nodes.values()):
            if hasattr(node, "_is_default"):
                continue
            node._delete_trailing_comment()

    @property
    def comments(self):
        pass

    def flatten(self):
        ret = []
        for node in self.nodes.values():
            if isinstance(node, (ValueNode, PaddingNode)):
                ret.append(node)
            else:
                ret += node.flatten()
        return ret
