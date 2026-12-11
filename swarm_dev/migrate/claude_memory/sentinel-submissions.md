---
name: sentinel-submissions
description: "On-chain Sentinel submissions made for the user - v100 from hotkey tr-va (uid 46, model 1529) on 2026-12-04; wallet location; hotkey now used up; LOCAL live zip = v233 since 2026-12-09 01:05 UTC"
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-07T08:43:35.458Z
---

**2026-12-04 12:36 UTC: v100 submitted at the user's explicit request** (after being told it would rank ~#108 and earn
nothing vs champion 0.9728): `swarm model submit --artifact Submission/submission.zip --family-id cf_solar_patrol
--wallet.name tr-va --wallet.hotkey tr-va` (log c40/submit_v100_uid46.log). Commitment on uid 46 =
sha 4f01f53a7d057bff... (v100); backend row model_id 1529, status PENDING_BENCHMARK.

- Wallet `tr-va` (coldkey 5G1WvHV2..., hotkey 5DwDxShj... = uid 46) lives in /root/.bittensor/wallets/tr-va (downloaded
  from the user's Google Drive folder; coldkey encrypted). btcli 9.23.2 installed as a uv tool, /usr/local/bin/btcli.
- Hotkey tr-va is now USED UP (one submission per hotkey, ever). Any later submission needs a new registered hotkey
  (burn was τ0.5 on 12-04).
- The submit process prints only the verify block; commit/upload success shows as the on-chain commitment
  (subtensor.get_commitment(netuid=124, uid=46)) and the leaderboard row (swarm124.com/api/leaderboard?family_id=cf_solar_patrol).

- btcli is a separate uv tool; never install it into miner_env (the sims use it). If a commit landed but the upload did
  not, rerun the same command with `--upload-only` within 6 h.

**Official result of v100 (model 1529, evaluated 2026-12-04 21:39 UTC): 0.5784** (114 missed, 45 FA, rank 111/151).

**2026-12-07 08:43 UTC: the LOCAL live zip /root/swarm/Submission/submission.zip is now v215** (sha 84a09ca475db...,
44,437,926 bytes, `swarm model verify` compliant + runtime smoke ok; 10 of 10 package flights identical to the test
flights). The user asked for the replacement ("after testing, it's result is good than v100, replace it"). Nothing was
sent on-chain: the chain still holds v100. Backups: /root/submission_review/submission_v100.zip (sha 4f01f53a...),
/root/submission_review/submission_v215.zip. Submitting v215 needs a new registered hotkey and the user's explicit request.

**2026-12-07 18:02 UTC: LOCAL live zip replaced again, v215 -> v223** (sha 72137f4dc2b782ee..., 44,441,743 bytes, from
/root/submission_review/submission_v223.zip) after v223 passed its pre-registered two-stage ship rule (see
[[sentinel-night-candidate-1207]]). v215 backup stays at /root/submission_review/submission_v215.zip (sha 84a09ca4...).
Still nothing on-chain beyond v100.

**2026-12-07 ~19:25 UTC: LOCAL live zip replaced again, v223 -> v228** (v223 + coverage mop-up after the loop; sha
cc910a07646a5a0e..., 44,443,643 bytes, /root/submission_review/submission_v228.zip, swarm model verify compliant + smoke ok,
6 day flights and 4 unpacked-zip flights identical to the reference flights). Passed its pre-registered check
c40/confirm228.json (c40/k228_readout.txt). v223 backup: /root/submission_review/submission_v223.zip (sha 72137f4d...).

**2026-12-09 01:05 UTC: LOCAL live zip replaced v228 -> v233** (crew watch: aim + hold + stand 50 m from the crew; sha
180768d9e7dd..., 44,445,279 bytes, /root/submission_review/submission_v233.zip; verify compliant + smoke ok; zip identity
10/10 flights identical incl. 6 day seeds = v228 day). Passed c40/confirm1208.json: 800 fresh theft nights -13.2 +- 4.6 per
2000 (z -2.88), 0 FA on 100 empties, timing ok. v228 backup /root/submission_review/submission_v228.zip (sha cc910a07...).
Still nothing on-chain beyond v100.

Related: [[sentinel-silent-patrol-1204]], [[sentinel-standoff-plan]], [[sentinel-night-rebuild-1206]], [[sentinel-scope-night-only]]
