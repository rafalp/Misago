from django import template
from django.utils.safestring import mark_safe

from ..dates import (
    age_short,
    date_relative,
    date_relative_in_sentence,
    date_relative_short,
)
from ..numbers import format_number

register = template.Library()

register.filter(is_safe=False, expects_localtime=True)(age_short)
register.filter(is_safe=False, expects_localtime=True)(date_relative)
register.filter(is_safe=False, expects_localtime=True)(date_relative_in_sentence)
register.filter(is_safe=False, expects_localtime=True)(date_relative_short)

register.simple_tag(format_number, name="number_format")


@register.simple_tag
def str_format(value, **kwargs):
    try:
        return value % kwargs
    except (TypeError, ValueError, KeyError):
        return value


@register.simple_tag
def safe_str_format(value, **kwargs):
    return mark_safe(str_format(value, **kwargs))
