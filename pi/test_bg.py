import numpy as np, sys
from ai_edge_litert.interpreter import Interpreter
from thirdeye_common2 import normalize   # background-subtracted version

clip = np.load(sys.argv[1])
it=Interpreter(model_path="/home/ryzzzen/models/cnn_posture_v2.tflite"); it.allocate_tensors()
i,o=it.get_input_details()[0],it.get_output_details()[0]
for idx,f in enumerate(clip):
    n=normalize(f)
    it.set_tensor(i["index"], n.reshape(1,24,32,1).astype(np.float32)); it.invoke()
    print(f"frame {idx:02d} p_fall={float(it.get_tensor(o['index']).ravel()[0]):.3f}  bodypx={int((n>0.5).sum())}")
