"""Controleer profielmenu's en registratie van gespeelde rondes."""

import io
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import main
import profiles


class ProfileMenuTests(unittest.TestCase):
    """Menu's gebruiken steeds het profiel van de actieve speler."""

    def setUp(self):
        profile_directory = TemporaryDirectory()
        self.addCleanup(profile_directory.cleanup)
        profiles_path = Path(profile_directory.name) / "players.json"
        path_patch = patch.object(profiles, "PROFILES_FILE", profiles_path)
        path_patch.start()
        self.addCleanup(path_patch.stop)
        players_patch = patch.object(
            profiles, "players", profiles.create_start_players()
        )
        players_patch.start()
        self.addCleanup(players_patch.stop)
        current_patch = patch.object(
            profiles, "current_player", "Nora De Vries"
        )
        current_patch.start()
        self.addCleanup(current_patch.stop)
        profiles.update_current_balance(Decimal("100.00"))
        self.output = io.StringIO()
        output_patch = redirect_stdout(self.output)
        output_patch.__enter__()
        self.addCleanup(output_patch.__exit__, None, None, None)

    def test_fruitmachine_counts_each_round_including_equal_payout(self):
        rolls = [("kers", "citroen", "ster"), ("kers", "kers", "ster")]
        answers = ["1", "", "10", "", "5", "stop", "0"]
        with patch("builtins.input", side_effect=answers):
            with patch(
                "games.fruitmachine.determine_rolls", side_effect=rolls
            ):
                main.play_games()
        self.assertEqual(profiles.get_current_balance(), Decimal("90.00"))
        self.assertEqual(profiles.get_played_games(), {"fruitmachine": 2})
        self.assertEqual(
            profiles.players["Milan Jansen"]["saldo"], Decimal("100")
        )
        self.assertEqual(
            profiles.players["Milan Jansen"]["gespeelde_spellen"], {}
        )

    def test_roulette_updates_balance_and_counts_after_each_round(self):
        answers = ["2", "1", "10", "1", "5", "0", "0"]
        with patch("builtins.input", side_effect=answers):
            main.play_games()
        self.assertEqual(profiles.get_current_balance(), Decimal("105.00"))
        self.assertEqual(profiles.get_played_games(), {"roulette": 2})

    def test_blackjack_round_updates_current_profile_through_game_menu(self):
        cards = ["♥10", "♣9", "♦10", "♠8"]
        answers = ["3", "10", "stand", "0"]
        with patch("builtins.input", side_effect=answers):
            with patch(
                "games.blackjack.create_deck", return_value=cards[::-1]
            ):
                main.play_games()
        self.assertEqual(profiles.get_current_balance(), Decimal("105.00"))
        self.assertEqual(profiles.get_played_games(), {"blackjack": 1})

    def test_leaving_games_without_playing_does_not_count_as_played(self):
        answers = ["1", "stop", "2", "0", "0"]
        with patch("builtins.input", side_effect=answers):
            main.play_games()
        self.assertEqual(profiles.get_current_balance(), Decimal("100.00"))
        self.assertEqual(profiles.get_played_games(), {})

    def test_invalid_choices_do_not_create_play_statistics(self):
        answers = ["ongeldig", "1", "fout", "stop", "0"]
        with patch("builtins.input", side_effect=answers):
            main.play_games()
        self.assertEqual(profiles.get_played_games(), {})
        self.assertEqual(profiles.get_current_balance(), Decimal("100.00"))

    def test_zero_balance_blocks_every_game(self):
        profiles.update_current_balance(Decimal("0.00"))
        with patch("builtins.input", side_effect=["1", "2", "3", "0"]):
            with (
                patch("main.play_fruitmachine") as fruit_mock,
                patch("main.play_roulette") as roulette_mock,
                patch("main.play_blackjack") as blackjack_mock,
            ):
                main.play_games()
        fruit_mock.assert_not_called()
        roulette_mock.assert_not_called()
        blackjack_mock.assert_not_called()
        self.assertEqual(profiles.get_played_games(), {})

    def test_account_menu_immediately_shows_current_account(self):
        with patch("builtins.input", return_value="0"):
            main.show_account_menu()
        output = self.output.getvalue()
        self.assertIn("Nora De Vries", output)
        self.assertIn("100.00", output)

    def test_account_menu_can_show_all_accounts(self):
        with patch("builtins.input", side_effect=["1", "0"]):
            main.show_account_menu()
        output = self.output.getvalue()
        self.assertIn("Nora De Vries", output)
        self.assertIn("Milan Jansen", output)
        self.assertIn("Sofie Bakker", output)

    def test_account_menu_creates_and_activates_new_account(self):
        answers = [
            "2", "Robin", "Smit", "14-11-2000", "N", "50", "robin123", "0"
        ]
        with patch("builtins.input", side_effect=answers):
            main.show_account_menu()
        self.assertEqual(profiles.current_player, "Robin Smit")
        self.assertEqual(profiles.get_current_balance(), Decimal("40.50"))

    def test_account_menu_switches_to_authenticated_player(self):
        answers = ["3", "Milan", "Jansen", "milan123", "0"]
        with patch("builtins.input", side_effect=answers):
            main.show_account_menu()
        self.assertEqual(profiles.current_player, "Milan Jansen")

    def test_account_menu_deletes_current_player_then_logs_in_again(self):
        answers = ["4", "Nora", "De Vries", "Milan", "Jansen", "milan123", "0"]
        with patch("builtins.input", side_effect=answers):
            main.show_account_menu()
        self.assertNotIn("Nora De Vries", profiles.players)
        self.assertEqual(profiles.current_player, "Milan Jansen")

    def test_main_balance_uses_the_player_selected_in_account_menu(self):
        profiles.players["Milan Jansen"]["saldo"] = Decimal("27.25")
        answers = [
            "Nora", "De Vries", "nora123", "3", "3", "Milan", "Jansen",
            "milan123", "0", "0",
        ]
        with patch("builtins.input", side_effect=answers):
            main.main()
        self.assertEqual(profiles.current_player, "Milan Jansen")
        self.assertIn("Eindsaldo: € 27.25", self.output.getvalue())
        self.assertEqual(
            profiles.players["Nora De Vries"]["saldo"], Decimal("100.00")
        )


if __name__ == "__main__":
    unittest.main()
