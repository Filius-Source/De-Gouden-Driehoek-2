"""Controleer accounts, toegang en gegevens per speler."""

import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import profiles


TOTAL_COST = Decimal("9.50")


class ProfileTests(unittest.TestCase):
    """Begin iedere test met eigen accounts en een actieve Nora."""

    def setUp(self):
        profile_directory = TemporaryDirectory()
        self.addCleanup(profile_directory.cleanup)
        profiles_path = Path(profile_directory.name) / "players.json"
        path_patch = patch.object(profiles, "PROFILES_FILE", profiles_path)
        path_patch.start()
        self.addCleanup(path_patch.stop)
        self.players_patch = patch.object(
            profiles, "players", profiles.create_start_players()
        )
        self.players_patch.start()
        self.addCleanup(self.players_patch.stop)
        self.current_patch = patch.object(
            profiles, "current_player", "Nora De Vries"
        )
        self.current_patch.start()
        self.addCleanup(self.current_patch.stop)
        self.output = io.StringIO()
        output_patch = redirect_stdout(self.output)
        output_patch.__enter__()
        self.addCleanup(output_patch.__exit__, None, None, None)

    def test_examples_have_independent_game_dictionaries(self):
        profiles.register_played_game("blackjack")
        self.assertEqual(
            profiles.players["Nora De Vries"]["gespeelde_spellen"],
            {"blackjack": 1},
        )
        self.assertEqual(
            profiles.players["Milan Jansen"]["gespeelde_spellen"], {}
        )
        self.assertEqual(
            profiles.players["Sofie Bakker"]["gespeelde_spellen"], {}
        )
        fresh_players = profiles.create_start_players()
        self.assertEqual(
            fresh_players["Nora De Vries"]["gespeelde_spellen"], {}
        )

    def test_new_account_subtracts_only_fixed_costs(self):
        answers = ["Robin", "Smit", "14-11-2000", "N", "100,00", "robin123"]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.create_account(TOTAL_COST))
        self.assertEqual(profiles.current_player, "Robin Smit")
        account = profiles.players["Robin Smit"]
        self.assertEqual(account["naam"], "Robin Smit")
        self.assertEqual(account["geboortedatum"], "14-11-2000")
        self.assertEqual(account["gender"], "N")
        self.assertEqual(account["saldo"], Decimal("90.50"))
        self.assertEqual(account["gespeelde_spellen"], {})

    def test_duplicate_name_cannot_overwrite_existing_account(self):
        original_account = profiles.players["Nora De Vries"].copy()
        with patch("builtins.input") as input_mock:
            self.assertFalse(
                profiles.create_account(TOTAL_COST, name=" nORA  de VRIES ")
            )
        input_mock.assert_not_called()
        self.assertEqual(profiles.players["Nora De Vries"], original_account)
        self.assertEqual(profiles.current_player, "Nora De Vries")

    def test_menu_creation_rejects_duplicate_name(self):
        answers = [" nORA ", " de  VRIES "]
        with patch("builtins.input", side_effect=answers) as input_mock:
            self.assertFalse(profiles.create_account(TOTAL_COST))
        self.assertEqual(input_mock.call_count, 2)
        self.assertEqual(len(profiles.players), 3)

    def test_minor_cannot_create_account_or_replace_current_player(self):
        with patch("builtins.input", return_value="01-01-2020"):
            self.assertFalse(
                profiles.create_account(TOTAL_COST, name="Kind")
            )
        self.assertNotIn("Kind", profiles.players)
        self.assertEqual(profiles.current_player, "Nora De Vries")

    def test_creation_requires_nonempty_password(self):
        answers = ["14-11-2000", "N", "50", "", "   ", "robin123"]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(
                profiles.create_account(TOTAL_COST, name="Robin Smit")
            )
        answers = ["Robin", "Smit", "robin123"]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.switch_account())

    def test_initialization_creates_default_accounts_once(self):
        profiles.players = {}
        profiles.current_player = None
        answers = ["Nora", "De Vries", "nora123"]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.initialize_player(TOTAL_COST))
        self.assertEqual(
            set(profiles.players),
            {"Nora De Vries", "Milan Jansen", "Sofie Bakker"},
        )
        self.assertEqual(profiles.current_player, "Nora De Vries")

    def test_returning_player_authenticates_without_new_costs(self):
        profiles.current_player = None
        profiles.players["Nora De Vries"]["saldo"] = Decimal("73.25")
        answers = [" nORA ", " de  VRIES ", "verkeerd", "nora123"]
        with patch("builtins.input", side_effect=answers) as input_mock:
            self.assertTrue(profiles.initialize_player(TOTAL_COST))
        self.assertEqual(input_mock.call_count, 4)
        self.assertEqual(profiles.current_player, "Nora De Vries")
        self.assertEqual(profiles.get_current_balance(), Decimal("73.25"))
        self.assertIn("welkom terug", self.output.getvalue().lower())

    def test_initialization_uses_creation_and_age_check_for_new_player(self):
        profiles.current_player = None
        answers = ["Kind", "Nieuw", "01-01-2020"]
        with patch("builtins.input", side_effect=answers):
            self.assertFalse(profiles.initialize_player(TOTAL_COST))
        self.assertIsNone(profiles.current_player)
        self.assertNotIn("Kind Nieuw", profiles.players)

    def test_switch_requires_correct_password(self):
        with patch("builtins.input", side_effect=["Milan", "Jansen", "fout"]):
            self.assertFalse(profiles.switch_account())
        self.assertEqual(profiles.current_player, "Nora De Vries")
        answers = ["Milan", "Jansen", "milan123"]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.switch_account())
        self.assertEqual(profiles.current_player, "Milan Jansen")

    def test_unknown_switch_leaves_active_account_unchanged(self):
        answers = ["Onbekend", "Account"]
        with patch("builtins.input", side_effect=answers) as input_mock:
            self.assertFalse(profiles.switch_account())
        self.assertEqual(input_mock.call_count, 2)
        self.assertEqual(profiles.current_player, "Nora De Vries")

    def test_balance_and_play_counts_stay_with_each_player(self):
        milan_balance = profiles.players["Milan Jansen"]["saldo"]
        profiles.update_current_balance(Decimal("42.75"))
        profiles.register_played_game("blackjack")
        profiles.register_played_game("blackjack")
        profiles.register_played_game("roulette")
        self.assertEqual(
            profiles.get_played_games(), {"blackjack": 2, "roulette": 1}
        )
        answers = ["Milan", "Jansen", "milan123"]
        with patch("builtins.input", side_effect=answers):
            profiles.switch_account()
        self.assertEqual(profiles.get_current_balance(), milan_balance)
        self.assertEqual(profiles.get_played_games(), {})
        self.assertEqual(
            profiles.players["Nora De Vries"]["saldo"], Decimal("42.75")
        )

    def test_played_games_accessor_does_not_expose_mutable_state(self):
        profiles.register_played_game("blackjack")
        played_games = profiles.get_played_games()
        played_games["blackjack"] = 100
        self.assertEqual(profiles.get_played_games(), {"blackjack": 1})

    def test_remove_other_player_keeps_current_account(self):
        with patch("builtins.input", side_effect=["Milan", "Jansen"]):
            self.assertTrue(profiles.remove_account(TOTAL_COST))
        self.assertNotIn("Milan Jansen", profiles.players)
        self.assertEqual(profiles.current_player, "Nora De Vries")

    def test_remove_unknown_player_preserves_all_accounts(self):
        with patch("builtins.input", side_effect=["Onbekend", "Account"]):
            self.assertFalse(profiles.remove_account(TOTAL_COST))
        self.assertEqual(
            set(profiles.players),
            {"Nora De Vries", "Milan Jansen", "Sofie Bakker"},
        )
        self.assertEqual(profiles.current_player, "Nora De Vries")

    def test_last_account_cannot_be_removed(self):
        profiles.players = {"Nora De Vries": profiles.players["Nora De Vries"]}
        with patch("builtins.input", side_effect=["Nora", "De Vries"]):
            self.assertFalse(profiles.remove_account(TOTAL_COST))
        self.assertIn("Nora De Vries", profiles.players)
        self.assertEqual(profiles.current_player, "Nora De Vries")

    def test_remove_current_player_reauthenticates_without_resetting(self):
        profiles.players["Milan Jansen"]["saldo"] = Decimal("27.00")
        profiles.players["Milan Jansen"]["gespeelde_spellen"] = {"roulette": 3}
        answers = ["Nora", "De Vries", "Milan", "Jansen", "milan123"]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.remove_account(TOTAL_COST))
        self.assertNotIn("Nora De Vries", profiles.players)
        self.assertEqual(profiles.current_player, "Milan Jansen")
        self.assertEqual(profiles.get_current_balance(), Decimal("27.00"))
        self.assertEqual(profiles.get_played_games(), {"roulette": 3})

    def test_delete_current_player_can_be_followed_by_new_account(self):
        answers = [
            "Nora", "De Vries", "Robin", "Smit", "14-11-2000", "N",
            "50", "robin123",
        ]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.remove_account(TOTAL_COST))
        self.assertNotIn("Nora De Vries", profiles.players)
        self.assertEqual(profiles.current_player, "Robin Smit")
        self.assertEqual(profiles.get_current_balance(), Decimal("40.50"))

    def test_deletion_retries_login_after_minor_is_rejected(self):
        answers = [
            "Nora", "De Vries", "Kind", "Nieuw", "01-01-2020",
            "Milan", "Jansen", "verkeerd", "milan123",
        ]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.remove_account(TOTAL_COST))
        self.assertNotIn("Nora De Vries", profiles.players)
        self.assertNotIn("Kind Nieuw", profiles.players)
        self.assertEqual(profiles.current_player, "Milan Jansen")

    def test_age_calculation_observes_eighteenth_birthday(self):
        with patch("profiles.date") as date_mock:
            date_mock.today.return_value = date(2026, 12, 12)
            self.assertEqual(profiles.calculate_age("12-12-2008"), 18)
            self.assertEqual(profiles.calculate_age("13-12-2008"), 17)
            self.assertEqual(profiles.calculate_age("11-12-2008"), 18)

    def test_invalid_and_future_birthdates_require_valid_replacement(self):
        for birthdate in ["31-02-2000", "12-12-2999", "2000-12-12"]:
            with self.subTest(birthdate=birthdate):
                with patch("builtins.input", return_value="14-11-2000"):
                    self.assertEqual(
                        profiles.check_age(birthdate), "14-11-2000"
                    )

    def test_budget_rejects_nonfinite_negative_and_invalid_values(self):
        answers = ["NaN", "Infinity", "-1", "geen bedrag", "12,345"]
        with patch("builtins.input", side_effect=answers):
            self.assertEqual(profiles.ask_startbudget(), Decimal("12.35"))

    def test_account_output_shows_statistics_without_passwords(self):
        profiles.update_current_balance(Decimal("50.00"))
        profiles.register_played_game("blackjack")
        profiles.register_played_game("blackjack")
        profiles.register_played_game("roulette")
        profiles.show_account()
        output = self.output.getvalue()
        expected_values = [
            "Nora De Vries", "50.00", "blackjack", "roulette", "2"
        ]
        for expected in expected_values:
            self.assertIn(expected, output)
        for password in ["nora123", "milan123", "sofie123"]:
            self.assertNotIn(password, output)

    def test_all_accounts_output_shows_only_names_and_balances(self):
        profiles.show_all_players()
        output = self.output.getvalue()
        for name, profile in profiles.players.items():
            self.assertIn(name, output)
            self.assertIn(f"{profile['saldo']:.2f}", output)
            self.assertNotIn(profile["geboortedatum"], output)
        for password in ["nora123", "milan123", "sofie123"]:
            self.assertNotIn(password, output)

    def test_existing_name_matches_saved_capitalization(self):
        account = profiles.players.pop("Nora De Vries")
        saved_name = "nora de vries"
        account["naam"] = saved_name
        profiles.players[saved_name] = account
        answers = [" NORA ", " DE   VRIES ", "nora123"]
        with patch("builtins.input", side_effect=answers) as input_mock:
            self.assertTrue(profiles.initialize_player(TOTAL_COST))
        self.assertEqual(input_mock.call_count, 3)
        self.assertEqual(profiles.current_player, saved_name)
        self.assertEqual(len(profiles.players), 3)

    def test_first_name_alone_does_not_match_another_surname(self):
        answers = ["Nora", "Anders", "14-11-2000", "V", "50", "anders123"]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.create_account(TOTAL_COST))
        self.assertIn("Nora De Vries", profiles.players)
        self.assertEqual(profiles.current_player, "Nora Anders")
        self.assertEqual(profiles.get_current_balance(), Decimal("40.50"))

    def test_json_roundtrip_preserves_money_passwords_and_game_counts(self):
        profiles.record_game_result("blackjack", Decimal("12.35"))
        profiles.record_game_result("blackjack", Decimal("13.35"))
        profiles.record_game_result("roulette", Decimal("0.01"))
        saved_json = json.loads(
            profiles.PROFILES_FILE.read_text(encoding="utf-8")
        )
        self.assertEqual(saved_json["Nora De Vries"]["saldo"], "0.01")
        restored = profiles.load_players()
        self.assertEqual(restored["Nora De Vries"]["saldo"], Decimal("0.01"))
        self.assertIsInstance(restored["Nora De Vries"]["saldo"], Decimal)
        self.assertEqual(
            restored["Nora De Vries"]["gespeelde_spellen"],
            {"blackjack": 2, "roulette": 1},
        )
        self.assertEqual(restored["Nora De Vries"]["wachtwoord"], "nora123")

    def test_new_account_survives_restart_without_new_personal_questions(self):
        answers = ["Robin", "Smit", "14-11-2000", "N", "100", "robin123"]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.create_account(TOTAL_COST))
        profiles.players = {}
        profiles.current_player = None
        with patch(
            "builtins.input", side_effect=["robin", " SMIT ", "robin123"]
        ) as input_mock:
            self.assertTrue(profiles.initialize_player(TOTAL_COST))
        self.assertEqual(input_mock.call_count, 3)
        self.assertEqual(profiles.current_player, "Robin Smit")
        self.assertEqual(profiles.get_current_balance(), Decimal("90.50"))
        self.assertEqual(
            profiles.players["Robin Smit"]["geboortedatum"], "14-11-2000"
        )

    def test_deleted_account_stays_deleted_after_restart(self):
        profiles.record_game_result("roulette", Decimal("31.25"))
        with patch("builtins.input", side_effect=["Milan", "Jansen"]):
            self.assertTrue(profiles.remove_account(TOTAL_COST))
        profiles.players = {}
        profiles.current_player = None
        with patch(
            "builtins.input", side_effect=["Nora", "De Vries", "nora123"]
        ):
            self.assertTrue(profiles.initialize_player(TOTAL_COST))
        self.assertNotIn("Milan Jansen", profiles.players)
        self.assertEqual(profiles.get_current_balance(), Decimal("31.25"))
        self.assertEqual(profiles.get_played_games(), {"roulette": 1})

    def test_corrupt_storage_is_rejected_without_overwriting(self):
        for contents in ["geen JSON", "{}", '{"Nora": {}}']:
            with self.subTest(contents=contents):
                profiles.PROFILES_FILE.write_text(contents, encoding="utf-8")
                with self.assertRaises(profiles.ProfileStorageError):
                    profiles.load_players()
                self.assertEqual(
                    profiles.PROFILES_FILE.read_text(encoding="utf-8"),
                    contents,
                )

    def test_invalid_money_cannot_overwrite_saved_accounts(self):
        profiles.save_players()
        saved_contents = profiles.PROFILES_FILE.read_bytes()
        profiles.players["Nora De Vries"]["saldo"] = Decimal("NaN")
        with self.assertRaises(profiles.ProfileStorageError):
            profiles.save_players()
        self.assertEqual(profiles.PROFILES_FILE.read_bytes(), saved_contents)

    def test_missing_password_requires_birthdate_before_replacement(self):
        profile = profiles.players["Milan Jansen"]
        del profile["wachtwoord"]
        original_balance = profile["saldo"]
        answers = ["Milan", "Jansen", "20-08-1990", "", "  ", "nieuw123"]
        with patch("builtins.input", side_effect=answers):
            self.assertTrue(profiles.switch_account())
        self.assertEqual(profiles.current_player, "Milan Jansen")
        self.assertEqual(profile["wachtwoord"], "nieuw123")
        self.assertEqual(profile["saldo"], original_balance)
        self.assertEqual(
            profiles.load_players()["Milan Jansen"]["wachtwoord"], "nieuw123"
        )

    def test_wrong_birthdate_cannot_replace_missing_password(self):
        for password in [None, ""]:
            with self.subTest(password=password):
                profile = profiles.players["Milan Jansen"]
                profile["wachtwoord"] = password
                original_profile = profile.copy()
                answers = ["Milan", "Jansen", "01-01-2000"]
                with patch("builtins.input", side_effect=answers):
                    self.assertFalse(profiles.switch_account())
                self.assertEqual(profiles.current_player, "Nora De Vries")
                self.assertEqual(profile, original_profile)


if __name__ == "__main__":
    unittest.main()
