#include <linux/module.h>
#include <linux/version.h>
#include <linux/kernel.h>
#include <linux/types.h>

#include <linux/kdev_t.h>
#include <linux/fs.h>
#include <linux/device.h>
#include <linux/cdev.h>

#include <linux/uaccess.h>

static dev_t first;              // Numero de dispositivo (major/minor)
static struct cdev c_dev;        // Character Device
static struct class *cl;         // Clase del dispositivo

// Canal actualmente seleccionado.
// En el TP:
// 1 -> Temperatura
// 2 -> Voltaje

static int canal_activo = 1;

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
// se invoca esta funcion.
//
// Devuelve el canal actualmente seleccionado.
//
// Canal 1 -> Temperatura
// Canal 2 -> Voltaje

static ssize_t ataque_x86_read(
    struct file *f,
    char __user *buf,
    size_t len,
    loff_t *off)
{
    char mensaje[16];
    int bytes_a_copiar;

    printk(KERN_INFO "ataque_x86: read()\n");

    // Si ya se realizo una lectura,
    // devolvemos EOF.

    if (*off > 0)
        return 0;

    bytes_a_copiar = snprintf(
        mensaje,
        sizeof(mensaje),
        "%d\n",
        canal_activo
    );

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
// se invoca esta funcion.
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
            "ataque_x86: canal seleccionado -> Temperatura\n"
        );
    }
    else if (kbuf[0] == '2')
    {
        canal_activo = 2;

        printk(
            KERN_INFO
            "ataque_x86: canal seleccionado -> Voltaje\n"
        );
    }
    else
    {
        printk(
            KERN_ERR
            "ataque_x86: canal invalido\n"
        );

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
    .write = ataque_x86_write
};

/* ===================================================== */
/* Constructor                                           */
/* ===================================================== */

static int __init ataque_x86_init(void)
{
    int ret;
    struct device *dev_ret;

    printk(
        KERN_INFO
        "ataque_x86: Registrado exitosamente\n"
    );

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
        "ataque_x86"
    );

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

    printk(
        KERN_INFO
        "ataque_x86: Major=%d Minor=%d\n",
        MAJOR(first),
        MINOR(first)
    );

    return 0;
}

/* ===================================================== */
/* Destructor                                            */
/* ===================================================== */

static void __exit ataque_x86_exit(void)
{
    cdev_del(&c_dev);

    device_destroy(cl, first);

    class_destroy(cl);

    unregister_chrdev_region(first, 1);

    printk(
        KERN_INFO
        "ataque_x86: dice Adios mundo cruel\n"
    );
}

module_init(ataque_x86_init);
module_exit(ataque_x86_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("ataque_x86");
MODULE_DESCRIPTION("CDD para el TP");
MODULE_VERSION("0.2");