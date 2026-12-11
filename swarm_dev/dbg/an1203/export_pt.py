"""Export a train62 checkpoint to ONNX as train62 does (fixed input, opset 17).
  python export_pt.py PT OUT_ONNX IN_CH H W"""
import sys
sys.path.insert(0, "/root/swarm_dev")
import torch
from det import Net
pt, out, in_ch, H, W = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
model = Net(in_ch=in_ch)
model.load_state_dict(torch.load(pt, map_location="cpu"))
model = model.float().cpu().eval()
torch.onnx.export(model, torch.zeros(1, in_ch, H, W), out, input_names=["x"], output_names=["y"], opset_version=17, dynamo=False)
print("exported", out)
