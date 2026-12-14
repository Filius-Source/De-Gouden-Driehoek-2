from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def ask_for_bet(balance):
    """Vraag een inzet binnen het saldo; geef None bij annuleren terug."""
    while True:
        bet_input = input("Hoeveel wil je inzetten? (0 = terug) € ")
        bet_input = bet_input.strip().lower()
        if bet_input == "stop":
            print("Inzet geannuleerd.")
            return None
        bet_input = bet_input.replace(",", ".")

        try:
            stake = Decimal(bet_input)
        except InvalidOperation:
            print("Vul een geldig bedrag in, bijvoorbeeld 2,50.")
            continue

        # NaN en Infinity zijn geen bruikbare geldbedragen.
        if not stake.is_finite() or stake < 0:
            print("Je inzet moet een geldig bedrag hoger dan 0 zijn.")
            continue

        if stake == 0:
            print("Inzet geannuleerd.")
            return None

        if stake > balance:
            print("Je inzet mag niet hoger zijn dan je speelsaldo.")
            continue

        try:
            stake = stake.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except InvalidOperation:
            print(
                "Deze inzet kan niet worden verwerkt. Kies een lager bedrag."
            )
            continue

        if stake <= 0:
            print("Je inzet moet na afronding minstens € 0,01 zijn.")
            continue

        if stake > balance:
            print("Je inzet mag na afronding niet hoger zijn dan je speelsaldo.")
            continue

        return stake
