# Claims ledger: Kinward Freight lane pilot (MODEL)

Every claim in the pilot note points to one row. Source classes: VPF verified public fact, PA practitioner anecdote, SBI source-based inference, HYP falsifiable hypothesis, NDC normative design choice, AI-QA synthetic quality assurance, UNR unresolved. Strength runs from S0 (no positive claim) to S4 (blocked).

| ID | Claim | Source class | Strength | Evidence | Allowed wording | Prohibited wording |
|---|---|---|---|---|---|---|
| PL-001 | The pilot covers one ocean import lane, Hamburg to Houston, for 120 days. | `NDC` | `S1` | Pilot charter v1.0, section 2 (MODEL) | “The pilot covers one lane for 120 days.” | “company-wide rollout”; “all lanes” |
| PL-002 | One home per order reduces the status questions the desk answers. | `HYP` | `S1` | Pilot charter v1.0, hypothesis H1 (MODEL) | “The pilot tests whether one home per order changes…” | “proven to reduce”; “reduces status questions by” |
| PL-003 | In one synthetic replay of 40 model orders, every order kept one reference from quote to delivery. | `AI-QA` | `S2` case-specific | Replay log RL-2026-11-30 (MODEL) | “In one synthetic replay, every model order kept its reference.” | “validated in production”; “works for every order” |
| PL-004 | The carrier schedule lists two weekly sailings from Hamburg to Houston. | `VPF` | `S1` | https://carrier.example/schedules/ham-hou, accessed 2026-11-28 (MODEL) | “The carrier schedule lists two weekly sailings.” | “daily sailings” |
| PL-005 | One desk lead reports that status questions peak on Monday mornings. | `PA` | `S1` anecdotal | Interview note, Houston desk lead, 2026-11-12 (MODEL) | “A desk lead reports that…” | “every desk”; “always peak” |
| PL-006 | No measurement yet shows an effect of the pilot on customer satisfaction. | `UNR` | `S2` | Pilot status report, open point O-4 (MODEL) | “No effect on customer satisfaction has been measured.” | “improves customer satisfaction”; “happier customers” |
| PL-007 | Because the three releases arrive separately after discharge, the dray pickup waits for the last of them. | `SBI` | `S2` | Release log RL-HOU, October 2026 (MODEL); https://port.example/release-process | “The pickup waits for the last release.” | “releases always arrive late” |
| PL-008 | The pilot cut the time to answer a status question in half. | `HYP` | `S1` | — | “The pilot tests whether…” | “cut in half” |
