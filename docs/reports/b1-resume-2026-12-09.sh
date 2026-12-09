#!/bin/bash
# B1: resume every test/CLOP that was running when the laptop closed (Wed 9 Dec). Run: bash ~/bc/RESUME-B1.sh
P=/Users/rishik/bc/YSL-TWIZZY-IITB-CHESSBOT-EDITION/venv/bin/python; L=/Users/rishik/bc/ysl-sw/runs/sw
(cd /Users/rishik/bc/ysl-ec && echo '=== resumed' $(date +%H:%M) >> $L/ec-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-ec-025.json >> $L/ec-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-ec && echo '=== resumed' $(date +%H:%M) >> $L/ec-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-ec-05.json >> $L/ec-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-m3p && echo '=== resumed' $(date +%H:%M) >> $L/pack-m3-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-pack-m3-025.json >> $L/pack-m3-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-mlazy && echo '=== resumed' $(date +%H:%M) >> $L/lazy-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-lazy-05.json >> $L/lazy-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-s1cb && echo '=== resumed' $(date +%H:%M) >> $L/cbishop-s1-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-cbishop-s1-025.json >> $L/cbishop-s1-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sp && echo '=== resumed' $(date +%H:%M) >> $L/sp-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-sp-025.json >> $L/sp-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sp && echo '=== resumed' $(date +%H:%M) >> $L/sp-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-sp-05.json >> $L/sp-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-stack1 && echo '=== resumed' $(date +%H:%M) >> $L/c20-self.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-c20-self.json >> $L/c20-self.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-stack1 && echo '=== resumed' $(date +%H:%M) >> $L/t10main-smoke025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-t10main-smoke025.json >> $L/t10main-smoke025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-stack1 && echo '=== resumed' $(date +%H:%M) >> $L/t10main-smoke05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-t10main-smoke05.json >> $L/t10main-smoke05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/buildA3-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-buildA3-05.json >> $L/buildA3-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/m3-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-m3-025.json >> $L/m3-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/m3-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-m3-05.json >> $L/m3-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/nmpev-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-nmpev-025.json >> $L/nmpev-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/nmpev-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-nmpev-05.json >> $L/nmpev-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/square-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-square-025.json >> $L/square-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/tempo14-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-tempo14-025.json >> $L/tempo14-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-lazy && nohup caffeinate -i $P tools/clop.py --resume runs/clop-clop_lazyM025.json --st 0.25 --farm-groups 1 --seed 7 >> runs/clop-resume.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && nohup caffeinate -i $P tools/clop.py --resume runs/clop-clop_r2_qs.json --st 0.5 --farm-groups 8 --seed 7 >> runs/clop-resume.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && nohup caffeinate -i $P tools/clop.py --resume runs/clop-clop_t0_qs.json --st 0.25 --farm-groups 8 --seed 7 >> runs/clop-resume.log 2>&1 &); sleep 20
