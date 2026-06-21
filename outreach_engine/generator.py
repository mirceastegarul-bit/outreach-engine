"""Outreach message generator.

Supports two modes:
- **offline** (default): deterministic template filling, zero third-party deps.
- **claude**: uses the Anthropic SDK (lazily imported) when ANTHROPIC_API_KEY is set
  and the caller passes ``mode="claude"``.
"""

from __future__ import annotations

import os
import textwrap
from typing import TYPE_CHECKING

from outreach_engine.models import Lead, Message

if TYPE_CHECKING:
    pass  # anthropic imported lazily at runtime

# ---------------------------------------------------------------------------
# Offline template
# ---------------------------------------------------------------------------

_SUBJECT_TEMPLATE = "Quick idea for {company} — {industry} efficiency"

_BODY_TEMPLATE = textwrap.dedent(
    """\
    Hi {first_name},

    I noticed that {hook} — that caught my attention.

    Many {role}s at {industry} companies tell us their biggest headache is
    {pain_point}. We've built a lightweight tool that addresses exactly that,
    typically cutting resolution time by 30–40% in the first 60 days.

    Would a 20-minute call this week make sense? I'd love to show you what
    we've put together for teams like yours at {company}.

    Best,
    Alex Rivera
    Growth Lead
    """
)


def generate_offline(lead: Lead) -> Message:
    """Generate a personalised outreach message using deterministic templating.

    No external dependencies are required.  All token substitution is done
    with :py:meth:`str.format` against the lead's fields.

    Args:
        lead: The lead to generate an outreach message for.

    Returns:
        A :class:`~outreach_engine.models.Message` with mode ``'offline'``.
    """
    subject = _SUBJECT_TEMPLATE.format(
        company=lead.company,
        industry=lead.industry,
    )
    body = _BODY_TEMPLATE.format(
        first_name=lead.first_name,
        hook=lead.hook,
        role=lead.role,
        industry=lead.industry,
        pain_point=lead.pain_point,
        company=lead.company,
    )
    return Message(lead_id=lead.id, subject=subject, body=body, mode="offline")


def generate_claude(lead: Lead) -> Message:
    """Generate a personalised outreach message using the Claude API.

    Requires the ``anthropic`` package (``pip install anthropic>=0.40``) and the
    ``ANTHROPIC_API_KEY`` environment variable.

    Args:
        lead: The lead to generate an outreach message for.

    Returns:
        A :class:`~outreach_engine.models.Message` with mode ``'claude'``.

    Raises:
        ImportError: If the ``anthropic`` package is not installed.
        EnvironmentError: If ``ANTHROPIC_API_KEY`` is not set.
    """
    try:
        import anthropic  # noqa: PLC0415 — intentional lazy import
    except ImportError as exc:
        raise ImportError(
            "The 'anthropic' package is required for Claude mode. "
            "Install it with: pip install 'outreach-engine[llm]'"
        ) from exc

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY environment variable is not set."
        )

    client = anthropic.Anthropic(api_key=api_key)

    prompt = textwrap.dedent(
        f"""\
        You are an expert B2B sales copywriter.
        Write a SHORT, personalised cold-outreach email (subject + body) for the
        following lead. Be concise, conversational, and value-focused. Avoid jargon.

        Lead details:
        - Name: {lead.name}
        - Company: {lead.company}
        - Role: {lead.role}
        - Industry: {lead.industry}
        - Pain point: {lead.pain_point}
        - Hook: {lead.hook}

        Format your response EXACTLY as:
        SUBJECT: <subject line>
        BODY:
        <email body>
        """
    )

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()

    # Parse the structured response
    subject = ""
    body_lines: list[str] = []
    in_body = False
    for line in raw.splitlines():
        if line.startswith("SUBJECT:") and not in_body:
            subject = line.removeprefix("SUBJECT:").strip()
        elif line.startswith("BODY:"):
            in_body = True
        elif in_body:
            body_lines.append(line)

    body = "\n".join(body_lines).strip()
    if not subject:
        subject = f"Outreach to {lead.first_name} at {lead.company}"

    return Message(lead_id=lead.id, subject=subject, body=body, mode="claude")


def generate_message(lead: Lead, mode: str = "offline") -> Message:
    """Generate an outreach message for a lead.

    Args:
        lead: The lead to contact.
        mode: ``'offline'`` for deterministic templating (default) or
            ``'claude'`` to use the Anthropic API.

    Returns:
        A populated :class:`~outreach_engine.models.Message`.

    Raises:
        ValueError: If an unknown mode is specified.
    """
    if mode == "offline":
        return generate_offline(lead)
    elif mode == "claude":
        return generate_claude(lead)
    else:
        raise ValueError(f"Unknown generation mode: {mode!r}. Use 'offline' or 'claude'.")
