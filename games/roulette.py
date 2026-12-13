"""Speel roulette en meld iedere afgeronde ronde aan het spellenmenu."""

from games.inzet import ask_for_bet


def show_roulette_options():
    """Toon de vier inzetmogelijkheden en de keuze om te stoppen."""
    print("1. Rood")
    print("2. Zwart")
    print("3. Even")
    print("4. Oneven")
    print("0. Stop")


def determine_result(spin):
    """Bepaal kleur en even/oneven volgens de bestaande regels."""
    odd_even = "oneven"
    if spin % 2 == 0:
        odd_even = "even"

    # In deze opdrachtvariant telt 0 als zwart en even.
    color = "zwart"
    if spin <= 18 and odd_even == "oneven":
        color = "rood"
    elif spin > 18 and odd_even == "even":
        color = "rood"

    return color, odd_even


def determine_win(choice, color, odd_even):
    """Controleer of de gekozen kleur of even/oneven overeenkomt."""
    if choice == "1" and color == "rood":
        return True
    elif choice == "2" and color == "zwart":
        return True
    elif choice == "3" and odd_even == "even":
        return True
    elif choice == "4" and odd_even == "oneven":
        return True
    else:
        return False


def play_roulette(
    balance, salutation="", on_round_end=None, player_name=None
):
    """Speel roulette en geef bij stoppen het bijgewerkte saldo terug.

    Roep de eventuele callback aan met het saldo na elke ronde.
    """
    if salutation:
        print(f"\nWelkom bij roulette, {salutation}!")
    round_number = 1

    while True:
        if balance <= 0:
            print("Je speelsaldo is op.")
            break

        print("\nCasino de Gouden Driehoek - roulette")
        print("-" * 40)
        if player_name is not None:
            print(f"Ingelogd als: {player_name}")
        print(f"Huidig saldo: € {balance:.2f}")
        show_roulette_options()
        choice = input("Kies een optie (0 t/m 4): ").strip()

        if choice == "0":
            break

        if choice not in ("1", "2", "3", "4"):
            print("Ongeldige keuze. Kies 0, 1, 2, 3 of 4.")
            continue

        stake = ask_for_bet(balance)
        if stake is None:
            break
        balance = balance - stake

        # Alleen een gespeelde ronde telt mee voor de bestaande berekening.
        spin = (round_number * 7) % 37
        round_number = round_number + 1
        color, odd_even = determine_result(spin)
        print(f"Het balletje landt op {spin}: {color}, {odd_even}.")

        if determine_win(choice, color, odd_even):
            payout = stake * 2
            balance = balance + payout
            print(f"Gewonnen! Je winst is € {stake:.2f}.")
            print(f"Je krijgt € {payout:.2f} terug (inleg + winst).")
        else:
            print(f"Verloren. Je verliest je inzet van € {stake:.2f}.")

        if on_round_end is not None:
            on_round_end(balance)
        print(f"Nieuw saldo: € {balance:.2f}")

    print(f"Je verlaat roulette met € {balance:.2f}.")
    return balance
