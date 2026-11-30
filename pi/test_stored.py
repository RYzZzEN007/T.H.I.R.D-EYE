import numpy as np
from ai_edge_litert.interpreter import Interpreter
from thirdeye_common import normalize
# need a stored raw clip on the Pi - copy one over first (see instructions)
import sys
clip = np.load(sys.argv[1])   # (30,24,32) raw
cnn,ci,co = (lambda it:(it,it.get_input_details()[0],it.get_output_details()[0]))(
    (lambda p:(Interpreter(model_path=p)))("/home/ryzzzen/models/cnn_posture_v2.tflite"))
cnn.allocate_tensors()
for i,frame in enumerate(clip):
    n=normalize(frame)
    cnn.set_tensor(ci["index"], n.reshape(1,24,32,1).astype(np.float32)); cnn.invoke()
    p=float(cnn.get_tensor(co["index"]).ravel()[0])
    print(f"frame {i:02d} p_fall={p:.3f}")
