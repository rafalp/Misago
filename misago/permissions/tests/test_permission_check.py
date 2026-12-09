import pytest
from django.core.exceptions import PermissionDenied
from django.http import Http404

from ..check import permission_check


def test_permission_check_is_true_if_checks_passed():
    with permission_check() as check:
        pass

    assert check
    assert not check.exception
    assert not check.not_found
    assert not check.permission_denied


def test_permission_check_is_true_if_unsupported_exception_was_raised():
    with pytest.raises(ValueError):
        with permission_check() as check:
            raise ValueError()

    assert check
    assert not check.exception
    assert not check.not_found
    assert not check.permission_denied


def test_permission_check_is_false_if_http404_exception_was_raised():
    with permission_check() as check:
        raise Http404()

    assert not check
    assert check.exception
    assert check.not_found
    assert not check.permission_denied


def test_permission_check_is_false_if_permission_exception_was_raised():
    with permission_check() as check:
        raise PermissionDenied()

    assert not check
    assert check.exception
    assert not check.not_found
    assert check.permission_denied
