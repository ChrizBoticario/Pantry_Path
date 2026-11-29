# Research and pre-development decision

Access/review date: 2026-11-23 (Asia/Manila). Original source selected through internet research for the user's requested single trial. No private/user research data were collected. All software fixtures are synthetic.

| ID | Source and accessible extent | Finding used and limit |
|---|---|---|
| S1 original | [Mastorakis et al., 27 March 2024, FoodSaveShare](https://www.mdpi.com/2071-1050/16/7/2800), DOI 10.3390/su16072800, full publisher text, §§4.2, 4.4 | Documents a limitation representing partial consumption and partial waste of one product. Its survey covered 340 people; this does not establish effectiveness of our implementation. |
| S2 supporting | [Wong and Khalid, September 2026, GLANCE](https://www.gaexcellence.com/index.php/jistm/article/view/8335), DOI 10.35631/JISTM.1144014, publisher abstract | Exploratory interviews with 11 participants and prototype feedback from four support investigating inventory visibility. Small pilot; no transferable outcome claim. |
| S3 supporting | [Seta et al., June 2026, self-monitoring intervention](https://digital.detritusjournal.com/articles/effects-of-a-gamified-self-monitoring-app-on-household-food-waste-reduction/5732), DOI 10.31025/2611-4135/2026.19596, publisher abstract/method summary | 126 households and separate measurement periods support explicit self-monitoring. Published intervention results are not PantryPath results. |
| S4 supporting | [Castro et al., 5 July 2023, Less Is More](https://www.mdpi.com/2071-1050/15/13/10597), DOI 10.3390/su151310597, publisher text | Integrated acquisition/storage/consumption/disposal rationale. A concept rather than evidence that this app changes behavior. |

The original reference list was inspected first; related works and current publications informed the supplementary search. The three additional sources have distinct author groups and study designs; none is a duplicate/repost of S1. S2/S3 abstract-level findings only are used. S4 is conceptual, not counted as an implemented field trial.

## Problem validation and disconfirmation

P1 is a specific accounting limitation of S1: represent a lot partly consumed, partly discarded, with a balance left. It is a technical/practical extension opportunity for a reproducible research program, not a newly discovered universal market gap. P2 is the operational need for visible stock and auditable self-monitoring supported by S2–S4. Software can represent these events; changes in household behavior require a separate field study.

[Grocy's official food tutorial](https://github.com/grocy/grocy-docs/blob/master/tutorials/food.md) already supports consumption and spoiled quantities. [NoWaste](https://www.nowasteapp.com/home/) advertises inventory and waste tracking. This contradicts any claim that quantity-aware food tools do not exist. Original-source priority means addressing S1's specific limitation, not ignoring those alternatives. No competitor runtime was benchmarked here; capability comparisons are documentation-only.

## Solution comparison before implementation

Weights fixed before scoring: problem effectiveness 40%, feasible/reliable delivery 20%, user fit 15%, maintainability 15%, research reproducibility 10%. Scores 1–5 are engineering judgments, not measurements or claims of superiority.

| Alternative | Effectiveness | Feasibility | Fit | Maintainability | Reproducibility | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| Reuse Grocy as delivered | 5 | 3 | 3 | 4 | 3 | 3.95 |
| Extend FoodSaveShare | 5 | 1 | 3 | 2 | 2 | 3.15 |
| Build bounded local reference | 5 | 5 | 3 | 4 | 5 | 4.55 |
| Hybrid Grocy + separate study logger | 5 | 2 | 3 | 2 | 4 | 3.55 |

Grocy is the strongest ready alternative and preferable for broad household management. Here new code enables zero-package Python execution, a small inspectable schema, isolated exact-oracle tests and no service credentials. Extending S1 is infeasible without its source/runtime/retailer integration. Hybrid delivery adds integration burden. No external application code was reused. Tradeoff: manual entry and a smaller feature set than mature products.

Hard gates: P1 directly testable; supporting evidence read; synthetic fixtures sufficient for software correctness; no external dataset/API or copied source license needed; Python 3.11.5 available; local browser validation available; measurable stock conservation and recovery criteria defined. All pass for a local research demonstrator. Real-world waste reduction remains outside the demonstrated outcome.

## Market and user gate — final evaluation before implementation

- Target: individual households and student/research demonstrations on one trusted computer.
- Demand/significance: related studies motivate the workflow; local demand, willingness to pay and retention are unknown.
- Competition/non-software: Grocy, NoWaste and a spreadsheet already address parts of the workflow.
- Value: inspectable partial-quantity ledger with local persistence, explicit units and portable backup.
- Differentiation: constrained reproducible implementation, not proven feature or commercial superiority.
- Adoption: no account/service keys; manual entry is a substantial friction and data completeness limit.
- Sustainability: standard-library runtime and simple local storage; no vendor service dependency; operator owns backups.
- Classification: research-oriented with possible social use; commercial marketability unvalidated.
- Decision: **PROCEED** with the bounded specification in DESIGN.md. The current user instruction explicitly authorizes the local implementation. The historical Agent Management & Reliability Protocol is unavailable and was not claimed as inspected.
