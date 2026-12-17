/* The passes over the whole network of attribute_encode.connect_directed in C: the
 * largest strongly connected part of a class's links, the cheapest ways from it, and the
 * stranded links in parts. Compiled into the library of the route search (ntg1/native.py);
 * without it the same passes run in Python (Germany's 3.9 million main-road links:
 * twenty minutes, once for every round of tile splits).
 *
 * The result must be Python's, link for link, so this code follows it step by step:
 * - a node's links are tried in the order the caller gives (Python's ``fwd[u]``);
 * - the queue pops the lowest (cost, node), as Python's heapq of (d, u): which queue it
 *   is does not matter, a lowest pair is one pair;
 * - a cost is d + length * weight, a length sum runs in link order, and no fused
 *   multiply-add (FP_CONTRACT off, and -ffp-contract=off when built).
 *
 * The names carry a number: change a calculation and its number together, so that a
 * library built from an earlier source is not used for it.
 */
#ifdef _MSC_VER
#pragma fp_contract(off)
#else
#pragma STDC FP_CONTRACT OFF
#endif

#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

/* connect_directed.core_of: ``core`` (a byte per node) gets the nodes of the largest
 * strongly connected part of the links of class <= k, ``core_length`` its length.
 * start/to/piece: each node's links in the direction of travel (node u's are
 * start[u] .. start[u + 1] - 1). 0, or -1 without memory. */
EXPORT int ntg1_class_core_1(int32_t n, int32_t pieces,
                             const int32_t *start, const int32_t *to, const int32_t *piece,
                             const int32_t *end_a, const int32_t *end_b, const double *length,
                             const uint8_t *cls, const uint8_t *drivable, int32_t k,
                             uint8_t *core, double *core_length)
{
    int32_t *number = calloc((size_t)n + 1, sizeof(int32_t)), *low = calloc((size_t)n + 1, sizeof(int32_t));
    int32_t *comp = malloc(((size_t)n + 1) * sizeof(int32_t)), *stack = malloc(((size_t)n + 1) * sizeof(int32_t));
    int32_t *work_u = malloc(((size_t)n + 1) * sizeof(int32_t)), *work_j = malloc(((size_t)n + 1) * sizeof(int32_t));
    uint8_t *on = calloc((size_t)n + 1, 1);
    double *size = NULL;
    int32_t *first = NULL;
    int32_t count = 0, parts = 0, top = 0, depth = 0, root, x, p, best = -1;
    int status = -1;

    memset(core, 0, (size_t)n);
    *core_length = 0.0;
    if (!number || !low || !comp || !stack || !work_u || !work_j || !on)
        goto done;
    for (x = 0; x < n; x++)
        comp[x] = -1;
    for (root = 0; root < n; root++) {
        int32_t e, any = 0;
        if (number[root])
            continue;
        for (e = start[root]; e < start[root + 1]; e++)
            if (cls[piece[e]] <= k) {
                any = 1;
                break;
            }
        if (!any)
            continue;
        number[root] = low[root] = ++count;
        stack[top++] = root;
        on[root] = 1;
        work_u[0] = root;
        work_j[0] = start[root];
        depth = 1;
        while (depth) {
            int32_t u = work_u[depth - 1], j = work_j[depth - 1], deeper = 0;
            while (j < start[u + 1]) {
                int32_t v = to[j];
                p = piece[j++];
                if (cls[p] > k)
                    continue;
                if (!number[v]) {
                    work_j[depth - 1] = j;
                    number[v] = low[v] = ++count;
                    stack[top++] = v;
                    on[v] = 1;
                    work_u[depth] = v;
                    work_j[depth] = start[v];
                    depth++;
                    deeper = 1;
                    break;
                }
                if (on[v] && number[v] < low[u])
                    low[u] = number[v];
            }
            if (deeper)
                continue;
            depth--;
            if (depth && low[u] < low[work_u[depth - 1]])
                low[work_u[depth - 1]] = low[u];
            if (low[u] == number[u]) {
                for (;;) {
                    x = stack[--top];
                    on[x] = 0;
                    comp[x] = parts;
                    if (x == u)
                        break;
                }
                parts++;
            }
        }
    }
    size = calloc((size_t)parts + 1, sizeof(double));
    first = malloc(((size_t)parts + 1) * sizeof(int32_t));
    if (!size || !first)
        goto done;
    for (x = 0; x < parts; x++)
        first[x] = -1;
    for (p = 0; p < pieces; p++)
        if (cls[p] <= k && drivable[p]) {
            int32_t c = comp[end_a[p]];
            if (c >= 0 && c == comp[end_b[p]]) {
                size[c] += length[p];
                if (first[c] < 0)
                    first[c] = p;
            }
        }
    for (x = 0; x < parts; x++)             /* the longest; of equal ones that of the earliest link */
        if (first[x] >= 0 && (best < 0 || size[x] > size[best] || (size[x] == size[best] && first[x] < first[best])))
            best = x;
    if (best >= 0) {
        for (x = 0; x < n; x++)
            core[x] = comp[x] == best;
        *core_length = size[best];
    } else {                                /* one-way chains only: an end of the level's longest link */
        int32_t longest = -1;
        for (p = 0; p < pieces; p++)
            if (cls[p] <= k && drivable[p] && (longest < 0 || length[p] > length[longest]))
                longest = p;
        if (longest >= 0)
            core[end_a[longest]] = 1;
    }
    status = 0;
done:
    free(number); free(low); free(comp); free(stack); free(work_u); free(work_j); free(on); free(size); free(first);
    return status;
}

typedef struct {
    double d;
    int32_t node;
} Entry;

static int before(const Entry *a, const Entry *b)
{
    return a->d < b->d || (a->d == b->d && a->node < b->node);
}

/* connect_directed.reach: the cheapest way from the core to every node within ``most``,
 * links of class <= k free, the others at length * weight (4 for a road that is not a
 * main road, ``own`` for a main road of class <= k by its type, 1 for one a class below,
 * 2 for the rest; ``main_class``: the class by type, -1 for none). ``cost``: infinity
 * where no way is; ``came_piece``/``came_node``: the link a node was reached over and the
 * node before it, -1 for the core and where no way is. 0, or -1 without memory. */
EXPORT int ntg1_class_reach_1(int32_t n, const int32_t *start, const int32_t *to, const int32_t *piece,
                              const double *length, const uint8_t *cls, const int8_t *main_class,
                              int32_t k, double own, double most, const uint8_t *core,
                              double *cost, int32_t *came_piece, int32_t *came_node)
{
    uint8_t *done = calloc((size_t)n + 1, 1);
    int64_t size = 0, cap = 1024, i;
    Entry *heap;
    int32_t x;

    for (x = 0; x < n; x++)
        if (core[x])
            cap++;
    heap = malloc((size_t)cap * sizeof(Entry));
    if (!done || !heap) {
        free(done); free(heap);
        return -1;
    }
    for (x = 0; x < n; x++) {
        cost[x] = INFINITY;
        came_piece[x] = came_node[x] = -1;
        if (core[x]) {                      /* in node order: a heap as it stands */
            cost[x] = 0.0;
            heap[size].d = 0.0;
            heap[size++].node = x;
        }
    }
    while (size) {
        Entry top = heap[0], last = heap[--size];
        int32_t u = top.node, e;
        double d = top.d;
        i = 0;                              /* the last entry sinks from the top */
        for (;;) {
            int64_t child = 2 * i + 1;
            if (child >= size)
                break;
            if (child + 1 < size && before(&heap[child + 1], &heap[child]))
                child++;
            if (!before(&heap[child], &last))
                break;
            heap[i] = heap[child];
            i = child;
        }
        if (size)
            heap[i] = last;
        if (done[u])
            continue;
        done[u] = 1;
        for (e = start[u]; e < start[u + 1]; e++) {
            int32_t v = to[e], p = piece[e];
            double nd;
            if (done[v])
                continue;
            if (cls[p] <= k)
                nd = d + 0.0;
            else {
                int32_t m = main_class[p];
                double weight = m < 0 ? 4.0 : m <= k ? own : m == k + 1 ? 1.0 : 2.0;
                nd = d + length[p] * weight;
            }
            if (nd <= most && nd < cost[v]) {
                Entry item;
                cost[v] = nd;
                came_piece[v] = p;
                came_node[v] = u;
                if (size == cap) {
                    Entry *more = realloc(heap, (size_t)cap * 2 * sizeof(Entry));
                    if (!more) {
                        free(done); free(heap);
                        return -1;
                    }
                    heap = more;
                    cap *= 2;
                }
                item.d = nd;
                item.node = v;
                i = size++;
                while (i) {
                    int64_t parent = (i - 1) / 2;
                    if (!before(&item, &heap[parent]))
                        break;
                    heap[i] = heap[parent];
                    i = parent;
                }
                heap[i] = item;
            }
        }
    }
    free(done); free(heap);
    return 0;
}

static int32_t find(int32_t *parent, int32_t x)
{
    while (parent[x] != x) {
        parent[x] = parent[parent[x]];
        x = parent[x];
    }
    return x;
}

/* connect_directed.stranded_parts: the drivable links of class <= k that do not have both
 * ends in the core, in parts joined at nodes outside the core. ``out_piece``: those links
 * in rising order, ``out_part``: for each the lowest link of its part (room for
 * ``pieces`` each). How many, or -1 without memory. */
EXPORT int32_t ntg1_class_stranded_1(int32_t n, int32_t pieces, const int32_t *end_a, const int32_t *end_b,
                                     const uint8_t *cls, const uint8_t *drivable, int32_t k,
                                     const uint8_t *core, int32_t *out_piece, int32_t *out_part)
{
    int32_t *parent = malloc(((size_t)pieces + 1) * sizeof(int32_t)), *at = malloc(((size_t)n + 1) * sizeof(int32_t));
    int32_t *lowest = malloc(((size_t)pieces + 1) * sizeof(int32_t));
    int32_t p, x, count = 0, i;

    if (!parent || !at || !lowest) {
        free(parent); free(at); free(lowest);
        return -1;
    }
    for (x = 0; x < n; x++)
        at[x] = -1;
    for (p = 0; p < pieces; p++) {
        int32_t a = end_a[p], b = end_b[p];
        parent[p] = -1;
        lowest[p] = -1;
        if (!(cls[p] <= k && drivable[p]) || (core[a] && core[b]))
            continue;
        parent[p] = p;
        out_piece[count++] = p;
        if (!core[a]) {
            if (at[a] < 0)
                at[a] = p;
            parent[find(parent, p)] = find(parent, at[a]);
        }
        if (!core[b]) {
            if (at[b] < 0)
                at[b] = p;
            parent[find(parent, p)] = find(parent, at[b]);
        }
    }
    for (i = 0; i < count; i++) {           /* rising: the first of a part is its lowest */
        int32_t root = find(parent, out_piece[i]);
        if (lowest[root] < 0)
            lowest[root] = out_piece[i];
        out_part[i] = lowest[root];
    }
    free(parent); free(at); free(lowest);
    return count;
}
