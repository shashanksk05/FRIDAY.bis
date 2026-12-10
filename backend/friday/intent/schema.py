"""Intent JSON (D-14, D-25: small and flat, no optional nesting; empty string/list means "not mentioned")."""

from typing import Literal

from pydantic import BaseModel, Field

INTENTS = ("limit", "compare", "compliance", "explain", "process", "remedy", "verify", "out_of_scope", "injection")
CATEGORIES = ("cement", "steel", "gold", "law", "none")


class Intent(BaseModel):
    intent: Literal[
        "limit", "compare", "compliance", "explain", "process", "remedy", "verify", "out_of_scope", "injection"
    ]
    category: Literal["cement", "steel", "gold", "law", "none"]
    is_numbers: list[str] = Field(default_factory=list, description="IS numbers mentioned or implied, e.g. 'IS 1786'")
    grades: list[str] = Field(default_factory=list, description="grades as written, e.g. 'Fe 500D', 'OPC 53', '22K'")
    product: str = Field("", description="the product in plain words, e.g. 'TMT bars', 'PPC cement', 'gold chain'")
    topic: str = Field("", description="what is asked about, e.g. 'yield strength', 'compensation', 'hallmark'")
    out_of_scope_reason: str = Field("", description="short reason, only for out_of_scope or injection")
