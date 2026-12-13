"""Controleer terugkeren, inzetten en registratie van echte spelrondes."""

import unittest
from decimal import Decimal
from unittest.mock import Mock, call, patch

from games import blackjack, fruitmachine, roulette
from games.inzet import ask_for_bet


@patch("builtins.print")
class BetTests(unittest.TestCase):
    def test_invalid_amounts_are_retried_before_valid_bet(self, print_mock):
        answers = ["", "abc", "NaN", "sNaN", "Infinity", "-1", "11", "0,001", "2,50"]
        with patch("builtins.input", side_effect=answers) as input_mock:
            self.assertEqual(ask_for_bet(Decimal("10.00")), Decimal("2.50"))
        self.assertEqual(input_mock.call_count, len(answers))

    def test_zero_and_stop_cancel_bet(self, print_mock):
        for answer in ("0", "0,00", " STOP "):
            with self.subTest(answer=answer), patch(
                "builtins.input", return_value=answer
            ):
                self.assertIsNone(ask_for_bet(Decimal("10.00")))

    def test_all_remaining_money_can_be_bet(self, print_mock):
        with patch("builtins.input", return_value="0,01"):
            self.assertEqual(ask_for_bet(Decimal("0.01")), Decimal("0.01"))

    def test_rounding_cannot_raise_bet_above_balance(self, print_mock):
        with patch("builtins.input", side_effect=["1,005", "1,00"]) as input_mock:
            self.assertEqual(ask_for_bet(Decimal("1.005")), Decimal("1.00"))
        self.assertEqual(input_mock.call_count, 2)
        print_mock.assert_any_call(
            "Je inzet mag na afronding niet hoger zijn dan je speelsaldo."
        )

    def test_subcent_balance_cannot_be_overdrawn(self, print_mock):
        with patch("builtins.input", side_effect=["0,005", "0"]) as input_mock:
            self.assertIsNone(ask_for_bet(Decimal("0.005")))
        self.assertEqual(input_mock.call_count, 2)


@patch("builtins.print")
class GameNavigationTests(unittest.TestCase):
    def test_empty_balance_returns_without_input_or_registration(self, print_mock):
        for game in (
            fruitmachine.play_fruitmachine,
            roulette.play_roulette,
            blackjack.play_blackjack,
        ):
            with self.subTest(game=game.__name__), patch("builtins.input") as input_mock:
                callback = Mock()
                self.assertEqual(game(Decimal("0"), on_round_end=callback), Decimal("0"))
                input_mock.assert_not_called()
                callback.assert_not_called()

    def test_cancelled_bet_returns_without_registration(self, print_mock):
        cases = (
            (fruitmachine.play_fruitmachine, ["", "0"]),
            (roulette.play_roulette, ["1", "0"]),
            (blackjack.play_blackjack, ["0"]),
        )
        for game, answers in cases:
            with self.subTest(game=game.__name__), patch(
                "builtins.input", side_effect=answers
            ):
                callback = Mock()
                self.assertEqual(game(Decimal("10"), on_round_end=callback), Decimal("10"))
                callback.assert_not_called()

    def test_stopping_fruitmachine_and_roulette_does_not_count_as_round(self, print_mock):
        for game, answer in (
            (fruitmachine.play_fruitmachine, "stop"),
            (roulette.play_roulette, "0"),
        ):
            with self.subTest(game=game.__name__), patch(
                "builtins.input", return_value=answer
            ):
                callback = Mock()
                self.assertEqual(game(Decimal("10"), on_round_end=callback), Decimal("10"))
                callback.assert_not_called()


@patch("builtins.print")
class RoundRegistrationTests(unittest.TestCase):
    def test_fruitmachine_registers_every_round_with_its_balance(self, print_mock):
        callback = Mock()
        rolls = [
            ("kers", "citroen", "ster"),
            ("kers", "kers", "ster"),
            ("ster", "ster", "ster"),
        ]
        with (
            patch("builtins.input", side_effect=["", "2", "", "3", "", "1", "stop"]),
            patch("games.fruitmachine.determine_rolls", side_effect=rolls),
        ):
            balance = fruitmachine.play_fruitmachine(Decimal("10"), on_round_end=callback)
        self.assertEqual(balance, Decimal("10.00"))
        self.assertEqual(
            callback.call_args_list,
            [call(Decimal("8.00")), call(Decimal("8.00")), call(Decimal("10.00"))],
        )

    def test_fruitmachine_returns_after_losing_last_cent(self, print_mock):
        callback = Mock()
        with (
            patch("builtins.input", side_effect=["", "0,01"]) as input_mock,
            patch("games.fruitmachine.determine_rolls", return_value=("kers", "citroen", "ster")),
        ):
            balance = fruitmachine.play_fruitmachine(Decimal("0.01"), on_round_end=callback)
        self.assertEqual(balance, Decimal("0.00"))
        self.assertEqual(input_mock.call_count, 2)
        callback.assert_called_once_with(Decimal("0.00"))

    def test_invalid_roulette_choice_does_not_advance_round(self, print_mock):
        callback = Mock()
        with patch("builtins.input", side_effect=["ongeldig", "1", "2", "0"]):
            balance = roulette.play_roulette(Decimal("10"), on_round_end=callback)
        # De eerste gespeelde ronde blijft 7 (rood/oneven).
        self.assertEqual(balance, Decimal("12.00"))
        callback.assert_called_once_with(Decimal("12.00"))

    def test_roulette_registers_every_round_with_its_balance(self, print_mock):
        callback = Mock()
        with patch("builtins.input", side_effect=["1", "2", "1", "3", "0"]):
            balance = roulette.play_roulette(Decimal("10"), on_round_end=callback)
        self.assertEqual(balance, Decimal("9.00"))
        self.assertEqual(callback.call_args_list, [call(Decimal("12.00")), call(Decimal("9.00"))])

    def test_roulette_returns_after_losing_last_cent(self, print_mock):
        callback = Mock()
        with patch("builtins.input", side_effect=["2", "0,01"]) as input_mock:
            balance = roulette.play_roulette(Decimal("0.01"), on_round_end=callback)
        self.assertEqual(balance, Decimal("0.00"))
        self.assertEqual(input_mock.call_count, 2)
        callback.assert_called_once_with(Decimal("0.00"))

    def test_blackjack_registers_one_completed_round(self, print_mock):
        callback = Mock()
        cards = ["♥10", "♣9", "♦10", "♠8"]
        with (
            patch("builtins.input", side_effect=["2", "stand"]),
            patch("games.blackjack.create_deck", return_value=list(reversed(cards))),
        ):
            balance = blackjack.play_blackjack(Decimal("10"), on_round_end=callback)
        self.assertEqual(balance, Decimal("11.00"))
        callback.assert_called_once_with(Decimal("11.00"))


if __name__ == "__main__":
    unittest.main()
