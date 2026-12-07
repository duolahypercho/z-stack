# Ambition Playbooks & Push Prompts

Reference material for `/z-stack:ambitious`, grounded in *"Your Ambition is your Agent's Bottleneck"* (Addy Osmani) and *"How to be more ambitious"* (Felix Rieseberg).

---

## 1. The Multiplier Ladder (2x → 5x → 10x → 100x)

Every zero breaks the previous workflow and exposes the real next bottleneck. Most teams sit at 2x while believing they are at 10x—so they never build the verification layer 10x requires.

| Multiplier | What you do | Factory metaphor | What breaks first | Required infrastructure |
|---|---|---|---|---|
| **2x** (Speed) | Same plan, same 3 features, done in 30 days instead of 90 | Electric motor bolted to steam line-shafts | Typing / boilerplate speed | Basic agent coding |
| **5x** | Clear whole classes of backlog work in parallel | Dedicated motor per machine | Code review & vague specs | Crisp specs + automated test suites |
| **10x** | Redesign the plan: whole subsystem, 10 live prototypes instead of 1 meeting, 10s → 1s architecture | Single-story floor laid out around workflow | **Verification** (slop scales 1000x cheaper too) | Automated checks, benchmarks, visual diffs, sandboxes |
| **100x** (Range) | Ask a different question: new product, internal tool turned product, prototype the rival that kills you | New business model | **Deciding & killing** (inventory piles up; code is cheap, promises aren't) | Upfront metrics, kill dates, fast judgment |

**Rule of thumb:** Start with the hardest rung you can verify. You can skip rungs, never checks.

---

## 2. Backlog Matrix: Risk × Verifiability

Before picking "which 3 tickets next sprint?", ask: *"What would it take to clear the top 50 agreed-upon backlog items this month?"*

|  | **High Verifiability** (clear pass/fail check) | **Low Verifiability** (taste, strategy, ambiguity) |
|---|---|---|
| **Low Risk** | **Automate nightly.** Let agents + checks clear 45 routine items without sprint ceremonies. | **Prototype cheaply** with `/z-stack:ui-demo` or dogfooding; decide by reacting to live code, not docs. |
| **High Risk** | **Build sandbox checks first** (e.g. real IdP sandbox, staging replay, invariant harness), then let agents execute under guardrails. | **Human judgment zone.** Spend the freed capacity here—not on the 45 routine tickets. |

---

## 3. The 5-Stage Experiment Funnel (When Build Time < Meeting Time)

You don't need Booking.com traffic to test 10–20 ideas. Filter cheap-to-expensive:

1. **Build 5–10 real prototypes** (real working interactions in a sandbox, not static wireframes; use `/z-stack:ui-demo` for UI).
2. **Dogfood all of them for a day** — expect to kill ~50% immediately for flaws invisible in wireframes.
3. **5-user tests** on the survivors (Jakob Nielsen: 5 users expose most usability flaws cheaply).
4. **Small cohort / fake-door test** on the final 2–3 with tracked early metrics.
5. **A/B test the final 1** against current production with the traffic you have.

The prototype is the spec. The learning log becomes the PRD.

---

## 4. Extreme Compression Questions

### Delivery ÷30 ("Why not tomorrow?")
- 3 months → **3 days**
- 3 weeks → **tomorrow**
- 1 week → **6 hours**
- 1 day → **48 minutes**

Ask: *"Don't commit to this date—just list everything that would have to be true to hit it."* Sort every item into:
1. **Real constraint** (security review, external partner, legal, hardware) → trigger today.
2. **Assumed constraint** (2-round design doc written when prototyping took 3 weeks) → drop it.
3. **Missing verification** (automated tests against real sandbox) → build it first.

### Speed / Latency ÷10 ("10s → 1s")
- 10s user task / build / query → **1.0s**
- 1s response → **100ms**
- 10 manual steps → **1 step**

Ask: *"Optimizing the current path gets 10s → 7s. What completely different design hits 1.0s?"*
Common architectural levers:
- Precompute / incremental index / persistent cache instead of cold recomputation
- Stream partial results immediately instead of waiting for full batch
- Eliminate round-trips (local-first, batch RPCs, compiled native hot path)
- Parallelize independent stages (DAG fan-out instead of serial pipeline)
- Collapse multi-screen ceremony into a single keyboard-first or one-click action

---

## 5. The 3 Bottleneck Signals (Earning Each Zero)

| Bottleneck | Failure mode | Signal to track | Healthy action |
|---|---|---|---|
| **Verifying** | Scaled-up slop | **Revert rate** (slop meter) | Climbing? Drop a rung and harden checks before adding a zero. |
| **Deciding** | Unshipped "inventory" warehouse | **Time from evidence to decision** | Keep evidence crisp (`/z-stack:evidence`, `/z-stack:ui-demo`) and timebox picks. |
| **Killing** | Feature bloat & maintenance drag | **% of missed-threshold experiments killed on time** | Default-kill on kill date; celebrate early kills. |

---

## 6. Push Prompts (Use When a Plan Feels Too Small)

- **Move the machines:** *"This plan was written when building was expensive. If we deleted every step that only exists because code used to be slow, what would we build instead?"*
- **100x scope:** *"We're scoping one tiny piece (`<X>`). What is the 10x complete subsystem and the 100x product-level outcome that makes this whole category of manual work disappear—and what automated check proves it works?"*
- **10s → 1s:** *"This currently takes `<10s>`. Ignore incremental tuning. Design the architecture that hits `<1s>`, measure baseline over 7 runs, write the benchmark assertion, and build it."*
- **Cancel the meeting:** *"Stop debating `<A vs B vs C>`. Build all three as real clickable prototypes in one sandbox so we can kill two today."*
- **Build your rival:** *"If a 2-person AI-native startup launched tomorrow to put `<this product/workflow>` out of business, what working prototype would they ship this week? Build that prototype behind a flag and run it head-to-head."*
- **Challenge the model's own caution:** *"Assume you are a superintelligence with a strict verification harness. Don't shrink the scope to feel safe—name the exact check that defines done and take a full swing. If it genuinely fails the check, record the wall in `IMPOSSIBLE.md`."*
