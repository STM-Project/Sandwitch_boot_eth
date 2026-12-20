# Sandwitch_boot_eth

W katalogu repozytorium uruchom `make`. Wymagania: Linux, GNU Make, unzip,
arm-none-eabi-gcc (sprawdzono 14.2.1), binutils i newlib-nano.

- `make` rozpakowuje Sandwitch_boot_eth.zip, kompiluje C i asembler dla Cortex-M3
  z -Os, a następnie generuje Sandwitch_boot_eth.hex z build/source.elf.
  Linker ogranicza Flash do 40 KiB od 0x08000000. Aplikacja zaczyna się od 0x0800A000.
- `make verify` ponawia kompilację i porównuje wynik z HEX w katalogu głównym.
- `make compare` dodatkowo porównuje wynik kompilacji z archiwalnym BIN.
  Tylko ten test odczytuje reference/stm32f103vet6.bin. Obrazy różnią się.
  Plik referencyjny nachodzi na obszar aplikacji o 40 bajtów.

Starszy kod wymaga flag zgodności -fcommon i -fpermissive. Ostrzeżenia dotyczą
m.in. deklaracji funkcji i typów wskaźników. Działanie na płytce wymaga testów.

## Aktualizacja przez Ethernet

Wbudowana strona przesyła kolejne porcje po potwierdzeniu HTTP.
Format pliku pozostaje taki sam: 2048 bajtów nagłówka aktualizacji i od 1
do 446464 bajtów aplikacji. Sam HEX bootloadera nie jest plikiem aktualizacji.
Po zmianie bootloadera odśwież stronę bez pamięci podręcznej.

Bootloader buforuje jedną stronę w RAM. Potwierdzenie pośrednie oznacza
przyjęcie porcji. Po błędzie lub zaniku zasilania rozpocznij od początku.
Ostatnia odpowiedź potwierdza zapis i odczyt kontrolny ostatniej strony
oraz aktualizację flagi w konfiguracji. Nie uruchamiaj dwóch transferów naraz.
Protokół nadal wymaga, aby żądanie z porcją mieściło się w jednym segmencie TCP.

Testy na komputerze: `python3 tests/upload.py` (Python 3, cc, Node.js 18+).
Symulują Flash i odpowiedzi HTTP. Na płytce porównaj czas przesyłania tego
samego pliku od wyboru do potwierdzenia, a przed uruchomieniem aplikacji
porównaj odczyt Flash od 0x0800A000 z zawartością pliku po nagłówku.
