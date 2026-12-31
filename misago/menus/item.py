from dataclasses import dataclass


@dataclass
class MenuItem:
    id: str
    text: str
    icon: str | None = None
    url: str | None = None
    active: bool = False
    disabled: bool = False
    tooltip: str | None = None
    aria_label: str | None = None
    attrs: dict[str, str] | None = None
