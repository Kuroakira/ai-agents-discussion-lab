"""Dialogue protocol modules."""

from src.protocols.base import BaseProtocol
from src.protocols.debate import DebateProtocol
from src.protocols.synthesis import SynthesisProtocol

__all__ = ["BaseProtocol", "DebateProtocol", "SynthesisProtocol"]
