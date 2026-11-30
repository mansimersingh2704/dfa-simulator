"""
Request Validation Schemas
==========================
Pydantic schemas with configurable automata limits and input constraints.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator
from config import Config


class DFASchema(BaseModel):
    states: List[str] = Field(default_factory=list)
    alphabet: List[str] = Field(default_factory=list)
    start_state: str = ""
    accepting_states: List[str] = Field(default_factory=list)
    transitions: Union[Dict[str, Dict[str, str]], List[Any]] = Field(default_factory=dict)

    @field_validator("states")
    @classmethod
    def validate_states_limit(cls, v: List[str]) -> List[str]:
        if len(v) > Config.MAX_STATES:
            raise ValueError(f"State count ({len(v)}) exceeds limit of {Config.MAX_STATES}")
        return v

    @field_validator("alphabet")
    @classmethod
    def validate_alphabet_limit(cls, v: List[str]) -> List[str]:
        if len(v) > Config.MAX_ALPHABET:
            raise ValueError(f"Alphabet size ({len(v)}) exceeds limit of {Config.MAX_ALPHABET}")
        return v

    def to_dict(self) -> Dict[str, Any]:
        return {
            "states": self.states,
            "alphabet": self.alphabet,
            "start_state": self.start_state,
            "accepting_states": self.accepting_states,
            "transitions": self.transitions,
        }


class SimulateRequestSchema(BaseModel):
    dfa: DFASchema
    input_string: str = ""
    include_trace: bool = True
    max_trace_steps: Optional[int] = None

    @field_validator("input_string")
    @classmethod
    def validate_input_string_limit(cls, v: str) -> str:
        if len(v) > Config.MAX_INPUT_LENGTH:
            raise ValueError(f"Input string length ({len(v)}) exceeds limit of {Config.MAX_INPUT_LENGTH}")
        return v


class AICreateRequestSchema(BaseModel):
    description: str = Field(..., min_length=1)

    @field_validator("description")
    @classmethod
    def validate_description_not_empty(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Provide a 'description' field describing the DFA language.")
        return s


class AIVerifyRequestSchema(BaseModel):
    dfa: DFASchema


class DFAOperationRequestSchema(BaseModel):
    dfa: DFASchema


class EquivalentRequestSchema(BaseModel):
    dfa1: DFASchema
    dfa2: DFASchema

