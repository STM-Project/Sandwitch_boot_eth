CROSS ?= $(if $(wildcard /workspace/stm32/sdk/usr/bin/arm-none-eabi-gcc),/workspace/stm32/sdk/usr/bin/,)arm-none-eabi-
SDK := $(abspath $(dir $(CROSS))/..)
NEWLIB := $(SDK)/lib/arm-none-eabi/newlib/thumb/v7-m/nofp
LIBFLAGS := $(if $(wildcard $(NEWLIB)/nano.specs),-isystem $(SDK)/include/newlib -B$(NEWLIB)/)
BIN := reference/stm32f103vet6.bin
HEX := Sandwitch_boot_eth.hex

.PHONY: all source verify compare
all: source
	cp build/source.hex $(HEX)

verify: source
	cmp $(HEX) build/source.hex

# Compile the archived AC6 project independently of the reference binary.
source:
	mkdir -p build
	set -e; tmp=$$(mktemp -d build/src.XXXXXX); trap 'rm -rf "$$tmp"' EXIT; \
	unzip -q Sandwitch_boot_eth.zip -d "$$tmp"; \
	(cd "$$tmp/STM32F103VET6_BOOT" && \
	ln -s sx1278.h Inc/SX1278.h && \
	sed 's/LENGTH = 512K/LENGTH = 40K/' STM32F103VETx_FLASH.ld > boot.ld && \
	$(CROSS)gcc -mcpu=cortex-m3 -mthumb -Os -g -std=gnu11 -fcommon -fpermissive \
	-ffunction-sections -fdata-sections -DUSE_HAL_DRIVER -DSTM32F103xE \
	'-D__weak=__attribute__((weak))' '-D__packed=__attribute__((__packed__))' \
	-IInc -IDrivers/STM32F1xx_HAL_Driver/Inc -IDrivers/STM32F1xx_HAL_Driver/Inc/Legacy \
	-IDrivers/CMSIS/Device/ST/STM32F1xx/Include -IDrivers/CMSIS/Include $(LIBFLAGS) \
	Src/*.c Drivers/STM32F1xx_HAL_Driver/Src/*.c startup/*.s -Tboot.ld \
	--specs=nosys.specs --specs=nano.specs -Wl,--gc-sections -lm -o ../source.elf); \
	mv "$$tmp/source.elf" build/source.elf
	$(CROSS)objcopy -O binary build/source.elf build/source.bin
	test "$$(wc -c < build/source.bin)" -le 40960
	$(CROSS)objcopy -O ihex build/source.elf build/source.hex

	$(CROSS)objcopy -I ihex -O binary build/source.hex build/check.bin
	cmp build/source.bin build/check.bin
	$(CROSS)objdump -h build/source.hex | grep -Eq '^ *0 +[^ ]+ +[[:xdigit:]]+ +08000000 '

compare: source
	cmp $(BIN) build/source.bin
