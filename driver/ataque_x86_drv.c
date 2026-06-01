#include <linux/module.h>
#include <linux/version.h>
#include <linux/kernel.h>
#include <linux/types.h>

#include <linux/kdev_t.h>
#include <linux/fs.h>
#include <linux/device.h>
#include <linux/cdev.h>

#include <linux/uaccess.h>

#include <linux/timer.h>
#include <linux/jiffies.h>

static dev_t first;       // Numero de dispositivo (major/minor)
static struct cdev c_dev; // Character Device
static struct class *cl;  // Clase del dispositivo

// =====================================================
// Variables internas del driver
// =====================================================

// Canal seleccionado.
//
// 1 -> Temperatura
// 2 -> Pulsador

static int canal_activo = 1;

// Timestamp de la muestra.
//
// Se incrementa automaticamente
// cada 1 segundo.

static unsigned long timestamp = 0;

// Variables de las señales.
//
// En futuras versiones estas variables
// seran actualizadas mediante hardware real.

static int temperatura_actual = 250;
static int pulsador_actual = 0;

// Temporizador del kernel.

static struct timer_list ataque_x86_timer;

/* ===================================================== */
/* Callback del temporizador                             */
/* ===================================================== */

// Esta funcion se ejecuta automaticamente
// cada 1 segundo.
//
// Simula la adquisicion de las señales.

static void ataque_x86_timer_callback(struct timer_list *t)
{
    timestamp++;

    // Simulacion de temperatura.
    //
    // 250 = 25.0 °C
    // 251 = 25.1 °C
    // etc.

    temperatura_actual = 250 + timestamp;

    // Simulacion de pulsador.
    //
    // Alterna entre:
    //
    // 0
    // 1
    // 0
    // 1

    pulsador_actual = timestamp % 2;

    mod_timer(
        &ataque_x86_timer,
        jiffies + msecs_to_jiffies(1000));
}

/* ===================================================== */
/* Apertura del dispositivo                              */
/* ===================================================== */

static int ataque_x86_open(struct inode *i, struct file *f)
{
    printk(KERN_INFO "ataque_x86: open()\n");
    return 0;
}

/* ===================================================== */
/* Cierre del dispositivo                                */
/* ===================================================== */

static int ataque_x86_close(struct inode *i, struct file *f)
{
    printk(KERN_INFO "ataque_x86: release()\n");
    return 0;
}

/* ===================================================== */
/* Lectura del dispositivo                               */
/* ===================================================== */

// Cuando se ejecuta:
//
//     cat /dev/ataque_x86
//
// Devuelve:
//
//     timestamp,valor
//
// Ejemplos:
//
//     15,265
//
//     16,0

static ssize_t ataque_x86_read(
    struct file *f,
    char __user *buf,
    size_t len,
    loff_t *off)
{
    char mensaje[64];
    int bytes_a_copiar;
    int valor_leido;

    printk(KERN_INFO "ataque_x86: read()\n");

    if (*off > 0)
        return 0;

    if (canal_activo == 1)
    {
        valor_leido = temperatura_actual;
    }
    else
    {
        valor_leido = pulsador_actual;
    }

    bytes_a_copiar = snprintf(
        mensaje,
        sizeof(mensaje),
        "%lu,%d\n",
        timestamp,
        valor_leido);

    printk(
        KERN_INFO
        "ataque_x86: mensaje='%s' bytes=%d\n",
        mensaje,
        bytes_a_copiar);

    if (copy_to_user(buf, mensaje, bytes_a_copiar) != 0)
        return -EFAULT;

    *off += bytes_a_copiar;

    return bytes_a_copiar;
}

/* ===================================================== */
/* Escritura del dispositivo                             */
/* ===================================================== */

// Cuando se ejecuta:
//
//     echo 1 > /dev/ataque_x86
//
// o
//
//     echo 2 > /dev/ataque_x86
//
// Permite seleccionar el canal activo.

static ssize_t ataque_x86_write(
    struct file *f,
    const char __user *buf,
    size_t len,
    loff_t *off)
{
    char kbuf[16];

    printk(KERN_INFO "ataque_x86: write()\n");

    if (len >= sizeof(kbuf))
        return -EINVAL;

    if (copy_from_user(kbuf, buf, len) != 0)
        return -EFAULT;

    kbuf[len] = '\0';

    if (kbuf[0] == '1')
    {
        canal_activo = 1;

        printk(
            KERN_INFO
            "ataque_x86: canal seleccionado -> Temperatura\n");
    }
    else if (kbuf[0] == '2')
    {
        canal_activo = 2;

        printk(
            KERN_INFO
            "ataque_x86: canal seleccionado -> Pulsador\n");
    }
    else
    {
        printk(
            KERN_ERR
            "ataque_x86: canal invalido\n");

        return -EINVAL;
    }

    return len;
}

/* ===================================================== */
/* Tabla de operaciones                                  */
/* ===================================================== */

static struct file_operations ataque_x86_fops =
    {
        .owner = THIS_MODULE,
        .open = ataque_x86_open,
        .release = ataque_x86_close,
        .read = ataque_x86_read,
        .write = ataque_x86_write};

/* ===================================================== */
/* Constructor                                           */
/* ===================================================== */

static int __init ataque_x86_init(void)
{
    int ret;
    struct device *dev_ret;

    printk(
        KERN_INFO
        "ataque_x86: Registrado exitosamente\n");

    if ((ret = alloc_chrdev_region(
             &first,
             0,
             1,
             "ataque_x86")) < 0)
    {
        return ret;
    }

    cl = class_create("ataque_x86_class");

    if (IS_ERR(cl))
    {
        unregister_chrdev_region(first, 1);
        return PTR_ERR(cl);
    }

    dev_ret = device_create(
        cl,
        NULL,
        first,
        NULL,
        "ataque_x86");

    if (IS_ERR(dev_ret))
    {
        class_destroy(cl);
        unregister_chrdev_region(first, 1);
        return PTR_ERR(dev_ret);
    }

    cdev_init(&c_dev, &ataque_x86_fops);

    if ((ret = cdev_add(&c_dev, first, 1)) < 0)
    {
        device_destroy(cl, first);
        class_destroy(cl);
        unregister_chrdev_region(first, 1);
        return ret;
    }

    timer_setup(
        &ataque_x86_timer,
        ataque_x86_timer_callback,
        0);

    mod_timer(
        &ataque_x86_timer,
        jiffies + msecs_to_jiffies(1000));

    printk(
        KERN_INFO
        "ataque_x86: Major=%d Minor=%d\n",
        MAJOR(first),
        MINOR(first));

    return 0;
}

/* ===================================================== */
/* Destructor                                            */
/* ===================================================== */

static void __exit ataque_x86_exit(void)
{
    del_timer_sync(&ataque_x86_timer);

    cdev_del(&c_dev);

    device_destroy(cl, first);

    class_destroy(cl);

    unregister_chrdev_region(first, 1);

    printk(
        KERN_INFO
        "ataque_x86: dice Adios mundo cruel\n");
}

module_init(ataque_x86_init);
module_exit(ataque_x86_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("ataque_x86");
MODULE_DESCRIPTION("CDD para el TP");
MODULE_VERSION("0.5");