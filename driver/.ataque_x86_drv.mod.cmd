savedcmd_ataque_x86_drv.mod := printf '%s\n'   ataque_x86_drv.o | awk '!x[$$0]++ { print("./"$$0) }' > ataque_x86_drv.mod
