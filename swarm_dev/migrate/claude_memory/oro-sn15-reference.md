---
name: oro-sn15-reference
description: "ORO subnet 15 (shopping-agent competition) - where to look; user asked for an analysis on 2026-12-11, no decision to mine yet"
metadata:
  node_type: memory
  type: reference
  originSessionId: f3a5812f-c87c-40ac-b015-4cfec82debe1
  modified: 2026-12-11T01:59:46.689Z
---

User asked on 2026-12-11 for an analysis of ORO (Bittensor SN15, repo github.com/ORO-AI/oro). They have not decided to mine yet.

- Docs: oroagents.com/docs/... (docs.oroagents.com redirects there). The leaderboard page is rendered by JavaScript, so fetch the public API instead.
- Public API, no auth: https://api.oroagents.com/v1/public/top (policy: challenge margin and half-life), /top/history (all past leaders), /races/history?limit=20&offset=N, /races/current, /races/{id}, /inference/models?provider=openrouter (allowed models), /openapi.json.
- Code comments in the repo about the burn split (75/25) are out of date. The live policy comes from /top.
