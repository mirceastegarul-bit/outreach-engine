"""Pipeline: batch outreach generation + reply triage, with a markdown report.

CLI usage::

    python -m outreach_engine \\
        --leads data/sample_leads.json \\
        --replies data/sample_replies.json \\
        --out reports
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Sequence

from outreach_engine.generator import generate_message
from outreach_engine.models import Lead, Message, Reply, Triage
from outreach_engine.triage import triage_reply


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------


def load_leads(path: str | Path) -> list[Lead]:
    """Load leads from a JSON file.

    Args:
        path: Path to a JSON file containing a list of lead objects.

    Returns:
        A list of :class:`~outreach_engine.models.Lead` instances.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the JSON is malformed or missing required fields.
    """
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return [Lead(**item) for item in raw]


def load_replies(path: str | Path) -> list[Reply]:
    """Load replies from a JSON file.

    Args:
        path: Path to a JSON file containing a list of reply objects.

    Returns:
        A list of :class:`~outreach_engine.models.Reply` instances.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the JSON is malformed or missing required fields.
    """
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return [Reply(**item) for item in raw]


# ---------------------------------------------------------------------------
# Processing
# ---------------------------------------------------------------------------


def run_generation(leads: list[Lead], mode: str = "offline") -> list[Message]:
    """Generate outreach messages for a batch of leads.

    Args:
        leads: Leads to contact.
        mode: Message generation mode — ``'offline'`` or ``'claude'``.

    Returns:
        A list of generated :class:`~outreach_engine.models.Message` objects,
        one per lead.
    """
    messages: list[Message] = []
    for lead in leads:
        msg = generate_message(lead, mode=mode)
        messages.append(msg)
    return messages


def run_triage(replies: list[Reply]) -> list[Triage]:
    """Triage a batch of inbound replies.

    Args:
        replies: Replies to classify.

    Returns:
        A list of :class:`~outreach_engine.models.Triage` results.
    """
    return [triage_reply(reply) for reply in replies]


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


def build_report(
    messages: list[Message],
    leads: list[Lead],
    triages: list[Triage],
    replies: list[Reply],
    mode: str,
) -> str:
    """Render a markdown report of outreach messages and triage results.

    Args:
        messages: Generated outreach messages.
        leads: Source leads (used to look up names/companies for display).
        triages: Triage results for inbound replies.
        replies: Source replies (body displayed for context).
        mode: Generation mode label shown in the report header.

    Returns:
        A multi-line markdown string ready to write to disk.
    """
    lead_by_id = {l.id: l for l in leads}
    reply_by_id = {r.id: r for r in replies}

    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = [
        "# Outreach Engine — Pipeline Report",
        "",
        f"Generated: {ts}  |  Mode: `{mode}`",
        "",
        "---",
        "",
        "## 1. Outreach Messages",
        "",
        f"_{len(messages)} message(s) generated_",
        "",
    ]

    for msg in messages:
        lead = lead_by_id.get(msg.lead_id)
        lead_label = f"{lead.name} @ {lead.company}" if lead else msg.lead_id
        lines += [
            f"### {lead_label}",
            "",
            f"**Subject:** {msg.subject}",
            "",
            "```",
            msg.body.strip(),
            "```",
            "",
        ]

    lines += [
        "---",
        "",
        "## 2. Reply Triage",
        "",
        f"_{len(triages)} reply/replies triaged_",
        "",
        "| Reply ID | Lead | Intent | Confidence | Notes |",
        "| --- | --- | --- | --- | --- |",
    ]

    for triage in triages:
        lead = lead_by_id.get(triage.lead_id)
        lead_label = lead.name if lead else triage.lead_id
        notes = triage.notes.replace("|", "\\|")
        lines.append(
            f"| {triage.reply_id} | {lead_label} | **{triage.intent}** "
            f"| {triage.confidence} | {notes} |"
        )

    lines += ["", "### Detail", ""]
    for triage in triages:
        reply = reply_by_id.get(triage.reply_id)
        lead = lead_by_id.get(triage.lead_id)
        lead_label = f"{lead.name} @ {lead.company}" if lead else triage.lead_id
        reply_body = reply.body if reply else "—"
        lines += [
            f"#### {triage.reply_id} — {lead_label}",
            "",
            f"> {reply_body}",
            "",
            f"- **Intent:** {triage.intent}",
            f"- **Confidence:** {triage.confidence}",
            f"- **Next action:** {triage.next_action}",
            f"- **Notes:** {triage.notes}",
            "",
        ]

    lines += [
        "---",
        "",
        "_Report generated by [outreach-engine](https://github.com/example/outreach-engine)_",
        "",
    ]

    return "\n".join(lines)


def write_report(content: str, out_dir: str | Path, filename: str = "outreach_report.md") -> Path:
    """Write the markdown report to a file.

    Args:
        content: Markdown string to write.
        out_dir: Directory to write into (created if absent).
        filename: Output filename.

    Returns:
        The resolved :class:`pathlib.Path` of the written file.
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    report_path = out_path / filename
    report_path.write_text(content, encoding="utf-8")
    return report_path


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> None:
    """Entry point for the outreach-engine CLI.

    Args:
        argv: Argument list (defaults to :data:`sys.argv` when ``None``).
    """
    parser = argparse.ArgumentParser(
        prog="outreach-engine",
        description="Generate personalised outreach messages and triage inbound replies.",
    )
    parser.add_argument(
        "--leads",
        required=True,
        metavar="PATH",
        help="Path to leads JSON file.",
    )
    parser.add_argument(
        "--replies",
        required=True,
        metavar="PATH",
        help="Path to replies JSON file.",
    )
    parser.add_argument(
        "--out",
        default="reports",
        metavar="DIR",
        help="Output directory for the markdown report (default: reports).",
    )
    parser.add_argument(
        "--mode",
        choices=["offline", "claude"],
        default="offline",
        help="Message generation mode (default: offline).",
    )

    args = parser.parse_args(argv)

    print(f"[outreach-engine] Loading leads from {args.leads}")
    leads = load_leads(args.leads)
    print(f"[outreach-engine] Loaded {len(leads)} lead(s).")

    print(f"[outreach-engine] Loading replies from {args.replies}")
    replies = load_replies(args.replies)
    print(f"[outreach-engine] Loaded {len(replies)} reply/replies.")

    print(f"[outreach-engine] Generating outreach messages (mode={args.mode}) ...")
    messages = run_generation(leads, mode=args.mode)
    print(f"[outreach-engine] Generated {len(messages)} message(s).")

    print("[outreach-engine] Triaging replies ...")
    triages = run_triage(replies)
    print(f"[outreach-engine] Triaged {len(triages)} reply/replies.")

    report = build_report(messages, leads, triages, replies, mode=args.mode)
    report_path = write_report(report, args.out)
    print(f"[outreach-engine] Report written to {report_path}")
