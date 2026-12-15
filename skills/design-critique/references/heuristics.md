# Nielsen's 10 usability heuristics, applied to a static frame

Source: Jakob Nielsen, "10 Usability Heuristics for User Interface Design" (NN/g, 1994, updated 2020). Numbering follows the original. For each heuristic: what you can actually see in one frame, and what you can't.

| # | Heuristic | Look for on a static frame | Can't judge from one frame |
|---|---|---|---|
| H1 | Visibility of system status | Primary action that looks disabled (low-contrast or washed-out fill); no indication of progress in multi-step flows; no selected state in nav | Loading/latency feedback |
| H2 | Match between system and the real world | Internal codes or jargon in UI copy (`E_AUTH_401`, `null`, enum names); unfamiliar icons with no label | n/a |
| H3 | User control and freedom | No way back/out (close, back, cancel); bundled consents (one tap agrees to several things); forced options | Undo after the action |
| H4 | Consistency and standards | Same component styled two ways; button order differs from platform norm; inconsistent capitalisation | Cross-screen consistency unless given more frames |
| H5 | Error prevention | Destructive action styled as, or placed next to, the primary action; no confirmation affordance; free-text where a picker would prevent errors | Whether a confirm dialog exists |
| H6 | Recognition rather than recall | Placeholder-only labels (vanish on typing); requirements shown only after failure | n/a |
| H7 | Flexibility and efficiency of use | Missing obvious accelerators (e.g. "Use password manager", social sign-in where expected) | Low priority on single frames: report only if clearly missing |
| H8 | Aesthetic and minimalist design | Competing focal points; promotional content interrupting a task; three-plus primary-weight buttons | n/a |
| H9 | Help users recognize, diagnose, recover from errors | Error text without cause + fix in plain language; error not adjacent to its field | n/a |
| H10 | Help and documentation | Complex input with no inline help | n/a |

**Rule:** every heuristic finding names one node id and one heuristic. If two heuristics apply, cite the stronger and mention the other in the "why" line.
