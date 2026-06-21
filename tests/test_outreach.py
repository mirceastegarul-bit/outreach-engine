"""Tests for the outreach engine.

Runnable without pytest::

    PYTHONPATH=. python3 -c "
    import test_outreach as t
    [getattr(t, n)() for n in dir(t) if n.startswith('test_')]
    print('TESTS OK')
    "

Or with pytest::

    pytest tests/
"""

from __future__ import annotations

from outreach_engine.models import Lead, Reply
from outreach_engine.generator import generate_message
from outreach_engine.triage import triage_reply


# ---------------------------------------------------------------------------
# Fixtures (plain objects — no pytest dependency)
# ---------------------------------------------------------------------------


def _make_lead(
    lead_id: str = "test-001",
    name: str = "Samira Osei",
    company: str = "Aether Analytics",
    role: str = "VP of Data",
    industry: str = "analytics",
    pain_point: str = "data pipelines breaking silently",
    hook: str = "you spoke at DataConf 2026 about real-time observability",
) -> Lead:
    return Lead(
        id=lead_id,
        name=name,
        company=company,
        role=role,
        industry=industry,
        pain_point=pain_point,
        hook=hook,
    )


def _make_reply(body: str, reply_id: str = "r-001", lead_id: str = "test-001") -> Reply:
    return Reply(id=reply_id, lead_id=lead_id, body=body)


# ---------------------------------------------------------------------------
# Generator tests
# ---------------------------------------------------------------------------


def test_generated_message_contains_first_name() -> None:
    """Generated body must include the lead's first name."""
    lead = _make_lead(name="Samira Osei")
    msg = generate_message(lead, mode="offline")
    assert "Samira" in msg.body, f"First name 'Samira' not found in message body:\n{msg.body}"


def test_generated_message_contains_company() -> None:
    """Generated body must include the lead's company name."""
    lead = _make_lead(company="Aether Analytics")
    msg = generate_message(lead, mode="offline")
    assert "Aether Analytics" in msg.body, (
        f"Company 'Aether Analytics' not found in message body:\n{msg.body}"
    )


def test_generated_message_contains_hook() -> None:
    """Generated body must reference the personalisation hook."""
    lead = _make_lead(hook="you spoke at DataConf 2026 about real-time observability")
    msg = generate_message(lead, mode="offline")
    assert "DataConf 2026" in msg.body, (
        f"Hook text not found in message body:\n{msg.body}"
    )


def test_generated_message_contains_role() -> None:
    """Generated body must reference the lead's role."""
    lead = _make_lead(role="VP of Data")
    msg = generate_message(lead, mode="offline")
    assert "VP of Data" in msg.body, (
        f"Role 'VP of Data' not found in message body:\n{msg.body}"
    )


def test_generated_message_subject_contains_company() -> None:
    """Subject line must reference the company."""
    lead = _make_lead(company="Aether Analytics")
    msg = generate_message(lead, mode="offline")
    assert "Aether Analytics" in msg.subject, (
        f"Company not in subject: {msg.subject}"
    )


def test_generated_message_mode_is_offline() -> None:
    """Offline generator must set mode='offline' on the message."""
    lead = _make_lead()
    msg = generate_message(lead, mode="offline")
    assert msg.mode == "offline", f"Expected mode='offline', got {msg.mode!r}"


def test_generated_message_lead_id_matches() -> None:
    """Generated message lead_id must match the source lead."""
    lead = _make_lead(lead_id="abc-999")
    msg = generate_message(lead, mode="offline")
    assert msg.lead_id == "abc-999", f"lead_id mismatch: {msg.lead_id}"


def test_generate_message_unknown_mode_raises() -> None:
    """Passing an unknown mode must raise ValueError."""
    lead = _make_lead()
    try:
        generate_message(lead, mode="gpt-turbo")
        raise AssertionError("Expected ValueError was not raised")
    except ValueError as exc:
        assert "gpt-turbo" in str(exc), f"ValueError message unhelpful: {exc}"


# ---------------------------------------------------------------------------
# Triage tests
# ---------------------------------------------------------------------------


def test_triage_interested() -> None:
    """Replies expressing interest must map to 'interested'."""
    reply = _make_reply("This sounds great! I'd love to schedule a demo — when are you free?")
    result = triage_reply(reply)
    assert result.intent == "interested", f"Expected 'interested', got {result.intent!r}"


def test_triage_not_interested() -> None:
    """Explicit rejection replies must map to 'not_interested'."""
    reply = _make_reply("Thanks but we're not interested. This doesn't fit our needs.")
    result = triage_reply(reply)
    assert result.intent == "not_interested", (
        f"Expected 'not_interested', got {result.intent!r}"
    )


def test_triage_objection() -> None:
    """Replies citing budget constraints must map to 'objection'."""
    reply = _make_reply(
        "The budget just isn't there this quarter. Can you send more information for Q3?"
    )
    result = triage_reply(reply)
    assert result.intent == "objection", f"Expected 'objection', got {result.intent!r}"


def test_triage_out_of_office() -> None:
    """OOO autoreplies must map to 'out_of_office'."""
    reply = _make_reply(
        "I am out of the office until 15 July on annual leave. "
        "I will respond to emails on my return."
    )
    result = triage_reply(reply)
    assert result.intent == "out_of_office", (
        f"Expected 'out_of_office', got {result.intent!r}"
    )


def test_triage_referral() -> None:
    """Replies directing to another contact must map to 'referral'."""
    reply = _make_reply(
        "You should speak to our Head of Engineering, they're the right person for this."
    )
    result = triage_reply(reply)
    assert result.intent == "referral", f"Expected 'referral', got {result.intent!r}"


def test_triage_unsubscribe() -> None:
    """Explicit unsubscribe requests must map to 'unsubscribe'."""
    reply = _make_reply("Please unsubscribe me from your mailing list immediately.")
    result = triage_reply(reply)
    assert result.intent == "unsubscribe", (
        f"Expected 'unsubscribe', got {result.intent!r}"
    )


def test_triage_unsubscribe_takes_priority_over_interested() -> None:
    """'unsubscribe' must win even if the reply also contains interest language."""
    reply = _make_reply(
        "Sounds interesting but please remove me from your list and do not contact me again."
    )
    result = triage_reply(reply)
    assert result.intent == "unsubscribe", (
        f"'unsubscribe' should win, got {result.intent!r}"
    )


def test_triage_result_has_next_action() -> None:
    """Every triage result must include a non-empty next_action string."""
    for body in [
        "Love to chat!",
        "Not interested.",
        "Out of office until next week.",
        "Please remove me.",
        "Talk to Dana instead.",
        "Budget is tight right now.",
    ]:
        reply = _make_reply(body)
        result = triage_reply(reply)
        assert result.next_action, (
            f"next_action is empty for intent={result.intent!r}, body={body!r}"
        )


def test_triage_preserves_reply_and_lead_ids() -> None:
    """Triage result must carry through reply_id and lead_id unchanged."""
    reply = _make_reply("Happy to connect!", reply_id="r-xyz", lead_id="lead-abc")
    result = triage_reply(reply)
    assert result.reply_id == "r-xyz", f"reply_id mismatch: {result.reply_id}"
    assert result.lead_id == "lead-abc", f"lead_id mismatch: {result.lead_id}"


# ---------------------------------------------------------------------------
# Standalone runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    test_funcs = [
        name
        for name in sorted(globals())
        if name.startswith("test_") and callable(globals()[name])
    ]
    passed = 0
    failed = 0
    for name in test_funcs:
        try:
            globals()[name]()
            print(f"  PASS  {name}")
            passed += 1
        except Exception as exc:  # noqa: BLE001
            print(f"  FAIL  {name}: {exc}")
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
    if failed:
        raise SystemExit(1)
