# SOURCES - creator & corpus registry

Active source attributions in `PRINCIPLES.md` trace to rows here. Retired markers preserve history and are not supporting evidence. Principles are distilled and attributed; no source text is reproduced. To add a creator: run `scripts/intake.py`, distill into a new numbered section of `PRINCIPLES.md` with `[video_id t]` citations, then reconcile the operational skill and validators.

## Distilled and standing sources

| Source | Type | Cited as | Coverage | Status |
|---|---|---|---|---|
| [Apple - Designing Fluid Interfaces, WWDC18 session 803](https://developer.apple.com/videos/play/wwdc2018/803/) | official talk transcript, targeted primary source | `[APPLE-WWDC-FLUID]` | response, interruption and spatial continuity; §36 | **Reconciled; web transfer has counterexamples, no efficacy claim** |
| [Microsoft HAX - Support efficient correction](https://www.microsoft.com/en-us/haxtoolkit/guideline/support-efficient-correction/) | primary design guidance | `[HAX-CORRECTION]` | partial output correction and recovery; §36 | **Reconciled; task-specific procedure** |
| [Microsoft HAX - Support efficient dismissal](https://www.microsoft.com/en-us/haxtoolkit/guideline/support-efficient-dismissal/) | primary design guidance | `[HAX-DISMISSAL]` | rejection of unwanted assistance; §36 | **Reconciled; no universal inline-edit requirement** |
| [WAI-ARIA 1.2 progressbar](https://www.w3.org/TR/wai-aria-1.2/#progressbar) | primary standard | `[ARIA-PROGRESS]` | unknown versus determinate progress, §35 | **Verified; semantic scope only** |
| [WCAG 2.2 Understanding Status Messages](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html) | official criterion guidance | `[WAI-STATUS]` | status-message boundary and context-change guards, §35 | **Verified; no conformance claim** |
| [React State as a Snapshot](https://react.dev/learn/state-as-a-snapshot) | framework documentation | `[REACT-SNAPSHOT]` | submitted versus later render state mechanism, §35 | **Verified; not a universal defect rule** |
| Maintainer synthetic component/dashboard evaluations | operated field evidence, private target artifacts excluded from distribution | `[FIELD-STATE-PROBES]` | paired state-integrity probes, §35 and references/state-integrity.md | **Procedure hypothesis; not independent user research or detector efficacy evidence** |
| Historical founding video corpus; creator assignments unverified | 41 missing transcripts | `[retired attribution: video_id t]` | PRINCIPLES §1–20; hypotheses only | **Attribution retired; no authority or recovered-evidence claim** |
| Steven Haney (Paper) - Y Combinator *Design Review*, 2026-08-07 | interview transcript | `[P06RgnUKX_I]` | claimed AI-tell rules, typography-first fixes, expert-rules-as-moat | **Coverage claim withdrawn 2026-08-20** - no citation for this id exists in PRINCIPLES.md or SKILL.md and no transcript survives; re-queued in [SOURCE_LEDGER.md](SOURCE_LEDGER.md) |
| Nielsen Norman Group - 10 usability heuristics | published heuristics | `[NN/g #n]` | product-layer floor (skill §C4/§C3.15) | **Distilled** |
| Wathan & Schoger - *Refactoring UI* | book (principles only) | `[RUI]` | color/hierarchy/shadow/label rules | **Distilled** |
| Matthew Butterick - *Practical Typography* | book (principles only) | `[Butterick]` | line length, sizes, quotes, spacing | **Distilled** |
| [W3C - WCAG 2.2](https://www.w3.org/TR/WCAG22/) | standard | `[WCAG22]` | contrast, targets, focus | **Distilled** |
| [W3C WAI - Selecting Web Accessibility Evaluation Tools](https://www.w3.org/WAI/test-evaluate/tools/selecting/) | official evaluation guidance | `[W3C-EVAL]` | automated-tool limits and human-evaluation requirement | **Distilled 2026-08-08** |
| [W3C WAI - ARIA Authoring Practices, Read Me First](https://www.w3.org/WAI/ARIA/apg/practices/read-me-first/) | official implementation guidance | `[WAI-APG]` | native semantics, role promises, assistive-technology testing | **Distilled 2026-08-08** |
| [W3C WAI - ARIA APG Tabs Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/) | official widget pattern | `[WAI-TABS]` | tabs roles, states, focus, keyboard interaction | **Distilled 2026-08-08** |
| [W3C WAI - Images Tutorial](https://www.w3.org/WAI/tutorials/images/) | official implementation guidance | `[WAI-ALT]` | context-dependent and decorative image alternatives | **Distilled 2026-08-08** |
| [W3C WAI - Understanding SC 3.1.5: Reading Level](https://www.w3.org/WAI/WCAG22/Understanding/reading-level.html) | official accessibility guidance | `[W3C-READING]` | audience-aware readability, purpose-specific sampling, clear-language boundary | **Distilled 2026-08-09** |
| [GOV.UK - Use clear language](https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/writing-guidelines/clear-language/) | official content-design guidance | `[GOVUK-CLEAR]` | contextual active voice and readable sentence construction | **Distilled 2026-08-09** |
| [Sadasivan et al. - *Can AI-Generated Text be Reliably Detected?*](https://arxiv.org/abs/2303.11156) | research paper | `[SADASIVAN23]` | paraphrase/spoofing robustness and theoretical detector limits | **Distilled 2026-08-09** |
| [Liang et al. - *GPT detectors are biased against non-native English writers*](https://pmc.ncbi.nlm.nih.gov/articles/PMC10382961/) | peer-reviewed research paper | `[LIANG23]` | non-native-writer false positives and perplexity-bias guard | **Distilled 2026-08-09** |
| [Li et al. - *MAGE: Machine-generated Text Detection in the Wild*](https://aclanthology.org/2024.acl-long.3/) | peer-reviewed ACL paper | `[MAGE24]` | domain/model shift and out-of-distribution detector limits | **Distilled 2026-08-09** |
| [Zanotto and Aroyehun - *Linguistic and Embedding-Based Profiling of Texts Generated by Humans and Large Language Models*](https://aclanthology.org/2025.emnlp-main.1163/) | peer-reviewed EMNLP paper | `[ZANOTTO25]` | syntax, semantics, and variability as population-level leads | **Distilled 2026-08-09** |
| [Maimon and Tsarfaty - *COHESENTIA*](https://aclanthology.org/2023.emnlp-main.324/) | peer-reviewed EMNLP paper | `[COHESENTIA23]` | human-perceived passage coherence, incremental review, and weak automated reliability | **Distilled 2026-08-10** |
| [Namuduri et al. - *QUDsim: Quantifying Discourse Similarities in LLM-Generated Text*](https://openreview.net/forum?id=zFz1BJu211) | COLM research paper | `[QUDSIM25]` | repeated discourse structure across texts; passage-shape hypothesis only | **Distilled 2026-08-10** |
| [languagejones - *How to Detect AI Slop*](https://www.youtube.com/watch?v=ORgKY9AlybA) | supplied creator video; auto-caption transcript | `[ORgKY9AlybA t]` | surface-tell counterexamples, conceptual-coherence and editing hypotheses (PRINCIPLES §33) | **Targeted and corroborated 2026-08-10** |
| [Hank Green - public statement about AI use](https://www.reddit.com/r/nerdfighters/comments/1vc37aw/hanks_comment_about_his_ai_use_posted_here_as_its/) | primary public statement | `[HANKGREEN26]` | research assistance, personal authorship, audience trust, process dilution, and overreliance boundary | **Verified 2026-08-10** |
| r/WritingWithAI current discourse: [repetition/specificity thread](https://www.reddit.com/r/WritingWithAI/comments/1uvqg0f/why_is_ai_so_bad_at_writing/), [formality false-positive thread](https://www.reddit.com/r/WritingWithAI/comments/1ukagwg/cant_believe_they_used_ai_smh/), [false-accusation thread](https://www.reddit.com/r/WritingWithAI/comments/1s47ghm/writers_how_are_you_dealing_with_being_accused_of/) | community hypothesis corpus | `[REDDIT-WRITING26]` | repeated cadence/contrast, specificity/subtext, long-form voice drift, and false-positive reports | **Deep sample 2026-08-10; not authority** |
| web.dev - [LCP](https://web.dev/articles/optimize-lcp), [CLS](https://web.dev/articles/optimize-cls), [INP](https://web.dev/articles/optimize-inp), [responsive images](https://web.dev/articles/serve-responsive-images), [third-party JS](https://web.dev/articles/optimizing-content-efficiency-loading-third-party-javascript) | current browser-performance guidance | `[WEBDEV-LCP]`, `[WEBDEV-CLS]`, `[WEBDEV-INP]`, `[WEBDEV-RESPIMG]`, `[WEBDEV-3P]` | measurable performance axis and current thresholds | **Validated 2026-08-08** |
| [MDN - `font-display`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/%40font-face/font-display) | current CSS reference | `[MDN-FONTDISPLAY]` | explicit webfont display behavior | **Validated 2026-08-08** |
| Edward Tufte - *Visual Display of Quantitative Information* | book (principles only) | `[Tufte]` | data-ink, chartjunk, small multiples | **Distilled** |
| [Jon Yablonski - *Laws of UX*](https://lawsofux.com/) | published laws + current lawsofux.com pages | `[LawsUX]` | reconciled in PRINCIPLES §34: Hick, Miller, Jakob, Von Restorff, Doherty, common region/uniform connectedness, peak-end admitted with guards; Fitts/proximity/aesthetic-usability already §15/§11/§19; remaining popular laws recorded as rejected | **Distilled 2026-09-02 → §34** |
| Sergei Chyrkov - YouTube pilot | 3 transcripts | `[video_id t]` | system-first generation, token residue, transfer verification (PRINCIPLES §23) | **Pilot distilled 2026-08-08** |
| DesignCourse - YouTube pilot | 3 transcripts | `[video_id t]` | directed iteration, state economy, alternative testing (PRINCIPLES §24) | **Pilot distilled 2026-08-08** |
| UI Collective - YouTube pilot | 4 transcripts | `[video_id t]` | design-system bindings, semantic context, QA and drift audit (PRINCIPLES §25) | **Pilot distilled 2026-08-08** |
| NNgroup - YouTube pilot | 4 transcripts | `[video_id t]` | finding discipline, CTA specificity, adaptive paths, implementation specs (PRINCIPLES §26) | **Distilled 2026-08-08** (4/4 scoped) |
| Deque Systems - YouTube pilot | 4 transcripts | `[video_id t]` | agentic accessibility, interactive semantics, keyboard and measurement verification (PRINCIPLES §27) | **Distilled 2026-08-08** (4/4 scoped) |
| Eleken - YouTube pilot | 4 transcripts | `[video_id t]` | SaaS flow, data depth, implementation feasibility (PRINCIPLES §28) | **Pilot distilled 2026-08-08** |
| Kevin Powell - YouTube pilot | 3 transcripts + current W3C reconciliation | `[video_id t]` | native semantics, focus, hidden state, composite widgets (PRINCIPLES §29) | **Distilled 2026-08-08** |
| Tim Gabe - YouTube pilot | 4 transcripts | `[video_id t]` | engagement-mechanic harm and agency checks (PRINCIPLES §30) | **Contained pilot distilled 2026-08-08** |
| Baymard Institute - YouTube pilot | 3 transcripts | `[video_id t]` | evidence mapping and e-commerce decision support (PRINCIPLES §31) | **Distilled 2026-08-08** |
| Y Combinator - targeted *Design Review* series | 3 episodes total; 2 in this pilot | `[video_id t]` | first-viewport, generation-state, provenance, latency and control (PRINCIPLES §32) | **Targeted series distilled 2026-08-08** |
| languagejones - targeted sentence-slop reconciliation | 1 supplied transcript plus paper, primary-statement, and community corroboration | `[ORgKY9AlybA t]` | sentence-tell limits and semantic review (PRINCIPLES §33) | **Targeted reconciliation 2026-08-10; no channel sweep** |
| Field runs | live audits | `[field YYYY-MM-DD]` | interaction walks and detector limits; copy/performance axes validated in §21-22 | **Ongoing** |

## Vetted YouTube intake queue

Research date: **2026-08-08**. Channel identity, recent catalog, representative-video metadata, English-caption availability, and activity were checked from YouTube via `yt-dlp`. Subscriber and view counts were used only as reach/context signals; they do not determine source quality. All priority starter videos below had English captions at verification time unless a row says otherwise.

The strongest counterargument to expanding the corpus is source pollution: many channels teach how to make AI output look fashionable, not how to determine whether an interface works. This queue therefore separates research-backed rules, implementation evidence, explicit AI-default critiques, and taste-led redesign hypotheses.

### Priority 1 - pilot results

Pilot 2-4 named videos before considering a channel-wide sweep.

| Source | Exact scope | Detector value | Containment / caveat | Status |
|---|---|---|---|---|
| [Sergei Chyrkov](https://www.youtube.com/channel/UCxPu6HTtD9crtYerqBhdSLQ) | `T96O8dTzi2Q`, `1MdwweKCNwg`, `1d8vM0TXcTo` | Explicit AI-slop critique, design systems, iteration discipline, Figma-to-code workflow | Tool-specific claims age quickly; extract durable predicates, not Claude/Figma feature advice | **Distilled §23 (3/3)** - 2026-08-08 |
| [DesignCourse](https://www.youtube.com/channel/UCVyRiMvfUNMA1UPlDPzG5Ow) | `YSYqFBq68Wk`, `q1lGlhRnzsM`, `0_PuRInJFrc` | Direct anti-slop tests, live refactors, visual decisions tied to frontend implementation | Strong visual opinion; do not promote aesthetic preferences into usability findings without corroboration | **Distilled §24 (3/3)** - 2026-08-08 |
| [UI Collective](https://www.youtube.com/channel/UCBB1ZWZyf0RaKuHgpTjpcug) | `4vItmdk8F_M`, `guRNce9XMp4`, `gIvxgXRGGpk`, `nbk0PMS0tos` | AI-design workflow, design-system grounding, model-output comparison, repeatable senior-review prompts | High tool/vendor churn and tutorial framing; separate demonstrated checks from promotional claims | **Distilled §25 (4/4)** - 2026-08-08 |
| [NNgroup](https://www.youtube.com/channel/UC2oCugzU6W8-h95W7eBTUEg) | `odk2fkPNVRA`, `WmmBLgtkjN4`, `mqNSTz5sX6E`, `UR8jF5xqjnk` | Research-backed heuristic evaluation, design specs, calls-to-action, user-research operations | Course previews can be thin; prefer videos with a complete method and reconcile with existing `[NN/g #n]` rules | **Distilled §26 (4/4)** - 2026-08-08 |
| [Deque Systems](https://www.youtube.com/channel/UCvNQ5aJllZ5Oi49jtMKeb0Q) | `Yps3BHLE0yY`, `LaS00N9pOt0`, `CZ0SG4pH-yM`, `_eDRLi0C6a4` | Automated plus manual accessibility testing, keyboard behavior, interactive-element testing, measurement | Vendor examples may favor axe tooling; extract standards and verification procedures, not product claims; 2018 version/legal advice excluded | **Distilled §27 (4/4)** - 2026-08-08 |

### Priority 2 - fill known gaps

| Source | Exact scope | Detector value | Containment / caveat | Status |
|---|---|---|---|---|
| [Eleken](https://www.youtube.com/channel/UCbtfLuJnWVoxU03hRXcNixQ) | `QtgCnSWZkt4`, `K8yLcutmp-M`, `rP-I4Oihqc8`, `JGmcG1vRmuw` | SaaS heuristics, confusing-UI teardown, data-heavy UI, onboarding and activation case studies | Agency case studies may omit failed engagements or confound design changes with business changes | **Pilot distilled §28 (4/4)** - 2026-08-08 |
| [Kevin Powell](https://www.youtube.com/channel/UCJZv4d5rbIKd4QHMPkcABCw) | `pJ0GPI7BMIs`, `YAqRQoN8ykI`, `fI9VM5zzpu8` | Semantic HTML, accessible controls, responsive CSS, implementation-feasible visual rules | Broad CSS channel; targeted intake only, not a full sweep | **Distilled §29 (3/3)** - 2026-08-08 |
| [Tim Gabe](https://www.youtube.com/channel/UC8WLg9gshrtZA1-swL5D9Kg) | `BxhsCu9hNpY`, `Aa89MC8jX2c`, `LXX_qOA5D8E`, `Du2lkZ_cux8` | Behavioral design, onboarding, paywalls, gamification, retention mechanics, dark-pattern boundaries | Engagement optimization is not user value; every extracted mechanic needs an explicit harm/dark-pattern check; uncited statistics excluded | **Contained pilot distilled §30 (4/4)** - 2026-08-08 |
| [Baymard Institute](https://www.youtube.com/channel/UCnecIzOujUV0uK7i4P_pveA) | `vv74GmBXxHE`, `fuAdtcqLC6I`, `ss0jhpbAidc` | Large-scale benchmark evidence, product-page and checkout UX, comparative evaluation | E-commerce scope is narrow; proprietary studies not independently reproduced; product-performance claims excluded | **Distilled §31 (3/3)** - 2026-08-08 |
| [Y Combinator - Design Review only](https://www.youtube.com/channel/UCcefcZRL2oaA_uBNeo5UOWg) | `RynySryqM_0`, `DBhSfROq3wU`, plus standing `P06RgnUKX_I`; future videos explicitly titled `Design Review` | Expert critique of startup sites and AI interfaces; product/visual judgment under business constraints | Never sweep the YC channel; most uploads are unrelated to interface design | **Targeted series distilled §32 (3 episodes)** - 2026-08-08 |

### Hypothesis-only / corroboration required

These sources can generate visual hypotheses or point to candidate rules. They cannot independently establish product, interaction, accessibility, or severity claims.

| Source | Use | Why contained | Status |
|---|---|---|---|
| [Juxtopposed](https://www.youtube.com/channel/UCa8W2_uf81Ew6gYuw0VPSeA) | Cross-product UI comparisons, visual systems, redesign alternatives | Redesigns lack the product's internal data and may optimize taste over task success | **Visual hypothesis only** - active 2026-07-26 |
| [vaexperience](https://www.youtube.com/channel/UCMEQZDhP_k_YkFnwoCgT7SQ) | Evidence-vs-backlash discussions, AI-product trust, design systems interviews | Interview quality varies; channel last uploaded 2025-05-07 | **Targeted archive** |
| [Silktide](https://www.youtube.com/channel/UCyJpyDDIfXYBTKm9WZc5frg) | `7iZz0x0PsxQ`, `USh20gJjnzI`, `5H1JGdqLrWo` for manual auditing, tables, WCAG basics | Vendor content and mixed vibe-coding material; corroborate with WCAG/Deque | **Targeted P3** - active 2026-05-21 |
| [The UXverse](https://www.youtube.com/channel/UC5jo22J_qAN8o8CK7cwnkig) | `ZVnNB6km_6A` and narrowly selected AI trust/accessibility videos | Small, AI-tool-heavy corpus; Nielsen-derived claims must cite NN/g directly after verification | **Experimental** |
| [Jesse Showalter](https://www.youtube.com/channel/UCvBGFeXbBrq3W9_0oNLJREQ) | `XZf5A0wcruE` and selected design-in-code workflow videos | Broad creator/career/tool coverage; visually useful but not a detector authority by itself | **Targeted visual/implementation** - active 2026-08-05 |

### Do not sweep

| Source | Ruling | Evidence |
|---|---|---|
| [UX Tools](https://www.youtube.com/channel/UCYtJBl-oN9R3kUOerUeHFzA) | Target individual archive videos only | Useful teardown (`xkH4fOw9tsI`), but no upload since 2023-10-04 |
| [ProductSins](https://www.youtube.com/channel/UCQRhVWHMg4RFDEMKYmt53Xw) | Target individual archive videos only | Relevant teardown format, but no upload since 2021-10-14 and limited external validation |
| [Luke Carter](https://www.youtube.com/channel/UChmzi7CLJkugK-PsolIXuEA) | Keep `uPIIJDmq5OU` as a single-video lead; reject full-channel intake | The remaining catalog is primarily AI-business/tool promotion rather than repeatable critique |
| [Runable](https://www.youtube.com/channel/UCWOK6uDw7ePf1JM8PL_yoqA) | Reject as detector source | First-party product marketing; its no-slop video cannot independently validate its own workflow |
| [Nic Conley](https://www.youtube.com/channel/UCj88BHCCZgiBYNv4QryNEdQ) | Reject full-channel intake | Business/tutorial framing dominates; one non-AI-looking-websites video is not a durable corpus |
| [Griffin Wooldridge](https://www.youtube.com/channel/UCdPfG6El0NYgLdSOc8LfP4Q) | Reject full-channel intake for now | AI-tool and website-builder guidance dominates; revisit only if critique depth grows |

## Source admission gates

A queued source contributes **zero** detector rules until all gates pass:

1. **Repeatability:** at least three relevant videos show a recurring method, not one viral opinion.
2. **Traceability:** captions are available and every distilled observation receives `[video_id timestamp]` provenance.
3. **Operationalizability:** the observation can become a measurable predicate, a user task, or an evidence procedure. Pure taste stays a hypothesis.
4. **Layer discipline:** visual advice cannot establish product, backend, interaction, accessibility, or performance claims.
5. **Corroboration:** severity-bearing rules need either a research/standards source, a second independent creator, or a verified field result.
6. **Conflict labeling:** agency, vendor, course, and tool-affiliate incentives are recorded beside the rule.
7. **Freshness:** tool-specific advice receives a verification date and expires or is rechecked; durable human-factors rules do not inherit tool churn.
8. **Counterexample test:** record where the alleged tell is legitimate. A detector with no exceptions is a style enforcer, not an audit tool.

## Reproduce the completed pilot intake

Run from the repository root. These commands reproduce the transcript-only pilot. Existing transcript files are immutable and will be skipped; frames can be pulled later for observations that survive distillation.

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=T96O8dTzi2Q https://www.youtube.com/watch?v=1MdwweKCNwg https://www.youtube.com/watch?v=1d8vM0TXcTo
```

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=YSYqFBq68Wk https://www.youtube.com/watch?v=q1lGlhRnzsM https://www.youtube.com/watch?v=0_PuRInJFrc
```

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=4vItmdk8F_M https://www.youtube.com/watch?v=guRNce9XMp4 https://www.youtube.com/watch?v=gIvxgXRGGpk https://www.youtube.com/watch?v=nbk0PMS0tos
```

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=odk2fkPNVRA https://www.youtube.com/watch?v=WmmBLgtkjN4 https://www.youtube.com/watch?v=mqNSTz5sX6E https://www.youtube.com/watch?v=UR8jF5xqjnk
```

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=Yps3BHLE0yY https://www.youtube.com/watch?v=LaS00N9pOt0 https://www.youtube.com/watch?v=CZ0SG4pH-yM https://www.youtube.com/watch?v=_eDRLi0C6a4
```

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=QtgCnSWZkt4 https://www.youtube.com/watch?v=K8yLcutmp-M https://www.youtube.com/watch?v=rP-I4Oihqc8 https://www.youtube.com/watch?v=JGmcG1vRmuw
```

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=pJ0GPI7BMIs https://www.youtube.com/watch?v=YAqRQoN8ykI https://www.youtube.com/watch?v=fI9VM5zzpu8
```

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=BxhsCu9hNpY https://www.youtube.com/watch?v=Aa89MC8jX2c https://www.youtube.com/watch?v=LXX_qOA5D8E https://www.youtube.com/watch?v=Du2lkZ_cux8
```

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=vv74GmBXxHE https://www.youtube.com/watch?v=fuAdtcqLC6I https://www.youtube.com/watch?v=ss0jhpbAidc
```

```bash
python3 scripts/intake.py --no-frames https://www.youtube.com/watch?v=RynySryqM_0 https://www.youtube.com/watch?v=DBhSfROq3wU
```

## Intake pipeline

`scripts/intake.py` pulls creator transcripts (yt-dlp captions - no browser, no media download when `--no-frames` is passed) into a local `transcripts/` folder for distillation. Transcripts are working material and are **not committed to this repo** - only the distilled, cited principles are. Frames (paired screenshots) likewise stay local.

## Rules for this registry

- A queued creator contributes nothing until distilled - never cite from memory of a channel.
- Distillation adds a new numbered PRINCIPLES section; it never rewrites another creator's section.
- Conflicts between sources are resolved explicitly in PRINCIPLES with the ruling recorded (see the skill's §G).
- A source's popularity is never evidence that its rule is correct.
- Video titles and catalog metadata justify intake priority only; detector rules require transcript evidence.
