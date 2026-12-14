"""Speel blackjack en meld afgeronde rondes aan het spellenmenu."""

import random
from decimal import Decimal, ROUND_HALF_UP

from games.inzet import ask_for_bet


SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]


def create_deck():
    """Maak een lijst met 52 verschillende kaarten en schud deze."""
    deck = [suit + rank for suit in SUITS for rank in RANKS]
    random.shuffle(deck)
    return deck


def draw_card(deck, hand):
    """Verplaats een kaart naar de hand en geef de kaart terug."""
    card = deck.pop()
    hand.append(card)
    return card


def show_hand(label, hand, hide_card=False):
    """Toon de kaarten; verberg op verzoek alles na de eerste kaart."""
    visible_cards = hand
    if hide_card:
        visible_cards = hand[:1] + ["??"]
    print(f"{label}: {' | '.join(visible_cards)}")


def calculate_card_value(card):
    """Geef de kaartwaarde terug; een aas telt hier nog als 11."""
    # Neem alles na het symbool, zodat ook de waarde 10 compleet blijft.
    rank = card[1:]
    if rank in ("J", "Q", "K"):
        return 10
    if rank == "A":
        return 11
    return int(rank)


def calculate_hand_value(hand):
    """Tel de punten op en laat azen zo nodig als 1 tellen."""
    total = 0
    number_of_aces = 0
    for card in hand:
        total += calculate_card_value(card)
        if card[1:] == "A":
            number_of_aces += 1

    while total > 21 and number_of_aces > 0:
        total -= 10
        number_of_aces -= 1
    return total


def play_player_turn(deck, hand):
    """Laat de speler kaarten trekken tot stand, 21 of meer dan 21."""
    while calculate_hand_value(hand) < 21:
        choice = input("Kies hit of stand: ").strip().lower()
        if choice == "stand":
            return
        if choice != "hit":
            print("Ongeldige keuze. Kies hit of stand.")
            continue

        card = draw_card(deck, hand)
        print(f"Je trekt: {card}")
        show_hand("Jouw hand", hand)
        print(f"Jouw totaal: {calculate_hand_value(hand)}")


def play_dealer_turn(deck, hand):
    """Toon de dealerkaarten en trek kaarten tot minstens 17 punten."""
    show_hand("Dealer hand", hand)
    while calculate_hand_value(hand) < 17:
        card = draw_card(deck, hand)
        print(f"Dealer trekt: {card}")
        show_hand("Dealer hand", hand)


def determine_payout(player_value, dealer_value, bet):
    """Bereken de uitbetaling volgens de opdracht."""
    if player_value > 21:
        print("Je hebt meer dan 21. De dealer wint.")
        return Decimal("0.00")
    if dealer_value > 21:
        print("De dealer heeft meer dan 21. Je wint!")
        return bet * 2
    if player_value > dealer_value:
        print("Je wint van de dealer!")
        payout = bet * Decimal("1.5")
        return payout.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if player_value == dealer_value:
        print("Gelijkspel. Je krijgt je inzet terug.")
        return bet

    print("De dealer wint. Je verliest je inzet.")
    return Decimal("0.00")


def play_blackjack(balance, on_round_end=None, player_name=None):
    """Speel blackjack en geef na afloop het bijgewerkte saldo terug.

    Roep een eventuele callback aan met het saldo na de gespeelde ronde.
    """
    print("\nCasino de Gouden Driehoek - blackjack")
    print("-" * 40)
    if player_name is not None:
        print(f"Ingelogd als: {player_name}")
    print(f"Huidig saldo: € {balance:.2f}")
    if balance <= 0:
        print("Je speelsaldo is op.")
        return balance

    bet = ask_for_bet(balance)
    if bet is None:
        return balance
    balance -= bet
    print(f"Je inzet: € {bet:.2f}")

    deck = create_deck()
    player_hand = []
    dealer_hand = []
    draw_card(deck, player_hand)
    draw_card(deck, player_hand)
    draw_card(deck, dealer_hand)
    draw_card(deck, dealer_hand)

    show_hand("Jouw hand", player_hand)
    show_hand("Dealer hand", dealer_hand, hide_card=True)
    print(f"Jouw totaal: {calculate_hand_value(player_hand)}")
    play_player_turn(deck, player_hand)

    player_value = calculate_hand_value(player_hand)
    if player_value > 21:
        show_hand("Dealer hand", dealer_hand)
    else:
        play_dealer_turn(deck, dealer_hand)

    dealer_value = calculate_hand_value(dealer_hand)
    print(f"Jouw totaal: {player_value}")
    print(f"Dealer totaal: {dealer_value}")
    payout = determine_payout(player_value, dealer_value, bet)
    balance += payout
    if on_round_end is not None:
        on_round_end(balance)
    print(f"Je krijgt € {payout:.2f} terug.")
    print(f"Nieuw saldo: € {balance:.2f}")
    return balance
