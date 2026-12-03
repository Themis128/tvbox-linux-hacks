#!/system/bin/sh
mkdir -p /data/media/dump
for i in 0 1 2 3 4 5 6 7; do dd if=/dev/block/mtdblock$i of=/data/media/dump/mtd$i.bin bs=1024 2>/data/media/dump/err$i.log; done
dd if=/dev/block/mtdblock9 of=/data/media/dump/mtd9_system.bin bs=1048576 2>/data/media/dump/err9.log
dd if=/dev/block/mtdblock10 of=/data/media/dump/mtd10_cache.bin bs=1048576 2>/data/media/dump/err10.log
dd if=/dev/block/mtdblock11 of=/data/media/dump/mtd11_data.bin bs=1048576 2>/data/media/dump/err11.log
echo DONE > /data/media/dump/STATUS.txt
