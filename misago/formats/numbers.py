from django.utils.formats import number_format
from django.utils.translation import pgettext


def format_number(value: int | float, abbr_thousands: bool = False) -> str:
    if abbr_thousands and value >= 1000:
        thousands = round(value / 1000, 1)
        decimal_pos = 0 if thousands.is_integer() else 1

        return pgettext("short thousands", "%(number)sk") % {
            "number": number_format(
                thousands, decimal_pos=decimal_pos, force_grouping=True
            )
        }

    return number_format(value, force_grouping=True)
