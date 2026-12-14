"""Speel fruitmachine en meld afgeronde rondes aan het spellenmenu."""

import random
from decimal import Decimal

from games.inzet import ask_for_bet


def determine_rolls(round_number):
    """Toon het rondenummer en kies drie willekeurige symbolen."""
    print(f"Ronde {round_number}")
    symbols = ("kers", "citroen", "ster")
    rol1 = random.choice(symbols)
    rol2 = random.choice(symbols)
    rol3 = random.choice(symbols)
    return rol1, rol2, rol3


def determine_payout(rol1, rol2, rol3, inzet):
    """Geef de uitbetaling voor de drie symbolen terug."""
    if rol1 == rol2 and rol2 == rol3:
        return inzet * 3
    elif rol1 == rol2 or rol1 == rol3 or rol2 == rol3:
        return inzet
    else:
        return Decimal("0.00")


def play_fruitmachine(
    balance, salutation="", on_round_end=None, player_name=None
):
    """Speel tot stoppen of een leeg saldo en geef het saldo terug.

    Roep de eventuele callback aan met het saldo na elke ronde.
    """
    round_number = 1

    while True:
        print("\nCasino de Gouden Driehoek - fruitmachine")
        print("-" * 40)
        if player_name is not None:
            print(f"Ingelogd als: {player_name}")
        if salutation:
            print(f"Welkom bij de fruitmachine, {salutation}!")
        print(f"Huidig saldo: € {balance:.2f}")

        if balance <= 0:
            print("Je speelsaldo is op.")
            return balance

        choice = input(
            "Druk op enter om te spelen of typ stop om terug te gaan: "
        )
        choice = choice.strip().lower()

        if choice == "stop":
            return balance
        elif choice != "":
            print("Druk op enter of typ stop.")
            continue

        stake = ask_for_bet(balance)
        if stake is None:
            return balance
        balance = balance - stake

        rol1, rol2, rol3 = determine_rolls(round_number)
        print(f"Rollen: {rol1} | {rol2} | {rol3}")
        payout = determine_payout(rol1, rol2, rol3, stake)

        if payout > 0:
            balance = balance + payout
            if rol1 == rol2 and rol2 == rol3:
                print(f"Drie dezelfde! Je krijgt € {payout:.2f} terug.")
            else:
                print(
                    "Twee dezelfde! Je krijgt je inzet van "
                    f"€ {payout:.2f} terug."
                )
        else:
            print(f"Geen match. Je verliest € {stake:.2f}.")

        if on_round_end is not None:
            on_round_end(balance)
        print(f"Nieuw saldo: € {balance:.2f}")
        round_number = round_number + 1
