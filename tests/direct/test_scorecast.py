"""Direct-mode tests for ScoreCast — web + LLM mocked."""

import json

from tests.direct.conftest import to_hex


def _mock_result(vm, home_goals, away_goals, finished=True):
    vm.mock_web(
        r".*bbc\.com/sport/football/scores-fixtures.*",
        {"status": 200, "body": f"Full time: {home_goals}-{away_goals}"},
    )
    vm.mock_llm(
        r".*extracting a football result.*",
        json.dumps(
            {"finished": finished, "home_goals": home_goals, "away_goals": away_goals}
        ),
    )


def _deploy(vm, deploy, sender):
    contract = deploy("contracts/scorecast.py")
    vm.sender = sender
    return contract


def test_exact_score_earns_ten(direct_vm, direct_deploy, direct_alice):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    pid = contract.predict("2024-06-20", "Spain", "Italy", 1, 0)
    _mock_result(direct_vm, 1, 0)
    contract.resolve(pid)

    stats = contract.get_player_stats(to_hex(direct_alice))
    assert stats["total_points"] == 10
    assert stats["exact_scores"] == 1
    assert stats["current_streak"] == 1
    pred = contract.get_my_predictions(to_hex(direct_alice))[pid]
    assert pred.tier == "exact"
    assert int(pred.points_earned) == 10


def test_goal_difference_tier(direct_vm, direct_deploy, direct_alice):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    pid = contract.predict("2024-06-20", "Spain", "Italy", 2, 1)
    _mock_result(direct_vm, 1, 0)
    contract.resolve(pid)
    assert contract.get_player_stats(to_hex(direct_alice))["total_points"] == 6


def test_winner_only_tier(direct_vm, direct_deploy, direct_alice):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    pid = contract.predict("2024-06-20", "Spain", "Italy", 3, 0)
    _mock_result(direct_vm, 1, 0)
    contract.resolve(pid)
    assert contract.get_player_stats(to_hex(direct_alice))["total_points"] == 3


def test_wrong_outcome_zero_and_streak_reset(direct_vm, direct_deploy, direct_alice):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    pid = contract.predict("2024-06-20", "Spain", "Italy", 0, 2)
    _mock_result(direct_vm, 1, 0)
    contract.resolve(pid)
    stats = contract.get_player_stats(to_hex(direct_alice))
    assert stats["total_points"] == 0
    assert stats["current_streak"] == 0
    assert stats["resolved_predictions"] == 1


def test_streak_bonus_from_third_scoring(direct_vm, direct_deploy, direct_alice):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    matches = [
        ("2024-06-20", "Spain", "Italy"),
        ("2024-06-21", "France", "Netherlands"),
        ("2024-06-22", "Germany", "Denmark"),
    ]
    for date, home, away in matches:
        pid = contract.predict(date, home, away, 1, 0)
        _mock_result(direct_vm, 1, 0)
        contract.resolve(pid)
        direct_vm.clear_mocks()
    stats = contract.get_player_stats(to_hex(direct_alice))
    # 10 + 10 + (10 + 2 streak bonus)
    assert stats["total_points"] == 32
    assert stats["best_streak"] == 3


def test_season_and_all_time_leaderboards(direct_vm, direct_deploy, direct_alice, direct_bob):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    pid = contract.predict("2024-06-20", "Spain", "Italy", 1, 0)
    _mock_result(direct_vm, 1, 0)
    contract.resolve(pid)

    direct_vm.sender = direct_bob
    pid_bob = contract.predict("2024-06-20", "Spain", "Italy", 2, 0)
    contract.resolve(pid_bob)

    board = contract.get_leaderboard()
    assert board[0]["player"] == to_hex(direct_alice)
    assert board[0]["points"] == 10
    assert board[1]["points"] == 3

    season = contract.get_season_leaderboard("2024-06")
    assert season[0]["points"] == 10
    assert contract.get_season_leaderboard("2024-07") == []


def test_duplicate_prediction_rejected(direct_vm, direct_deploy, direct_alice):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    contract.predict("2024-06-20", "Spain", "Italy", 1, 0)
    with direct_vm.expect_revert("prediction already exists"):
        contract.predict("2024-06-20", "Spain", "Italy", 2, 0)


def test_invalid_inputs_rejected(direct_vm, direct_deploy, direct_alice):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    with direct_vm.expect_revert("YYYY-MM-DD"):
        contract.predict("20/06/2024", "Spain", "Italy", 1, 0)
    with direct_vm.expect_revert("must differ"):
        contract.predict("2024-06-20", "Spain", "spain", 1, 0)
    with direct_vm.expect_revert("between 0 and 20"):
        contract.predict("2024-06-20", "Spain", "Italy", 21, 0)


def test_unfinished_match_cannot_resolve(direct_vm, direct_deploy, direct_alice):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    pid = contract.predict("2024-06-20", "Spain", "Italy", 1, 0)
    _mock_result(direct_vm, -1, -1, finished=False)
    with direct_vm.expect_revert("match not finished"):
        contract.resolve(pid)


def test_double_resolve_rejected(direct_vm, direct_deploy, direct_alice):
    contract = _deploy(direct_vm, direct_deploy, direct_alice)
    pid = contract.predict("2024-06-20", "Spain", "Italy", 1, 0)
    _mock_result(direct_vm, 1, 0)
    contract.resolve(pid)
    with direct_vm.expect_revert("already resolved"):
        contract.resolve(pid)
