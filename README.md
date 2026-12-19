# ⚽ ScoreCast — Exact-Score Football Predictions on GenLayer

**Live app:** https://blackboot1.github.io/scorecast/
**Contract (GenLayer Studio / studionet, chain 61999):** `0x3BCaaBB17362fFBAf45CAfd20a0C3de6156EEFc7`
**Deploy tx:** `0x14916d5060ab34b8b2ac7aaf0a903ca3e6f7487b8371d6f932cbd3b42357da7b` (ACCEPTED)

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

## How to use

1. Open the live app and connect an EVM wallet; it adds/switches to the
   GenLayer Studio network (chain 61999).
2. Pick a match date, home/away teams, and your exact-score prediction, then
   submit. Your prediction id is `YYYY-MM-DD:home vs away` (lowercase).
3. After the match finishes, enter the prediction id and click **Resolve**.
   The contract fetches the BBC Sport result, validators reach consensus on
   the score, and tiered points are awarded.
4. Watch the all-time leaderboard update.

A real on-chain proof already exists: prediction `2024-06-20:spain vs italy`
(1–0) was resolved against the live BBC page and scored **10 points (exact)**.

## Project layout

- `contracts/scorecast.py` — the Intelligent Contract (fresh implementation:
  tiered scoring, streaks, seasons, leaderboards).
- `tests/direct/test_scorecast.py` — direct-mode tests with web/LLM mocks
  (10 tests: tiers, streak bonus, seasons, validation, double-resolve).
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
