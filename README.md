# gdpr-safe-visitor-models

**Web-visitor events that physically cannot hold a raw IP, and a tracker that physically cannot be turned on without an explicit privacy-regime acknowledgement.**

Identifying website visitors is a privacy-regulated activity. Two mistakes recur: a raw IP address leaks into an event record (so the "anonymous" log is, legally, personal data at rest), and a tracking provider gets switched on in code with nobody ever attesting that GDPR / CCPA / PECR / LGPD were considered. This library makes both impossible at the type level — the invariants live in the dataclasses, so every callsite inherits them whether or not it remembered to.

It is **domain-neutral**: provider *kinds*, *auth methods*, and the set of acknowledgeable *jurisdictions* are caller-overridable module-level tuples, and the only provider kind shipped is the unbranded `example_pixel`. There is no vendor or industry vocabulary baked in.

```python
from datetime import datetime, timezone
from gdpr_safe_visitor_models import (
    AnonymousVisitorEvent, VisitorProviderConfig, hash_ip,
    JurisdictionAcknowledgementRequired,
)

# 1) Hash the IP at the edge — the raw value never enters the model.
evt = AnonymousVisitorEvent(
    event_id="e1", tenant_id="t1",
    visitor_ip_address_hash=hash_ip("203.0.113.7", salt="deploy-salt"),
    visited_url="https://site.example/pricing",
    page_visited_path="/pricing",
    observed_at=datetime.now(timezone.utc),
)

# 2) A tracker cannot be activated without acknowledging a privacy regime.
VisitorProviderConfig(
    provider_id="p1", tenant_id="t1",
    provider_kind="example_pixel", auth_method="pixel_only",
    is_active=True,                       # <- raises ...
)  # JurisdictionAcknowledgementRequired
```

## The moat

The valuable, hard-to-fake part is that **the privacy invariants are unbypassable in-process, not policy a callsite is trusted to follow.** Two structural guarantees:

- **No raw IP can be stored.** `AnonymousVisitorEvent` has no raw-IP field at all — only `visitor_ip_address_hash`, which is required and must be a non-empty string. The `hash_ip` helper (pure `hashlib`, salted) is the intended path to derive it at the ingestion boundary, so the raw address never reaches the model. The "anonymous visitor log" is therefore hashed-by-construction; there is no code path that quietly persists a raw address.

- **A tracker cannot be activated unsigned.** `VisitorProviderConfig.__post_init__` refuses `is_active=True` unless the operator has both set `acknowledged_jurisdiction=True` *and* supplied a non-empty `jurisdiction_acknowledgement_text` (their verbatim attestation). An *inactive* config needs nothing — the gate guards the act of turning tracking **on**, which is exactly the regulated moment. The optional `acknowledged_jurisdictions` tuple records *which* named regimes were confirmed (validated against a canonical set so an audit trail never carries a bogus label).

The point is that "we hash IPs" and "someone signed off before we turned the pixel on" stop being review-time hopes and become facts the type system enforces from the first line of code. That is the property a DPIA, a privacy review, or a post-incident audit actually asks for, and it is far cheaper to adopt as a primitive than to retrofit across every ingestion path and every activation switch after the fact. See [docs/MOAT.md](docs/MOAT.md).

## Install

```bash
pip install -e .
```

Zero runtime dependencies — pure standard library, Python 3.9+.

## What's here

- `AnonymousVisitorEvent` — a pre-identification page-visit; stores a hashed IP, rejects a record built without one.
- `IdentifiedVisitorEvent` — a visit after resolution to a known entity; back-links the anonymous event, carries a `[0,1]` confidence.
- `VisitorProviderConfig` — a tracker config whose activation is gated behind a jurisdiction acknowledgement (`JurisdictionAcknowledgementRequired`).
- `hash_ip(raw_ip, *, salt="")` — salted SHA-256 helper to derive the hash at the edge.
- `InvalidVisitorEvent` — raised on any field/bounds/enum violation.
- Caller-overridable vocabularies: `VALID_PROVIDER_KINDS`, `VALID_AUTH_METHODS`, `VALID_JURISDICTIONS`, `VALID_SCOPES`, `VALID_UNCERTAINTY`.

Full reference: [docs/API.md](docs/API.md). How to wire it into your system: [docs/FORKING.md](docs/FORKING.md).

## License

MIT — see [LICENSE](LICENSE).

<!-- POWERWEAVE-SEO:START -->

---

## About Powerweave Skunkworks

**Powerweave Skunkworks** is the **AI R&D division** of [Powerweave Software Services](https://powerweave.com) — a rapid-innovation lab that turns real-world product feedback into working, reusable, open-source building blocks. Working in parallel to the main engineering backlog, a lean, cross-functional team of product and technology specialists (UX, data, software engineering, and AI) fast-tracks high-priority ideas into validated modules ready for full-scale build-out.

**`gdpr-safe-visitor-models`** is one such building block — a **de-domained, MIT-licensed, dependency-light** component extracted from Powerweave's internal R&D and engineered to be forked into any SaaS or enterprise product.

- 🧪 **Powerweave Skunkworks on GitHub** — the organization hosting this repository
- 🌐 **Powerweave** — https://powerweave.com
- 💼 **Powerweave on LinkedIn** — https://www.linkedin.com/company/powerweave

## About Powerweave

[Powerweave Software Services Pvt. Ltd.](https://powerweave.com) is a digital-transformation company founded in 2001 and headquartered in Mumbai, India. With **25+ years of experience**, **1,700+ professionals**, and **350+ global customers**, Powerweave builds platforms, processes, and teams across **enterprise eCommerce, AI-powered procurement, Microsoft Dynamics ERP, business services, and sustainability** — with a strong focus on **cutting-edge AI automation** that streamlines workflows, reduces manual errors, and accelerates decision-making. Powerweave is **ISO 27001:2013** certified.

**Explore Powerweave**
- 🌐 Website — https://powerweave.com
- 💼 LinkedIn — https://www.linkedin.com/company/powerweave
- 𝕏 Twitter / X — https://twitter.com/powerweave
- ▶️ YouTube — https://www.youtube.com/channel/UCE1t_rg38z4n5BAg29PDZFA
- 📘 Facebook — https://www.facebook.com/PowerweaveSoftwareSolutions/
- 🛒 Enterprise eCommerce — https://www.powerweave.com/solutions/enterprise-ecommerce/
- 📦 AI-Powered Procurement — https://www.powerweave.com/solutions/procurement/
- 🧮 Microsoft Dynamics ERP — https://www.powerweave.com/solutions/microsoft-dynamics-erp/
- 🌱 Snowkap — Sustainability — https://www.snowkap.com/
- 🎨 Powerweave Studio — https://www.powerweavestudio.com/
- 🧑‍💼 About Us & Leadership — https://www.powerweave.com/about-us/
- 🚀 Careers — https://www.powerweave.com/careers/

## Maintainers — Powerweave Skunkworks

- [Rajesh Patel](https://www.linkedin.com/in/rajesh-patel-7ba1164/)
- [Tarun Bhasin](https://www.linkedin.com/in/tarun-bhasin/)
- [Ayadi Mishra](https://www.linkedin.com/in/ayadimishra-climate-adaptation-and-ecosystem-restoration/)
- [Rahil Naik](https://www.linkedin.com/in/rahil-naik-b32244349/)

---
<sub><b>Keywords:</b> gdpr · privacy · consent · ip-hashing · dataclass · compliance · visitor · governance · Powerweave · Powerweave Skunkworks · AI R&D · open source · MIT · Python · forkable.</sub>

<!-- POWERWEAVE-SEO:END -->
