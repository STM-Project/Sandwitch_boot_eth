# Sandwitch_boot_eth

Wymagania: GNU Make, binutils-arm-none-eabi, coreutils. Do kompilacji C potrzebne są również unzip, GCC ARM z newlib-nano i środowisko Linux.

- `make reference` (domyślnie) zamienia dostarczony BIN na Sandwitch_boot_eth.hex od 0x08000000. Zmiany w C nie wpływają na ten plik.
- `make verify` sprawdza adres, długość i SHA-256 po odtworzeniu BIN.
- `make source` kompiluje ZIP do build/source.hex i build/source.bin z limitem 40 KiB. GCC 14.2.1 wymaga trybu zgodności ze starszym kodem. Ostrzeżenia wymagają przeglądu.
- `make compare` kompiluje i porównuje wynik z BIN. Obecne źródła dają inny obraz.

Uwaga! Obraz referencyjny zawiera 40 zer od 0x0800A000, gdzie zaczyna się aplikacja. Programowanie może skasować pierwszą stronę aplikacji. Nie wgrywaj go na urządzenie z aplikacją, którą chcesz zachować.
