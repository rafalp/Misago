from contextlib import contextmanager

from django.core.exceptions import PermissionDenied
from django.http import Http404


class PermissionCheckResult:
    exception: Http404 | PermissionDenied | None

    def __init__(self, exception: Http404 | PermissionDenied | None = None):
        self.exception = exception

    def __bool__(self):
        return not self.exception

    @property
    def not_found(self) -> bool:
        return isinstance(self.exception, Http404)

    @property
    def permission_denied(self) -> bool:
        return isinstance(self.exception, PermissionDenied)


@contextmanager
def permission_check():
    result = PermissionCheckResult()
    try:
        yield result
    except (Http404, PermissionDenied) as exception:
        result.exception = exception
