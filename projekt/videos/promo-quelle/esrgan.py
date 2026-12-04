"""Real-ESRGAN x4plus ohne torch: Gewichte aus der .pth lesen, RRDBNet als ONNX-Graph bauen, mit onnxruntime rechnen."""
import zipfile, pickle, sys, os
import numpy as np
import onnx
from onnx import helper, TensorProto, numpy_helper

HERE = os.path.dirname(os.path.abspath(__file__))
PTH = os.path.join(HERE, 'models/RealESRGAN_x4plus.pth')
ONNX = os.path.join(HERE, 'models/realesrgan_x4plus.onnx')


def load_pth(path):
    z = zipfile.ZipFile(path)
    prefix = z.namelist()[0].split('/')[0]
    class Storage:
        def __init__(self, dtype, key): self.dtype, self.key = dtype, key
    dtypes = {'FloatStorage': np.float32, 'HalfStorage': np.float16, 'LongStorage': np.int64, 'IntStorage': np.int32}
    def rebuild(storage, offset, size, stride, *a):
        raw = np.frombuffer(z.read(f'{prefix}/data/{storage.key}'), dtype=storage.dtype)
        n = int(np.prod(size)) if len(size) else 1
        if len(size) == 0:
            return raw[offset:offset + 1].reshape(())
        itemsize = raw.itemsize
        return np.lib.stride_tricks.as_strided(raw[offset:], shape=size, strides=[s * itemsize for s in stride]).copy()
    class U(pickle.Unpickler):
        def find_class(self, mod, name):
            if name == '_rebuild_tensor_v2': return rebuild
            if mod == 'collections' and name == 'OrderedDict':
                import collections; return collections.OrderedDict
            if name in dtypes: return name
            return super().find_class(mod, name)
        def persistent_load(self, pid):
            _, stype, key, loc, numel = pid
            return Storage(dtypes[stype if isinstance(stype, str) else stype.__name__], key)
    return U(z.open(f'{prefix}/data.pkl')).load()


def build():
    sd = load_pth(PTH)
    sd = sd.get('params_ema', sd.get('params', sd))
    nodes, inits = [], []
    cnt = [0]
    def nm(p):
        cnt[0] += 1; return f'{p}_{cnt[0]}'
    def conv(x, key):
        w = numpy_helper.from_array(sd[key + '.weight'].astype(np.float32), key + '.w')
        b = numpy_helper.from_array(sd[key + '.bias'].astype(np.float32), key + '.b')
        inits.extend([w, b]); o = nm('conv')
        nodes.append(helper.make_node('Conv', [x, w.name, b.name], [o], pads=[1, 1, 1, 1], kernel_shape=[3, 3]))
        return o
    def lrelu(x):
        o = nm('lr'); nodes.append(helper.make_node('LeakyRelu', [x], [o], alpha=0.2)); return o
    def cat(xs):
        o = nm('cat'); nodes.append(helper.make_node('Concat', xs, [o], axis=1)); return o
    cs = {}
    def const(v):
        if v not in cs:
            t = numpy_helper.from_array(np.array(v, np.float32), f'c{len(cs)}'); inits.append(t); cs[v] = t.name
        return cs[v]
    def axpy(a, x, y):  # a*x + y
        m = nm('mul'); nodes.append(helper.make_node('Mul', [x, const(a)], [m]))
        o = nm('add'); nodes.append(helper.make_node('Add', [m, y], [o])); return o
    def add(x, y):
        o = nm('add'); nodes.append(helper.make_node('Add', [x, y], [o])); return o
    def rdb(x, p):
        x1 = lrelu(conv(x, p + '.conv1'))
        x2 = lrelu(conv(cat([x, x1]), p + '.conv2'))
        x3 = lrelu(conv(cat([x, x1, x2]), p + '.conv3'))
        x4 = lrelu(conv(cat([x, x1, x2, x3]), p + '.conv4'))
        x5 = conv(cat([x, x1, x2, x3, x4]), p + '.conv5')
        return axpy(0.2, x5, x)
    def up(x):
        sc = numpy_helper.from_array(np.array([1, 1, 2, 2], np.float32), nm('scales')); inits.append(sc)
        o = nm('up'); nodes.append(helper.make_node('Resize', [x, '', sc.name], [o], mode='nearest')); return o
    feat = conv('input', 'conv_first')
    b = feat
    nb = len({k.split('.')[1] for k in sd if k.startswith('body.')})
    for i in range(nb):
        y = rdb(b, f'body.{i}.rdb1'); y = rdb(y, f'body.{i}.rdb2'); y = rdb(y, f'body.{i}.rdb3')
        b = axpy(0.2, y, b)
    feat = add(feat, conv(b, 'conv_body'))
    feat = lrelu(conv(up(feat), 'conv_up1'))
    feat = lrelu(conv(up(feat), 'conv_up2'))
    out = conv(lrelu(conv(feat, 'conv_hr')), 'conv_last')
    nodes.append(helper.make_node('Identity', [out], ['output']))
    g = helper.make_graph(nodes, 'rrdb', [helper.make_tensor_value_info('input', TensorProto.FLOAT, [1, 3, None, None])],
                          [helper.make_tensor_value_info('output', TensorProto.FLOAT, [1, 3, None, None])], inits)
    m = helper.make_model(g, opset_imports=[helper.make_opsetid('', 13)]); m.ir_version = 8
    onnx.save(m, ONNX)


_sess = None
def upscale(img, tile=192, pad=12):
    """img: HxWx3 uint8 RGB → 4x uint8 RGB (gekachelt)."""
    global _sess
    import onnxruntime as ort
    if not os.path.exists(ONNX): build()
    if _sess is None:
        so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count()
        _sess = ort.InferenceSession(ONNX, so, providers=['CPUExecutionProvider'])
    x = img.astype(np.float32) / 255.0
    H, W, _ = x.shape
    out = np.zeros((H * 4, W * 4, 3), np.float32)
    for y0 in range(0, H, tile):
        for x0 in range(0, W, tile):
            y1, x1 = min(y0 + tile, H), min(x0 + tile, W)
            ya, xa = max(0, y0 - pad), max(0, x0 - pad)
            yb, xb = min(H, y1 + pad), min(W, x1 + pad)
            t = x[ya:yb, xa:xb].transpose(2, 0, 1)[None]
            r = _sess.run(None, {'input': t})[0][0].transpose(1, 2, 0)
            out[y0 * 4:y1 * 4, x0 * 4:x1 * 4] = r[(y0 - ya) * 4:(y0 - ya) * 4 + (y1 - y0) * 4, (x0 - xa) * 4:(x0 - xa) * 4 + (x1 - x0) * 4]
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


if __name__ == '__main__':
    from PIL import Image
    import time
    src, dst = sys.argv[1], sys.argv[2]
    box = tuple(int(v) for v in sys.argv[3].split(',')) if len(sys.argv) > 3 else None
    im = Image.open(src).convert('RGB')
    if box: im = im.crop(box)
    t = time.time()
    Image.fromarray(upscale(np.asarray(im))).save(dst)
    print('ok', im.size, '→ x4 in', round(time.time() - t, 1), 's')
