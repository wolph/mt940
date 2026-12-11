"""Exceptions raised for statement content the parser cannot convert.

:class:`ParseError` is the common base. Catch it around :func:`mt940.parse`,
:func:`mt940.parse_statements` or
:meth:`mt940.models.Transactions.parse` to handle every malformed tag, amount
and date the built-in tags, models and processors reject.

Each subclass also inherits from the exception type that 5.1.3 and earlier
releases raised for the same input, and from nothing else, so every existing
``except`` clause catches exactly what it caught before:

.. list-table::
   :header-rows: 1

   * - Exception
     - Raised for
     - Also an instance of
   * - :class:`TagParseError`
     - A recognised tag whose value does not match its pattern
     - ``RuntimeError``
   * - :class:`AmountError`
     - An amount that is not decimal text
     - ``decimal.InvalidOperation``
   * - :class:`DateError`
     - A date or time component that is not a number or is out of range
     - ``ValueError``
   * - :class:`MissingStatusError`
     - A bare ``:90:`` summary, which has no debit or credit mark
     - ``AttributeError``
   * - :class:`TransactionCodeError`
     - An mBank transaction code that is not a number, raised by the opt-in
       :func:`~mt940.processors.mBank_set_transaction_code`
     - ``ValueError``

Source errors are not parse errors: an unreadable file, an unsupported source
type or an unknown encoding name raises ``OSError``, ``TypeError`` or
``LookupError`` as before. Exceptions raised by custom tags and processors
propagate unchanged as well.

Example:
    >>> import mt940
    >>> try:
    ...     _ = mt940.parse(':60F:C230101EUR1,2,3')
    ... except mt940.ParseError as error:
    ...     print(type(error).__name__, error)
    AmountError Invalid amount '1,2,3'
"""

from __future__ import annotations

import decimal


class ParseError(Exception):
    """Base class for statement content that cannot be parsed.

    Not a ``ValueError`` itself: each subclass carries the type raised for its
    input up to 5.1.3, so an ``except ValueError`` around a parse still catches
    only date and transaction code errors, as before. Catch ``ParseError`` to
    handle them all.
    """


class TagParseError(ParseError, RuntimeError):
    """A recognised tag's value does not match the tag's pattern.

    Also a ``RuntimeError``, the type raised before this class existed. The
    arguments are unchanged: a readable message, the
    :class:`~mt940.tags.Tag` instance and the original value.
    """


class AmountError(ParseError, decimal.InvalidOperation):
    """An amount is not valid decimal text.

    Also a ``decimal.InvalidOperation``, and through it an
    ``ArithmeticError``, the type raised before this class existed. The
    original exception is available as ``__cause__``.
    """


class DateError(ParseError, ValueError):
    """A date or time component is not a number or is out of range.

    Also a ``ValueError``, the type raised before this class existed. The
    arguments are those of the ``ValueError`` raised by the conversion, which
    is available as ``__cause__``.
    """


# AttributeError.__init__ only stores its optional ``name`` and ``obj``
# keywords. SumEntries assigns both as attributes instead.
class MissingStatusError(ParseError, AttributeError):  # pyright: ignore[reportUnsafeMultipleInheritance]
    """A summary tag has no debit or credit status to sign its amount with.

    Raised for a bare ``:90:`` field. Also an ``AttributeError``, the type
    raised before this class existed, with ``name`` and ``obj`` set as on the
    original, which is available as ``__cause__``.
    """


class TransactionCodeError(ParseError, ValueError):
    """An mBank transaction code is not a number.

    Raised by the opt-in :func:`~mt940.processors.mBank_set_transaction_code`.
    Also a ``ValueError``, the type raised before this class existed. The
    arguments are those of the ``ValueError`` raised by the conversion, which
    is available as ``__cause__``.
    """
