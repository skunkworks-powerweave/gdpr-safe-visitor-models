# The moat: raw IPs can't be stored, and trackers can't be activated unsigned

## The problem

Visitor identification sits squarely inside privacy regulation, and two failure modes recur — both invisible until an audit or an incident surfaces them:

1. **A raw IP leaks into the "anonymous" log.** A field meant to hold a hash quietly receives the raw address (a copy-paste, a refactor, a "we'll hash it downstream" that never happens). Now the supposedly-anonymous event store is personal data at rest, with all the retention, access, and breach-notification consequences that follow — and nobody noticed because the code still "worked".

2. **A tracker gets switched on with nobody on the hook.** Some configuration path sets `is_active = True` and the pixel starts firing, with no record that anyone considered whether GDPR / CCPA / PECR / LGPD applied. After the fact there is no one to point to, and no attestation to show a regulator.

Most codebases address these with policy ("please hash IPs", "get sign-off before enabling tracking") enforced by code review — which is to say, enforced inconsistently and only when someone remembers.

## The structural advantage

`gdpr-safe-visitor-models` moves both invariants into the type system, so every callsite inherits them:

- **There is no raw-IP field to misuse.** `AnonymousVisitorEvent` exposes only `visitor_ip_address_hash`. It is required and must be a non-empty string, so a record cannot even be constructed without *something* in the hash slot — and the intended path, `hash_ip()`, takes the raw IP, returns a salted SHA-256 digest, and is the only place the raw value appears (transiently, at the edge). The anonymous log is hashed-by-construction; there is no in-process path that persists a raw address through this model.

- **Activation is gated on a substantive acknowledgement.** `VisitorProviderConfig.__post_init__` refuses `is_active=True` unless `acknowledged_jurisdiction` is `True` *and* `jurisdiction_acknowledgement_text` is a non-empty string. A blank or absent attestation fails fast with `JurisdictionAcknowledgementRequired`. An inactive config requires nothing — the gate fires at exactly the regulated moment (turning tracking on), not on every harmless row. The optional `acknowledged_jurisdictions` tuple records *which* named regimes were confirmed and is validated against a canonical set, so the audit trail can't carry an unrecognised label.

- **The vocabulary is data, not hard-coded domain.** Provider kinds, auth methods, and acknowledgeable jurisdictions are module-level tuples a fork overrides. "What counts as a provider here" and "which regimes we recognise" are explicit and reviewable, not scattered through `if` statements — and there is no vendor or industry term baked into the behaviour.

## Why it is hard to retrofit

The raw-IP leak and the unsigned activation are both the kind of gap that is cheap to prevent up front and expensive to fix later: by the time you discover a raw address in the event store, the fix is a data-retention cleanup *plus* a sweep of every ingestion path; by the time a regulator asks who authorised the tracker, there is no attestation to produce. Adopting these dataclasses as the primitive means every event is *born* hashed and every activation is *born* attested — from the first line of code, with no field to misuse and no switch to flip silently. The cost is a single zero-dependency module.

## Where it pays off most

Anywhere you log or identify web visitors under a privacy regime: marketing/analytics pixels, reverse-IP company lookup, session reconstruction, fraud/abuse signals derived from IPs. It pairs naturally with an append-only sign-off ledger and a consent store: those record *what was acknowledged*; these dataclasses guarantee the tracker could not have been activated *without* an acknowledgement, and the event could not have stored a raw IP.
