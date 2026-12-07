# Test MSIX 1.1.0 na osobnym Windows

To pakiet testowy, nie opublikowany release ani potwierdzenie certyfikacji Store.
Nie używaj prawdziwych kont, sekretów 2FA, haseł ani vaultu. Potrzebny jest
Windows 11 x64, osobne konto/VM do testów i uprawnienia administratora do
tymczasowego zaufania certyfikatowi testowemu. Python i Qt nie są potrzebne.

## Co znajduje się w ZIP

- `store/`: niepodpisany kandydat z właściwą tożsamością Partner Center;
  przeznaczony do zgłoszenia w Store, nie do instalowania dwuklikiem.
- `synthetic/`: osobna tożsamość `Desktop2FA.Synthetic.MsixAcceptance`, której
  używa test. Nie wysyłaj tej paczki do Store.
- `scripts/`: przygotowanie oficjalnych narzędzi i test instalacji.
- `fixtures/`: jawnie syntetyczne obrazy QR PNG/JPEG i obraz do schowka.
- `build/tooling/msix-download/sdk.nupkg`: przypięte oficjalne narzędzia Microsoftu.
- `HANDOFF.json` i `SHA256SUMS.txt`: identyfikacja źródeł i plików.

## Uruchomienie

1. Zapisz sumę SHA256 całego ZIP i porównaj z przekazaną sumą obok archiwum.
   Rozpakuj ZIP, np. do `C:\MsixAcceptance`. Zachowaj strukturę katalogów.
2. Otwórz **Windows PowerShell jako administrator** na koncie testowym i przejdź
   do rozpakowanego katalogu. Zapisz edycję i numer kompilacji Windows (`winver`)
   oraz potwierdź, że przed testem nie było zainstalowanego Pythona/Qt.
3. Przygotuj narzędzia. Ta komenda zmienia politykę wykonywania tylko w swoim
   procesie; nie zmienia ustawień systemowych:

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/bootstrap_msix_tools.ps1
   ```

   Archiwum SDK jest w ZIP, więc ponowne pobieranie nie jest potrzebne, jeśli
   jego suma się zgadza. Weryfikacja łańcucha podpisu Windows może potrzebować
   połączenia z Internetem; wykonaj ten etap przed próbą offline.
4. Odłącz sieć. Uruchom test, wpisując rzeczywistą ścieżkę paczki z `synthetic/`:

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/test_msix_installed.ps1 -Package 'synthetic/Desktop2FA-TEST-ONLY-1.1.0.0-x64.msix' -DisposableHost -ManualAcceptance
   ```

   `-DisposableHost` oznacza świadome potwierdzenie, że to konto/VM testowe.
   Skrypt tworzy lokalnie niewyeksportowalny klucz certyfikatu testowego, ufa
   publicznemu certyfikatowi na czas testu i podpisuje oddzielną kopię MSIX.
   Instaluje wyłącznie tożsamość syntetyczną i uruchamia aplikację. Na końcu
   usuwa własną paczkę i certyfikaty. Nie używaj skryptu do nieznanych paczek.

## Ręczna lista akceptacji

Gdy aplikacja się otworzy, używaj katalogu `manual-data` wskazanego przez skrypt.
Nie wybieraj domyślnego vaultu ani własnych istniejących plików.

- [ ] About pokazuje 1.1.0; ikona i grupowanie paska zadań są poprawne.
- [ ] Utwórz syntetyczny vault `.d2fa`, także w ścieżce z polskimi znakami.
- [ ] Dodaj syntetyczne konto ręcznie, sprawdź odliczanie i kopiowanie kodu.
  Możesz użyć jawnie testowego klucza `JBSWY3DPEHPK3PXP`; nigdy nie używaj go
  do prawdziwego konta. Nie dołączaj kodów ani haseł do raportu.
- [ ] Zablokuj vault, odrzuć błędne hasło, odblokuj poprawnym.
- [ ] Zmień etykietę i usuń syntetyczne konto, sprawdź ponowne otwarcie vaultu.
- [ ] Importuj `fixtures/synthetic-file.png` (konto `qr-png@example.invalid`,
  SHA1, 6 cyfr, 30 s) i `fixtures/synthetic-file.jpg`
  (`qr-jpeg@example.invalid`, SHA512, 8 cyfr, 45 s). Otwórz
  `fixtures/synthetic-clipboard.png`, skopiuj piksele obrazu (nie sam plik)
  i użyj wklejania w aplikacji (`qr-clipboard@example.invalid`, SHA256,
  8 cyfr, 60 s). Wystawca wszystkich kont to `SYNTHETIC RC`.
  Sprawdź podgląd i anulowanie importu.
- [ ] Zrób zaszyfrowaną kopię zapasową i odtwórz ją do nowego pliku w `manual-data`.
  Istniejący cel ma być odrzucony. Nie niszcz jedynej kopii źródłowej.
- [ ] Celowo uszkodzona osobna kopia ma być odrzucona bez nadpisania pliku.
- [ ] Sprawdź pięć języków, klawiaturę, skalowanie, ręczne i pięciominutowe
  blokowanie bezczynności. Odnotuj zauważone problemy.
- [ ] Potwierdź działanie przy odłączonej sieci.

Wróć do PowerShell. Wpisz `ACCEPTED` wyłącznie po przejściu wszystkich prób;
inny wpis zapisze brak pełnej ręcznej akceptacji. Skrypt zamknie aplikację,
odinstaluje paczkę i sprawdzi, czy pliki utworzone w `manual-data` pozostały
niezmienione. Nie dowodzi to zachowania danych we wszystkich lokalizacjach.

## WACK i raport

WACK jest osobnym etapem, po próbie na czystym systemie. Pobierz Windows SDK
10.0.26100.9457 z [oficjalnej strony Microsoftu](https://learn.microsoft.com/en-us/windows/apps/windows-sdk/downloads)
i zainstaluj tylko Windows App Certification Kit. Nazwa funkcji w instalatorze
to `OptionId.WindowsSoftwareLogoToolkit`. Potem powtórz powyższy test z `-RunWack`
w aktywnej sesji administratora. Nie uruchamiaj go jako usługi ani w Session 0.

Przejrzyj treść raportu WACK XML; sam kod wyjścia nie dowodzi certyfikacji.
Skrypt zapisuje raport w `build/msix-installed/<identyfikator>/`.
Przekaż `installed-report.json`, raport WACK, wersję Windows, sumę ZIP i wypełnioną
listę wyników. Nie przesyłaj vaultów, prywatnego klucza, hasła, URI `otpauth`,
obrazów QR ani wygenerowanych kodów.

Ten test nie obejmuje jeszcze aktualizacji z poprzedniej zainstalowanej wersji
MSIX, przerwania aktualizacji ani współbieżnego zapisu CLI/Inno/MSIX. Te próby
oraz akceptacja paczki podpisanej przez Store pozostają bramkami wydania.
