#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>

#include <linux/fs.h>
#include <linux/cdev.h>
#include <linux/device.h>

static dev_t first;
static struct cdev c_dev;
static struct class *cl;

/* ===================================================== */
/* Operaciones del dispositivo                           */
/* ===================================================== */

static int ataque_x86_open(struct inode *i, struct file *f)
{
    pr_info("ataque_x86: open()\n");
    return 0;
}

static int ataque_x86_release(struct inode *i, struct file *f)
{
    pr_info("ataque_x86: release()\n");
    return 0;
}

/* ===================================================== */
/* Tabla de operaciones                                  */
/* ===================================================== */

static struct file_operations ataque_x86_fops =
{
    .owner = THIS_MODULE,
    .open = ataque_x86_open,
    .release = ataque_x86_release
};

/* ===================================================== */
/* Constructor                                           */
/* ===================================================== */

static int __init ataque_x86_init(void)
{
    int ret;
    struct device *dev_ret;

    pr_info("ataque_x86: init()\n");

    ret = alloc_chrdev_region(&first, 0, 1, "ataque_x86");

    if (ret < 0)
    {
        pr_err("ataque_x86: alloc_chrdev_region() fallo\n");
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

    ret = cdev_add(&c_dev, first, 1);

    if (ret < 0)
    {
        device_destroy(cl, first);
        class_destroy(cl);
        unregister_chrdev_region(first, 1);
        return ret;
    }

    pr_info(
        "ataque_x86: registrado Major=%d Minor=%d\n",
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

    pr_info("ataque_x86: exit()\n");
}

module_init(ataque_x86_init);
module_exit(ataque_x86_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("ataque_x86");
MODULE_DESCRIPTION("CDD base para TP");
MODULE_VERSION("0.1");