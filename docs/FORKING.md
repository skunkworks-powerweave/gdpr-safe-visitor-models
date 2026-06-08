# Forking this into your product

There is no domain code to strip — provider kinds, auth methods, and jurisdictions are caller-supplied vocabularies, and the only "vendor" shipped is the unbranded `example_pixel`.

## 1. Hash IPs at the edge

Compute the hash at the moment a request arrives — before anything is stored — and pass only the hash into the model. The default helper is salted SHA-256:

```python
from datetime import datetime, timezone
from gdpr_safe_visitor_models import AnonymousVisitorEvent, hash_ip

def ingest(request_ip: str, url: str, path: str, *, tenant_id: str) -> AnonymousVisitorEvent:
    return AnonymousVisitorEvent(
        event_id=new_id(),
        tenant_id=tenant_id,
        visitor_ip_address_hash=hash_ip(request_ip, salt=DEPLOY_SALT),  # raw IP stops here
        visited_url=url,
        page_visited_path=path,
        observed_at=datetime.now(timezone.utc),
    )
```

Want a different scheme (HMAC with a KMS key, IP truncation to a /24, etc.)? Compute it yourself and pass the result — the model only ever sees `visitor_ip_address_hash`, so the invariant ("no raw IP in the record") holds regardless of how you derive it.

## 2. Declare your provider vocabulary

Override the module-level tuples with your own abstractions before constructing configs:

```python
import gdpr_safe_visitor_models.models as m

m.VALID_PROVIDER_KINDS = ("first_party_pixel", "reverse_ip_lookup", "custom")
m.VALID_AUTH_METHODS = ("oauth", "api_key", "pixel_only")
m.VALID_JURISDICTIONS = ("GDPR", "CCPA", "PECR", "LGPD", "PDPA")  # add your regime
```

(Each is read inside `__post_init__`, so a reassignment takes effect for configs constructed afterward.)

## 3. Construct active configs only through your authorized path

Build a config with `is_active=True` **only** from the place that actually captures the operator's jurisdiction acknowledgement (a settings UI handler, an enable-tracking endpoint, a review flow). Everywhere else, construct it inactive and let the authorized path flip it on — the gate will refuse any activation that lacks a substantive attestation.

```python
from gdpr_safe_visitor_models import VisitorProviderConfig

def enable_tracking(provider_id, tenant_id, *, attestation: str, regimes) -> VisitorProviderConfig:
    return VisitorProviderConfig(
        provider_id=provider_id,
        tenant_id=tenant_id,
        provider_kind="first_party_pixel",
        auth_method="pixel_only",
        is_active=True,
        acknowledged_jurisdiction=True,
        jurisdiction_acknowledgement_text=attestation,   # the operator's words
        acknowledged_jurisdictions=tuple(regimes),       # e.g. ("GDPR", "PECR")
    )  # raises JurisdictionAcknowledgementRequired if the attestation is missing/blank
```

## 4. Persist however you like

These are plain dataclasses with no I/O. `dataclasses.asdict()` to JSON, map to a DB row, whatever fits — just keep the field contract so consumers don't change.

## What NOT to change

- The required, non-empty `visitor_ip_address_hash` field with **no raw-IP counterpart** — that absence is the privacy guarantee. Don't add a `raw_ip` field "for debugging".
- The `is_active=True` activation gate in `VisitorProviderConfig.__post_init__` — validating only an inactive config, or only the boolean without the verbatim text, reopens the unsigned-activation hole.
- Validating named jurisdictions against `VALID_JURISDICTIONS` — it keeps bogus regime labels out of the audit trail.
