```mermaid
flowchart TD
  subgraph Wave0["Wave 0: Open Frontier (Zero Incomplete Parents)"]
    N_flyingrobots_2fagent_2dcoach_231["flyingrobots/agent-coach#1: Ingest client transcripts and server logs into an idempotent ledger under taxonomy v1"]:::open
    N_flyingrobots_2fagent_2dcoach_232["flyingrobots/agent-coach#2: Investigate one recurring incident pattern and form an attribution hypothesis"]:::open
  end
  subgraph Wave1["Wave 1"]
    N_flyingrobots_2fagent_2dcoach_233["flyingrobots/agent-coach#3: Run one E1 experiment on a candidate skill revision against a pinned baseline"]:::blocked
  end
  subgraph Wave2["Wave 2"]
    N_flyingrobots_2fagent_2dcoach_234["flyingrobots/agent-coach#4: Run one E1 experiment on a candidate skill revision against a pinned baseline"]:::blocked
  end
  subgraph Wave3["Wave 3"]
    N_flyingrobots_2fagent_2dcoach_235["flyingrobots/agent-coach#5: Demonstrate that a coached skill improvement generalises without unacceptable regressions"]:::blocked
  end
  subgraph Wave4["Wave 4"]
    N_flyingrobots_2fagent_2dcoach_236["flyingrobots/agent-coach#6: Promote one accepted skill revision through the recorded bridge"]:::blocked
  end
  subgraph Wave5["Wave 5"]
    N_flyingrobots_2fagent_2dcoach_237["flyingrobots/agent-coach#7: Automate the pipeline steps that proved useful"]:::blocked
  end
  N_flyingrobots_2fagent_2dcoach_231 --> N_flyingrobots_2fagent_2dcoach_233
  N_flyingrobots_2fagent_2dcoach_233 --> N_flyingrobots_2fagent_2dcoach_234
  N_flyingrobots_2fagent_2dcoach_234 --> N_flyingrobots_2fagent_2dcoach_235
  N_flyingrobots_2fagent_2dcoach_235 --> N_flyingrobots_2fagent_2dcoach_236
  N_flyingrobots_2fagent_2dcoach_236 --> N_flyingrobots_2fagent_2dcoach_237
  click N_flyingrobots_2fagent_2dcoach_231 "https://github.com/flyingrobots/agent-coach/issues/1"
  click N_flyingrobots_2fagent_2dcoach_232 "https://github.com/flyingrobots/agent-coach/issues/2"
  click N_flyingrobots_2fagent_2dcoach_233 "https://github.com/flyingrobots/agent-coach/issues/3"
  click N_flyingrobots_2fagent_2dcoach_234 "https://github.com/flyingrobots/agent-coach/issues/4"
  click N_flyingrobots_2fagent_2dcoach_235 "https://github.com/flyingrobots/agent-coach/issues/5"
  click N_flyingrobots_2fagent_2dcoach_236 "https://github.com/flyingrobots/agent-coach/issues/6"
  click N_flyingrobots_2fagent_2dcoach_237 "https://github.com/flyingrobots/agent-coach/issues/7"
  classDef done fill:#f6f8fa,stroke:#8c959f,stroke-width:1px,stroke-dasharray:4 3,color:#57606a
  classDef blocked fill:#d0d7de,stroke:#6e7781,stroke-width:2px,color:#1f2328
  classDef open fill:#aceebb,stroke:#1a7f37,stroke-width:2px,color:#0f2e17
  classDef wip fill:#b6e3ff,stroke:#0969da,stroke-width:2px,color:#0a2540
  classDef active fill:#a2f2ef,stroke:#1b7c83,stroke-width:2px,color:#07383c
  classDef review fill:#e2d4ff,stroke:#8250df,stroke-width:2px,color:#2e1065
  classDef parked fill:#fff8c5,stroke:#9a6700,stroke-width:2px,color:#3b2300
```
**Legend:** light dashed = done, grey = blocked, green = open and unclaimed, blue = draft pull request, teal = active, purple = in review, yellow = parked.
