# Copyright 2024, Battelle Energy Alliance, LLC All Rights Reserved.
from montepy import constants
from montepy.utilities import fortran_float
import re
from sly import Lexer


class MCNP_Lexer(Lexer):
    """Base lexer for all MCNP lexers.

    Provides ~90% of the tokens definition.

    """

    tokens = {
        COMMENT,
        COMPLEMENT,
        DOLLAR_COMMENT,
        FILE_PATH,
        INTERPOLATE,
        JUMP,
        KEYWORD,
        LIBRARY_SUFFIX,
        LOG_INTERPOLATE,
        MESSAGE,
        MODIFIER,
        MULTIPLY,
        NUM_INTERPOLATE,
        NUM_JUMP,
        NUM_LOG_INTERPOLATE,
        NUM_MULTIPLY,
        NUM_REPEAT,
        NUMBER,
        NUMBER_WORD,
        NULL,
        PARTICLE,
        PARTICLE_SPECIAL,
        REPEAT,
        SOURCE_COMMENT,
        SPACE,
        SURFACE_TYPE,
        TALLY_COMMENT,
        TEXT,
        THERMAL_LAW,
        ZAID,
    }

    _KEYWORDS = {
        # read
        "read",
        "noecho",
        "file",
        "decode",
        "encode",
        # Cells
        "like",
        "but",
        "imp",
        "vol",
        "pwt",
        "ext",
        "fcl",
        "wwn",
        "dxc",
        "nonu",
        "pd",
        "tmp",
        "u",
        "trcl",
        "lat",
        "fill",
        "elpt",
        "cosy",
        "bflcl",
        "unc",
    }
    """Defines allowed keywords in MCNP."""

    literals = {"(", ":", ")", "&", "#", "=", "*", "+", ","}

    COMPLEMENT = r"\#"
    """A complement character."""

    reflags = re.IGNORECASE | re.VERBOSE

    @_(r"\$.*")
    def DOLLAR_COMMENT(self, t):
        """A comment starting with a dollar sign."""
        pass

    @_(r"C\n", r"C\s.*")
    def COMMENT(self, t):
        """A ``c`` style comment."""
        pass

    @_(r"SC\d+.*")
    def SOURCE_COMMENT(self, t):
        """A source comment."""
        pass

    @_(r"FC\d+.*")
    def TALLY_COMMENT(self, t):
        """A tally Comment."""
        pass

    @_(r"\s+")
    def SPACE(self, t):
        """Any white space."""
        pass

    @_(r"\d{4,6}\.(\d{2}[a-z]|\d{3}[a-z]{2})")
    def ZAID(self, t):
        """A ZAID isotope definition in the MCNP format.

        E.g.: ``1001.80c``.
        """
        pass

    # note: / is not escaping - since this doesn't not need escape in this position
    THERMAL_LAW = r"[a-z][a-z\d/-]+\.\d+[a-z]"
    """An MCNP formatted thermal scattering law.

    e.g.: ``lwtr.20t``.
    """

    @_(r"[+\-]?\d+(?!e)[a-z]+")
    def NUMBER_WORD(self, t):
        """An integer followed by letters.

        Can be used for library numbers, as well as shortcuts.

        E.g.: ``80c``, or ``15i``.
        """
        pass

    @_(r"[+\-]?[0-9]+\.?[0-9]*E?[+\-]?[0-9]*", r"[+\-]?[0-9]*\.?[0-9]+E?[+\-]?[0-9]*")
    def NUMBER(self, t):
        """A float, or int number, including "fortran floats"."""
        pass

    @_(r"[+\-]?[0-9]*\.?[0-9]*E?[+\-]?[0-9]*[ijrml]+[a-z\./]*", r"[a-z]+[a-z\./]*")
    def TEXT(self, t):
        """General text that covers shortcuts and Keywords."""
        pass

    NULL = r"0+"
    """Zero number."""

    @_(r"MESSAGE:.*\s")
    def MESSAGE(self, t):
        """A message block."""
        pass

    _EXPRESSIONS = {
        "INTERPOLATE": re.compile(r"^\d*I$", re.I),
        "JUMP": re.compile(r"^\d*J$", re.I),
        "LOG_INTERPOLATE": re.compile(r"^\d*I?LOG$", re.I),
        "MULTIPLY": re.compile(r"^[+\-]?[0-9]+\.?[0-9]*E?[+\-]?[0-9]*M$", re.I),
        "REPEAT": re.compile(r"^\d*R$", re.I),
    }

    def _parse_shortcut(self, t):
        pass

    @_(r"([|+\-!<>/%^_~@\*\?\#]|\#\d*)+")
    def PARTICLE_SPECIAL(self, t):
        """
        Particle designators that are special characters.
        """
        pass

    INTERPOLATE = r"\d*I"
    """An interpolate shortcut."""
    NUM_INTERPOLATE = r"\d+I"
    """An interpolate shortcut with a number."""

    JUMP = r"\d*J"
    """A jump shortcut."""

    NUM_JUMP = r"\d+J"
    """A jump shortcut with a number."""

    LOG_INTERPOLATE = r"\d*I?LOG"
    """A logarithmic interpolate shortcut."""

    NUM_LOG_INTERPOLATE = r"\d+I?LOG"
    """A logarithmic interpolate shortcut."""

    MULTIPLY = r"[+\-]?[0-9]+\.?[0-9]*E?[+\-]?[0-9]*M"
    """A multiply shortcut."""

    NUM_MULTIPLY = r"[+\-]?[0-9]+\.?[0-9]*E?[+\-]?[0-9]*M"
    """A multiply shortcut with a number."""

    REPEAT = r"\d*R"
    """A repeat shortcut."""

    NUM_REPEAT = r"\d+R"
    """A repeat shortcut with a number."""

    FILE_PATH = r'[^><:"%,;=&\(\)|?*\s]+'
    """A file path that covers basically anything that windows or linux allows."""

    @staticmethod
    def find_column(text, token):
        """Calculates the column number for the start of this token.

        Uses 0-indexing.

        Parameters
        ----------
        text : str
            the text being lexed.
        token : sly.lex.Token
            the token currently being processed
        """
        pass


class ParticleLexer(MCNP_Lexer):
    """A lexer for lexing an input that has particles in it."""

    tokens = {
        COMMENT,
        COMPLEMENT,
        DOLLAR_COMMENT,
        INTERPOLATE,
        JUMP,
        KEYWORD,
        LOG_INTERPOLATE,
        MESSAGE,
        MULTIPLY,
        NUMBER,
        NUMBER_WORD,
        NULL,
        PARTICLE,
        PARTICLE_DESIGNATOR,
        REPEAT,
        SOURCE_COMMENT,
        SPACE,
        TALLY_COMMENT,
        TEXT,
        THERMAL_LAW,
        ZAID,
    }

    _PARTICLES = {
        "n",
        "p",
        "e",
        "|",
        "q",
        "u",
        "v",
        "f",
        "h",
        "l",
        "+",
        "-",
        "x",
        "y",
        "o",
        "!",
        "<",
        ">",
        "g",
        "/",
        "z",
        "k",
        "%",
        "^",
        "b",
        "_",
        "~",
        "c",
        "w",
        "@",
        "d",
        "t",
        "s",
        "a",
        "*",
        "?",
        "#",
    }

    @_(r"[+\-]?[0-9]*\.?[0-9]*E?[+\-]?[0-9]*[ijrml]+[a-z\./]*", r"[a-z]+[a-z\./]*")
    def TEXT(self, t):
        pass


class CellLexer(ParticleLexer):
    """A lexer for cell inputs that allows particles."""

    tokens = {
        COMMENT,
        COMPLEMENT,
        DOLLAR_COMMENT,
        INTERPOLATE,
        JUMP,
        KEYWORD,
        LOG_INTERPOLATE,
        MESSAGE,
        MULTIPLY,
        NUMBER,
        NULL,
        PARTICLE,
        PARTICLE_DESIGNATOR,
        REPEAT,
        SPACE,
        TEXT,
        THERMAL_LAW,
        ZAID,
    }


class DataLexer(ParticleLexer):
    """A lexer for data inputs."""

    tokens = {
        COMMENT,
        COMPLEMENT,
        DOLLAR_COMMENT,
        INTERPOLATE,
        JUMP,
        KEYWORD,
        LOG_INTERPOLATE,
        MODIFIER,
        MESSAGE,
        MULTIPLY,
        NUMBER,
        NULL,
        PARTICLE,
        PARTICLE_DESIGNATOR,
        REPEAT,
        SOURCE_COMMENT,
        SPACE,
        TALLY_COMMENT,
        TEXT,
        THERMAL_LAW,
        ZAID,
    }

    _KEYWORDS = set(MCNP_Lexer._KEYWORDS) | {
        # ssw
        "sym",
        "pty",
        "cel",
        # ssr
        "old",
        "new",
        "col",
        "wgt",
        "tr",
        "psc",
        "poa",
        "bcw",
        # materials
        "gas",
        "estep",
        "hstep",
        "nlib",
        "plib",
        "pnlib",
        "elib",
        "hlib",
        "alib",
        "slib",
        "tlib",
        "dlib",
        "cond",
        "refi",
        "refc",
        "refs",
        # volume
        "no",
        # sdef
        "cel",
        "sur",
        "erg",
        "tme",
        "dir",
        "vec",
        "nrm",
        "pos",
        "rad",
        "ext",
        "axs",
        "x",
        "y",
        "z",
        "ccc",
        "ara",
        "wgt",
        "tr",
        "eff",
        "par",
        "dat",
        "loc",
        "bem",
        "bap",
    }

    _MODIFIERS = {
        "no",  # VOLUME
    }
    """A keyword flag at the beginning of a input that modifies it's behavior."""

    @_(r"([|+\-!<>/%^_~@\*\?\#]|\#\d*)+")
    def PARTICLE_SPECIAL(self, t):
        """Particle designators that are special characters."""
        pass

    @_(r"[+\-]?[0-9]*\.?[0-9]*E?[+\-]?[0-9]*[ijrml]+[a-z\./]*", r"[a-z]+[a-z\./]*")
    def TEXT(self, t):
        pass


class SurfaceLexer(MCNP_Lexer):
    """A lexer for Surface inputs.

    The main difference is that ``p`` will be interpreted as a plane,
    and not a photon.
    """

    tokens = {
        COMMENT,
        COMPLEMENT,
        DOLLAR_COMMENT,
        INTERPOLATE,
        JUMP,
        KEYWORD,
        LOG_INTERPOLATE,
        MESSAGE,
        MULTIPLY,
        NUMBER,
        NUMBER_WORD,
        NULL,
        REPEAT,
        SPACE,
        SURFACE_TYPE,
        TEXT,
        THERMAL_LAW,
        ZAID,
    }

    _SURFACE_TYPES = {
        "p",
        "px",
        "py",
        "pz",
        "so",
        "s",
        "sx",
        "sy",
        "sz",
        "c/x",
        "c/y",
        "c/z",
        "cx",
        "cy",
        "cz",
        "k/x",
        "k/y",
        "k/z",
        "kx",
        "ky",
        "kz",
        "sq",
        "gq",
        "tx",
        "ty",
        "tz",
        "x",
        "y",
        "z",
        "box",
        "rpp",
        "sph",
        "rcc",
        "rhp",
        "hex",
        "rec",
        "trc",
        "ell",
        "wed",
        "arb",
    }
    """All allowed surface types."""

    PARTICLE_SPECIAL = None

    @_(r"[+\-]?[0-9]*\.?[0-9]*E?[+\-]?[0-9]*[ijrml]+[a-z\./]*", r"[a-z]+[a-z\./]*")
    def TEXT(self, t):
        pass
