from dataclasses import dataclass

from ..config import DENSITIES, Settings
from ..core.models import Document


@dataclass(frozen=True)
class RenderContext:
    document: Document
    settings: Settings
    style: str
    tokens: dict

    @property
    def colors(self):
        return self.tokens["colors"]

    @property
    def typography(self):
        return self.tokens["typography"]

    @property
    def spacing(self):
        return self.tokens["spacing"]

    @property
    def components(self):
        return self.tokens["components"]

    @property
    def density(self):
        return DENSITIES[self.spacing["density"]]

    @property
    def page_numbers(self):
        return self.settings.document.get("footer", {}).get("page_numbers", False)

    @property
    def alignment(self):
        return self.settings.document.get("alignment", "left")

    def feature(self, key):
        value = getattr(self.settings.table, key)
        return self.components.get(key, False) if value is None else value
