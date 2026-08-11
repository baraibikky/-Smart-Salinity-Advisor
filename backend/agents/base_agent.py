"""
backend/agents/base_agent.py
------------------------------
Abstract base class for all five agents.

Contract:
  - Each agent implements .run(shared_state: dict) -> dict
  - .run() reads from shared_state, adds its result key, and returns the dict
  - Agents NEVER call each other directly — only through shared_state
  - Each agent is responsible for calling Granite LLM and handling LLM fallback
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    """Abstract base for all five salinity advisor agents."""

    #: Override in subclass — used for logging and status reporting
    agent_id: int = 0
    agent_name: str = "Base Agent"
    output_key: str = "agent_output"  # key written into shared_state

    def __init__(self) -> None:
        self.logger = logging.getLogger(
            f"agents.{self.__class__.__name__}"
        )

    @abstractmethod
    def run(self, shared_state: dict[str, Any]) -> dict[str, Any]:
        """
        Execute agent logic.

        Parameters
        ----------
        shared_state : dict
            Accumulated pipeline state.  Read upstream results from here;
            write this agent's result under self.output_key.

        Returns
        -------
        Updated shared_state dict (same object, mutated in place and returned).
        """
        ...

    def _get_field_id(self, shared_state: dict) -> str:
        field_id = shared_state.get("field_id", "")
        if not field_id:
            raise ValueError("shared_state missing 'field_id'")
        return field_id

    def _get_salinity_report(self, shared_state: dict) -> dict:
        report = shared_state.get("salinity_report", {})
        if not report or report.get("fallback"):
            raise ValueError("salinity_report not available in shared_state")
        return report

    def _get_crop_recommendation(self, shared_state: dict) -> dict:
        rec = shared_state.get("crop_recommendation", {})
        if not rec or rec.get("fallback"):
            raise ValueError("crop_recommendation not available in shared_state")
        return rec
