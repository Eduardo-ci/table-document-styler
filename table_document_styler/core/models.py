from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Literal

Value = str | int | float | Decimal | date | datetime | time | timedelta | bool | None
Alignment = Literal["left", "center", "right"]


@dataclass(frozen=True)
class Cell:
    value: Value = None
    number_format: str | None = None


@dataclass(frozen=True)
class Column:
    name: str
    alignment: Alignment | None = None
    width: float | None = None  # relative weight
    kind: str = "auto"
    currency: str | None = None


@dataclass(frozen=True)
class Group:
    label: str
    span: int


@dataclass(frozen=True)
class Rule:
    column: int
    operator: str
    value: Value
    state: str


@dataclass
class Table:
    columns: list[Column]
    rows: list[list[Cell]]
    name: str | None = None
    has_header: bool = True
    groups: list[Group] = field(default_factory=list)
    row_roles: dict[int, str] = field(default_factory=dict)
    rules: list[Rule] = field(default_factory=list)
    row_groups: dict[int, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Paragraph:
    text: str
    role: str = "body"


@dataclass(frozen=True)
class ListBlock:
    items: list[str]
    ordered: bool = False
    start: int = 1


@dataclass(frozen=True)
class Image:
    png: bytes
    alt: str
    width_mm: float
    alignment: Alignment = "left"


@dataclass(frozen=True)
class Break:
    page: bool = False


@dataclass
class Section:
    blocks: list["Block"] = field(default_factory=list)
    title: str | None = None


Block = Table | Paragraph | ListBlock | Image | Break | Section


@dataclass
class Document:
    blocks: list[Block] = field(default_factory=list)
    title: str | None = None
    subtitle: str | None = None
    description: str | None = None
    author: str | None = None
    organization: str | None = None
    date: str | None = None
    header: str | None = None
    footer: str | None = None
    logo: Image | None = None
    warnings: list[str] = field(default_factory=list)


def tables(blocks: list[Block]):
    for block in blocks:
        if isinstance(block, Table):
            yield block
        elif isinstance(block, Section):
            yield from tables(block.blocks)
