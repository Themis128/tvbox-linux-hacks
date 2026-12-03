#!/system/bin/sh
dd if=/sdcard/debian-boot.img of=/dev/block/mtdblock6 bs=2048 2>&1
sync
echo FLASH_DONE_$?
