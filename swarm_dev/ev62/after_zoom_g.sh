#!/bin/sh
# once zoom_g is exported: assemble v20G (final logic + zoom_g + thermal_g + v19 day + shipped look) and A/B it
cd /root/swarm_dev
until grep -q "exported" logs/train_zoom_g.log; do sleep 20; done
rm -rf v20G; mkdir v20G
cp v20/drone_agent.py v20G/
cp models/zoom_g/model.onnx v20G/model_zoom.onnx
cp models/thermal_g/model.onnx v20G/model_night.onnx
cp v19/model_day.onnx v20G/model_day.onnx
cp v19/model_reid.onnx v20G/model_reid.onnx
md5sum v20G/*.onnx > logs/v20G_models.txt
grep -q "^v20G " ev62/variants.txt || echo "v20G /root/swarm_dev/v20G/drone_agent.py" >> ev62/variants.txt
cd ev62
nice -n 6 ./queue.sh ab195.txt 30 v20G > queue_v20G.log 2>&1
