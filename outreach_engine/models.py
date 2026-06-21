"""Data models for the outreach engine."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Lead:
    """Represents a sales lead to be contacted.

    Attributes:
        id: Unique identifier for the lead.
        name: Full name of the lead.
        first_name: First name, derived from name if not provided.
        company: Company the lead works at.
        role: Job title / role of the lead.
        industry: Industry sector of the lead's company.
        pain_point: Known pain point or challenge for personalisation.
        hook: A specific conversation hook (e.g. recent news, shared interest).
    """

    id: str
    name: str
    company: str
    role: str
    industry: str
    pain_point: str
    hook: str
    first_name: Optional[str] = None

    def __post_init__(self) -> None:
        """Derive first_name from name when not explicitly set."""
        if self.first_name is None:
            self.first_name = self.name.split()[0]


@dataclass
class Message:
    """A personalised outreach message generated for a lead.

    Attributes:
        lead_id: ID of the lead this message targets.
        subject: Email subject line.
        body: Full message body.
        mode: Generation mode — 'offline' or 'claude'.
    """

    lead_id: str
    subject: str
    body: str
    mode: str = "offline"


@dataclass
class Reply:
    """An inbound reply from a lead or prospect.

    Attributes:
        id: Unique identifier for the reply.
        lead_id: ID of the lead who sent this reply.
        body: Raw text of the reply.
    """

    id: str
    lead_id: str
    body: str


@dataclass
class Triage:
    """Result of classifying an inbound reply.

    Attributes:
        reply_id: ID of the reply that was triaged.
        lead_id: ID of the associated lead.
        intent: Detected intent category.
        confidence: Rough confidence label — 'high', 'medium', or 'low'.
        next_action: Suggested next action for the sales team.
        notes: Optional human-readable notes from the classifier.
    """

    reply_id: str
    lead_id: str
    intent: str
    confidence: str
    next_action: str
    notes: str = ""
