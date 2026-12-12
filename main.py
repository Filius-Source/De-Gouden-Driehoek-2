"""Verbind de casino menus met spellen en spelersprofielen."""

from decimal import Decimal
from functools import partial

import profiles
from games.blackjack import play_blackjack
from games.fruitmachine import play_fruitmachine
from games.roulette import play_roulette

# Toegang: € 5,00. Drankje: € 2,50. Chips omwisselen: € 2,00.
TOTAL_COST = Decimal("5.00") + Decimal("2.50") + Decimal("2.00")


def show_main_menu():
    """Toon de vier keuzes van het hoofdmenu."""
    print("\nCasino de Gouden Driehoek - hoofdmenu")
    print("-" * 40)
    profiles.show_current_player()
    print("1. Spellen")
    print("2. Saldo")
    print("3. Account")
    print("0. Stop")


def show_games_menu():
    """Toon de beschikbare spellen en de keuze om terug te gaan."""
    print("\nCasino de Gouden Driehoek - spellen")
    print("-" * 40)
    profiles.show_current_player()
    print("1. Fruitmachine")
    print("2. Roulette")
    print("3. Blackjack")
    print("0. Terug")


def play_games():
    """Speel en registreer elke ronde voor het actieve profiel."""
    while True:
        show_games_menu()
        balance = profiles.get_current_balance()
        show_balance()
        choice = input("Kies een spel: ").strip()

        if choice == "0":
            return
        if choice not in ("1", "2", "3"):
            print("Ongeldige keuze. Kies 0, 1, 2 of 3.")
            continue
        if balance <= 0:
            print("Je speelsaldo is op. Kies een ander account om te spelen.")
            continue

        salutation = profiles.get_current_salutation()
        # partial vult de spelnaam in; het spel geeft het saldo door.
        if choice == "1":
            play_fruitmachine(
                balance,
                salutation,
                on_round_end=partial(
                    profiles.record_game_result, "fruitmachine",
                ),
                player_name=profiles.get_current_player_name(),
            )
        elif choice == "2":
            play_roulette(
                balance,
                salutation,
                on_round_end=partial(profiles.record_game_result, "roulette"),
                player_name=profiles.get_current_player_name(),
            )
        else:
            play_blackjack(
                balance,
                on_round_end=partial(profiles.record_game_result, "blackjack"),
                player_name=profiles.get_current_player_name(),
            )


def show_balance():
    """Toon het saldo van de huidige speler."""
    balance = profiles.get_current_balance()
    print(f"Huidig saldo: € {balance:.2f}")


def ask_transaction_amount():
    """Vraag een positief bedrag in euro's met maximaal twee decimalen."""
    while True:
        amount_input = input("Bedrag in euro's (0 = annuleren): ")
        amount_input = amount_input.strip().replace(",", ".")

        try:
            if not amount_input.replace(".", "", 1).isdigit():
                raise InvalidOperation

            amount = Decimal(amount_input)
            if not amount.is_finite() or amount < 0:
                raise InvalidOperation

            if amount.as_tuple().exponent < -2:
                raise InvalidOperation

            return amount.quantize(Decimal("0.01"))
        except InvalidOperation:
            print("Vul een geldig bedrag in, bijvoorbeeld 25,50.")


def balance_menu():
    """Laat de actieve speler het saldo inzien en wijzigen."""
    while True:
        balance = profiles.get_current_balance()

        print("\nCasino de Gouden Driehoek - saldo")
        print("-" * 40)
        print(f"Huidig saldo: € {balance:.2f}")
        print("1. Geld inleggen")
        print("2. Geld laten uitbetalen")
        print("0. Terug naar hoofdmenu")

        choice = input("Kies een optie: ").strip()

        if choice == "0":
            return

        if choice not in ("1", "2"):
            print("Ongeldige keuze. Kies 0, 1 of 2.")
            continue

        amount = ask_transaction_amount()

        if amount == 0:
            print("Transactie geannuleerd.")
            continue

        if choice == "1":
            new_balance = balance + amount
        else:
            if amount > balance:
                print("Onvoldoende saldo voor deze uitbetaling.")
                continue
            new_balance = balance - amount

        try:
            profiles.save_current_balance(new_balance)
        except profiles.ProfileStorageError as error:
            print(f"Transactie niet opgeslagen: {error}")
            continue

        if choice == "1":
            print(f"€ {amount:.2f} is toegevoegd aan je saldo.")
        else:
            print(f"€ {amount:.2f} is uitbetaald.")

        print(f"Nieuw saldo: € {new_balance:.2f}")


def show_account_menu():
    """Toon het actieve profiel en beheer de beschikbare spelers."""
    while True:
        profiles.show_account()
        print("\n1. Toon alle accounts")
        print("2. Nieuw account")
        print("3. Wissel account")
        print("4. Verwijder account")
        print("0. Terug")
        choice = input("Kies een accountoptie: ").strip()

        if choice == "1":
            profiles.show_all_players()
        elif choice == "2":
            profiles.create_account(TOTAL_COST)
        elif choice == "3":
            profiles.switch_account()
        elif choice == "4":
            profiles.remove_account(TOTAL_COST)
        elif choice == "0":
            return
        else:
            print("Ongeldige keuze. Kies 0, 1, 2, 3 of 4.")


def main():
    """Meld een speler aan en verwerk de keuzes in het hoofdmenu."""
    try:
        if not profiles.initialize_player(TOTAL_COST):
            return

        while True:
            balance = profiles.get_current_balance()
            salutation = profiles.get_current_salutation()

            show_main_menu()
            print(f"Huidig saldo: € {balance:.2f}")
            choice = input("Kies een optie: ").strip()

            if choice == "1":
                if balance <= 0:
                    print("Je hebt onvoldoende saldo om te spelen.")
                    continue

                balance = play_games(balance, salutation)
                profiles.save_current_balance(balance)
            elif choice == "2":
                balance_menu()
            elif choice == "3":
                profiles.show_account()
            elif choice == "0":
                print(f"Eindsaldo: € {balance:.2f}")
                break
            else:
                print("Ongeldige keuze. Kies 0, 1, 2 of 3.")
    except profiles.ProfileStorageError as error:
        print(f"Het programma stopt vanwege een opslagfout: {error}")


if __name__ == "__main__":
    try:
        main()

    except profiles.ProfileStorageError as error:
        print(f"De profielgegevens konden niet worden verwerkt: {error}")
