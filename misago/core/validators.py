import re
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.template import TemplateDoesNotExist, TemplateSyntaxError
from django.template.loader import get_template
from django.utils.translation import pgettext_lazy

from .utils import slugify


class validate_sluggable:
    def __init__(self, error_short=None, error_long=None):
        self.error_short = error_short or pgettext_lazy(
            "sluggable validator", "Value has to contain alpha-numerical characters."
        )
        self.error_long = error_long or pgettext_lazy(
            "sluggable validator", "Value is too long."
        )

    def __call__(self, value):
        slug = slugify(value)

        if not slug.replace("-", ""):
            raise ValidationError(self.error_short)

        if len(slug) > 255:
            raise ValidationError(self.error_long)


def validate_image_square(image):
    if image.width != image.height:
        raise ValidationError(
            pgettext_lazy("image validator", "Uploaded image is not a square.")
        )


validate_color_hex = RegexValidator(
    re.compile(r"^#[0-9a-f][0-9a-f][0-9a-f]([0-9a-f][0-9a-f][0-9a-f]?)$", re.I),
    pgettext_lazy(
        "color hex validator",
        "Entered value is not a valid color in the hex format (eg. #FA8072).",
    ),
    "invalid",
)


validate_css_name = RegexValidator(
    re.compile(r"^[a-zA-Z_-]+([a-zA-Z0-9-_]+)?$"),
    pgettext_lazy(
        "css name validator",
        "Enter a valid CSS class name that starts with a Latin letter, underscore, or a hyphen, and is followed by any combination of Latin letters, numbers, hyphens, and underscore characters.",
    ),
    "invalid",
)


def validate_icon(value: str):
    if not value.lower().endswith(".svg"):
        raise ValidationError(
            message=pgettext_lazy("group icon validation", "Must be an SVG file."),
            code="invalid",
        )

    if "./" in value or ".\\" in value:
        raise ValidationError(
            message=pgettext_lazy(
                "group icon validation", "Icon path can't contain dot path segments."
            ),
            code="invalid",
        )

    try:
        icon_path = Path(value)
    except (TypeError, ValueError) as error:
        raise ValidationError(
            message=pgettext_lazy("group icon validation", "Invalid icon path."),
            code="invalid",
        ) from error

    if icon_path.parts[0] not in settings.MISAGO_ICON_PATHS:
        raise ValidationError(
            message=pgettext_lazy(
                "group icon validation", 'Invalid icon path: "%(path)s"'
            ),
            params={"path": icon_path.parts[0]},
            code="invalid",
        )

    try:
        get_template(value)
    except (TemplateDoesNotExist, TemplateSyntaxError) as error:
        raise ValidationError(
            message=pgettext_lazy(
                "group icon validation",
                "Icon doesn't exist or is not a valid SVG file.",
            ),
            params={"path": icon_path.parts[0]},
            code="invalid",
        )
