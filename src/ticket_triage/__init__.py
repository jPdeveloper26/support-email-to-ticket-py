"""Turn raw support emails into structured, validated tickets with the Claude API."""

from .classify import ClassifyResult, classify_email
from .ticket import Ticket

__all__ = ["ClassifyResult", "Ticket", "classify_email"]
