"""Re-run of the System 16B sprite zoom arithmetic, copied in logic (not code) from
MAME src/mame/sega/sega16sp.cpp, sega_sys16b_sprite_device::draw.
Prints, for each 5-bit zoom value, how many of N source pixels/rows survive and which are kept.
Usage: python3 sys16b_zoom.py [N]"""
import sys

def h_kept(hzoom, n):
    xacc = 4 * hzoom          # "compute the initial X zoom accumulator; this is verified on the real PCB"
    kept = []
    for i in range(n):
        xacc = (xacc & 0x3f) + hzoom
        if xacc < 0x40:
            kept.append(i)
    return kept

def v_rows(vzoom, out_rows):
    # each output scanline advances one source row, plus one more when the accumulator carries into bit 15
    acc, src, rows = 0, 0, []
    for _ in range(out_rows):
        src += 1
        acc += vzoom << 10
        if acc & 0x8000:
            src += 1
            acc &= ~0x8000
        rows.append(src)
    return rows

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 64
    assert h_kept(0, 8) == list(range(8))            # zoom 0 = full size, nothing dropped
    assert v_rows(0, 4) == [1, 2, 3, 4]
    print("zoom  h_kept/%d  h_scale  v_src_rows_per_%d_out  v_scale" % (n, n))
    for z in range(32):
        hk = len(h_kept(z, n))
        vr = v_rows(z, n)[-1]
        print(f"0x{z:02x}  {hk:3d}  {hk/n:.3f}   {vr:4d}  {n/vr:.3f}")
    print("kept columns of a 16-px row at h=0x10:", h_kept(0x10, 16))
    print("kept columns of a 16-px row at h=0x1f:", h_kept(0x1f, 16))
