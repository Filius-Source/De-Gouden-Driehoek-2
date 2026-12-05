from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from games.blackjack import play_blackjack
from games.fruitmachine import play_fruitmachine
from games.roulette import play_roulette


# Toegang: € 5,00. Drankje: € 2,50. Chips omwisselen: € 2,00.
TOTAL_COST = Decimal("5.00") + Decimal("2.50") + Decimal("2.00")


def ask_name(question):
    """Vraag een naam met alleen letters en spaties en geef deze terug."""
    while True:
        name = input(question).strip()
        name_without_spaces = name.replace(" ", "")

        if name_without_spaces.isalpha():
            name = name[:1].upper() + name[1:]
            return name

        print("Vul een naam in met alleen letters en spaties.")


def calculate_age(birthdate):
    """Bereken de leeftijd aan de hand van een geboortedatum als dd-mm-jjjj."""
    birthdate = datetime.strptime(birthdate, "%d-%m-%Y").date()
    today = date.today()
    age = today.year - birthdate.year

    # Trek een jaar af als de verjaardag dit jaar nog moet komen.
    today_month_day = (today.month, today.day)
    birthday_month_day = (birthdate.month, birthdate.day)
    if today_month_day < birthday_month_day:
        age = age - 1

    return age


def check_age(birthdate):
    """Controleer de datum en leeftijd; geef de datum terug vanaf 18 jaar."""
    while True:
        birthdate = birthdate.strip()

        try:
            # Dag en maand: twee cijfers. Jaar: vier cijfers. Twee streepjes.
            if len(birthdate) != 10:
                raise ValueError
            age = calculate_age(birthdate)
        except ValueError:
            print(
                "Ongeldige datum. Gebruik dd-mm-jjjj, bijvoorbeeld 14-11-2000."
            )
            birthdate = input("Wat is je geboortedatum? (dd-mm-jjjj) ")
            continue

        if age < 18:
            print(
                "Sorry, maar je bent nog niet oud genoeg. "
                "Kom terug als je 18 bent."
            )
            raise SystemExit

        return birthdate


def ask_gender():
    """Vraag M, V of N en geef de gekozen letter als hoofdletter terug."""
    while True:
        gender = input("Wat is je geslacht? (M, V of N voor non-binair) ")
        gender = gender.strip()
        gender = gender.upper()

        if gender in ("M", "V", "N"):
            return gender

        print("Ongeldige invoer. Kies M, V of N.")


def determine_salutation(name, gender):
    """Geef de aanspreekvorm met de opgegeven naam terug."""
    if gender == "M":
        return "meneer " + name
    elif gender == "V":
        return "mevrouw " + name
    else:
        return name


def ask_startbudget():
    """Vraag een geldig startbudget en geef het afgeronde bedrag terug."""
    while True:
        budget_input = input("Wat is je startbudget (€)? ")
        budget_input = budget_input.strip()
        budget_input = budget_input.replace(",", ".")
        budget_without_dot = budget_input.replace(".", "", 1)

        if not budget_without_dot.isdigit():
            print("Vul een geldig eurobedrag in, bijvoorbeeld 25,50.")
            continue

        try:
            startbudget = Decimal(budget_input)
            startbudget = startbudget.quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        except InvalidOperation:
            print("Vul een geldig eurobedrag in, bijvoorbeeld 25,50.")
            continue

        return startbudget


def calculate_balance(startbudget):
    """Trek de vaste kosten en de op centen afgeronde belasting van 5% af."""
    tax = startbudget * Decimal("0.05")
    tax = tax.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    balance = startbudget - TOTAL_COST - tax
    return balance


def show_welcome_message(startbudget, balance, salutation):
    """Toon de begroeting, het startbudget, de totale kosten en het saldo."""
    total_cost = startbudget - balance

    print("\nCasino de Gouden Driehoek")
    print("-" * 40)
    print(f"Welkom, {salutation}")
    print(f"\nStartbudget:   € {startbudget:.2f}")
    print(f"Totale kosten: € {total_cost:.2f}")
    print(f"Saldo:         € {balance:.2f}")

    if balance <= 0:
        print("Je budget is te laag om te spelen.")
    else:
        print("Je hebt nog genoeg budget om te spelen.")


def show_main_menu():
    """Toon de vier keuzes van het hoofdmenu."""
    print("\nCasino de Gouden Driehoek - hoofdmenu")
    print("-" * 40)
    print("1. Spellen")
    print("2. Saldo")
    print("3. Account")
    print("0. Stop")


def show_games_menu():
    """Toon de beschikbare spellen en de keuze om terug te gaan."""
    print("\nCasino de Gouden Driehoek - spellen")
    print("-" * 40)
    print("1. Fruitmachine")
    print("2. Roulette")
    print("3. Blackjack")
    print("0. Terug")


def play_games(balance, salutation):
    """Laat de speler een spel kiezen en geef het bijgewerkte saldo terug."""
    while True:
        show_games_menu()
        show_balance(balance)
        choice = input("Kies een spel: ").strip()

        if choice == "1":
            balance = play_fruitmachine(balance, salutation)
        elif choice == "2":
            balance = play_roulette(balance, salutation)
        elif choice == "3":
            balance = play_blackjack(balance)
        elif choice == "0":
            return balance
        else:
            print("Ongeldige keuze. Kies 0, 1, 2 of 3.")


def show_balance(balance):
    """Toon het huidige saldo van de speler."""
    print(f"Huidig saldo: € {balance:.2f}")


def show_account(name, birthdate, salutation):
    """Toon de naam, aanspreekvorm, geboortedatum en berekende leeftijd."""
    print("\nAccount")
    print("-" * 40)
    print(f"Naam: {name}")
    print(f"Aanspreekvorm: {salutation}")
    print(f"Geboortedatum: {birthdate}")
    print(f"Leeftijd: {calculate_age(birthdate)} jaar")


def main():
    """Vraag de spelersgegevens en laat de speler de menu's gebruiken."""
    first_name = ask_name("Wat is je voornaam: ")
    last_name = ask_name("Wat is je achternaam: ")
    name = first_name + " " + last_name
    birthdate = check_age(input("Wat is je geboortedatum? (dd-mm-jjjj) "))
    gender = ask_gender()

    if gender in ("M", "V"):
        salutation = determine_salutation(last_name, gender)
    else:
        salutation = determine_salutation(name, gender)

    startbudget = ask_startbudget()
    balance = calculate_balance(startbudget)
    show_welcome_message(startbudget, balance, salutation)

    if balance <= 0:
        return

    while True:
        show_main_menu()
        show_balance(balance)
        choice = input("Kies een optie: ").strip()

        if choice == "1":
            balance = play_games(balance, salutation)
        elif choice == "2":
            show_balance(balance)
        elif choice == "3":
            show_account(name, birthdate, salutation)
        elif choice == "0":
            print(f"Eindsaldo: € {balance:.2f}")
            break
        else:
            print("Ongeldige keuze. Kies 0, 1, 2 of 3.")


if __name__ == "__main__":
    main()
