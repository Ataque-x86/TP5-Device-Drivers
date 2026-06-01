#include <linux/init.h>
#include <linux/module.h>
#include <linux/kernel.h>

MODULE_LICENSE("GPL");
MODULE_AUTHOR("ataque_x86");
MODULE_DESCRIPTION("Modulo inicial del proyecto");
MODULE_VERSION("0.1");

static int __init ataque_x86_init(void)
{
    pr_info("ataque_x86: modulo cargado\n");
    return 0;
}

static void __exit ataque_x86_exit(void)
{
    pr_info("ataque_x86: modulo descargado\n");
}

module_init(ataque_x86_init);
module_exit(ataque_x86_exit);