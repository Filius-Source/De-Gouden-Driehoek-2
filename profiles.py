"""Beheer spelers, aanmelding, saldi en gespeelde spellen."""

import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from tempfile import NamedTemporaryFile

MIN_AGE = 18
PROFILES_FILE = Path(__file__).with_name("players.json")
players = {}
current_player = None


class ProfileStorageError(Exception):
    """Het profielbestand kan niet veilig gelezen of bewaard worden."""


def normalize_name(name):
    """Verwijder overtollige spaties en normaliseer hoofdletters."""
    return " ".join(name.split()).title()


def ask_name(question):
    """Vraag een naam met alleen letters en spaties."""
    while True:
        name = normalize_name(input(question))
        if name.replace(" ", "").isalpha():
            return name
        print("Vul een naam in met alleen letters en spaties.")


def ask_full_name():
    """Vraag de voornaam en achternaam en voeg ze samen."""
    first_name = ask_name("Wat is je voornaam? ")
    last_name = ask_name("Wat is je achternaam? ")
    return normalize_name(f"{first_name} {last_name}")


def find_player_name(name):
    """Zoek een bestaande naam zonder verschil in hoofdletters."""
    normalized_name = normalize_name(name).casefold()
    for player_name in players:
        if normalize_name(player_name).casefold() == normalized_name:
            return player_name
    return None


def calculate_age(birthdate):
    """Bereken de leeftijd bij een geboortedatum als dd-mm-jjjj."""
    birthdate = datetime.strptime(birthdate, "%d-%m-%Y").date()
    today = date.today()
    age = today.year - birthdate.year
    if (today.month, today.day) < (birthdate.month, birthdate.day):
        age -= 1
    return age


def check_age(birthdate):
    """Vraag geldige datums opnieuw en weiger minderjarige spelers."""
    while True:
        birthdate = birthdate.strip()
        try:
            parsed_date = datetime.strptime(birthdate, "%d-%m-%Y").date()
            if parsed_date.strftime("%d-%m-%Y") != birthdate:
                raise ValueError
            if parsed_date > date.today():
                raise ValueError
            age = calculate_age(birthdate)
        except ValueError:
            print(
                "Ongeldige geboortedatum. Gebruik dd-mm-jjjj en kies "
                "een datum die niet in de toekomst ligt."
            )
            birthdate = input("Wat is je geboortedatum? (dd-mm-jjjj) ")
            continue

        if age < MIN_AGE:
            print(
                f"Je moet minstens {MIN_AGE} jaar zijn. "
                "Er is geen account aangemaakt."
            )
            return None
        return birthdate


def ask_gender():
    """Vraag M, V of N en geef de gekozen hoofdletter terug."""
    while True:
        gender = input("Wat is je geslacht? (M, V of N voor non-binair) ")
        gender = gender.strip().upper()
        if gender in ("M", "V", "N"):
            return gender
        print("Ongeldige invoer. Kies M, V of N.")


def determine_salutation(name, gender):
    """Geef de aanspreekvorm met de opgegeven naam terug."""
    if gender == "M":
        return "meneer " + name
    if gender == "V":
        return "mevrouw " + name
    return name


def ask_startbudget():
    """Vraag een niet-negatief eurobedrag en rond af op centen."""
    while True:
        budget_input = input("Wat is je startbudget (€)? ")
        budget_input = budget_input.strip().replace(",", ".")
        try:
            startbudget = Decimal(budget_input)
            if not startbudget.is_finite() or startbudget < 0:
                raise InvalidOperation
            return startbudget.quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        except InvalidOperation:
            print("Vul een geldig bedrag vanaf 0 in, bijvoorbeeld 25,50.")


def ask_password():
    """Vraag een niet-leeg wachtwoord voor een nieuw profiel."""
    while True:
        password = input("Kies een wachtwoord: ")
        if password.strip():
            return password
        print("Het wachtwoord mag niet leeg zijn.")


def verify_password(name):
    """Controleer toegang; geef None terug als de speler annuleert."""
    profile = players[name]
    stored_password = profile.get("wachtwoord")
    if not stored_password or not stored_password.strip():
        print("Dit account heeft nog geen wachtwoord.")
        birthdate = input(
            "Bevestig je geboortedatum (dd-mm-jjjj, 0 = annuleren): "
        ).strip()
        if birthdate == "0":
            print("Aanmelden geannuleerd.")
            return None
        if birthdate != profile["geboortedatum"]:
            print("De geboortedatum komt niet overeen met het profiel.")
            return False
        had_password = "wachtwoord" in profile
        profile["wachtwoord"] = ask_password()
        try:
            save_players()
        except ProfileStorageError:
            if had_password:
                profile["wachtwoord"] = stored_password
            else:
                del profile["wachtwoord"]
            raise
        print("Je wachtwoord is opgeslagen.")
        return True

    password = input(f"Wachtwoord voor {name} (0 = annuleren): ")
    if password == stored_password:
        return True
    if password == "0":
        print("Aanmelden geannuleerd.")
        return None
    print("Onjuist wachtwoord. Het account is niet geopend.")
    return False


def create_profile(name, birthdate, gender, balance, password):
    """Maak een profiel met een lege dictionary voor de spellen."""
    return {
        "naam": name,
        "geboortedatum": birthdate,
        "gender": gender,
        "saldo": balance,
        "gespeelde_spellen": {},
        "wachtwoord": password,
    }


def create_start_players():
    """Maak drie volwassen voorbeeldspelers met eigen profielen."""
    return {
        "Nora De Vries": create_profile(
            "Nora De Vries", "14-05-1994", "V", Decimal("50.00"), "nora123"
        ),
        "Milan Jansen": create_profile(
            "Milan Jansen", "20-08-1990", "M", Decimal("100.00"), "milan123"
        ),
        "Sofie Bakker": create_profile(
            "Sofie Bakker", "03-11-1996", "V", Decimal("75.00"), "sofie123"
        ),
    }


def calculate_balance(startbudget, total_cost):
    """Trek de vaste kosten uit main af van het startbudget."""
    return startbudget - total_cost


def show_welcome_message(startbudget, balance, salutation):
    """Toon het startbudget, de afgetrokken kosten en het speelsaldo."""
    print("\nCasino de Gouden Driehoek")
    print("-" * 40)
    print(f"Welkom, {salutation}")
    print(f"\nStartbudget:   € {startbudget:.2f}")
    print(f"Vaste kosten:  € {startbudget - balance:.2f}")
    print(f"Saldo:         € {balance:.2f}")
    if balance <= 0:
        print("Je budget is te laag om te spelen.")
    else:
        print("Je hebt nog genoeg budget om te spelen.")


def create_account(total_cost, name=None):
    """Maak na de leeftijdscheck een nieuw account en activeer het."""
    global current_player

    if name is None:
        print("\nNieuw account")
        name = ask_full_name()
    else:
        name = normalize_name(name)
        if not name.replace(" ", "").isalpha():
            print("Vul een naam in met alleen letters en spaties.")
            return False

    if find_player_name(name) is not None:
        print("Dit account bestaat al. Gebruik wissel account.")
        return False

    birthdate = check_age(input("Wat is je geboortedatum? (dd-mm-jjjj) "))
    if birthdate is None:
        return False

    gender = ask_gender()
    startbudget = ask_startbudget()
    password = ask_password()
    balance = calculate_balance(startbudget, total_cost)
    players[name] = create_profile(name, birthdate, gender, balance, password)
    try:
        save_players()
    except ProfileStorageError:
        del players[name]
        raise
    current_player = name
    salutation = determine_salutation(name, gender)
    show_welcome_message(startbudget, balance, salutation)
    return True


def initialize_player(total_cost):
    """Meld een bestaande speler aan of maak een nieuw profiel."""
    global players
    global current_player

    # Laad eenmaal; opnieuw aanmelden behoudt de ingelezen gegevens.
    if not players:
        players = load_players()

    print("\nAanmelden bij Casino de Gouden Driehoek")
    requested_name = ask_full_name()
    name = find_player_name(requested_name)
    if name is None:
        print(f"Er bestaat nog geen account voor {requested_name}.")
        return create_account(total_cost, requested_name)

    while True:
        verified = verify_password(name)
        if verified is None:
            return False
        if verified:
            break
        print("De controle is niet geslaagd. Probeer opnieuw.")

    save_players()
    current_player = name
    print("\nCasino de Gouden Driehoek")
    print("-" * 40)
    print(f"Welkom terug, {get_current_salutation()}!")
    print(f"Huidig saldo: € {get_current_balance():.2f}")
    return True


def show_account():
    """Toon het actieve profiel, speltellingen en spelers."""
    print("\nCasino de Gouden Driehoek - account")
    print("-" * 40)
    if current_player is None:
        print("Er is geen speler ingelogd.")
        return

    profile = players[current_player]
    played_games = get_played_games()
    show_current_player()
    print(f"Geboortedatum: {profile['geboortedatum']}")
    print(f"Gender: {profile['gender']}")
    print(f"Saldo: € {profile['saldo']:.2f}")
    if played_games:
        favorite = max(played_games, key=played_games.get)
        print(f"Favoriete spel: {favorite}")
        print("Gespeelde spellen:")
        for game_name, count in played_games.items():
            print(f"- {game_name}: {count} keer")
    else:
        print("Favoriete spel: nog geen")
        print("Gespeelde spellen: nog geen")
    print(f"\nUnieke gespeelde spellen: {list(played_games.keys())}")
    print(f"Beschikbare spelers: {list(players.keys())}")


def show_all_players():
    """Toon van ieder profiel de naam en het saldo."""
    print("\nAlle spelers")
    print("-" * 40)
    show_current_player()
    for name, profile in players.items():
        print(f"- {name}: saldo € {profile['saldo']:.2f}")


def switch_account():
    """Wissel pas na een geslaagde wachtwoordcontrole van profiel."""
    global current_player

    print("\nNaar welk account wil je wisselen?")
    name = find_player_name(ask_full_name())
    if name is None:
        print("Dit account bestaat niet.")
        return False
    if not verify_password(name):
        return False
    current_player = name
    print(f"Je bent nu ingelogd als {name}.")
    return True


def remove_account(total_cost):
    """Verwijder een profiel en meld de actieve speler opnieuw aan."""
    global current_player

    print("\nWelk account wil je verwijderen?")
    name = find_player_name(ask_full_name())
    if name is None:
        print("Dit account bestaat niet.")
        return False
    if len(players) == 1:
        print("Het laatste account mag niet verwijderd worden.")
        return False

    previous_players = players.copy()
    del players[name]
    try:
        save_players()
    except ProfileStorageError:
        players.clear()
        players.update(previous_players)
        raise
    print(f"Account {name} is verwijderd.")
    if name == current_player:
        current_player = None
        print("Je bent uitgelogd. Meld je opnieuw aan.")
        while not initialize_player(total_cost):
            print("Meld je aan met een bestaand of nieuw volwassen profiel.")
    return True


def get_current_player_name():
    """Geef de spelersnaam terug, of None als niemand is ingelogd."""
    return current_player


def show_current_player():
    """Toon wie momenteel is ingelogd."""
    name = get_current_player_name()
    print(f"Ingelogd als: {name if name is not None else 'niemand'}")


def get_current_balance():
    """Geef het saldo van de actieve speler terug."""
    return players[current_player]["saldo"]


def update_current_balance(balance):
    """Bewaar het nieuwe saldo in het actieve profiel."""
    players[current_player]["saldo"] = balance


def save_current_balance(balance):
    """Sla het saldo op en herstel het oude saldo bij een opslagfout."""
    previous_balance = get_current_balance()
    update_current_balance(balance)

    try:
        save_players()
    except ProfileStorageError:
        update_current_balance(previous_balance)
        raise


def get_current_salutation():
    """Geef de aanspreekvorm van de actieve speler terug."""
    profile = players[current_player]
    return determine_salutation(profile["naam"], profile["gender"])


def get_played_games():
    """Kopieer de speltellingen van de actieve speler."""
    return players[current_player]["gespeelde_spellen"].copy()


def register_played_game(game_name):
    """Registreer een spel of verhoog de bestaande speltelling."""
    played_games = players[current_player]["gespeelde_spellen"]
    if game_name in played_games:
        played_games[game_name] += 1
    else:
        played_games[game_name] = 1


def record_game_result(game_name, balance):
    """Bewaar saldo en speltelling samen; herstel ze bij een opslagfout."""
    previous_balance = get_current_balance()
    previous_played_games = get_played_games()
    update_current_balance(balance)
    register_played_game(game_name)
    try:
        save_players()
    except ProfileStorageError:
        update_current_balance(previous_balance)
        played_games = players[current_player]["gespeelde_spellen"]
        played_games.clear()
        played_games.update(previous_played_games)
        raise


def _unique_json_object(pairs):
    """Weiger dubbele JSON-sleutels om gegevensverlies te voorkomen."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ProfileStorageError(f"Dubbele sleutel in JSON: {key}.")
        result[key] = value
    return result


def _reject_json_constant(value):
    """Weiger NaN en Infinity: dit zijn geen geldige JSON-getallen."""
    raise ProfileStorageError(f"Ongeldig JSON-getal: {value}.")


def _decode_players(data):
    """Controleer opgeslagen profielen en herstel Decimal-saldi."""
    if not isinstance(data, dict) or not data:
        raise ProfileStorageError("Het profielbestand bevat geen spelers.")

    required_fields = {
        "naam", "geboortedatum", "gender", "saldo", "gespeelde_spellen"
    }
    loaded_players = {}
    known_names = set()
    for name, profile in data.items():
        if not isinstance(name, str) or not name.strip():
            raise ProfileStorageError("Een profiel heeft geen geldige naam.")
        if name != " ".join(name.split()):
            raise ProfileStorageError(f"Ongeldige spaties in naam: {name}.")
        if name.casefold() in known_names:
            raise ProfileStorageError(f"Dubbele spelersnaam: {name}.")
        known_names.add(name.casefold())
        if not isinstance(profile, dict):
            raise ProfileStorageError(f"Ongeldig profiel voor {name}.")
        if not required_fields.issubset(profile):
            raise ProfileStorageError(f"Onvolledig profiel voor {name}.")
        if profile["naam"] != name:
            raise ProfileStorageError(f"Profielnaam klopt niet voor {name}.")

        birthdate = profile["geboortedatum"]
        if not isinstance(birthdate, str):
            raise ProfileStorageError(f"Ongeldige geboortedatum: {name}.")
        try:
            parsed_date = datetime.strptime(birthdate, "%d-%m-%Y").date()
        except ValueError as error:
            raise ProfileStorageError(
                f"Ongeldige geboortedatum voor {name}."
            ) from error
        if (
                parsed_date.strftime("%d-%m-%Y") != birthdate
                or parsed_date > date.today()
        ):
            raise ProfileStorageError(f"Ongeldige geboortedatum: {name}.")
        if profile["gender"] not in ("M", "V", "N"):
            raise ProfileStorageError(f"Ongeldig gender voor {name}.")

        balance_text = profile["saldo"]
        if not isinstance(balance_text, str):
            raise ProfileStorageError(f"Het saldo van {name} moet tekst zijn.")
        try:
            balance = Decimal(balance_text)
        except InvalidOperation as error:
            raise ProfileStorageError(
                f"Ongeldig saldo voor {name}."
            ) from error
        if not balance.is_finite():
            raise ProfileStorageError(f"Ongeldig saldo voor {name}.")

        played_games = profile["gespeelde_spellen"]
        if not isinstance(played_games, dict):
            raise ProfileStorageError(f"Ongeldige speltellingen: {name}.")
        for game_name, count in played_games.items():
            if not isinstance(game_name, str) or not game_name.strip():
                raise ProfileStorageError(f"Ongeldige spelnaam voor {name}.")
            if type(count) is not int or count < 1:
                raise ProfileStorageError(f"Ongeldige speltelling: {name}.")

        password = profile.get("wachtwoord")
        if password is not None and not isinstance(password, str):
            raise ProfileStorageError(f"Ongeldig wachtwoord voor {name}.")
        loaded_players[name] = {**profile, "saldo": balance}
    return loaded_players


def load_players():
    """Lees profielen; laad demos als het bestand ontbreekt."""
    try:
        content = PROFILES_FILE.read_text(encoding="utf-8")
    except FileNotFoundError:
        return create_start_players()
    except (OSError, UnicodeError) as error:
        raise ProfileStorageError(
            f"Het profielbestand kan niet gelezen worden: {error}"
        ) from error

    try:
        data = json.loads(
            content,
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
        )
    except (ValueError, RecursionError) as error:
        raise ProfileStorageError(
            "Het profielbestand bevat ongeldige JSON."
        ) from error
    return _decode_players(data)


def save_players():
    """Bewaar profielen atomair met exacte saldi als JSON-tekst."""
    temporary_path = None
    try:
        if not isinstance(players, dict):
            raise ProfileStorageError("Er is geen geldige spelersdictionary.")
        data = {
            name: {**profile, "saldo": str(profile["saldo"])}
            for name, profile in players.items()
        }
        _decode_players(data)
        content = json.dumps(
            data, ensure_ascii=False, indent=4, allow_nan=False
        )
        with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=PROFILES_FILE.parent,
                prefix=f".{PROFILES_FILE.name}.",
                suffix=".tmp",
                delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(content + "\n")
        temporary_path.replace(PROFILES_FILE)
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as error:
        raise ProfileStorageError(
            f"De profielen kunnen niet bewaard worden: {error}"
        ) from error
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass
