#!/usr/bin/env python3
"""Generate Scruffy's repair-stage deliverable: a self-contained decision dashboard.

The primary handoff copies both human-choice artifacts in a paste-ready AI
message. Individual JSON downloads remain available as a fallback.

The operator reads Mop output in a terminal, so a dashboard is the only surface
where they can see evidence and act on it. It must therefore be one file with
every image embedded as a ``data:`` URI — no sibling folder, no external fetch,
no login-gated link needed to render — and it must let the operator **close the
loop**: review every Scruffy finding beside the recommended direction,
Approve / Defer / Reject each active item in-browser, retain terminal items as
read-only history, and export an updated ``decisions.json``
(schema 2.1) that feeds straight back into ``mop_bundle.py`` / ``mop_dashboard.py``.

All interaction is client-side JS embedded in the file (no server): the decision
controls and the copy/download of ``decisions.json`` run offline.

Inputs: a Scruffy audit bundle (findings/context/decisions) plus an assets
manifest (screenshots, references, preflight, per-item directions). See
``ASSETS SCHEMA`` below. Dependency-free (stdlib only). Fails closed if any
referenced image would load externally.
"""
from __future__ import annotations

import argparse
import base64
import copy
import html
import json
import re
import sys
from pathlib import Path

from mop_directions import direction_is_draft
from mop_bundle import TERMINAL_STATUSES, InteropError, build_plan, load_bundle, load_interop

# ASSETS SCHEMA (JSON) — same as before:
# {
#   "target": "…",  "preflight": {…}|"preflight.json",
#   "screenshots": [{"path":..,"mime":..?,"caption":..,"item_ids":[..]}],
#   "references":  [{"path":..,"mime":..?,"app":..,"url":..,"note":..,"for_items":[..]}],
#   "directions":  {"ITEM_ID":{"recommended":..,"principle":..,"alternates":[..]}}
# }

_HREF_SCHEME = re.compile(r"https?://", re.IGNORECASE)
_SCRIPT_SLOT = re.compile(r"__(?:AUDIT|DIRECTIONS|DECISIONS)__")
_DECISIONS = ("approve", "defer", "reject", "pending")
_DECISION_LABEL = {"approve": "Approve", "defer": "Defer", "reject": "Reject", "pending": "Pending"}
_ACTIONABLE_KINDS = ("finding", "enhancement")
_STATUS_LABEL = {
    "open": "Open",
    "needs-verification": "Needs verification",
    "fixed": "Fixed",
    "cleared": "Cleared",
    "merged": "Merged",
    "superseded": "Superseded",
}


# Scruffy's public category labels (schema/taxonomy.json is canonical; display copy only).
CATEGORY_LABELS = {
    "product": "Product slop",
    "information_architecture": "Information-architecture slop",
    "interaction": "Interaction slop",
    "accessibility": "Accessibility slop",
    "visual": "Visual slop",
    "copy": "Editorial slop",
    "backend_shape": "Structure slop",
    "performance": "Performance slop",
}

# Human credits for principle-citation aliases (Scruffy's principles/SOURCES.md is canonical).
SOURCE_CREDITS = {
    "KJ": "Kole Jain",
    "RUI": "Steve Schoger & Adam Wathan, Refactoring UI",
    "Butterick": "Matthew Butterick, Practical Typography",
    "NN/g": "Nielsen Norman Group",
    "LawsUX": "Jon Yablonski, Laws of UX",
    "Tufte": "Edward Tufte",
    "WCAG22": "W3C, WCAG 2.2",
    "GOVUK-CLEAR": "GOV.UK clear-language guidance",
    "P06RgnUKX_I": "Steven Haney (Paper), Y Combinator Design Review",
    "Lp6ey4AyDzA": "Kole Jain (video Lp6ey4AyDzA)",
    "ORgKY9AlybA": "languagejones, How to Detect AI Slop",
    "field": "Scruffy field observation",
    "PRINCIPLES": "Scruffy principles corpus",
}


def credit_reference(ref: str) -> str:
    """Expand a citation alias into 'citation — human credit' when the source is known."""
    text = str(ref)
    for alias, credit in SOURCE_CREDITS.items():
        if alias in text and credit.split(",")[0] not in text:
            return f"{text} — {credit}"
    return text


def category_label(key: str) -> str:
    label = CATEGORY_LABELS.get(key)
    return label if label else str(key)


def _data_uri(path: Path, mime: str | None, base: Path | None = None) -> str:
    """Embed only bounded, signature-checked raster evidence."""
    resolved = path.resolve()
    if base is not None and not resolved.is_relative_to(base.resolve()):
        raise InteropError("image evidence escapes the declared asset directory")
    try:
        with resolved.open("rb") as stream:
            data = stream.read(25 * 1024 * 1024 + 1)
    except OSError as exc:
        raise InteropError(f"cannot read image evidence: {exc}") from exc
    if len(data) > 25 * 1024 * 1024:
        raise InteropError("image evidence exceeds 25 MiB")
    detected = None
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        detected = "image/png"
    elif data.startswith(b"\xff\xd8\xff"):
        detected = "image/jpeg"
    elif data.startswith((b"GIF87a", b"GIF89a")):
        detected = "image/gif"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        detected = "image/webp"
    if detected is None or (mime is not None and mime != detected):
        raise InteropError("image evidence must be PNG, JPEG, GIF or WebP with a matching MIME")
    return f"data:{detected};base64," + base64.b64encode(data).decode("ascii")



def _resolve_preflight(assets: dict, base: Path) -> dict | None:
    pf = assets.get("preflight")
    if pf is None:
        return None
    if isinstance(pf, str):
        return json.loads((base / pf).read_text(encoding="utf-8"))
    return pf


def _e(text) -> str:
    return html.escape(str(text if text is not None else ""))


def _safe_href(url) -> str | None:
    """Escaped http(s) href, or None.

    A reference URL arrives in the assets manifest, which is written while
    reading a target nobody controls. Escaping alone keeps it inside the
    attribute but still lets ``javascript:`` run when the reader clicks it.
    """
    text = str(url or "").strip()
    if not _HREF_SCHEME.match(text):
        return None
    return _e(text)


def _script_json(value) -> str:
    """JSON safe to embed in a <script> block: ``</`` cannot close the element."""
    return json.dumps(value).replace("</", "<\\/")


def _ordered_items(bundle: dict) -> list[dict]:
    """All registry items in presentation order, then any not listed."""
    items = {it["id"]: it for it in bundle["findings"].get("items", [])}
    pres = bundle["findings"].get("presentation", {})
    order: list[str] = []
    for key in ("prioritized_finding_ids", "prioritized_enhancement_ids", "strength_ids"):
        for iid in pres.get(key, []):
            if iid in items and iid not in order:
                order.append(iid)
    for iid in items:
        if iid not in order:
            order.append(iid)
    return [items[i] for i in order]


def _is_actionable(item: dict) -> bool:
    return item.get("kind", "finding") in _ACTIONABLE_KINDS and item.get("status") not in TERMINAL_STATUSES


def _active_direction_doc(direction_doc: dict | None, findings: dict) -> dict | None:
    """Return only direction groups that still contain actionable registry items."""
    if not direction_doc:
        return None
    items = {item["id"]: item for item in findings.get("items", [])}
    active_ids = {item_id for item_id, item in items.items() if _is_actionable(item)}
    filtered = copy.deepcopy(direction_doc)
    groups = []
    for group in filtered.get("groups", []):
        item_ids = [item_id for item_id in group.get("item_ids", []) if item_id in active_ids]
        if not item_ids:
            continue
        group["item_ids"] = item_ids
        groups.append(group)
    filtered["groups"] = groups
    return filtered if groups else None


def build_dashboard_html(bundle: dict, plan: dict, assets: dict, base: Path, direction_doc: dict | None = None, bundle_base: Path | None = None, demo_note: str | None = None) -> str:
    findings = bundle["findings"]
    decisions = {d["item_id"]: d for d in bundle["decisions"].get("decisions", [])}
    audit_id = findings.get("audit_id")
    target = assets.get("target") or findings.get("target", "")
    preflight = _resolve_preflight(assets, base)

    screenshots = assets.get("screenshots", [])
    references = assets.get("references", [])
    directions = assets.get("directions", {})
    ordered_items = _ordered_items(bundle)
    settled_count = sum(
        1 for item in ordered_items
        if item.get("kind", "finding") in _ACTIONABLE_KINDS and item.get("status") in TERMINAL_STATUSES
    )
    shot_uri = {s["path"]: _data_uri(base / s["path"], s.get("mime"), base) for s in screenshots}
    ref_uri = {r["path"]: _data_uri(base / r["path"], r.get("mime"), base) for r in references}

    p: list[str] = [_HEAD]
    p.append('<div class="wrap">')
    brand = Path(__file__).resolve().parent.parent / "assets" / "scruffy-sweeping-unified.png"
    if brand.exists():
        p.append(f'<img class="brand" src="{_data_uri(brand, "image/png")}" '
                 'alt="Scruffy sweeping a field of cartoon nuts and bolts">')
    p.append('<header><div class="kick">Scruffy &middot; repair decision dashboard '
             '&middot; self-contained</div>'
             f'<h1>{_e(audit_id)}</h1>')
    if target:
        p.append(f'<p class="tgt-big">Every item below judges one product: <b>{_e(target)}</b></p>')
    if demo_note:
        p.append(f'<p class="demo-banner">{_e(demo_note)}</p>')
    p.append('</header>')

    # Capabilities from the preflight (never assumed).
    if preflight:
        p.append('<div class="caps">')
        for cap, rec in preflight.get("augmentations", {}).items():
            st = rec.get("status", "not_run")
            extra = rec.get("tool") or rec.get("reason") or rec.get("detail") or ""
            p.append(f'<div class="cap cap-{_e(st)}"><span class="st">{_e(st)}</span>'
                     f'<span class="nm">{_e(cap)}</span><p>{_e(extra)}</p></div>')
        p.append('</div>')

    # Decision bar — live counts + safe bulk decision + handoff.
    p.append(f'<div class="decbar"><div class="tchip">{_e(audit_id)}{" &middot; " + _e(target[:60]) if target else ""}</div><div class="counts"><span>Active queue:</span> '
             '<b id="c-approve">0</b> approved &middot; <b id="c-defer">0</b> deferred &middot; '
             f'<b id="c-reject">0</b> rejected &middot; <b id="c-pending">0</b> pending &middot; <b>{settled_count}</b> settled</div>'
             '<div class="acts"><button id="copyAllBtn" type="button" class="primary">Copy AI handoff</button>'
             '<button id="approvePendingBtn" type="button">Approve all pending</button>'
             '<button id="dlBtn" type="button">Download decisions.json</button></div></div>'
             '<p class="hint">Edits are not saved automatically. Copy or download before refreshing or closing this page.</p>')

    # Direction picker (design lanes): a human selects; recommended is advice only.
    if direction_doc and direction_doc.get("groups"):
        p.append('<section><h2>Design directions &mdash; pick one per group</h2>'
                 '<p class="hint">Scruffy implements a design-lane item only after a direction is selected here '
                 '(or in <code>directions.json</code>). <b>Recommended</b> is advice; nothing is preselected for you.</p>')
        for g in direction_doc["groups"]:
            gid = g.get("id", "")
            sel = g.get("selected")
            p.append(f'<article class="item dirgroup" data-group-id="{_e(gid)}">')
            imagery = g.get("imagery", "available")
            p.append('<div class="ihead"><div class="ttl">'
                     f'<h3>{_e(gid)}{" &middot; " + _e(g.get("work_order_id")) if g.get("work_order_id") else ""}</h3>'
                     f'<p class="meta">items: {_e(", ".join(g.get("item_ids", [])))} &middot; {_e("; ".join(category_label(c) for c in g.get("categories", [])))} '
                     f'&middot; craft: {_e(g.get("craft_engine",""))} &middot; grounding: {_e(g.get("grounding_tier",""))}</p></div>'
                     + (f'<span class="dpill dpill-reject">imagery unavailable &mdash; advisory only</span>' if imagery == "unavailable" else "")
                     + '</div>')
            p.append('<div class="ibody"><div class="dirs">')
            for d in g.get("directions", []):
                did = d.get("id", "")
                draft = direction_is_draft(d)
                unavailable_image = "visual" in g.get("categories", []) and not any(ref.get("image") for ref in d.get("grounding", []))
                disabled = draft or unavailable_image
                on = " on" if sel == did else ""
                recommended = '<span class="tag">Recommended</span> ' if d.get("recommended") else ""
                ground_bits = []
                for ref in d.get("grounding", []):
                    img_html = ""
                    image = ref.get("image")
                    if image and bundle_base is not None:
                        ipath = Path(image)
                        if not ipath.is_absolute():
                            ipath = bundle_base / ipath
                        if ipath.exists() and ipath.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}:
                            img_html = f'<img class="gimg" src="{_data_uri(ipath, None, bundle_base)}" alt="{_e(ref.get("source",""))}">'
                    origin = ref.get("origin", "")
                    origin_html = f'<span class="obadge">{_e(origin.replace("_", " "))}</span> ' if origin else ""
                    ground_bits.append(
                        f'<li>{img_html}{origin_html}{_e(ref.get("source",""))}'
                        f'{" — " + _e(ref["note"]) if ref.get("note") else ""}</li>'
                    )
                grounds = "".join(ground_bits)
                principles = "; ".join(credit_reference(x) for x in d.get("principle_refs", []))
                p.append(
                    f'<label class="dir{on}" data-direction-id="{_e(did)}">'
                    f'<input type="radio" name="dir-{_e(gid)}" value="{_e(did)}"{" checked" if sel == did and not disabled else ""}{" disabled" if disabled else ""}>'
                    f'<span class="dtitle">{"Draft — unavailable for selection. " if disabled else ""}{recommended}{_e(d.get("title",""))}</span>'
                    f'<span class="dmeta">{_e(d.get("paradigm",""))} &middot; {_e(d.get("material",""))}</span>'
                    + (f'<span class="dmeta">Principle: {_e(principles)}</span>' if principles else "")
                    + f'<p class="txt">{_e(d.get("thesis",""))}</p>'
                    + (f'<ul class="ev evg">{grounds}</ul>' if grounds else "")
                    + (f'<p class="dmeta">Risk: {_e(d["risk"])}</p>' if d.get("risk") else "")
                    + '</label>'
                )
            p.append('</div>'
                     '<div class="decide"><button type="button" class="b-clear" data-clear-group>Clear selection</button></div>'
                     '</div></article>')
        p.append('<div class="acts" style="margin-bottom:24px">'
                 '<button id="dirDlBtn" type="button">Download directions.json</button></div>'
                 '</section>')

    # Lead screenshots (rendered evidence not tied to one item).
    lead = [s for s in screenshots if not s.get("item_ids")]
    if lead:
        p.append('<section><h2>What it looks like</h2><div class="shots">')
        for s in lead:
            p.append(f'<figure class="shot"><img src="{shot_uri[s["path"]]}" '
                     f'alt="{_e(s.get("caption", "rendered evidence"))}">'
                     f'<figcaption>{_e(s.get("caption", ""))}</figcaption></figure>')
        p.append('</div></section>')

    gate = plan.get("gate", {})
    if not gate.get("permissible", True):
        p.append('<p class="blocked">Authority BLOCKED — advisory only: '
                 + _e("; ".join(gate.get("reasons", []))) + '</p>')

    p.append(f'<section><h2>Findings &amp; decisions &mdash; {len(ordered_items)} item(s)</h2>')
    p.append('<p class="hint">Choose Approve, Defer, or Reject for active items. Fixed, cleared, merged, and superseded items remain visible as read-only history.</p>')

    for n, item in enumerate(ordered_items, 1):
        iid = item["id"]
        kind = item.get("kind", "finding")
        cur = decisions.get(iid, {}).get("decision", "pending")
        if cur not in _DECISIONS:
            cur = "pending"
        note = decisions.get(iid, {}).get("note", "")
        actionable = _is_actionable(item)
        status = item.get("status", "open")
        d = directions.get(iid)
        item_shots = [s for s in screenshots if iid in (s.get("item_ids") or [])]
        item_refs = [r for r in references if iid in (r.get("for_items") or [])]

        badge_text = _DECISION_LABEL[cur] if actionable else ("Strength" if kind == "strength" else _STATUS_LABEL.get(status, status.replace("-", " ").title()))
        badge_class = cur if actionable else ("settled" if status in TERMINAL_STATUSES else "history")
        p.append(f'<article class="item kind-{_e(kind)}{" item-settled" if status in TERMINAL_STATUSES else ""}" data-registry-item-id="{_e(iid)}">')
        p.append(f'<div class="ihead"><span class="rank">{n}</span><div class="ttl">'
                 f'<h3>{_e(item.get("title"))}</h3>'
                 f'<p class="meta">{_e(kind)} &middot; <b class="cat">{_e(category_label(item.get("category")))}</b> &middot; '
                 f'{_e(item.get("severity"))} severity &middot; {_e(item.get("confidence"))} confidence &middot; '
                 f'{_e(_STATUS_LABEL.get(status, status.replace("-", " ").title()))}</p></div>'
                 f'<span class="dpill dpill-{badge_class}" data-pill="{_e(iid)}">{_e(badge_text)}</span></div>')
        p.append(f'<div class="tabs" role="tablist" aria-label="Details for {_e(item.get("title"))}"><button type="button" role="tab" aria-selected="true" aria-controls="finding-{_e(iid)}" id="finding-tab-{_e(iid)}" class="tab on" data-tab="finding" data-for="{_e(iid)}">Finding</button>'
                 f'<button type="button" role="tab" aria-selected="false" tabindex="-1" aria-controls="provenance-{_e(iid)}" id="provenance-tab-{_e(iid)}" class="tab" data-tab="provenance" data-for="{_e(iid)}">Sources &amp; method</button></div>')
        p.append(f'<div class="ibody tabpane on" role="tabpanel" tabindex="0" id="finding-{_e(iid)}" aria-labelledby="finding-tab-{_e(iid)}" data-pane="finding" data-for="{_e(iid)}">')

        # Scruffy finding detail.
        if item.get("observation"):
            p.append(f'<p class="lab">What Scruffy found</p><p class="txt">{_e(item["observation"])}</p>')
        if item.get("user_impact"):
            p.append(f'<p class="lab">Who it affects</p><p class="txt">{_e(item["user_impact"])}</p>')
        ev = item.get("evidence") or []
        if ev:
            p.append('<p class="lab">Evidence</p><ul class="ev">'
                     + "".join(f'<li>{_e(x)}</li>' for x in ev) + '</ul>')

        # Principle provenance, credited to its source.
        item_principles = item.get("principle_refs") or []
        if item_principles:
            p.append('<p class="lab">Principle behind this finding</p><ul class="ev">'
                     + "".join(f'<li>{_e(credit_reference(r))}</li>' for r in item_principles) + '</ul>')

        # Mop fix + direction.
        if item.get("recommendation"):
            p.append(f'<p class="do"><b>Fix:</b> {_e(item["recommendation"])}</p>')
        if d:
            p.append('<div class="rec"><span class="tag">Recommended direction</span>'
                     f'<p>{_e(d.get("recommended", ""))}</p></div>')
            if d.get("principle"):
                p.append(f'<p class="principle">{_e(d["principle"])}</p>')
            for alt in d.get("alternates", []):
                p.append(f'<p class="alt">{_e(alt)}</p>')

        if item.get("acceptance_checks"):
            p.append('<p class="lab">Acceptance checks</p><ul class="ac">'
                     + "".join(f'<li>{_e(c)}</li>' for c in item["acceptance_checks"]) + '</ul>')

        for s in item_shots:
            p.append(f'<figure class="shot"><img src="{shot_uri[s["path"]]}" '
                     f'alt="{_e(s.get("caption",""))}"><figcaption>{_e(s.get("caption",""))}'
                     f'</figcaption></figure>')
        # Rendered evidence from the bundle's own receipts: embed when the file
        # exists, and say so plainly when it does not — a silent absence reads
        # as "no evidence needed", which is worse than the truth.
        receipt_shots = [
            asset for asset in (bundle.get("context", {}).get("evidence_assets") or [])
            if asset.get("kind") == "screenshot" and asset.get("id") in (item.get("evidence_refs") or [])
        ]
        if not item_shots:
            for asset in receipt_shots:
                loc = asset.get("locator", "")
                ipath = Path(loc)
                if not ipath.is_absolute() and bundle_base is not None:
                    ipath = bundle_base / loc
                if ipath.exists() and ipath.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}:
                    p.append(f'<figure class="shot"><img src="{_data_uri(ipath, None, bundle_base)}" '
                             f'alt="{_e(asset.get("description", asset["id"]))}">'
                             f'<figcaption>{_e(asset.get("description", ""))} ({_e(asset["id"])})</figcaption></figure>')
                else:
                    p.append(f'<p class="noshot">No rendered image in this bundle for {_e(asset["id"])} '
                             f'(locator: <code>{_e(loc)}</code>) &mdash; judge this item from the text evidence '
                             'or request a re-audit with screenshot capability.</p>')
            if not receipt_shots and item.get("category") in ("visual", "interaction"):
                p.append('<p class="noshot">No screenshot receipt is attached to this item &mdash; '
                         'rendered evidence was not captured in this audit.</p>')
        if item_refs:
            p.append('<p class="lab">Grounded in</p><div class="refs">')
            for r in item_refs:
                app = _e(r.get("app", "reference"))
                note_r = f' &mdash; {_e(r["note"])}' if r.get("note") else ""
                href = _safe_href(r.get("url"))
                link = f' <a href="{href}" rel="noopener noreferrer">source</a>' if href else ""
                p.append(f'<figure><img src="{ref_uri[r["path"]]}" alt="{app}">'
                         f'<figcaption><b>{app}</b>{note_r}{link}</figcaption></figure>')
            p.append('</div>')

        # Active findings/enhancements get controls. Terminal rows retain their
        # prior choice as history but can never be re-approved from this surface.
        if actionable:
            p.append(f'<div class="decide dec-{cur}" data-item-id="{_e(iid)}" data-decision="{cur}">')
            p.append(f'<div class="seg" role="group" aria-label="Decision for {_e(item.get("title"))}">')
            for opt in ("approve", "defer", "reject"):
                on = " on" if cur == opt else ""
                p.append(f'<button type="button" class="b-{opt}{on}" data-set="{opt}" aria-pressed="{str(cur == opt).lower()}">{_DECISION_LABEL[opt]}</button>')
            p.append('</div>')
            p.append(f'<label class="note-label" for="note-{_e(iid)}">Note for the developer<input id="note-{_e(iid)}" class="note" type="text" placeholder="Optional instruction" value="{_e(note)}"></label>')
            p.append('</div>')
        elif kind in _ACTIONABLE_KINDS and status in TERMINAL_STATUSES:
            history_note = f' &middot; {_e(note)}' if note else ""
            p.append(f'<div class="decision-history" data-history-item-id="{_e(iid)}">'
                     f'<b>{_e(_STATUS_LABEL.get(status, status.title()))}</b> &middot; '
                     f'prior decision: {_e(_DECISION_LABEL[cur])}{history_note}</div>')
        p.append('</div>')

        # Provenance pane: Source → Rule → Detector pack → Signal → Evidence, standardized.
        p.append(f'<div class="ibody tabpane" role="tabpanel" tabindex="0" id="provenance-{_e(iid)}" aria-labelledby="provenance-tab-{_e(iid)}" data-pane="provenance" data-for="{_e(iid)}">')
        rules = item.get("principle_refs") or []
        detectors = item.get("detector_refs") or []
        p.append('<p class="lab">Rules applied (and their sources)</p>')
        if rules:
            p.append('<ul class="ev">' + "".join(f'<li>{_e(credit_reference(r))}</li>' for r in rules) + '</ul>')
        else:
            p.append('<p class="noshot">No rule citation recorded on this item. Audits made before '
                     'rule provenance existed in the schema may lack it; newer audits must record it.</p>')
        p.append('<p class="lab">Detector packs and signals</p>')
        if detectors:
            p.append('<ul class="ev">' + "".join(f'<li>{_e(d)}</li>' for d in detectors) + '</ul>')
        else:
            p.append('<p class="txt">No deterministic detector contributed; this judgement is human-only, '
                     'grounded in the evidence below.</p>')
        p.append('<p class="lab">Evidence receipts</p>')
        receipt_ids = item.get("evidence_refs") or []
        assets_by_id = {a["id"]: a for a in (bundle.get("context", {}).get("evidence_assets") or [])}
        if receipt_ids:
            bits = []
            for rid in receipt_ids:
                a = assets_by_id.get(rid)
                if a:
                    bits.append(f'<li><code>{_e(rid)}</code> ({_e(a.get("kind",""))}) — {_e(a.get("description",""))}</li>')
                else:
                    bits.append(f'<li><code>{_e(rid)}</code> — receipt not present in this bundle</li>')
            p.append('<ul class="ev">' + "".join(bits) + '</ul>')
        else:
            p.append('<p class="txt">No typed receipts attached.</p>')
        p.append('</div></article>')
    p.append('</section>')

    p.append('<section class="handoff"><h2>Send choices back</h2>'
             '<p>Copying does not start a repair.</p>'
             '<details><summary>Preview the exact handoff</summary><label for="repairHandoff">Instructions and choices</label>'
             '<textarea id="repairHandoff" rows="12" readonly spellcheck="false"></textarea></details>'
             '<div class="acts"><button id="copyAllBottomBtn" type="button" class="primary">Copy AI handoff</button>'
             '<span id="handoffStatus" class="handoff-status" role="status" aria-live="polite"></span></div></section>')

    aug = "not reported"
    if preflight:
        aug = ", ".join(f"{k}={v.get('status')}" for k, v in preflight["augmentations"].items())
    p.append(f'<footer><span>Scruffy &middot; augmentations: {_e(aug)} &middot; self-contained</span></footer>')
    p.append('</div>')

    audit_meta = {
        "audit_id": findings.get("audit_id"),
        "revision_id": bundle["decisions"].get("revision_id") or findings.get("revision_id"),
        "baseline_revision_id": bundle["decisions"].get("baseline_revision_id"),
        "schema_version": bundle["decisions"].get("schema_version", "2.1"),
    }
    p.append(
        # One pass, not chained replaces. Chaining lets an audit_id containing
        # the literal "__DECISIONS__" be substituted a second time, and raw
        # json.dumps lets a "</script>" anywhere in registry text end the block.
        _SCRIPT_SLOT.sub(
            lambda match: {
                "__AUDIT__": _script_json(audit_meta),
                "__DIRECTIONS__": _script_json(direction_doc) if direction_doc else "null",
                "__DECISIONS__": _script_json(bundle["decisions"]),
            }[match.group(0)],
            _SCRIPT,
        )
    )
    p.append(_TAIL)
    doc = "".join(p)
    _assert_self_contained(doc)
    return doc


def _assert_self_contained(doc: str) -> None:
    loaders = re.findall(r'src="([^"]+)"', doc) + re.findall(r'url\(([^)]+)\)', doc)
    external = [u for u in loaders if not u.startswith("data:")]
    if external:
        raise InteropError(f"dashboard is not self-contained; external loaders: {external}")
    # Links may leave the file, but only over http(s). A javascript: or data:
    # href executes in the reader's browser, which "self-contained" would
    # otherwise quietly certify as safe.
    unsafe = [
        href for href in re.findall(r'href="([^"]*)"', doc)
        if not (href.startswith("#") or _HREF_SCHEME.match(html.unescape(href).strip()))
    ]
    if unsafe:
        raise InteropError(f"dashboard carries non-http links: {unsafe}")


def render(
    bundle_dir,
    assets_path,
    out_path,
    authorized: bool = False,
    baseline_source=None,
) -> Path:
    out = Path(out_path)
    if out.is_dir() or not out.parent.is_dir():
        raise InteropError("--out must name an HTML file in an existing directory")
    interop = load_interop()
    bundle = load_bundle(bundle_dir, interop, baseline_source=baseline_source)
    plan = build_plan(bundle, interop, authorized)
    base = Path(assets_path).resolve().parent if assets_path else Path(bundle_dir)
    assets = json.loads(Path(assets_path).read_text(encoding="utf-8")) if assets_path else {}
    directions_path = Path(bundle_dir) / "directions.json"
    direction_doc = (
        json.loads(directions_path.read_text(encoding="utf-8")) if directions_path.exists() else None
    )
    direction_doc = _active_direction_doc(direction_doc, bundle["findings"])
    demo_note = None
    fixture_markers = ("fixtures", "sample-audit")
    if any(marker in str(Path(bundle_dir).resolve()).lower() for marker in fixture_markers) or assets.get("demo_note"):
        demo_note = assets.get("demo_note") or (
            "DEMO FIXTURE — this bundle is Scruffy's built-in test product, not one of your real audits."
        )
    doc = build_dashboard_html(bundle, plan, assets, base, direction_doc, Path(bundle_dir), demo_note)
    out = Path(out_path)
    out.write_text(doc, encoding="utf-8")
    return out


_HEAD = """<!doctype html><html lang="en" data-theme="light"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Scruffy — repair decision dashboard</title><style>
:root{--fs:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;--mono:ui-monospace,Menlo,monospace;
--paper:#e9eaec;--surface:#fff;--lane:#f2f3f4;--ink:#14161a;--ink2:#4d525c;--ink3:#6d6b69;--rule:#dcdee1;
--brand:#d40f2e;--acton:#fff;--cob:#2a53d8;--crit:#fdeceb;--ok:#1f6b3f;--ok-soft:#e7f2ec;--warn:#8a5a06;--warn-soft:#f6efe2;
--radius:8px;--shadow:0 1px 2px rgb(20 22 26/.06),0 8px 24px rgb(20 22 26/.05)}
color-scheme:light}
*{box-sizing:border-box;margin:0}body{font:14px/1.5 var(--fs);color:var(--ink);background:var(--paper);
font-variant-numeric:tabular-nums;padding:32px 20px 80px}.wrap{max-width:920px;margin:0 auto}a{color:var(--cob)}
code{font-family:var(--mono);font-size:.9em}
img.brand{display:block;max-height:96px;width:auto;margin:0 0 12px}
header{border-bottom:1px solid var(--rule);padding-bottom:20px;margin-bottom:20px}
.kick{font-size:11px;color:var(--brand);font-weight:600}
h1{font-size:25px;margin:8px 0 4px}.target{font-size:12.5px;color:var(--ink3)}
.caps{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-bottom:16px}
.cap{border:1px solid var(--rule);border-radius:var(--radius);background:var(--surface);padding:12px 14px;box-shadow:var(--shadow)}
.cap .st{float:right;font-size:11px;font-weight:600;color:var(--ink3)}
.cap-available .st{color:var(--ok)}.cap-absent .st{color:var(--warn)}.cap .nm{font-weight:600;font-size:12.5px}.cap p{font-size:12px;color:var(--ink2);margin-top:6px}
.decbar{position:sticky;top:0;z-index:9;display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;align-items:center;
background:var(--surface);border:1px solid var(--rule);border-radius:var(--radius);padding:10px 14px;box-shadow:var(--shadow);margin-bottom:24px}
.counts{font-size:12.5px;color:var(--ink2)}.counts b{color:var(--ink);font-variant-numeric:tabular-nums}
.acts{display:flex;gap:8px}.acts button{font:inherit;font-size:12.5px;border:1px solid var(--rule);background:var(--lane);color:var(--ink);
border-radius:var(--radius);padding:7px 12px;cursor:pointer}.acts button:hover{border-color:var(--ink3)}
.acts button:disabled{cursor:default;opacity:.55;border-color:var(--rule)}
.acts button.primary{background:var(--brand);color:var(--acton);border-color:var(--brand)}
section{margin-top:24px}h2{font-size:15px;padding-bottom:8px;border-bottom:1px solid var(--rule);margin-bottom:8px}
.hint{font-size:12.5px;color:var(--ink3);margin-bottom:16px}.hint b{color:var(--ink2)}
.shots{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:720px){.shots{grid-template-columns:1fr}}
figure.shot{margin:0 0 12px;border:1px solid var(--rule);border-radius:var(--radius);overflow:hidden;background:var(--surface);box-shadow:var(--shadow)}
figure.shot img{display:block;width:100%;height:auto}figure.shot figcaption{font-size:12px;color:var(--ink2);padding:8px 12px;border-top:1px solid var(--rule)}
.blocked{color:var(--brand);font-size:12.5px;margin-bottom:12px}
.tgt-big{font-size:14px;color:var(--ink);margin-top:6px}.tgt-big b{border-bottom:2px solid var(--brand)}
.demo-banner{display:inline-block;margin-top:10px;font-size:12.5px;font-weight:600;color:var(--warn);background:var(--warn-soft);border:1px solid var(--warn);border-radius:var(--radius);padding:6px 12px}
.tchip{font-size:11.5px;font-weight:600;color:var(--ink3);max-width:280px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.noshot{font-size:12.5px;color:var(--warn);background:var(--warn-soft);border:1px dashed var(--warn);border-radius:var(--radius);padding:8px 12px;margin-top:10px}
.item{border:1px solid var(--rule);border-radius:var(--radius);background:var(--surface);box-shadow:var(--shadow);overflow:hidden;margin-bottom:16px}
.ihead{display:flex;gap:12px;align-items:flex-start;padding:14px 16px;border-bottom:1px solid var(--rule)}
.rank{font-family:var(--mono);font-size:12.5px;color:var(--acton);background:var(--ink);border-radius:6px;padding:2px 8px;flex:none;margin-top:2px}
.ttl{flex:1;min-width:0}.ihead h3{font-size:15px}.meta{font-size:12px;color:var(--ink3);margin-top:3px}.meta .cat{color:var(--ink2);font-weight:600}
.dpill{flex:none;font-size:11px;font-weight:600;border-radius:999px;padding:3px 10px;border:1px solid var(--rule);color:var(--ink3)}
.dpill-approve{color:var(--ok);background:var(--ok-soft);border-color:transparent}
.dpill-defer{color:var(--warn);background:var(--warn-soft);border-color:transparent}
.dpill-reject{color:var(--brand);background:var(--crit);border-color:transparent}
.dpill-settled{color:var(--ok);background:var(--ok-soft);border-color:transparent}.dpill-history{color:var(--ink2);background:var(--lane)}
.item-settled{box-shadow:none}.item-settled .rank{background:var(--ink3)}
.ibody{padding:14px 16px}
.tabs{display:flex;gap:2px;padding:0 16px;border-bottom:1px solid var(--rule);background:var(--lane)}
.tab{font:inherit;font-size:12.5px;font-weight:600;color:var(--ink3);background:none;border:0;border-bottom:2px solid transparent;padding:9px 12px;cursor:pointer}
:focus-visible{outline:2px solid var(--cob);outline-offset:3px}
.tab:hover{color:var(--ink)}.tab.on{color:var(--ink);border-bottom-color:var(--brand)}
.tabpane{display:none}.tabpane.on{display:block}
.lab{font-size:11px;color:var(--ink3);margin:12px 0 4px}
.txt{font-size:13px;color:var(--ink2)}ul.ev,ul.ac{margin:2px 0 0 18px;font-size:12.5px;color:var(--ink2)}
.do{font-size:13px;color:var(--ink2);margin-top:12px}.do b{color:var(--ink)}
.rec{border:1px solid var(--brand);background:var(--crit);border-radius:var(--radius);padding:12px;margin:10px 0}
.rec .tag{font-size:11px;font-weight:600;color:var(--brand)}.rec p{margin-top:5px}
.principle{font-size:12.5px;color:var(--cob);margin-bottom:6px}.alt{font-size:12.5px;color:var(--ink2);margin-left:14px}
.refs{display:flex;gap:12px;flex-wrap:wrap}.refs figure{margin:0;width:190px;max-width:100%;border:1px solid var(--rule);border-radius:6px;overflow:hidden;background:var(--lane)}
.refs img{display:block;width:100%;height:112px;object-fit:cover;object-position:top left;border-bottom:1px solid var(--rule)}
.refs figcaption{font-size:11px;color:var(--ink2);padding:5px 8px}.refs b{color:var(--ink)}
.decide{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:14px;padding-top:14px;border-top:1px dashed var(--rule)}
.seg{display:inline-flex;border:1px solid var(--rule);border-radius:var(--radius);overflow:hidden}
.seg button{font:inherit;font-size:12.5px;border:0;border-right:1px solid var(--rule);background:var(--surface);color:var(--ink2);padding:7px 14px;cursor:pointer}
.seg button:last-child{border-right:0}.seg button:hover{background:var(--lane)}
.seg .b-approve.on{background:var(--ok);color:#fff}.seg .b-defer.on{background:var(--warn);color:#fff}.seg .b-reject.on{background:var(--brand);color:var(--acton)}
.note-label{flex:1;min-width:160px;font-size:12px;color:var(--ink2)}.note-label .note{display:block;width:100%;margin-top:4px}
.note{flex:1;min-width:160px;font:inherit;font-size:12.5px;border:1px solid var(--rule);border-radius:var(--radius);background:var(--paper);color:var(--ink);padding:7px 10px}
.note:focus{outline:2px solid var(--cob);outline-offset:1px}
.decision-history{margin-top:14px;padding-top:14px;border-top:1px dashed var(--rule);font-size:12.5px;color:var(--ink2)}
.decision-history b{color:var(--ok)}
.dirs{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-top:8px}
label.dir{display:block;border:1px solid var(--rule);border-radius:var(--radius);background:var(--lane);padding:12px;cursor:pointer}
label.dir:hover{border-color:var(--ink3)}label.dir.on{border-color:var(--cob);outline:2px solid var(--cob);outline-offset:-1px}
label.dir input{margin-right:8px}.dtitle{font-weight:600;font-size:13px}.dmeta{display:block;font-size:11.5px;color:var(--ink3);margin-top:4px}
label.dir .tag{font-size:10.5px;font-weight:700;color:var(--brand)}
ul.evg{list-style:none;margin:8px 0 0}ul.evg li{margin-bottom:6px}
.obadge{font-size:10px;font-weight:700;color:var(--cob);border:1px solid var(--cob);border-radius:999px;padding:1px 7px;margin-right:4px}
.gimg{display:block;width:100%;max-height:140px;object-fit:cover;object-position:top left;border:1px solid var(--rule);border-radius:6px;margin-bottom:4px}
.b-clear{font:inherit;font-size:12px;border:1px solid var(--rule);background:var(--surface);color:var(--ink2);border-radius:var(--radius);padding:5px 10px;cursor:pointer}
.handoff{background:var(--surface);border:1px solid var(--rule);border-radius:var(--radius);padding:16px;box-shadow:var(--shadow)}
.handoff h2{margin-bottom:6px}.handoff p{font-size:12.5px;color:var(--ink2);margin-bottom:12px}
#repairHandoff{display:block;width:100%;padding:12px;margin:8px 0 16px;color:var(--ink);background:var(--surface);border:1px solid var(--rule);font:13px/1.6 monospace;resize:vertical}
.handoff summary{padding:12px 0;cursor:pointer;font-weight:600}
.handoff label{font-size:13px}
@media(prefers-reduced-motion:no-preference){.seg button{transition:background-color 140ms ease-out,color 140ms ease-out}}
.handoff-status{align-self:center;font-size:12.5px;color:var(--ink2)}
footer{margin-top:24px;padding-top:16px;border-top:1px solid var(--rule);font-size:11px;color:var(--ink3);display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
@media(max-width:720px){.decbar{position:static}.acts{width:100%;flex-wrap:wrap}.acts button{flex:1 1 auto}.handoff .acts button{flex:0 1 auto}}
</style></head><body>"""

_SCRIPT = """<script>
(function(){
  var AUDIT = __AUDIT__;
  var DIRECTIONS = __DIRECTIONS__;
  var INITIAL_DECISIONS = __DECISIONS__;
  var currentDecisions=JSON.parse(JSON.stringify(INITIAL_DECISIONS));
  var initialDirections=JSON.stringify(DIRECTIONS);
  window.addEventListener('beforeunload',function(event){
    if(JSON.stringify(currentDecisions)!==JSON.stringify(INITIAL_DECISIONS)||JSON.stringify(DIRECTIONS)!==initialDirections){
      event.preventDefault();event.returnValue='';
    }
  });
  var decisionRows={};currentDecisions.decisions.forEach(function(row){decisionRows[row.item_id]=row;});
  function recordEdit(el){
    var row=decisionRows[el.dataset.itemId];
    if(!row)return;
    var value=el.dataset.decision||'pending',note=(el.querySelector('.note')||{}).value||'';
    if(row.decision===value&&row.note===note)return;
    row.history=row.history||[];
    row.history.push({decision:row.decision,note:row.note,updated_at:row.updated_at});
    row.decision=value;row.note=note;row.updated_at=new Date().toISOString();
  }
  function decisionElements(){return document.querySelectorAll('.decide[data-item-id]');}
  function refresh(){
    var c={approve:0,defer:0,reject:0,pending:0};
    decisionElements().forEach(function(el){var d=el.dataset.decision||'pending';c[d]=(c[d]||0)+1;});
    ['approve','defer','reject','pending'].forEach(function(k){var n=document.getElementById('c-'+k);if(n)n.textContent=c[k]||0;});
    var bulk=document.getElementById('approvePendingBtn');
    if(bulk){bulk.disabled=!c.pending;bulk.textContent=c.pending?'Approve all pending':'No pending items';}
    var preview=document.getElementById('repairHandoff');
    if(preview)preview.value=buildAIHandoff();
    return c;
  }
  function setDecision(el,v){
    var pill=document.querySelector('[data-pill="'+el.dataset.itemId+'"]');
    el.dataset.decision=v; el.className='decide dec-'+v;
    el.querySelectorAll('.seg button').forEach(function(x){x.classList.toggle('on',x.dataset.set===v);x.setAttribute('aria-pressed',String(x.dataset.set===v));});
    if(pill){pill.className='dpill dpill-'+v; pill.textContent=v.charAt(0).toUpperCase()+v.slice(1);}
    recordEdit(el);
  }
  decisionElements().forEach(function(el){
    el.querySelectorAll('.seg button').forEach(function(b){
      b.addEventListener('click',function(){
        setDecision(el,b.dataset.set);
        refresh();
      });
    });
  });
  decisionElements().forEach(function(el){
    var note=el.querySelector('.note');
    if(note)note.addEventListener('input',function(){recordEdit(el);refresh();});
  });
  function build(){return JSON.stringify(currentDecisions,null,2);}
  function buildAIHandoff(){
    var parts=['Use these exact Scruffy repair choices and preserved decision history for audit '+AUDIT.audit_id+' at revision '+AUDIT.revision_id+'.',
      '', 'decisions.json', '```json', build(), '```'];
    if(DIRECTIONS){parts.push('', 'directions.json', '```json', JSON.stringify(DIRECTIONS,null,2), '```');}
    return parts.join('\\n');
  }
  function copyText(text){
    if(navigator.clipboard&&navigator.clipboard.writeText){return navigator.clipboard.writeText(text);}
    return new Promise(function(resolve,reject){
      var area=document.createElement('textarea'); area.value=text; area.setAttribute('readonly','');
      area.style.position='fixed'; area.style.opacity='0'; document.body.appendChild(area); area.select();
      try{if(document.execCommand('copy'))resolve();else reject(new Error('copy refused'));}
      catch(err){reject(err);}finally{document.body.removeChild(area);}
    });
  }
  var copyButtons=[document.getElementById('copyAllBtn'),document.getElementById('copyAllBottomBtn')].filter(Boolean);
  var handoffStatus=document.getElementById('handoffStatus');
  function copyHandoff(){
    copyText(buildAIHandoff()).then(function(){
      copyButtons.forEach(function(btn){btn.textContent='Copied \\u2713';});
      if(handoffStatus)handoffStatus.textContent='Copied. Paste it into your AI task; no repair has started.';
      setTimeout(function(){copyButtons.forEach(function(btn){btn.textContent='Copy AI handoff';});},1600);
    }).catch(function(){if(handoffStatus)handoffStatus.textContent='Copy failed. Select and copy the exact preview, or use the JSON downloads.';});
  }
  copyButtons.forEach(function(btn){btn.addEventListener('click',copyHandoff);});
  var approvePendingBtn=document.getElementById('approvePendingBtn');
  if(approvePendingBtn)approvePendingBtn.addEventListener('click',function(){
    var changed=0;
    decisionElements().forEach(function(el){
      if((el.dataset.decision||'pending')!=='pending')return;
      setDecision(el,'approve');changed+=1;
    });
    refresh();
    if(handoffStatus)handoffStatus.textContent=changed?'Approved '+changed+' pending item'+(changed===1?'':'s')+'.':'Nothing was pending.';
  });
  var dlBtn=document.getElementById('dlBtn');
  dlBtn.addEventListener('click',function(){
    var b=new Blob([build()],{type:'application/json'}); var u=URL.createObjectURL(b);
    var a=document.createElement('a'); a.href=u; a.download='decisions.json'; document.body.appendChild(a); a.click();
    document.body.removeChild(a); URL.revokeObjectURL(u);
    if(handoffStatus)handoffStatus.textContent='Download requested. Check your downloads for decisions.json.';
  });
  document.querySelectorAll('.tab').forEach(function(t){
    t.addEventListener('keydown',function(event){
      if(['ArrowLeft','ArrowRight','Home','End'].indexOf(event.key)<0)return;
      event.preventDefault();
      var peers=Array.from(document.querySelectorAll('.tab[data-for="'+t.dataset.for+'"]'));
      var index=event.key==='Home'?0:event.key==='End'?peers.length-1:(peers.indexOf(t)+(event.key==='ArrowRight'?1:peers.length-1))%peers.length;
      peers[index].click();peers[index].focus();
    });
    t.addEventListener('click', function(){
      var id = t.dataset.for, tab = t.dataset.tab;
      document.querySelectorAll('.tab[data-for="'+id+'"]').forEach(function(x){x.classList.toggle('on', x===t);x.setAttribute('aria-selected',String(x===t));x.tabIndex=x===t?0:-1;});
      document.querySelectorAll('.tabpane[data-for="'+id+'"]').forEach(function(pn){
        pn.classList.toggle('on', pn.dataset.pane===tab);
      });
    });
  });
  if (DIRECTIONS) {
    document.querySelectorAll('.dirgroup').forEach(function(gEl){
      var gid = gEl.dataset.groupId;
      gEl.querySelectorAll('input[type=radio]').forEach(function(r){
        r.addEventListener('change', function(){
          DIRECTIONS.groups.forEach(function(g){ if (g.id === gid) g.selected = r.value; });
          refresh();
          gEl.querySelectorAll('label.dir').forEach(function(l){
            l.classList.toggle('on', l.dataset.directionId === r.value);
          });
        });
      });
      var clear = gEl.querySelector('[data-clear-group]');
      if (clear) clear.addEventListener('click', function(){
        DIRECTIONS.groups.forEach(function(g){ if (g.id === gid) g.selected = null; });
        refresh();
        gEl.querySelectorAll('input[type=radio]').forEach(function(r){ r.checked = false; });
        gEl.querySelectorAll('label.dir').forEach(function(l){ l.classList.remove('on'); });
      });
    });
    var dirBtn = document.getElementById('dirDlBtn');
    if (dirBtn) dirBtn.addEventListener('click', function(){
      var b = new Blob([JSON.stringify(DIRECTIONS, null, 2)], {type: 'application/json'});
      var u = URL.createObjectURL(b); var a = document.createElement('a');
      a.href = u; a.download = 'directions.json'; document.body.appendChild(a); a.click();
      document.body.removeChild(a); URL.revokeObjectURL(u);
      if(handoffStatus)handoffStatus.textContent='Download requested. Check your downloads for directions.json.';
    });
  }
  refresh();
})();
</script>"""

_TAIL = "</body></html>"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Generate a self-contained Mop decision dashboard")
    p.add_argument("bundle", help="Scruffy audit bundle directory")
    p.add_argument(
        "--baseline-bundle",
        help="prior Scruffy bundle directory required by a repeat context-1.2 audit",
    )
    p.add_argument("--assets", help="assets manifest JSON")
    p.add_argument("--out", required=True, help="output HTML path")
    p.add_argument("--authorized", action="store_true")
    args = p.parse_args(argv)
    try:
        out = render(
            args.bundle,
            args.assets,
            args.out,
            args.authorized,
            args.baseline_bundle,
        )
    except InteropError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {out} ({out.stat().st_size // 1024} KB), self-contained")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
