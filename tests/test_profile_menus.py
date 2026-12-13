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

    def test_main_enters_and_leaves_games_without_overwriting_balance(self):
        answers = ["Nora", "De Vries", "nora123", "1", "0", "0"]
        with patch("builtins.input", side_effect=answers):
            main.main()
        self.assertEqual(profiles.get_current_balance(), Decimal("100.00"))
        self.assertEqual(profiles.get_played_games(), {})
        self.assertIn("Eindsaldo: € 100.00", self.output.getvalue())
        self.assertEqual(
            profiles.load_players()["Nora De Vries"]["saldo"],
            Decimal("100.00"),
        )

    def test_full_menu_routes_preserve_each_players_money_and_statistics(self):
        profiles.players["Milan Jansen"]["saldo"] = Decimal("27.25")
        answers = [
            "Nora", "De Vries", "nora123",
            "1", "1", "", "10", "stop", "0",  # Fruitmachine: 100 -> 90.
            "2", "1", "12,50", "0",  # Inleggen: 90 -> 102,50.
            "3", "3", "Milan", "Jansen", "milan123", "0",
            "1", "2", "1", "2,25", "0", "0",  # Roulette: 27,25 -> 29,50.
            "2", "2", "9,50", "0",  # Uitbetalen: 29,50 -> 20.
            "3", "3", "Nora", "De Vries", "nora123", "0",
            "1", "3", "5", "stand", "0",  # Blackjack: 102,50 -> 105.
            "3", "3", "Milan", "Jansen", "milan123", "0",
            "0",
        ]
        with (
            patch("builtins.input", side_effect=answers),
            patch(
                "games.fruitmachine.determine_rolls",
                return_value=("kers", "citroen", "ster"),
            ),
            patch(
                "games.blackjack.create_deck",
                return_value=["♠8", "♦10", "♣9", "♥10"],
            ),
        ):
            main.main()

        self.assertEqual(profiles.current_player, "Milan Jansen")
        self.assertIn("Eindsaldo: € 20.00", self.output.getvalue())
        saved_players = profiles.load_players()
        for players in (profiles.players, saved_players):
            self.assertEqual(players["Nora De Vries"]["saldo"], Decimal("105"))
            self.assertEqual(
                players["Nora De Vries"]["gespeelde_spellen"],
                {"fruitmachine": 1, "blackjack": 1},
            )
            self.assertEqual(players["Milan Jansen"]["saldo"], Decimal("20"))
            self.assertEqual(
                players["Milan Jansen"]["gespeelde_spellen"], {"roulette": 1}
            )
            self.assertEqual(players["Sofie Bakker"]["saldo"], Decimal("75"))
            self.assertEqual(players["Sofie Bakker"]["gespeelde_spellen"], {})

    def test_failed_switch_leaves_games_and_transactions_with_original_player(self):
        answers = [
            "Nora", "De Vries", "nora123",
            "3", "3", "Milan", "Jansen", "fout", "0",
            "2", "1", "5", "0",
            "1", "2", "1", "10", "0", "0", "0",
        ]
        with patch("builtins.input", side_effect=answers):
            main.main()
        self.assertEqual(profiles.current_player, "Nora De Vries")
        self.assertEqual(profiles.get_current_balance(), Decimal("115.00"))
        self.assertEqual(profiles.get_played_games(), {"roulette": 1})
        self.assertEqual(
            profiles.players["Milan Jansen"]["saldo"], Decimal("100.00")
        )
        self.assertEqual(
            profiles.players["Milan Jansen"]["gespeelde_spellen"], {}
        )

    def test_new_account_from_main_is_used_by_games_and_balance_menu(self):
        answers = [
            "Nora", "De Vries", "nora123",
            "3", "2", "Robin", "Smit", "14-11-2000", "N", "50",
            "robin123", "0",
            "1", "2", "1", "10", "0", "0",
            "2", "2", "5", "0", "0",
        ]
        with patch("builtins.input", side_effect=answers):
            main.main()
        self.assertEqual(profiles.current_player, "Robin Smit")
        self.assertEqual(profiles.get_current_balance(), Decimal("45.50"))
        self.assertEqual(profiles.get_played_games(), {"roulette": 1})
        self.assertEqual(
            profiles.players["Nora De Vries"]["saldo"], Decimal("100.00")
        )

    def test_delete_active_account_then_play_and_deposit_for_replacement(self):
        answers = [
            "Nora", "De Vries", "nora123",
            "3", "4", "Nora", "De Vries", "Milan", "Jansen", "milan123", "0",
            "1", "2", "1", "10", "0", "0",
            "2", "1", "5", "0", "0",
        ]
        with patch("builtins.input", side_effect=answers):
            main.main()
        self.assertNotIn("Nora De Vries", profiles.players)
        self.assertEqual(profiles.current_player, "Milan Jansen")
        self.assertEqual(profiles.get_current_balance(), Decimal("115.00"))
        self.assertEqual(profiles.get_played_games(), {"roulette": 1})
        saved_players = profiles.load_players()
        self.assertNotIn("Nora De Vries", saved_players)
        self.assertEqual(saved_players["Milan Jansen"]["saldo"], Decimal("115"))

    def test_empty_balance_can_be_topped_up_before_playing(self):
        profiles.update_current_balance(Decimal("0"))
        answers = [
            "Nora", "De Vries", "nora123", "1",
            "2", "1", "10", "0",
            "1", "2", "1", "5", "0", "0", "0",
        ]
        with patch("builtins.input", side_effect=answers):
            main.main()
        self.assertEqual(profiles.get_current_balance(), Decimal("15.00"))
        self.assertEqual(profiles.get_played_games(), {"roulette": 1})
        self.assertIn("onvoldoende saldo", self.output.getvalue())

    def test_losing_last_money_returns_to_main_for_top_up(self):
        profiles.update_current_balance(Decimal("5"))
        answers = [
            "Nora", "De Vries", "nora123",
            "1", "1", "", "5", "2", "0",
            "2", "1", "10", "0", "0",
        ]
        with (
            patch("builtins.input", side_effect=answers),
            patch(
                "games.fruitmachine.determine_rolls",
                return_value=("kers", "citroen", "ster"),
            ),
        ):
            main.main()
        self.assertEqual(profiles.get_current_balance(), Decimal("10.00"))
        self.assertEqual(profiles.get_played_games(), {"fruitmachine": 1})

    def test_invalid_main_account_and_balance_choices_keep_menus_running(self):
        answers = [
            "Nora", "De Vries", "nora123", "fout",
            "3", "fout", "0", "2", "fout", "0", "0",
        ]
        with patch("builtins.input", side_effect=answers):
            main.main()
        self.assertEqual(profiles.get_current_balance(), Decimal("100.00"))
        self.assertIn("Eindsaldo: € 100.00", self.output.getvalue())

    def test_transaction_amount_retries_invalid_values(self):
        invalid_amounts = [
            "", "abc", "-5", "NaN", "Infinity", "1.001", "1.2.3", "1e2",
            "9" * 50,
        ]
        with patch("builtins.input", side_effect=invalid_amounts + [" 12,50 "]):
            amount = main.ask_transaction_amount()
        self.assertEqual(amount, Decimal("12.50"))

    def test_cancelled_and_overdrawn_transactions_do_not_change_accounts(self):
        answers = ["1", "0", "2", "0", "2", "101", "0"]
        with patch("builtins.input", side_effect=answers):
            main.balance_menu()
        self.assertEqual(profiles.get_current_balance(), Decimal("100.00"))
        self.assertEqual(profiles.get_played_games(), {})
        self.assertIn("Onvoldoende saldo", self.output.getvalue())
        self.assertFalse(profiles.PROFILES_FILE.exists())

    def test_failed_transaction_restores_balance_and_menu_remains_usable(self):
        with (
            patch("builtins.input", side_effect=["1", "5", "0"]),
            patch.object(
                profiles, "save_players",
                side_effect=profiles.ProfileStorageError("testfout"),
            ),
        ):
            main.balance_menu()
        self.assertEqual(profiles.get_current_balance(), Decimal("100.00"))
        self.assertIn("Transactie niet opgeslagen", self.output.getvalue())
        self.assertNotIn("is toegevoegd", self.output.getvalue())

    def test_game_storage_failure_stops_cleanly_before_another_round(self):
        # Aanmelden slaagt; het opslaan van de eerste spelronde mislukt.
        with (
            patch(
                "builtins.input",
                side_effect=["Nora", "De Vries", "nora123", "1", "2", "1", "5"],
            ) as input_mock,
            patch.object(
                profiles, "save_players",
                side_effect=[None, profiles.ProfileStorageError("testfout")],
            ),
        ):
            main.main()
        self.assertEqual(input_mock.call_count, 7)
        self.assertIn("Het programma stopt", self.output.getvalue())
        self.assertEqual(profiles.get_current_balance(), Decimal("100.00"))
        self.assertEqual(profiles.get_played_games(), {})

    def test_cancelling_each_game_allows_switching_and_playing_afterwards(self):
        answers = [
            "Nora", "De Vries", "nora123",
            "1", "3", "0", "2", "1", "stop", "1", "", "0", "0",
            "3", "3", "Milan", "Jansen", "milan123", "0",
            "1", "2", "1", "5", "0", "0", "0",
        ]
        with patch("builtins.input", side_effect=answers):
            main.main()
        self.assertEqual(profiles.current_player, "Milan Jansen")
        self.assertEqual(profiles.get_current_balance(), Decimal("105.00"))
        self.assertEqual(profiles.get_played_games(), {"roulette": 1})
        self.assertEqual(
            profiles.players["Nora De Vries"]["saldo"], Decimal("100.00")
        )
        self.assertEqual(
            profiles.players["Nora De Vries"]["gespeelde_spellen"], {}
        )

    def test_cancelling_startup_login_does_not_open_menus(self):
        profiles.current_player = None
        with patch("builtins.input", side_effect=["Nora", "De Vries", "0"]):
            main.main()
        self.assertIsNone(profiles.current_player)
        self.assertNotIn("- hoofdmenu", self.output.getvalue())
        self.assertEqual(
            profiles.players["Nora De Vries"]["saldo"], Decimal("100.00")
        )

    def test_balance_menu_identifies_active_player_after_switch(self):
        with patch("builtins.input", side_effect=["Milan", "Jansen", "milan123"]):
            profiles.switch_account()
        self.output.truncate(0)
        self.output.seek(0)
        with patch("builtins.input", return_value="0"):
            main.balance_menu()
        self.assertIn("Ingelogd als: Milan Jansen", self.output.getvalue())


if __name__ == "__main__":
    unittest.main()
