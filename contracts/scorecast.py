# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

import json
from dataclasses import dataclass
from genlayer import *


@allow_storage
@dataclass
class Prediction:
    id: str
    season: str
    game_date: str
    home_team: str
    away_team: str
    predicted_home_goals: u256
    predicted_away_goals: u256
    resolved: bool
    actual_home_goals: u256
    actual_away_goals: u256
    tier: str
    points_earned: u256


@allow_storage
@dataclass
class PlayerStats:
    total_points: u256
    exact_scores: u256
    scoring_predictions: u256
    resolved_predictions: u256
    current_streak: u256
    best_streak: u256


class ScoreCast(gl.Contract):
    """Exact-score football prediction game settled by GenLayer consensus.

    Players predict the exact final score of a match. After the match, anyone
    can resolve their own prediction: the contract reads the BBC Sport scores
    page for that date, an LLM extracts the final score, and validators agree
    on it through the equivalence principle. Points are tiered:

      exact score                      -> 10 points
      correct winner + goal difference ->  6 points
      correct winner only              ->  3 points
      wrong outcome                    ->  0 points

    A scoring streak of 3 or more consecutive resolved predictions earns a
    +2 bonus on each further scoring prediction. Points accumulate into
    monthly seasons (derived from the match date) and an all-time leaderboard.
    """

    predictions: TreeMap[Address, TreeMap[str, Prediction]]
    stats: TreeMap[Address, PlayerStats]
    season_points: TreeMap[str, TreeMap[Address, u256]]

    def __init__(self):
        pass

    # ---------- internal helpers ----------

    def _season_of(self, game_date: str) -> str:
        return game_date[:7]

    def _outcome(self, home_goals: int, away_goals: int) -> int:
        if home_goals > away_goals:
            return 1
        if home_goals < away_goals:
            return -1
        return 0

    def _tier_points(
        self, pred_home: int, pred_away: int, real_home: int, real_away: int
    ) -> tuple:
        if pred_home == real_home and pred_away == real_away:
            return ("exact", 10)
        if self._outcome(pred_home, pred_away) != self._outcome(real_home, real_away):
            return ("miss", 0)
        if (pred_home - pred_away) == (real_home - real_away):
            return ("goal_difference", 6)
        return ("winner", 3)

    def _fetch_final_score(self, game_date: str, home_team: str, away_team: str) -> dict:
        url = "https://www.bbc.com/sport/football/scores-fixtures/" + game_date

        def extract() -> str:
            page = gl.nondet.web.render(url, mode="text")
            prompt = f"""You are extracting a football result from a BBC Sport scores page.

Match: {home_team} (home) vs {away_team} (away), played on {game_date}.

Page content:
{page}

Reply with ONLY a JSON object, no other words:
{{"finished": true or false, "home_goals": int, "away_goals": int}}
Use finished=false and goals of -1 if the match has not finished or is not listed."""
            result = gl.nondet.exec_prompt(prompt, response_format="json")
            return json.dumps(result, sort_keys=True)

        return json.loads(gl.eq_principle.strict_eq(extract))

    # ---------- write methods ----------

    @gl.public.write
    def predict(
        self,
        game_date: str,
        home_team: str,
        away_team: str,
        home_goals: int,
        away_goals: int,
    ) -> str:
        if len(game_date) != 10 or game_date[4] != "-" or game_date[7] != "-":
            raise gl.vm.UserError("game_date must be YYYY-MM-DD")
        home = home_team.strip()
        away = away_team.strip()
        if not home or not away:
            raise gl.vm.UserError("team names must not be empty")
        if home.lower() == away.lower():
            raise gl.vm.UserError("home and away teams must differ")
        if home_goals < 0 or home_goals > 20 or away_goals < 0 or away_goals > 20:
            raise gl.vm.UserError("predicted goals must be between 0 and 20")

        sender = gl.message.sender_address
        prediction_id = f"{game_date}:{home.lower()} vs {away.lower()}"
        mine = self.predictions.get_or_insert_default(sender)
        if prediction_id in mine:
            raise gl.vm.UserError("prediction already exists for this match")

        mine[prediction_id] = Prediction(
            id=prediction_id,
            season=self._season_of(game_date),
            game_date=game_date,
            home_team=home,
            away_team=away,
            predicted_home_goals=u256(home_goals),
            predicted_away_goals=u256(away_goals),
            resolved=False,
            actual_home_goals=u256(0),
            actual_away_goals=u256(0),
            tier="pending",
            points_earned=u256(0),
        )
        return prediction_id

    @gl.public.write
    def resolve(self, prediction_id: str) -> None:
        sender = gl.message.sender_address
        if sender not in self.predictions or prediction_id not in self.predictions[sender]:
            raise gl.vm.UserError("prediction not found")
        prediction = self.predictions[sender][prediction_id]
        if prediction.resolved:
            raise gl.vm.UserError("prediction already resolved")

        result = self._fetch_final_score(
            prediction.game_date, prediction.home_team, prediction.away_team
        )
        if not result.get("finished"):
            raise gl.vm.UserError("match not finished yet")

        real_home = int(result["home_goals"])
        real_away = int(result["away_goals"])
        tier, points = self._tier_points(
            int(prediction.predicted_home_goals),
            int(prediction.predicted_away_goals),
            real_home,
            real_away,
        )

        player = self.stats.get_or_insert_default(sender)
        if points > 0:
            player.current_streak += u256(1)
            if player.current_streak > player.best_streak:
                player.best_streak = player.current_streak
            if player.current_streak >= u256(3):
                points += 2
            player.scoring_predictions += u256(1)
            if tier == "exact":
                player.exact_scores += u256(1)
        else:
            player.current_streak = u256(0)
        player.resolved_predictions += u256(1)
        player.total_points += u256(points)

        season_board = self.season_points.get_or_insert_default(prediction.season)
        season_board[sender] = season_board.get(sender, u256(0)) + u256(points)

        prediction.resolved = True
        prediction.actual_home_goals = u256(real_home)
        prediction.actual_away_goals = u256(real_away)
        prediction.tier = tier
        prediction.points_earned = u256(points)

    # ---------- view methods ----------

    @gl.public.view
    def get_my_predictions(self, player_address: str) -> dict:
        player = Address(player_address)
        if player not in self.predictions:
            return {}
        return {pid: p for pid, p in self.predictions[player].items()}

    @gl.public.view
    def get_player_stats(self, player_address: str) -> dict:
        player = Address(player_address)
        if player not in self.stats:
            return {
                "total_points": 0,
                "exact_scores": 0,
                "scoring_predictions": 0,
                "resolved_predictions": 0,
                "current_streak": 0,
                "best_streak": 0,
            }
        s = self.stats[player]
        return {
            "total_points": int(s.total_points),
            "exact_scores": int(s.exact_scores),
            "scoring_predictions": int(s.scoring_predictions),
            "resolved_predictions": int(s.resolved_predictions),
            "current_streak": int(s.current_streak),
            "best_streak": int(s.best_streak),
        }

    @gl.public.view
    def get_leaderboard(self) -> list:
        board = [
            {
                "player": addr.as_hex,
                "points": int(s.total_points),
                "exact_scores": int(s.exact_scores),
                "best_streak": int(s.best_streak),
            }
            for addr, s in self.stats.items()
        ]
        board.sort(key=lambda row: (-row["points"], -row["exact_scores"]))
        return board

    @gl.public.view
    def get_season_leaderboard(self, season: str) -> list:
        if season not in self.season_points:
            return []
        board = [
            {"player": addr.as_hex, "points": int(points)}
            for addr, points in self.season_points[season].items()
        ]
        board.sort(key=lambda row: -row["points"])
        return board
