#include <linux/module.h>
#include <linux/export-internal.h>
#include <linux/compiler.h>

MODULE_INFO(name, KBUILD_MODNAME);

__visible struct module __this_module
__section(".gnu.linkonce.this_module") = {
	.name = KBUILD_MODNAME,
	.init = init_module,
#ifdef CONFIG_MODULE_UNLOAD
	.exit = cleanup_module,
#endif
	.arch = MODULE_ARCH_INIT,
};



static const struct modversion_info ____versions[]
__used __section("__versions") = {
	{ 0xf98f93a7, "device_create" },
	{ 0xefd5d5d8, "cdev_init" },
	{ 0x4c1dbbd9, "cdev_add" },
	{ 0x02f9bbf0, "init_timer_key" },
	{ 0x14fcde53, "class_destroy" },
	{ 0x0bc5fb0d, "unregister_chrdev_region" },
	{ 0x6fdeeff0, "device_destroy" },
	{ 0xa61fd7aa, "__check_object_size" },
	{ 0x092a35a2, "_copy_from_user" },
	{ 0x90a48d82, "__ubsan_handle_out_of_bounds" },
	{ 0xd272d446, "__stack_chk_fail" },
	{ 0x40a621c5, "snprintf" },
	{ 0x092a35a2, "_copy_to_user" },
	{ 0x2352b148, "timer_delete_sync" },
	{ 0x0c72f9ad, "cdev_del" },
	{ 0xd272d446, "__fentry__" },
	{ 0xe8213e80, "_printk" },
	{ 0xd272d446, "__x86_return_thunk" },
	{ 0x058c185a, "jiffies" },
	{ 0x32feeafc, "mod_timer" },
	{ 0x9f222e1e, "alloc_chrdev_region" },
	{ 0xea5ac1d9, "class_create" },
	{ 0xba157484, "module_layout" },
};

static const u32 ____version_ext_crcs[]
__used __section("__version_ext_crcs") = {
	0xf98f93a7,
	0xefd5d5d8,
	0x4c1dbbd9,
	0x02f9bbf0,
	0x14fcde53,
	0x0bc5fb0d,
	0x6fdeeff0,
	0xa61fd7aa,
	0x092a35a2,
	0x90a48d82,
	0xd272d446,
	0x40a621c5,
	0x092a35a2,
	0x2352b148,
	0x0c72f9ad,
	0xd272d446,
	0xe8213e80,
	0xd272d446,
	0x058c185a,
	0x32feeafc,
	0x9f222e1e,
	0xea5ac1d9,
	0xba157484,
};
static const char ____version_ext_names[]
__used __section("__version_ext_names") =
	"device_create\0"
	"cdev_init\0"
	"cdev_add\0"
	"init_timer_key\0"
	"class_destroy\0"
	"unregister_chrdev_region\0"
	"device_destroy\0"
	"__check_object_size\0"
	"_copy_from_user\0"
	"__ubsan_handle_out_of_bounds\0"
	"__stack_chk_fail\0"
	"snprintf\0"
	"_copy_to_user\0"
	"timer_delete_sync\0"
	"cdev_del\0"
	"__fentry__\0"
	"_printk\0"
	"__x86_return_thunk\0"
	"jiffies\0"
	"mod_timer\0"
	"alloc_chrdev_region\0"
	"class_create\0"
	"module_layout\0"
;

MODULE_INFO(depends, "");


MODULE_INFO(srcversion, "3BA1B0009EA75D45FF6C23A");
