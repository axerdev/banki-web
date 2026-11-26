import base64
from getpass import getpass
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django_otp.plugins.otp_totp.models import TOTPDevice


class Command(BaseCommand):
    help = "Meglévő admin TOTP-eszközének regisztrálása szerverkonzolról. Soha nincs webes 2FA-megkerülés."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument(
            "--reset",
            action="store_true",
            help="A korábbi eszköz cseréje, csak a friss kód ellenőrzése után.",
        )

    @transaction.atomic
    def handle(self, username, reset, **options):
        try:
            user = get_user_model().objects.get(username=username, is_staff=True)
        except get_user_model().DoesNotExist:
            raise CommandError(
                "Nem található ilyen aktív szerkesztő. Előbb: createsuperuser."
            )
        devices = TOTPDevice.objects.filter(user=user)
        if devices.exists() and not reset:
            raise CommandError(
                "Már van eszköz. Elveszett telefon esetén: --reset (szerverhozzáférés szükséges)."
            )
        device = TOTPDevice(user=user, name="Hitelesítő alkalmazás", confirmed=True)
        secret = base64.b32encode(device.bin_key).decode()
        self.stdout.write(
            "Adj hozzá egy időalapú TOTP-fiókot a hitelesítő alkalmazásodban (6 számjegy, 30 másodperc)."
        )
        self.stdout.write(
            f"Fióknév: {username}\nTitkos beállítókulcs (csak most látható): {secret}"
        )
        self.stdout.write(
            "Ne oszd meg, ne fotózd le nyilvánosan, ne másold hibajegybe. A terminál előzménye bizalmas."
        )
        token = getpass("Az alkalmazásban látható kód: ").strip()
        # A verify_token menti a sikeres időlépést; mindez tranzakción belül történik.
        if not device.verify_token(token):
            raise CommandError("Hibás kód. Semmilyen eszközcserét nem mentettünk.")
        if reset:
            devices.exclude(pk=device.pk).delete()
        self.stdout.write(
            self.style.SUCCESS(
                "Kétlépcsős belépés beállítva. Várd meg a következő kódot az első bejelentkezéshez."
            )
        )
