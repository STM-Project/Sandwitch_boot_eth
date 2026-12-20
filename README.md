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
