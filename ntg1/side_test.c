/* The side test of osm_tile.Sides.inside in C: of the old roads' points in the cells
 * around a place, the nearest, and whether it is the tile's own. Compiled into the
 * library of the route search (ntg1/native.py); without it the same loop runs in Python
 * (a large tile's roads from OSM: 270,000 places, some 300 points measured for each, a
 * third of the job's time).
 *
 * It reads the packed cells as they are (keys, starts, dx, dy, own), so a job need not
 * unpack them (Sides.open).
 *
 * The result must be Python's, so this code follows it step by step:
 * - the rings and their cells in Python's order, a cell's points in theirs, and of equal
 *   distances the first wins;
 * - a distance is ((qx - x) * 1.117) ** 2 + (qy - y) ** 2 as Python computes it for a
 *   whole number or a float in x and y: a float's square is the C library's
 *   pow(|v|, 2.0), called through a pointer so that the compiler does not write v * v
 *   in its place (the two can differ in the last bit); a whole number's is exact;
 * - no fused multiply-add (FP_CONTRACT off, and -ffp-contract=off when built).
 *
 * The name carries a number: change the calculation and the number together, so that a
 * library built from an earlier source is not used for it.
 */
#ifdef _MSC_VER
#pragma fp_contract(off)
#else
#pragma STDC FP_CONTRACT OFF
#endif

#include <math.h>
#include <stdint.h>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

#define BIAS ((int64_t)1 << 30)

static double (*volatile lib_pow)(double, double) = pow;

static double square(double v)          /* Python's v ** 2 for a float (floatobject.c: float_pow) */
{
    if (v < 0.0)
        v = -v;
    if (v == 0.0)
        return 0.0;
    if (v == 1.0)
        return 1.0;
    return lib_pow(v, 2.0);
}

static int32_t cell_at(const int64_t *keys, int32_t n, int64_t gx, int64_t gy)
{
    int64_t a = gx + BIAS, b = gy + BIAS, key;
    int32_t lo = 0, hi = n;
    if (a < 0 || a > 0x7fffffffLL || b < 0)
        return -1;
    key = (int64_t)(((uint64_t)a << 32) | (uint64_t)b);
    while (lo < hi) {
        int32_t mid = lo + (hi - lo) / 2;
        if (keys[mid] < key)
            lo = mid + 1;
        else
            hi = mid;
    }
    return (lo < n && keys[lo] == key) ? lo : -1;
}

/* 1 when the nearest point is the tile's own, 0 when it is another tile's or no point
 * is within ``rings`` rings of the cell (cx, cy) of the place (x, y). ``x_whole``,
 * ``y_whole``: the coordinate is a Python int (given as a double, exactly). */
EXPORT int ntg1_side_nearest_1(const int64_t *keys, int32_t n, const uint32_t *starts,
                               const uint8_t *dx, const uint8_t *dy, const uint8_t *own, int32_t cell,
                               double x, double y, int32_t x_whole, int32_t y_whole,
                               int64_t cx, int64_t cy, int32_t rings)
{
    int found = 0, side = 0;
    int32_t found_at = -1, r;
    double best = 0.0;
    int64_t xi = x_whole ? (int64_t)x : 0, yi = y_whole ? (int64_t)y : 0;
    for (r = 0; r < rings; r++) {
        int64_t gx;
        for (gx = cx - r; gx <= cx + r; gx++) {
            int edge = (gx == cx - r || gx == cx + r);
            int64_t gy = cy - r;
            for (;;) {
                int32_t i = cell_at(keys, n, gx, gy);
                if (i >= 0) {
                    int64_t x0 = gx * cell, y0 = gy * cell;
                    uint32_t k;
                    for (k = starts[i]; k < starts[i + 1]; k++) {
                        int64_t qx = x0 + dx[k], qy = y0 + dy[k];
                        double a, b, d;
                        a = x_whole ? (double)(qx - xi) : (double)qx - x;
                        a = square(a * 1.117);
                        if (y_whole)
                            b = (double)((qy - yi) * (qy - yi));
                        else
                            b = square((double)qy - y);
                        d = a + b;
                        if (!found || d < best) {
                            best = d;
                            side = own[k] == 1;
                            found = 1;
                        }
                    }
                }
                if (edge) {
                    if (gy == cy + r)
                        break;
                    gy++;
                } else {
                    if (r == 0 || gy == cy + r)
                        break;
                    gy = cy + r;
                }
            }
        }
        if (found && found_at < 0)
            found_at = r;
        if (found_at >= 0 && r >= found_at + 1)
            break;
    }
    return found ? side : 0;
}
