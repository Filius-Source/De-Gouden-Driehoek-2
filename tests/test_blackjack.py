"""Controleer kaarten, spelregels, saldi en menu's van blackjack."""

import unittest
from decimal import Decimal
from unittest.mock import ANY, patch

import main
from games import blackjack


class CardTests(unittest.TestCase):
    """Kaarten blijven uniek en krijgen de juiste waarde."""

    def test_deck_has_all_52_cards(self):
        deck = blackjack.create_deck()
        expected = {
            suit + rank
            for suit in blackjack.SUITS
            for rank in blackjack.RANKS
        }
        self.assertIsInstance(deck, list)
        self.assertEqual(len(deck), 52)
        self.assertEqual(set(deck), expected)

    def test_drawing_moves_card_from_deck_to_hand(self):
        deck = blackjack.create_deck()
        hand = []
        original_cards = set(deck)
        card = blackjack.draw_card(deck, hand)
        self.assertEqual(hand, [card])
        self.assertEqual(len(deck), 51)
        self.assertNotIn(card, deck)
        self.assertEqual(set(deck + hand), original_cards)

    def test_card_values_include_ten_and_face_cards(self):
        cards = ["♥2", "♣9", "♦10", "♠J", "♥Q", "♣K", "♦A"]
        values = [blackjack.calculate_card_value(card) for card in cards]
        self.assertEqual(values, [2, 9, 10, 10, 10, 10, 11])

    def test_aces_can_change_from_eleven_to_one(self):
        hands = [
            ["♥A", "♣A"],
            ["♥A", "♣A", "♦9"],
            ["♥A", "♣A", "♦K"],
            ["♥A", "♣A", "♦A", "♠9"],
            ["♥A", "♣A", "♦A", "♠A", "♥K"],
        ]
        values = [blackjack.calculate_hand_value(hand) for hand in hands]
        self.assertEqual(values, [12, 21, 12, 12, 14])

    @patch("builtins.print")
    def test_hidden_hand_does_not_change_actual_cards(self, print_mock):
        hand = ["♥3", "♣10"]
        blackjack.show_hand("Dealer", hand, hide_card=True)
        print_mock.assert_called_once_with("Dealer: ♥3 | ??")
        self.assertEqual(hand, ["♥3", "♣10"])

    @patch("builtins.print")
    def test_visible_hand_shows_all_cards(self, print_mock):
        blackjack.show_hand("Dealer", ["♥3", "♣10"])
        print_mock.assert_called_once_with("Dealer: ♥3 | ♣10")


class TurnTests(unittest.TestCase):
    """De speler kiest zelf; de dealer volgt de grens van 17."""

    @patch("builtins.print")
    @patch("builtins.input", side_effect=["fout", " HIT ", "stand"])
    def test_invalid_choice_and_hit(self, input_mock, print_mock):
        hand = ["♥5", "♣4"]
        deck = ["♦10"]
        blackjack.play_player_turn(deck, hand)
        self.assertEqual(hand, ["♥5", "♣4", "♦10"])
        self.assertEqual(deck, [])
        self.assertEqual(input_mock.call_count, 3)

    @patch("builtins.input")
    def test_player_stops_automatically_at_21(self, input_mock):
        blackjack.play_player_turn([], ["♥A", "♣K"])
        input_mock.assert_not_called()

    @patch("builtins.print")
    def test_dealer_draws_until_at_least_17(self, print_mock):
        hand = ["♥6", "♣4"]
        deck = ["♠K", "♦3", "♥4"]
        blackjack.play_dealer_turn(deck, hand)
        self.assertEqual(hand, ["♥6", "♣4", "♥4", "♦3"])
        self.assertEqual(deck, ["♠K"])

    @patch("builtins.print")
    def test_dealer_stands_on_soft_17(self, print_mock):
        hand = ["♥A", "♣6"]
        deck = ["♦4"]
        blackjack.play_dealer_turn(deck, hand)
        self.assertEqual(hand, ["♥A", "♣6"])
        self.assertEqual(deck, ["♦4"])


class RoundTests(unittest.TestCase):
    """Vaste kaarten maken de uitkomst van iedere ronde voorspelbaar."""

    @patch("builtins.print")
    @patch("builtins.input")
    @patch("games.blackjack.create_deck")
    def run_round(self, cards, answers, deck_mock, input_mock, print_mock):
        """Geef kaarten op in trekvolgorde en speel vanaf 100 euro."""
        deck_mock.return_value = list(reversed(cards))
        input_mock.side_effect = answers
        balance = blackjack.play_blackjack(Decimal("100.00"))
        output = "\n".join(
            str(call.args[0]) for call in print_mock.call_args_list
        )
        return balance, output

    def test_dealer_bust_pays_twice_the_bet(self):
        cards = ["♥10", "♣9", "♦10", "♠6", "♥K"]
        balance, output = self.run_round(cards, ["10", "stand"])
        self.assertEqual(balance, Decimal("110.00"))
        self.assertIn("♦10 | ??", output)
        self.assertIn("♦10 | ♠6 | ♥K", output)

    def test_higher_player_hand_pays_one_and_a_half(self):
        cards = ["♥10", "♣9", "♦10", "♠8"]
        balance, output = self.run_round(cards, ["10", "stand"])
        self.assertEqual(balance, Decimal("105.00"))
        self.assertIn("♦10 | ♠8", output)

    def test_equal_hands_return_the_bet(self):
        cards = ["♥10", "♣8", "♦10", "♠8"]
        balance, _ = self.run_round(cards, ["10", "stand"])
        self.assertEqual(balance, Decimal("100.00"))

    def test_higher_dealer_hand_loses_the_bet(self):
        cards = ["♥10", "♣7", "♦10", "♠8"]
        balance, _ = self.run_round(cards, ["10", "stand"])
        self.assertEqual(balance, Decimal("90.00"))

    @patch("games.blackjack.play_dealer_turn")
    def test_player_bust_loses_without_dealer_turn(self, dealer_mock):
        cards = ["♥10", "♣8", "♦10", "♠7", "♥Q"]
        balance, output = self.run_round(cards, ["10", "hit"])
        self.assertEqual(balance, Decimal("90.00"))
        self.assertIn("♦10 | ♠7", output)
        dealer_mock.assert_not_called()

    def test_initial_21_needs_no_player_choice(self):
        cards = ["♥A", "♣K", "♦10", "♠7"]
        balance, _ = self.run_round(cards, ["10"])
        self.assertEqual(balance, Decimal("105.00"))

    @patch("builtins.print")
    @patch("builtins.input")
    def test_empty_balance_does_not_ask_for_bet(self, input_mock, print_mock):
        self.assertEqual(blackjack.play_blackjack(Decimal("0")), Decimal("0"))
        input_mock.assert_not_called()

    @patch("builtins.print")
    def test_half_cent_payout_rounds_up(self, print_mock):
        payout = blackjack.determine_payout(20, 18, Decimal("0.01"))
        self.assertEqual(payout, Decimal("0.02"))


class MenuTests(unittest.TestCase):
    """Controleer spelkeuzes en updates van het actieve profiel."""

    @patch("builtins.print")
    def test_menu_shows_blackjack(self, print_mock):
        main.show_games_menu()
        print_mock.assert_any_call("3. Blackjack")

    @patch("builtins.print")
    @patch("builtins.input", side_effect=["1", "2", "3", "0"])
    @patch("main.play_blackjack")
    @patch("main.play_roulette")
    @patch("main.play_fruitmachine")
    def test_all_games_receive_and_return_balance(
        self, fruit_mock, roulette_mock, blackjack_mock, input_mock, print_mock
    ):
        balances = iter([Decimal("90"), Decimal("100"), Decimal("105")])

        def finish_round(
            balance, salutation="", on_round_end=None, player_name=None
        ):
            new_balance = next(balances)
            on_round_end(new_balance)
            return new_balance

        for game_mock in (fruit_mock, roulette_mock, blackjack_mock):
            game_mock.side_effect = finish_round

        players = main.profiles.create_start_players()
        players["Nora De Vries"]["saldo"] = Decimal("100")
        with (
            patch.object(main.profiles, "players", players),
            patch.object(main.profiles, "current_player", "Nora De Vries"),
            patch.object(main.profiles, "save_players"),
        ):
            main.play_games()
            self.assertEqual(
                main.profiles.get_current_balance(), Decimal("105")
            )
            self.assertEqual(
                main.profiles.get_played_games(),
                {"fruitmachine": 1, "roulette": 1, "blackjack": 1},
            )
            self.assertEqual(
                players["Milan Jansen"]["saldo"], Decimal("100.00")
            )

        fruit_mock.assert_called_once_with(
            Decimal("100"), "mevrouw Nora De Vries", on_round_end=ANY,
            player_name="Nora De Vries",
        )
        roulette_mock.assert_called_once_with(
            Decimal("90"), "mevrouw Nora De Vries", on_round_end=ANY,
            player_name="Nora De Vries",
        )
        blackjack_mock.assert_called_once_with(
            Decimal("100"), on_round_end=ANY, player_name="Nora De Vries"
        )


if __name__ == "__main__":
    unittest.main()
