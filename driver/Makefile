obj-m += ataquex86_driver.o

KDIR ?= /lib/modules/$(shell uname -r)/build
PWD := $(CURDIR)
ARCH ?=
CROSS_COMPILE ?=
KBUILD_ARGS := M=$(PWD)

ifneq ($(ARCH),)
KBUILD_ARGS += ARCH=$(ARCH)
endif

ifneq ($(CROSS_COMPILE),)
KBUILD_ARGS += CROSS_COMPILE=$(CROSS_COMPILE)
endif

all:
	$(MAKE) -C $(KDIR) $(KBUILD_ARGS) modules

clean:
	$(MAKE) -C $(KDIR) $(KBUILD_ARGS) clean

help:
	@echo "Local build:"
	@echo "  make"
	@echo
	@echo "Raspberry Pi 3 64-bit cross-compilation example:"
	@echo "  make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KDIR=/path/to/kernel/build"
