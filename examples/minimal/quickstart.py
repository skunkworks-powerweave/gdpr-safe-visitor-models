"""Minimal, runnable example — no domain dependencies.

    python examples/minimal/quickstart.py

Demonstrates the two privacy invariants: a visitor event stores a hashed IP
(never a raw one), and a tracker config cannot be activated without an explicit
jurisdiction acknowledgement.
"""
from datetime import datetime, timezone

from gdpr_safe_visitor_models import (
    AnonymousVisitorEvent,
    VisitorProviderConfig,
    JurisdictionAcknowledgementRequired,
    hash_ip,
)

# 1) Hash the IP at the edge — the raw value never enters the model.
raw_ip = "203.0.113.7"
evt = AnonymousVisitorEvent(
    event_id="e1",
    tenant_id="t1",
    visitor_ip_address_hash=hash_ip(raw_ip, salt="deploy-salt"),
    visited_url="https://site.example/pricing",
    page_visited_path="/pricing",
    observed_at=datetime.now(timezone.utc),
)
print("anonymous event stored hash (not the raw IP):", evt.visitor_ip_address_hash[:16], "…")
print("  raw IP appears in the record?", raw_ip in evt.visitor_ip_address_hash)

# 2) Turning a tracker ON without acknowledging a privacy regime is blocked.
try:
    VisitorProviderConfig(
        provider_id="p1",
        tenant_id="t1",
        provider_kind="example_pixel",
        auth_method="pixel_only",
        is_active=True,
    )
except JurisdictionAcknowledgementRequired as exc:
    print("activation without acknowledgement: blocked —", str(exc).split("(")[0].strip())

# 3) An INACTIVE config needs no acknowledgement — the gate guards activation.
draft = VisitorProviderConfig(
    provider_id="p1",
    tenant_id="t1",
    provider_kind="example_pixel",
    auth_method="pixel_only",
    is_active=False,
)
print("inactive config constructed (no acknowledgement needed):", draft.is_active)

# 4) Activate it through the authorized path, with the operator's verbatim attestation.
live = VisitorProviderConfig(
    provider_id="p1",
    tenant_id="t1",
    provider_kind="example_pixel",
    auth_method="pixel_only",
    is_active=True,
    acknowledged_jurisdiction=True,
    jurisdiction_acknowledgement_text=(
        "Reviewed with counsel; GDPR and PECR apply to EU visitors and we have a "
        "lawful basis plus a published privacy notice covering this tracker."
    ),
    acknowledged_jurisdictions=("GDPR", "PECR"),
)
print("activated with acknowledgement for:", live.acknowledged_jurisdictions)
