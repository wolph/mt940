"""Malformed statement content raises :class:`mt940.ParseError`.

Every error here was raised before :class:`mt940.ParseError` existed, as a
bare built-in or :mod:`decimal` exception. The new classes inherit from those
types, so the tests pin both sides: the common base and each ``except`` clause
that caught the error in 5.1.3.
"""

from __future__ import annotations

import copy
import decimal
import pickle
from typing import Any, ClassVar

import mt940
import pytest

# Minimal valid MT940 statement to wrap single-tag test values in.
_PREAMBLE = ':20:REF\n:25:ACC\n:28C:1\n'
_OPENING = ':60F:C231229EUR0,00\n'
_HEADER = _PREAMBLE + _OPENING
_FOOTER = ':62F:C231229EUR10,00\n'

#: A statement whose opening balance carries a letter where the amount starts.
_LETTER_IN_AMOUNT = (
    ':20:R\r\n:25:A\r\n:28C:1\r\n'
    ':60F:C230101EURX,00\r\n'
    ':62F:C230101EUR0,00\r\n'
)

#: Malformed input, the error it raises and the type 5.1.3 raised for it.
_MALFORMED: dict[str, tuple[str, type[mt940.ParseError], type[Exception]]] = {
    'letter in the opening balance amount': (
        _LETTER_IN_AMOUNT,
        mt940.exceptions.AmountError,
        decimal.InvalidOperation,
    ),
    'empty closing balance amount': (
        _HEADER + ':62F:C231229EUR\n',
        mt940.exceptions.AmountError,
        decimal.InvalidOperation,
    ),
    'two decimal commas in a transaction amount': (
        _HEADER + ':61:2312290101C1,2,3NTRFREF//BANK\n' + _FOOTER,
        mt940.exceptions.AmountError,
        decimal.InvalidOperation,
    ),
    'empty floor limit amount': (
        _PREAMBLE + ':34F:EURD\n',
        mt940.exceptions.AmountError,
        decimal.InvalidOperation,
    ),
    'two decimal commas in a credit summary': (
        _HEADER + ':90C:1EUR1,2,3\n',
        mt940.exceptions.AmountError,
        decimal.InvalidOperation,
    ),
    'statement number without digits': (
        _PREAMBLE.replace(':28C:1', ':28C:X'),
        mt940.exceptions.TagParseError,
        RuntimeError,
    ),
    'truncated transaction line': (
        _HEADER + ':61:2312\n' + _FOOTER,
        mt940.exceptions.TagParseError,
        RuntimeError,
    ),
    'month 13 in the opening balance': (
        _PREAMBLE + ':60F:C231329EUR0,00\n',
        mt940.exceptions.DateError,
        ValueError,
    ),
    'entry date 30 February': (
        _HEADER + ':61:2312290230C10,00NTRFREF//BANK\n' + _FOOTER,
        mt940.exceptions.DateError,
        ValueError,
    ),
    'hour 25 in the creation time': (
        _HEADER + ':13D:2312292500+0100\n',
        mt940.exceptions.DateError,
        ValueError,
    ),
    'summary without a debit or credit mark': (
        _HEADER + ':90:1EUR1,00\n',
        mt940.exceptions.MissingStatusError,
        AttributeError,
    ),
}

_MALFORMED_PARAMS = [
    pytest.param(*case, id=name) for name, case in _MALFORMED.items()
]


def test_parse_error_is_exported() -> None:
    assert mt940.ParseError is mt940.exceptions.ParseError
    assert 'ParseError' in mt940.__all__
    assert 'exceptions' in mt940.__all__


#: Every built-in type in the hierarchy that an ``except`` clause could name.
_CATCHABLE: tuple[type[Exception], ...] = (
    ValueError,
    RuntimeError,
    ArithmeticError,
    decimal.DecimalException,
    decimal.InvalidOperation,
    AttributeError,
)


@pytest.mark.parametrize(
    ('error', 'legacy'),
    [
        (mt940.exceptions.ParseError, set[type[Exception]]()),
        (mt940.exceptions.TagParseError, {RuntimeError}),
        (
            mt940.exceptions.AmountError,
            {
                decimal.InvalidOperation,
                decimal.DecimalException,
                ArithmeticError,
            },
        ),
        (mt940.exceptions.DateError, {ValueError}),
        (mt940.exceptions.MissingStatusError, {AttributeError}),
        (mt940.exceptions.TransactionCodeError, {ValueError}),
    ],
)
def test_hierarchy_adds_no_builtin_type(
    error: type[Exception], legacy: set[type[Exception]]
) -> None:
    # Each class is exactly as catchable as the type 5.1.3 raised, so no
    # existing ``except`` clause starts or stops matching it.
    assert issubclass(error, mt940.ParseError)
    assert {base for base in _CATCHABLE if issubclass(error, base)} == legacy


@pytest.mark.parametrize('legacy', [decimal.InvalidOperation, ArithmeticError])
def test_letter_in_amount_is_caught_by(legacy: type[Exception]) -> None:
    with pytest.raises(legacy) as caught:
        _ = mt940.parse(_LETTER_IN_AMOUNT)
    assert type(caught.value) is mt940.exceptions.AmountError
    assert isinstance(caught.value.__cause__, decimal.InvalidOperation)


@pytest.mark.parametrize(('data', 'error', 'legacy'), _MALFORMED_PARAMS)
def test_except_chain_takes_the_5_1_3_branch(
    data: str,
    error: type[mt940.ParseError],
    legacy: type[Exception],
) -> None:
    # Clauses in the order the 5.1.3 docstring of parse listed the types, as
    # callers copy them: ValueError before InvalidOperation and
    # AttributeError. Each failure must still land in its 5.1.3 clause.
    del error
    branch: type[Exception] | None = None
    try:
        _ = mt940.parse(data)
    except RuntimeError:
        branch = RuntimeError
    except ValueError:
        branch = ValueError
    except decimal.InvalidOperation:
        branch = decimal.InvalidOperation
    except AttributeError:
        branch = AttributeError
    assert branch is legacy


@pytest.mark.parametrize(('data', 'error', 'legacy'), _MALFORMED_PARAMS)
def test_malformed_input_raises_parse_error(
    data: str,
    error: type[mt940.ParseError],
    legacy: type[Exception],
) -> None:
    with pytest.raises(mt940.ParseError) as caught:
        _ = mt940.parse(data)
    assert type(caught.value) is error
    assert isinstance(caught.value, legacy)


@pytest.mark.parametrize(('data', 'error', 'legacy'), _MALFORMED_PARAMS)
def test_legacy_except_clause_still_catches(
    data: str,
    error: type[mt940.ParseError],
    legacy: type[Exception],
) -> None:
    # Written as the try/except a 5.1.3 caller has, not as pytest.raises.
    caught: Exception | None = None
    try:
        _ = mt940.parse(data)
    except legacy as exc:
        caught = exc
    assert type(caught) is error


@pytest.mark.parametrize(('data', 'error', 'legacy'), _MALFORMED_PARAMS)
def test_every_entry_point_raises_the_same_error(
    data: str,
    error: type[mt940.ParseError],
    legacy: type[Exception],
) -> None:
    del legacy
    with pytest.raises(error):
        _ = mt940.parse_statements(data)
    with pytest.raises(error):
        _ = mt940.models.Transactions().parse(data)
    with pytest.raises(error):
        _ = mt940.parse(data, options=mt940.Options.all())


def test_tag_parse_error_keeps_the_runtime_error_arguments() -> None:
    # Tag.parse documents (message, tag, value) as the RuntimeError arguments.
    with pytest.raises(RuntimeError, match='Unable to parse') as caught:
        _ = mt940.parse(_PREAMBLE.replace(':28C:1', ':28C:X'))
    message, tag, value = caught.value.args
    assert message == f'Unable to parse {tag!r} from {value!r}'
    assert tag is mt940.tags.Tags.STATEMENT_NUMBER.value
    assert value == 'X'


def test_amount_error_names_the_amount() -> None:
    with pytest.raises(
        mt940.exceptions.AmountError, match="Invalid amount '1,2,3'"
    ):
        _ = mt940.models.Amount('1,2,3', 'C', 'EUR')


def test_date_error_keeps_the_message_of_its_cause() -> None:
    with pytest.raises(mt940.exceptions.DateError) as caught:
        _ = mt940.models.Date(year='23', month='13', day='01')
    cause = caught.value.__cause__
    assert type(cause) is ValueError
    assert caught.value.args == cause.args
    assert 'month must be in 1..12' in str(caught.value)


def test_date_error_from_a_component_that_is_not_a_number() -> None:
    with pytest.raises(mt940.exceptions.DateError, match='invalid literal'):
        _ = mt940.models.DateTime(year='23', month='xx', day='01')
    with pytest.raises(mt940.exceptions.DateError, match='invalid literal'):
        _ = mt940.models.DateTime(year='23', month='01', day='01', offset='xx')


@pytest.mark.parametrize(
    ('kwargs', 'error'),
    [
        ({'year': '23', 'month': '01'}, KeyError),
        ({'year': '23', 'month': '01', 'day': None}, TypeError),
        ({'year': '23', 'month': '01', 'day': 2**64}, OverflowError),
    ],
)
def test_other_date_errors_are_not_translated(
    kwargs: dict[str, object], error: type[Exception]
) -> None:
    with pytest.raises(error) as caught:
        _ = mt940.models.Date(**kwargs)
    assert type(caught.value) is error


def test_mbank_transaction_code_that_is_not_a_number() -> None:
    # The opt-in mBank processor raised a bare ValueError in 5.1.3.
    details = ':86:NOT-A-CODE; details\n'
    with pytest.raises(ValueError, match='invalid literal') as caught:
        _ = mt940.parse(
            _HEADER + ':61:2312290101C10,00NTRFREF//BANK\n' + details,
            processors={
                'post_transaction_details': [
                    mt940.processors.mBank_set_transaction_code
                ]
            },
        )
    assert type(caught.value) is mt940.exceptions.TransactionCodeError
    assert type(caught.value.__cause__) is ValueError
    assert caught.value.args == caught.value.__cause__.args


def test_missing_status_error_describes_the_attribute() -> None:
    with pytest.raises(AttributeError) as caught:
        _ = mt940.parse(_HEADER + ':90:1EUR1,00\n')
    error = caught.value
    assert type(error) is mt940.exceptions.MissingStatusError
    assert error.name == 'status'
    assert error.obj is mt940.tags.Tags.SUM_ENTRIES.value
    assert str(error).startswith(
        "'SumEntries' object has no attribute 'status'"
    )
    assert type(error.__cause__) is AttributeError


@pytest.mark.parametrize(
    'error',
    [
        mt940.exceptions.ParseError('message'),
        mt940.exceptions.TagParseError('message', 61, 'value'),
        mt940.exceptions.AmountError('message'),
        mt940.exceptions.DateError('message'),
        mt940.exceptions.MissingStatusError('message'),
        mt940.exceptions.TransactionCodeError('message'),
    ],
    ids=lambda error: type(error).__name__,
)
def test_errors_survive_pickle_and_copy(error: mt940.ParseError) -> None:
    # Trusted, self-produced pickle (a round-trip of our own object), so
    # pickle.loads is safe here.
    for clone in (pickle.loads(pickle.dumps(error)), copy.copy(error)):
        assert type(clone) is type(error)
        assert clone.args == error.args


class _RaisingTag(mt940.tags.Tag):
    """Tag whose own ``parse`` rejects every value with a plain exception."""

    id: ClassVar[str | int] = 28
    pattern: ClassVar[str] = r'(?P<statement_number>.*)'

    def parse(
        self, transactions: mt940.models.Transactions, value: str
    ) -> dict[str, str | None]:
        del transactions
        msg = f'{self.name} rejects {value!r}'
        raise RuntimeError(msg)


def _raising_processor(
    transactions: mt940.models.Transactions,
    tag: mt940.tags.Tag,
    tag_dict: dict[str, Any],
    *args: Any,
) -> dict[str, Any]:
    del transactions, tag, args
    return {'missing': tag_dict['missing']}


def test_custom_tag_errors_propagate_unchanged() -> None:
    with pytest.raises(RuntimeError) as caught:
        _ = mt940.parse(_HEADER, tags={28: _RaisingTag()})
    assert type(caught.value) is RuntimeError
    assert caught.value.args == ("_RaisingTag rejects '1'",)


def _failing_status(tag: mt940.tags.SumEntries) -> str:
    del tag
    msg = 'status lookup failed'
    raise AttributeError(msg)


def test_custom_sum_entries_attribute_error_propagates_unchanged() -> None:
    # Only the missing ``status`` of the base class is a parse error. An
    # AttributeError a subclass's own ``status`` raises is a custom tag
    # error. The subclass is built with type() because SumEntries declares
    # ``status`` as a ClassVar, which a property cannot override statically.
    sum_with_failing_status = type(
        '_SumWithFailingStatus',
        (mt940.tags.SumEntries,),
        {'status': property(_failing_status)},
    )
    with pytest.raises(AttributeError) as caught:
        _ = mt940.models.Transactions(
            tags={'90': sum_with_failing_status()}
        ).parse(':90:5EUR10,00')
    assert type(caught.value) is AttributeError
    assert caught.value.args == ('status lookup failed',)


def test_custom_processor_errors_propagate_unchanged() -> None:
    with pytest.raises(KeyError) as caught:
        _ = mt940.parse(
            _HEADER,
            processors={'pre_statement_number': [_raising_processor]},
        )
    assert type(caught.value) is KeyError
