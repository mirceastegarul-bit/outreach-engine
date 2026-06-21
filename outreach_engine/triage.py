"""Rule-based inbound reply triage.

Classifies replies into one of six intent categories and suggests a next action.
All logic is deterministic and runs offline with no third-party dependencies.

Intent categories
-----------------
- ``interested``        — prospect wants to learn more or book a meeting.
- ``not_interested``    — explicit rejection.
- ``objection``         — has concerns / questions but hasn't rejected.
- ``out_of_office``     — automated or human OOO message.
- ``referral``          — directs us to speak to someone else.
- ``unsubscribe``       — requests removal from the list.
"""

from __future__ import annotations

import re
from outreach_engine.models import Reply, Triage

# ---------------------------------------------------------------------------
# Keyword maps — order matters: more specific patterns first
# ---------------------------------------------------------------------------

_PATTERNS: list[tuple[str, list[str], str, str]] = [
    # (intent, keywords, confidence, next_action)
    (
        "unsubscribe",
        [
            "unsubscribe", "remove me", "opt out", "opt-out",
            "stop emailing", "do not contact", "please remove",
            "take me off", "no longer wish",
        ],
        "high",
        "Mark as unsubscribed immediately. Do not contact again.",
    ),
    (
        "out_of_office",
        [
            "out of office", "out of the office", "ooo", "on leave",
            "away until", "annual leave", "on holiday", "on vacation",
            "be back", "returning", "auto-reply", "automatic reply",
        ],
        "high",
        "Note return date and follow up after they're back.",
    ),
    (
        "referral",
        [
            "speak to", "talk to", "contact", "reach out to",
            "better person", "right person", "colleague",
            "cc:", "cc'ing", "looping in", "forwarding",
        ],
        "medium",
        "Follow up with the referred contact directly; thank the sender.",
    ),
    (
        "objection",
        [
            "not sure", "not the right time", "budget", "price", "cost",
            "too expensive", "already using", "have a solution",
            "no need", "not a priority", "let me think", "maybe later",
            "send more info", "send information", "tell me more",
            "what does", "how does", "can you explain",
        ],
        "medium",
        "Address the specific objection with a tailored response or case study.",
    ),
    (
        "not_interested",
        [
            "not interested", "no thank you", "no thanks", "pass",
            "don't need", "do not need", "doesn't fit", "does not fit",
            "not a fit", "irrelevant", "not relevant", "wrong company",
            "please don't", "stop contacting",
        ],
        "high",
        "Respect the decision. Mark as closed-lost; pause outreach for 6 months.",
    ),
    (
        "interested",
        [
            "interested", "sounds good", "love to", "would love",
            "great idea", "let's chat", "let's talk", "let's connect",
            "book a call", "schedule", "calendar", "availability",
            "tell me more", "keen", "excited", "demo", "free slot",
            "when can", "works for me", "happy to",
        ],
        "high",
        "Reply within 4 hours with a calendar link; propose 2–3 time slots.",
    ),
]


def _normalise(text: str) -> str:
    """Lowercase and strip punctuation for reliable keyword matching.

    Args:
        text: Raw reply text.

    Returns:
        Normalised string safe for substring search.
    """
    return re.sub(r"[^\w\s]", " ", text.lower())


def triage_reply(reply: Reply) -> Triage:
    """Classify an inbound reply and recommend a next action.

    Uses a ranked keyword-pattern approach.  The first matching intent wins,
    so list order in ``_PATTERNS`` encodes priority (most unambiguous intents
    like ``unsubscribe`` are checked first).

    Args:
        reply: The inbound reply to classify.

    Returns:
        A :class:`~outreach_engine.models.Triage` with the detected intent,
        a confidence label, and a suggested next action.
    """
    normalised = _normalise(reply.body)

    for intent, keywords, confidence, next_action in _PATTERNS:
        matched = [kw for kw in keywords if kw in normalised]
        if matched:
            notes = f"Matched keyword(s): {', '.join(matched[:3])}"
            return Triage(
                reply_id=reply.id,
                lead_id=reply.lead_id,
                intent=intent,
                confidence=confidence,
                next_action=next_action,
                notes=notes,
            )

    # Fallback — ambiguous / unclear reply
    return Triage(
        reply_id=reply.id,
        lead_id=reply.lead_id,
        intent="objection",
        confidence="low",
        next_action="Read carefully and craft a bespoke response; intent was unclear.",
        notes="No strong keyword signal found; defaulted to 'objection' for human review.",
    )
