#!/bin/sh
# wait_dir.sh DIR N : wait until DIR holds N json files or no collector is running for it
until [ $(ls $1/*.json 2>/dev/null | wc -l) -ge $2 ] || ! pgrep -f "$(basename $1)/" > /dev/null; do sleep 15; done
ls $1/*.json | wc -l
