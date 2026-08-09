# appointment_race_solutions

Healthcare appointment booking system — designing a solution for appointment race conditions (e.g. double-booking).

## Conversation logging ("agent" toggle)

This project uses a human-readable decision log, separate from Claude's internal memory system. It exists purely so the conversation and decisions can be shared with other people (teammates, stakeholders).

- **Turn on**: say "turn on agent" (or "turn on agent for this project") → Claude starts appending entries to the log for the rest of the session.
- **Turn off**: say "turn off agent" → Claude stops appending.
- **Status**: currently **ON**, mode **full transcript** (enabled 2026-08-09, switched to full-transcript mode 2026-08-09).
- **Log file**: `logs/decision-log.md`
- **Modes**:
  - *Decision log* (default when first turned on): timestamp, question/topic, options presented, choice made, reasoning.
  - *Full transcript* (current mode): every user message and every Claude response logged verbatim, in order, from the point it was requested onward.
- Logging happens inline as part of the normal conversation turns — it is not a passive background process; it only updates when Claude is actively responding in this project.
