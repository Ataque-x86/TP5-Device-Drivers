#!/usr/bin/env python3

import time

DEVICE = "/dev/ataque_x86"


def seleccionar_canal():
    print()
    print("Canales disponibles")
    print("-------------------")
    print("1 - Temperatura")
    print("2 - Pulsador")
    print()

    canal = input("Seleccione canal: ")

    if canal not in ("1", "2"):
        print("Canal invalido")
        return None

    with open(DEVICE, "w") as dev:
        dev.write(canal)

    return canal


def leer_muestra():
    with open(DEVICE, "r") as dev:
        dato = dev.read().strip()

    timestamp, valor = dato.split(",")

    return int(timestamp), int(valor)


def main():

    canal = seleccionar_canal()

    if canal is None:
        return

    print()

    if canal == "1":
        print("Leyendo TEMPERATURA")
    else:
        print("Leyendo PULSADOR")

    print()

    while True:

        timestamp, valor = leer_muestra()

        print(
            f"t = {timestamp:5d}    valor = {valor}"
        )

        time.sleep(1)


if __name__ == "__main__":
    main()