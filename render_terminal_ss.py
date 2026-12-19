import struct, numpy as np, subprocess

def save_bmp(arr, path):
    H, W = arr.shape[:2]
    bgr = arr[:, :, [2, 1, 0]] if arr.shape[2] >= 3 else np.repeat(arr[:, :, :1], 3, axis=2)
    row_pad = (4 - (W * 3) % 4) % 4
    pad_bytes = b'\x00' * row_pad
    padded_rows = [bgr[y].tobytes() + pad_bytes for y in range(H - 1, -1, -1)]
    data = b''.join(padded_rows)
    header = struct.pack('<2sIHHI', b'BM', 54 + len(data), 0, 0, 54) + \
             struct.pack('<IIIHHIIIIII', 40, W, H, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    with open(path, 'wb') as f:
        f.write(header + data)

# 7x11 bitmap font definition
# We can create a simple 5x7 or 6x9 font procedurally for standard ASCII
print("Font module ready")
