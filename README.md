# outreach-engine

**Personalised B2B outreach generation + inbound reply triage — offline-first, Claude-optional.**

## What it does

```
  Lead profiles (JSON)
        │
        ▼
  ┌─────────────┐       ┌──────────────────┐
  │  generator  │──────▶│  outreach_report │
  │  (offline / │       │  (.md)           │
  │   Claude)   │       └──────────────────┘
  └─────────────┘              ▲
                               │
  Inbound replies (JSON)       │
        │                      │
        ▼                      │
  ┌───────────┐                │
  │  triage   │────────────────┘
  │  (rules)  │
  └───────────┘
```

The engine has two responsibilities:

1. **Outreach generation** — reads a lead profile (name, company, role, industry, pain point, personalisation hook) and fills a battle-tested cold-email template. Optionally calls `claude-sonnet-4-6` for richer copy.
2. **Reply triage** — classifies an inbound reply into one of six intents (`interested`, `not_interested`, `objection`, `out_of_office`, `referral`, `unsubscribe`) using rule-based keyword matching and returns a suggested next action.

Both steps run with **zero third-party dependencies** in offline mode.

---

## Quick start

```bash
# Clone and enter
git clone https://github.com/example/outreach-engine.git
cd outreach-engine

# No install needed — stdlib only
python3 -m outreach_engine \
    --leads data/sample_leads.json \
    --replies data/sample_replies.json \
    --out reports
```

Expected output:

```
[outreach-engine] Loading leads from data/sample_leads.json
[outreach-engine] Loaded 6 lead(s).
[outreach-engine] Loading replies from data/sample_replies.json
[outreach-engine] Loaded 6 reply/replies.
[outreach-engine] Generating outreach messages (mode=offline) ...
[outreach-engine] Generated 6 message(s).
[outreach-engine] Triaging replies ...
[outreach-engine] Triaged 6 reply/replies.
[outreach-engine] Report written to reports/outreach_report.md
```

The full report lands at `reports/outreach_report.md`.
A committed sample is at [`reports/sample_outreach_report.md`](reports/sample_outreach_report.md).

### Optional: Claude-powered generation

```bash
pip install "outreach-engine[llm]"
export ANTHROPIC_API_KEY=sk-...

python3 -m outreach_engine \
    --leads data/sample_leads.json \
    --replies data/sample_replies.json \
    --out reports \
    --mode claude
```

---

## Code snippet

```python
from outreach_engine.models import Lead, Reply
from outreach_engine.generator import generate_message
from outreach_engine.triage import triage_reply

lead = Lead(
    id="demo-1",
    name="Jordan Avery",
    company="NovaBridge Logistics",
    role="Head of Operations",
    industry="logistics",
    pain_point="manual shipment reconciliation eating 15+ hours a week",
    hook="you recently expanded to three new distribution hubs",
)
msg = generate_message(lead)
print(msg.subject)
# → "Quick idea for NovaBridge Logistics — logistics efficiency"

reply = Reply(id="r-1", lead_id="demo-1", body="Sounds great! Happy to chat next week.")
result = triage_reply(reply)
print(result.intent, "→", result.next_action)
# → interested → Reply within 4 hours with a calendar link; propose 2–3 time slots.
```

---

## Project layout

```
outreach-engine/
├── outreach_engine/
│   ├── __init__.py       # Package version
│   ├── __main__.py       # python -m outreach_engine entry point
│   ├── models.py         # Dataclasses: Lead, Message, Reply, Triage
│   ├── generator.py      # Offline + Claude message generation
│   ├── triage.py         # Rule-based reply intent classification
│   └── pipeline.py       # Batch orchestration + markdown report + CLI
├── data/
│   ├── sample_leads.json   # 6 fictional leads
│   └── sample_replies.json # 6 fictional replies (one per intent)
├── tests/
│   └── test_outreach.py  # Plain-function tests (pytest or standalone)
├── reports/
│   └── sample_outreach_report.md  # Committed sample output
├── pyproject.toml
├── LICENSE               # MIT
└── README.md
```

---

## Running tests

```bash
# With pytest (install dev extras first)
pip install -e ".[dev]"
pytest

# Without pytest — stdlib only
PYTHONPATH=. python3 -c "
import test_outreach as t, sys
fns = [n for n in dir(t) if n.startswith('test_')]
[getattr(t, n)() for n in fns]
print('TESTS OK')
"
```

---

## License

MIT — Copyright (c) 2026 Mircea Stegaru. See [LICENSE](LICENSE).
