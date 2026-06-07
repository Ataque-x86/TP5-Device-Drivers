# TP5 - Device Drivers

Trabajo práctico de Sistemas de Computación sobre drivers de caracteres en Linux.

El proyecto implementa un Character Device Driver para Raspberry Pi 3 y una aplicación web que permite visualizar en tiempo real una de dos señales digitales externas.

## Qué hace el sistema

El driver corre en kernel space y lee dos entradas GPIO una vez por segundo:

```text
Canal 1 -> GPIO17
Canal 2 -> GPIO27
```

La aplicación de usuario corre en user space, lee el driver y muestra la señal seleccionada en una interfaz web. Desde la interfaz también se puede cambiar el canal activo.

Cuando se cambia de canal, el gráfico se reinicia para que la nueva señal no quede mezclada con la anterior.

## Arquitectura

```mermaid
flowchart LR
    signal1["Señal externa 1"] --> gpio17["GPIO17"]
    signal2["Señal externa 2"] --> gpio27["GPIO27"]
    gpio17 --> driver["ataquex86_driver.ko"]
    gpio27 --> driver
    driver --> device["/dev/ataquex86"]
    device --> flask["Aplicación Flask"]
    flask --> browser["Browser"]
```

## Archivos principales

```text
driver/
  Makefile              Makefile para compilar el módulo
  ataquex86_driver.c    Driver de caracteres

user/
  ataque_x86_app.py     Aplicación web Flask

docker/
  Dockerfile
  docker-compose.yml
  requirements.txt
```

## Probar la aplicación sin Raspberry

La aplicación tiene un modo demo para probar la interfaz sin tener la Raspberry ni el driver cargado.

Crear el entorno Python:

```bash
python -m venv .venv
.venv/bin/pip install -r docker/requirements.txt
```

Ejecutar la app en modo demo:

```bash
ATAQUEX86_DEMO=1 PORT=5000 .venv/bin/python user/ataque_x86_app.py
```

Abrir en el navegador:

```text
http://127.0.0.1:5000
```

En este modo la app genera muestras digitales simuladas. Sirve para validar la UI y el flujo de selección de canal.

## Contrato entre driver y aplicación

El driver crea el dispositivo:

```text
/dev/ataquex86
```

La aplicación se comunica con ese archivo de dispositivo usando operaciones normales de lectura y escritura.

### Lectura

Leer el dispositivo devuelve:

```text
timestamp,valor
```

Ejemplo:

```text
42,1
```

Significado:

- `42`: segundos desde que se cargó el módulo.
- `1`: estado lógico de la señal seleccionada.

### Escritura

Escribir `1` selecciona GPIO17:

```bash
echo 1 > /dev/ataquex86
```

Escribir `2` selecciona GPIO27:

```bash
echo 2 > /dev/ataquex86
```

Ese mismo mecanismo lo usa la aplicación web cuando se cambia el canal desde la interfaz.

## Compilar el driver

### Compilación local

Esta opción compila contra el kernel de la máquina actual. Es útil solo como prueba de compilación si el host tiene headers instalados.

```bash
make -C driver
```

Limpiar artefactos:

```bash
make -C driver clean
```

### Cross-compilation para Raspberry Pi 3

El TP pide desarrollar en la PC host y compilar para la arquitectura de la Raspberry.

Para eso se necesita:

- un compilador ARM que coincida con el sistema de la Raspberry;
- el árbol o headers del kernel que va a correr en la Raspberry;
- que la configuración del kernel coincida con la Raspberry usada.

Ejemplo para una Raspberry con sistema de 64 bits:

```bash
make -C driver \
  ARCH=arm64 \
  CROSS_COMPILE=aarch64-linux-gnu- \
  KDIR=/path/a/headers-del-kernel
```

El resultado esperado es:

```text
driver/ataquex86_driver.ko
```

Nota: si el árbol del kernel fue preparado solo con `modules_prepare`, puede aparecer una advertencia por falta de `Module.symvers`. Para ejecutar en hardware real, lo correcto es compilar contra los headers exactos del kernel instalado en la Raspberry.

## Ejecutar en Raspberry

La Raspberry usada para la validación real corre:

```text
Linux raspberrypi 6.12.34+rpt-rpi-v8 aarch64
```

El módulo validado se compiló en la PC `x86_64` mediante cross-compilation, usando el toolchain `aarch64-linux-gnu-` y el árbol fuente del kernel `6.12.34+rpt-rpi-v8` preparado con la configuración y `Module.symvers` de la Raspberry.

Copiar el módulo ya compilado a la Raspberry:

```bash
scp driver/ataquex86_driver.ko gastpi@100.102.115.33:/tmp/ataquex86_driver.ko
```

Verificar compatibilidad con el kernel objetivo:

```bash
modinfo /tmp/ataquex86_driver.ko | sed -n '1,25p'
uname -r
```

Cargar el módulo:

```bash
sudo insmod /tmp/ataquex86_driver.ko
```

Verificar que el dispositivo fue creado:

```bash
ls -l /dev/ataquex86
dmesg | tail
```

Dar permisos para pruebas:

```bash
sudo chmod 666 /dev/ataquex86
```

Probar lectura:

```bash
cat /dev/ataquex86
```

Probar cambio de canal:

```bash
echo 1 > /dev/ataquex86
cat /dev/ataquex86

echo 2 > /dev/ataquex86
cat /dev/ataquex86
```

Ejecutar la aplicación web usando el driver real:

```bash
cd user
PORT=5000 python3 ataque_x86_app.py
```

Desde otra máquina en la misma red, abrir:

```text
http://IP_DE_LA_RASPBERRY:5000
```

Descargar el módulo:

```bash
sudo rmmod ataquex86_driver
```

## Docker

También se puede ejecutar la aplicación web dentro de Docker.

Primero debe estar cargado el módulo en el host y debe existir:

```text
/dev/ataquex86
```

Luego:

```bash
cd docker
docker compose up --build
```

El `docker-compose.yml` monta el dispositivo del host dentro del contenedor:

```text
/dev/ataquex86:/dev/ataquex86
```

## Detalles del driver

El driver implementa:

- registro dinámico de major/minor;
- creación del dispositivo `/dev/ataquex86`;
- operaciones `open`, `release`, `read` y `write`;
- configuración de GPIO17 y GPIO27 como entradas;
- temporizador de kernel con periodo de 1 segundo;
- lectura periódica de ambas entradas;
- selección de canal activo mediante `write`.

En la Raspberry validada, el kernel expone el controlador BCM con base global `512`; por eso el driver mapea internamente:

```text
BCM GPIO17 -> GPIO529
BCM GPIO27 -> GPIO539
```

El valor graficado es digital, por lo tanto solo puede ser:

```text
0 o 1
```

## Detalles de la aplicación web

La aplicación:

- lee una muestra por segundo;
- mantiene un buffer de 60 muestras;
- muestra el valor actual;
- gráfica la señal seleccionada;
- permite cambiar entre Canal 1 y Canal 2;
- reinicia el gráfico al cambiar de canal;
- muestra eventos de lectura, cambio de canal y errores;
- puede ejecutarse en modo demo o modo real.

## Resumen del flujo real

```mermaid
flowchart TD
    gpio["GPIO17 / GPIO27"]
    driver["ataquex86_driver.ko"]
    device["/dev/ataquex86"]
    app["user/ataque_x86_app.py"]
    browser["Navegador web"]

    gpio --> driver
    driver --> device
    device --> app
    app --> browser
```
