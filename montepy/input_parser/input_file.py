# Copyright 2024, Battelle Energy Alliance, LLC All Rights Reserved.
import itertools as it
from montepy.constants import ASCII_CEILING
from montepy.utilities import *
import os


class MCNP_InputFile:
    """A class to represent a distinct input file.

    .. Note::
        this is a bare bones implementation to be fleshed out in the future.

    .. versionchanged:: 0.3.0
        Added the overwrite attribute.

    Parameters
    ----------
    path : str
        the path to the input file
    parent_file : str
        the parent file for this file if any. This occurs when a "read"
        input is used.
    overwrite : bool
        Whether to overwrite the file 'path' if it exists
    """

    def __init__(self, path, parent_file=None, overwrite=False):
        self._path = path
        self._parent_file = parent_file
        self._lineno = 1
        self._replace_with_space = False
        self._overwrite = overwrite
        self._mode = None
        self._fh = None
        self._is_stream = False

    @classmethod
    def from_open_stream(cls, fh):
        """Create an MCNP Input File from an open, writable stream

        Parameters
        ----------
        fh : io.TextIOBase
            An open and writable object, such as a file handle.
        """
        pass

    @make_prop_pointer("_path")
    def path(self):
        """The path for the file.

        Returns
        -------
        str
        """
        pass

    @property
    def name(self):
        pass

    @property
    def is_stream(self):
        pass

    @make_prop_pointer("_parent_file")
    def parent_file(self):
        """The parent file for this file.

        This is only used when this file is pointed to by a "read" input.

        Returns
        -------
        str
        """
        pass

    @make_prop_pointer("_lineno")
    def lineno(self):
        """The current line number being read in the file.

        This is 1-indexed.

        Returns
        -------
        int
        """
        pass

    def open(self, mode, encoding="ascii", replace=True):
        """Opens the underlying file, and returns self.

        This should only ever be completed from within a ``with`` statement.
        For this reason, a ``close`` functional is intentionally
        not provided.

        .. Note::
            For different encoding schemes see the available list
            `here <https://docs.python.org/3.9/library/codecs.html#standard-encodings>`_.

            CP1252 is commonly referred to as "extended-ASCII".
            You may have success with this encoding for working with special characters.

        .. versionchanged:: 0.2.11
            Added guardrails to raise FileExistsError and IsADirectoryError.

        Parameters
        ----------
        mode : str
            the mode to open the file in
        encoding : str
            The encoding scheme to use. If replace is true, this is
            ignored, and changed to ASCII
        replace : bool
            replace all non-ASCII characters with a space (0x20)

        Returns
        -------
        MCNP_InputFile
            self

        Raises
        ------
        FileExistsError
            if a file already exists with the same path while writing.
        IsADirectoryError
            if the path given is actually a directory while writing.
        """
        pass

    def __enter__(self):
        self._fh.__enter__()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        status = self._fh.__exit__(exc_type, exc_val, exc_tb)
        self._fh = None
        return status

    def __iter__(self):
        for lineno, line in enumerate(self._fh):
            self._lineno = lineno + 1
            if self._mode == "rb" and self._replace_with_space:
                line = self._clean_line(line)
            yield line

    @staticmethod
    def _clean_line(line):
        pass

    def read(self, size=-1):
        """"""
        pass

    def readline(self, size=-1):
        """"""
        pass

    def write(self, to_write):
        if self._fh:
            self._lineno += to_write.count("\n")
            return self._fh.write(to_write)

    def __str__(self):
        return str(self.name)
