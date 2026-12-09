#!/bin/bash
# B1: resume every running test/CLOP (generated Wed 09 Dec 22:39 GMT from live processes). Run: bash ~/bc/RESUME-B1.sh
# Skip any run whose log already ends with a final H0/H1 or max-games result.
P=/Users/rishik/bc/YSL-TWIZZY-IITB-CHESSBOT-EDITION/venv/bin/python; L=/Users/rishik/bc/ysl-sw/runs/sw
(cd /Users/rishik/bc/ysl-ec && echo '=== resumed' $(date +%H:%M) >> $L/ec-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-ec-025.json >> $L/ec-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-ec && echo '=== resumed' $(date +%H:%M) >> $L/ec-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-ec-05.json >> $L/ec-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-mlazy && echo '=== resumed' $(date +%H:%M) >> $L/lazy-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-lazy-05.json >> $L/lazy-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-s1cb && echo '=== resumed' $(date +%H:%M) >> $L/cbishop-s1-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-cbishop-s1-025.json >> $L/cbishop-s1-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sp && echo '=== resumed' $(date +%H:%M) >> $L/sp-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-sp-025.json >> $L/sp-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sp && echo '=== resumed' $(date +%H:%M) >> $L/sp-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-sp-05.json >> $L/sp-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-stack1 && echo '=== resumed' $(date +%H:%M) >> $L/c20-self.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-c20-self.json >> $L/c20-self.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-stack1 && echo '=== resumed' $(date +%H:%M) >> $L/sf2300-t10-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-sf2300-t10-025.json >> $L/sf2300-t10-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-stack1 && echo '=== resumed' $(date +%H:%M) >> $L/sf2300-t10-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-sf2300-t10-05.json >> $L/sf2300-t10-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-stack1 && echo '=== resumed' $(date +%H:%M) >> $L/tempo14-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-tempo14-05.json >> $L/tempo14-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/buildA3-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-buildA3-05.json >> $L/buildA3-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/m3-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-m3-025.json >> $L/m3-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/m3-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-m3-05.json >> $L/m3-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/nmpev-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-nmpev-025.json >> $L/nmpev-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/nmpev-05.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-nmpev-05.json >> $L/nmpev-05.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && echo '=== resumed' $(date +%H:%M) >> $L/square-025.log && nohup caffeinate -i $P tools/farm/farm.py resume runs/farm-square-025.json >> $L/square-025.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-lazy && nohup caffeinate -i $P tools/clop.py --resume runs/clop-clop_lazyM025.json --st 0.25 --farm-groups 1 --seed 7 >> runs/clop-resume.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && nohup caffeinate -i $P tools/clop.py --resume runs/clop-clop_r2_qs.json --st 0.5 --farm-groups 8 --seed 7 >> runs/clop-resume.log 2>&1 &); sleep 20
(cd /Users/rishik/bc/ysl-sw && nohup caffeinate -i $P tools/clop.py --resume runs/clop-clop_t0_qs.json --st 0.25 --farm-groups 8 --seed 7 >> runs/clop-resume.log 2>&1 &); sleep 20
