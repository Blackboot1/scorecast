# ⚽ ScoreCast — Exact-Score Football Predictions on GenLayer

**Live app:** https://blackboot1.github.io/scorecast/
**Contract (GenLayer Studio / studionet, chain 61999):** `0xc041E0D80e4754dd9e43778e50A4E36A14A5C854`
**Deploy tx:** `0x57f9e70987a63921961ee35049f623278d9f375f9aab59983e7ac6a7fe12f874` (ACCEPTED)

## What it does

ScoreCast is a prediction game where players forecast the **exact final score**
of football matches. After full time, the Intelligent Contract itself reads
the real result from BBC Sport, an LLM extracts the final score, and GenLayer
validators agree on it through the **equivalence principle** before points are
awarded. No trusted oracle, admin, or off-chain referee decides who was right.

## The problem it solves

Prediction games normally depend on a trusted operator to enter results and
compute standings — players must trust that results are entered honestly and
points are not manipulated. ScoreCast removes that trust: result extraction
and scoring happen inside the contract under validator consensus, and every
prediction, tier, and point is public on-chain state.

## Game rules (original design)

| Prediction quality | Points |
|---|---|
| Exact score | 10 |
| Correct winner + goal difference | 6 |
| Correct winner only | 3 |
| Wrong outcome | 0 |

- **Streak bonus:** from the 3rd consecutive scoring prediction, each further
  scoring prediction earns +2.
- **Seasons:** points also accumulate into monthly seasons derived from the
  match date, with a per-season leaderboard next to the all-time one.
- Player stats track total points, exact scores, scoring/resolved counts, and
  current/best streaks.
- **Fixture binding, predictions close at kickoff:** `predict()` reads the
  BBC Sport scores/fixtures page for the match date; validators must agree
  the fixture is listed, still scheduled, and its kickoff time (UTC). The
  prediction is rejected unless chain time is before kickoff, and it records
  the verified kickoff plus submission chain time — a finished or in-play
  match can never be "predicted" against a known result.

## How to use

1. Open the live app and connect an EVM wallet; it adds/switches to the
   GenLayer Studio network (chain 61999).
2. Pick a match date, home/away teams, and your exact-score prediction, then
   submit. Your prediction id is `YYYY-MM-DD:home vs away` (lowercase).
3. After the match finishes, enter the prediction id and click **Resolve**.
   The contract fetches the BBC Sport result, validators reach consensus on
   the score, and tiered points are awarded.
4. Watch the all-time leaderboard update.

On-chain proof on the current contract: predicting the already finished
Spain–Italy match (2024-06-20) is rejected with "predictions close at
kickoff: fixture is not scheduled", while a prediction for the upcoming
Chelsea–Aston Villa fixture (2026-12-21, kickoff 20:00 UTC) was accepted,
tx `0x0d9330ea11953cc72fdfa40ea9f2da4c88c97b3062a2fed88825cd41be1a7789`.

## Project layout

- `contracts/scorecast.py` — the Intelligent Contract (fresh implementation:
  tiered scoring, streaks, seasons, leaderboards).
- `tests/direct/test_scorecast.py` — direct-mode tests with web/LLM mocks
  (14 tests: tiers, streak bonus, seasons, validation, double-resolve,
  fixture binding / kickoff-close regressions).
- `frontend/` — Next.js app (static export) talking to the contract via
  `genlayer-js`; reads the leaderboard without a wallet, writes via MetaMask.

## Run it yourself

```shell
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pytest
pytest tests/direct/ -v          # direct-mode tests, no Studio needed
genvm-lint check contracts/scorecast.py
genlayer network set studionet
genlayer deploy --contract contracts/scorecast.py
cd frontend && npm install && npm run build   # static export in out/
```

## Contract methods

- `predict(game_date, home_team, away_team, home_goals, away_goals) -> str`
- `resolve(prediction_id)`
- `get_my_predictions(player_address)`, `get_player_stats(player_address)`
- `get_leaderboard()`, `get_season_leaderboard(season)`
