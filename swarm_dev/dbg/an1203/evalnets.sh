#!/bin/sh
# evalnets.sh WHICH MODEL_ONNX : offline checks of a fine-tuned net against v100's, written to scratchpad/ev_WHICH_*.txt
#   WHICH = ncol | thermal | zoom
S=/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad
D=/root/swarm_dev
PY=/root/swarm/miner_env/bin/python
w=$1; m=$2
cd $D
case $w in
  ncol)
    ANY_IN=1 $PY $S/eval_pose_any.py $m "data/gprone_val/*.pkl.gz" colour night > $S/ev_ncol_prone.txt 2>&1
    # real held-out night colour frames (not in either net's training)
    $PY $S/eval_pose_any.py $m "data/c61d_val/*.pkl.gz" colour night > $S/ev_ncol_c61dval.txt 2>&1
    $PY $S/eval_pose_any.py v100/model_night_colour.onnx "data/c61d_val/*.pkl.gz" colour night > $S/ev_ncol_c61dval_base.txt 2>&1
    ;;
  thermal)
    ANY_IN=1 $PY $S/eval_pose_any.py $m "data/gprone_val/*.pkl.gz" thermal night > $S/ev_thermal_prone.txt 2>&1
    $PY $S/eval_pose_any.py $m "data/c61d_val/*.pkl.gz" thermal night > $S/ev_thermal_c61dval.txt 2>&1
    $PY $S/eval_pose_any.py v100/model_night.onnx "data/c61d_val/*.pkl.gz" thermal night > $S/ev_thermal_c61dval_base.txt 2>&1
    ;;
  zoom)
    ANY_IN=1 $PY $S/zoom_pose_eval.py $m "data/gprone_val/*.pkl.gz" night > $S/ev_zoom_prone.txt 2>&1
    # real night close-ups the zoom net never trained on (c62, c62_val)
    $PY $S/zoom_pose_eval.py $m "data/c62/*.pkl.gz,data/c62_val/*.pkl.gz" night 460 > $S/ev_zoom_c62.txt 2>&1
    $PY $S/zoom_fp_eval.py "data/c62/*.pkl.gz,data/c62_val/*.pkl.gz" night 460 v100/model_zoom.onnx $m > $S/ev_zoom_fp.txt 2>&1
    ;;
esac
echo done $w
