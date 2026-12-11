#!/bin/sh
# assemble_v20.sh ZOOM DAY NIGHT : the v20 agent directory with the chosen networks (paths to model.onnx files);
# the look network stays the shipped one (the same-man rule is calibrated to its distances)
cd /root/swarm_dev
cp "$1" v20/model_zoom.onnx
cp "$2" v20/model_day.onnx
cp "$3" v20/model_night.onnx
cp v19/model_reid.onnx v20/model_reid.onnx
md5sum v20/*.onnx
