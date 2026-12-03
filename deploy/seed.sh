#!/bin/sh
set -eu

db() { mysql --default-character-set=utf8mb4 -h mysql -u lab_user -D lab_agent "$@"; }

if [ -n "$(db -Nse "SHOW TABLES LIKE 'fancylab_seed_history'")" ]; then
    applied=$(db -Nse "SELECT COUNT(*) FROM fancylab_seed_history WHERE version = 'demo-v1'")
    if [ "$applied" = 1 ]; then
        echo 'demo-v1 已导入，跳过。'
        exit 0
    fi
fi
db < /equipments_data.sql
echo 'demo-v1 导入完成。'
