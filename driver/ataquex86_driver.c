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
#include <linux/gpio.h>

#define DEVICE_NAME "ataquex86"
#define CLASS_NAME "ataquex86_class"

#define CHANNEL_GPIO_17 1
#define CHANNEL_GPIO_27 2

#define BCM_GPIO_CHANNEL_1 17
#define BCM_GPIO_CHANNEL_2 27

/*
 * Raspberry Pi OS 64-bit with kernel 6.12 exposes the BCM GPIO controller
 * with global GPIO base 512. Therefore BCM GPIO17 maps to GPIO529 and
 * BCM GPIO27 maps to GPIO539.
 */
#define GPIO_CHANNEL_1 529
#define GPIO_CHANNEL_2 539

static dev_t device_number;
static struct cdev char_device;
static struct class *device_class;

// =====================================================
// Estado interno del driver
// =====================================================

// Canal seleccionado:
//
// 1 -> GPIO17
// 2 -> GPIO27

static int active_channel = CHANNEL_GPIO_17;

// Timestamp de la muestra.
//
// Se incrementa automaticamente cada 1 segundo.

static unsigned long sample_timestamp = 0;

// Valores de las senales digitales leidas desde GPIO.

static int gpio_17_value = 0;
static int gpio_27_value = 0;

static struct timer_list sample_timer;

/* ===================================================== */
/* Configuracion GPIO                                    */
/* ===================================================== */

static void release_gpios(void)
{
    gpio_free(GPIO_CHANNEL_2);
    gpio_free(GPIO_CHANNEL_1);
}

static int setup_gpios(void)
{
    int ret;

    if (!gpio_is_valid(GPIO_CHANNEL_1) || !gpio_is_valid(GPIO_CHANNEL_2))
    {
        printk(KERN_ERR "ataquex86: invalid GPIO configuration\n");
        return -EINVAL;
    }

    ret = gpio_request(GPIO_CHANNEL_1, "ataquex86_gpio17");

    if (ret != 0)
    {
        printk(KERN_ERR "ataquex86: failed to request GPIO17, ret=%d\n", ret);
        return ret;
    }

    ret = gpio_direction_input(GPIO_CHANNEL_1);

    if (ret != 0)
    {
        printk(KERN_ERR "ataquex86: failed to configure GPIO17 as input, ret=%d\n", ret);
        gpio_free(GPIO_CHANNEL_1);
        return ret;
    }

    ret = gpio_request(GPIO_CHANNEL_2, "ataquex86_gpio27");

    if (ret != 0)
    {
        printk(KERN_ERR "ataquex86: failed to request GPIO27, ret=%d\n", ret);
        gpio_free(GPIO_CHANNEL_1);
        return ret;
    }

    ret = gpio_direction_input(GPIO_CHANNEL_2);

    if (ret != 0)
    {
        printk(KERN_ERR "ataquex86: failed to configure GPIO27 as input, ret=%d\n", ret);
        release_gpios();
        return ret;
    }

    printk(KERN_INFO "ataquex86: GPIO17 and GPIO27 configured as inputs\n");

    return 0;
}

/* ===================================================== */
/* Adquisicion de muestras                               */
/* ===================================================== */

// Esta funcion concentra la adquisicion de datos desde GPIO.

static void update_samples(void)
{
    gpio_17_value = gpio_get_value(GPIO_CHANNEL_1);
    gpio_27_value = gpio_get_value(GPIO_CHANNEL_2);
}

/* ===================================================== */
/* Callback del temporizador                             */
/* ===================================================== */

static void sample_timer_callback(struct timer_list *t)
{
    sample_timestamp++;

    update_samples();

    mod_timer(
        &sample_timer,
        jiffies + msecs_to_jiffies(1000));
}

/* ===================================================== */
/* Apertura del dispositivo                              */
/* ===================================================== */

static int ataquex86_open(struct inode *inode, struct file *file)
{
    printk(KERN_INFO "ataquex86: open()\n");
    return 0;
}

/* ===================================================== */
/* Cierre del dispositivo                                */
/* ===================================================== */

static int ataquex86_release(struct inode *inode, struct file *file)
{
    printk(KERN_INFO "ataquex86: release()\n");
    return 0;
}

/* ===================================================== */
/* Lectura del dispositivo                               */
/* ===================================================== */

// Cuando se ejecuta:
//
//     cat /dev/ataquex86
//
// Devuelve:
//
//     timestamp,valor

static ssize_t ataquex86_read(
    struct file *file,
    char __user *user_buffer,
    size_t length,
    loff_t *offset)
{
    char message[64];
    int message_length;
    int selected_value;

    printk(KERN_INFO "ataquex86: read()\n");

    if (active_channel == CHANNEL_GPIO_17)
    {
        selected_value = gpio_17_value;
    }
    else
    {
        selected_value = gpio_27_value;
    }

    message_length = scnprintf(
        message,
        sizeof(message),
        "%lu,%d\n",
        sample_timestamp,
        selected_value);

    printk(
        KERN_INFO
        "ataquex86: message='%s' bytes=%d\n",
        message,
        message_length);

    return simple_read_from_buffer(
        user_buffer,
        length,
        offset,
        message,
        message_length);
}

/* ===================================================== */
/* Escritura del dispositivo                             */
/* ===================================================== */

// Cuando se ejecuta:
//
//     echo 1 > /dev/ataquex86
//
// o
//
//     echo 2 > /dev/ataquex86
//
// Permite seleccionar el canal activo.

static ssize_t ataquex86_write(
    struct file *file,
    const char __user *user_buffer,
    size_t length,
    loff_t *offset)
{
    char kernel_buffer[16];

    printk(KERN_INFO "ataquex86: write()\n");

    if (length >= sizeof(kernel_buffer))
        return -EINVAL;

    if (copy_from_user(kernel_buffer, user_buffer, length) != 0)
        return -EFAULT;

    kernel_buffer[length] = '\0';

    if (kernel_buffer[0] == '1')
    {
        active_channel = CHANNEL_GPIO_17;

        printk(
            KERN_INFO
            "ataquex86: selected channel -> GPIO17\n");
    }
    else if (kernel_buffer[0] == '2')
    {
        active_channel = CHANNEL_GPIO_27;

        printk(
            KERN_INFO
            "ataquex86: selected channel -> GPIO27\n");
    }
    else
    {
        printk(
            KERN_ERR
            "ataquex86: invalid channel\n");

        return -EINVAL;
    }

    return length;
}

/* ===================================================== */
/* Tabla de operaciones                                  */
/* ===================================================== */

static struct file_operations ataquex86_fops =
    {
        .owner = THIS_MODULE,
        .open = ataquex86_open,
        .release = ataquex86_release,
        .read = ataquex86_read,
        .write = ataquex86_write};

/* ===================================================== */
/* Constructor                                           */
/* ===================================================== */

static int __init ataquex86_init(void)
{
    int ret;
    struct device *device;

    printk(KERN_INFO "ataquex86: init()\n");

    ret = alloc_chrdev_region(
        &device_number,
        0,
        1,
        DEVICE_NAME);

    if (ret < 0)
        return ret;

    device_class = class_create(CLASS_NAME);

    if (IS_ERR(device_class))
    {
        unregister_chrdev_region(device_number, 1);
        return PTR_ERR(device_class);
    }

    device = device_create(
        device_class,
        NULL,
        device_number,
        NULL,
        DEVICE_NAME);

    if (IS_ERR(device))
    {
        class_destroy(device_class);
        unregister_chrdev_region(device_number, 1);
        return PTR_ERR(device);
    }

    cdev_init(&char_device, &ataquex86_fops);

    ret = cdev_add(&char_device, device_number, 1);

    if (ret < 0)
    {
        device_destroy(device_class, device_number);
        class_destroy(device_class);
        unregister_chrdev_region(device_number, 1);
        return ret;
    }

    ret = setup_gpios();

    if (ret != 0)
    {
        cdev_del(&char_device);
        device_destroy(device_class, device_number);
        class_destroy(device_class);
        unregister_chrdev_region(device_number, 1);
        return ret;
    }

    update_samples();

    timer_setup(
        &sample_timer,
        sample_timer_callback,
        0);

    mod_timer(
        &sample_timer,
        jiffies + msecs_to_jiffies(1000));

    printk(
        KERN_INFO
        "ataquex86: Major=%d Minor=%d\n",
        MAJOR(device_number),
        MINOR(device_number));

    return 0;
}

/* ===================================================== */
/* Destructor                                            */
/* ===================================================== */

static void __exit ataquex86_exit(void)
{
    del_timer_sync(&sample_timer);

    release_gpios();

    cdev_del(&char_device);

    device_destroy(device_class, device_number);

    class_destroy(device_class);

    unregister_chrdev_region(device_number, 1);

    printk(KERN_INFO "ataquex86: exit()\n");
}

module_init(ataquex86_init);
module_exit(ataquex86_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("ataquex86");
MODULE_DESCRIPTION("Character device driver for TP5");
MODULE_VERSION("0.6");
