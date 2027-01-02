/* The searches of higher_levels._Search.through in C: from each source border node the
 * cheapest way to every (link, entry end), then the links on the cheapest route to every
 * other border node. Built by ``python3 -m ntg1 build-native`` (ntg1/native.py) and
 * loaded with ctypes; without it the same search runs in Python.
 *
 * The result must be the Python search's, link for link (two routes of equal cost are
 * common enough to matter), so this code follows it step by step:
 * - the queue pops the lowest (cost, push number), as Python's heapq of (d, n, state);
 * - the links at a node are tried in the order the caller gives (``graph.at`` order);
 * - a cost is (d + link cost) + bend penalty, with the bend computed as Python's
 *   ``abs((hj - h + 180) % 360 - 180)`` (Python's % of floats takes the divisor's sign),
 *   and no fused multiply-add (FP_CONTRACT off, and -ffp-contract=off when built);
 * - of equal arrivals at a target the first in the caller's order is taken, and a
 *   route traced back stops at a state traced before from the same source;
 * - a forbidden turn (turn restrictions: at a node, from one link into another) is not
 *   taken, as the Python search skips (node, link, next link) in ``Graph.forbidden``.
 */
#ifdef _MSC_VER
#pragma fp_contract(off)
#else
#pragma STDC FP_CONTRACT OFF
#endif

#include <math.h>
#include <stdint.h>
#include <stdlib.h>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

typedef struct {
    double d;
    int64_t n;
    int32_t s;
} Item;

typedef struct {
    Item *items;
    int64_t size, cap;
} Heap;

static int before(const Item *a, const Item *b) {
    return a->d < b->d || (a->d == b->d && a->n < b->n);
}

static int push(Heap *h, double d, int64_t n, int32_t s) {
    if (h->size == h->cap) {
        int64_t cap = h->cap ? 2 * h->cap : 1024;
        Item *items = (Item *)realloc(h->items, (size_t)cap * sizeof(Item));
        if (!items)
            return -1;
        h->items = items;
        h->cap = cap;
    }
    int64_t k = h->size++;
    Item it = {d, n, s};
    while (k > 0) {
        int64_t up = (k - 1) / 2;
        if (!before(&it, &h->items[up]))
            break;
        h->items[k] = h->items[up];
        k = up;
    }
    h->items[k] = it;
    return 0;
}

static Item pop(Heap *h) {
    Item top = h->items[0];
    Item last = h->items[--h->size];
    int64_t k = 0;
    for (;;) {
        int64_t c = 2 * k + 1;
        if (c >= h->size)
            break;
        if (c + 1 < h->size && before(&h->items[c + 1], &h->items[c]))
            c++;
        if (!before(&h->items[c], &last))
            break;
        h->items[k] = h->items[c];
        k = c;
    }
    if (h->size > 0)
        h->items[k] = last;
    return top;
}

static double bend(double rate, double h, double hj) {
    double t = hj - h;
    t = t + 180.0;
    double m = fmod(t, 360.0);
    if (m != 0.0) {
        if (m < 0.0)
            m = m + 360.0;
    } else {
        m = 0.0;
    }
    double turn = fabs(m - 180.0);
    return rate * turn;
}

static int forbidden(const int32_t *fb_from, const int32_t *fb_to, int32_t f0, int32_t f1,
                     int32_t from, int32_t to) {
    for (int32_t k = f0; k < f1; k++)
        if (fb_from[k] == from && fb_to[k] == to)
            return 1;
    return 0;
}

/* States are (link, entry end) pairs numbered 0 .. n_states-1, nodes 0 .. n_nodes-1.
 * st_link, st_exit, st_head, st_rate: each state's link, the node it leaves the link at,
 *   its heading, and the bend rate of its link's class.
 * en_ptr[node] .. en_ptr[node + 1]: the states that may be entered at the node, in
 *   order, with the link's cost (en_cost).
 * ar_ptr[node] .. ar_ptr[node + 1]: the states that arrive at the node, in order.
 * sources: the nodes to search from; border: the targets (a source is skipped as its
 *   own target). used_links[link] is set to 1 for each link on a traced route.
 * fb_ptr[node] .. fb_ptr[node + 1] (fb_ptr may be NULL): the forbidden turns at the node,
 *   from link fb_from[k] into link fb_to[k].
 * Returns 0, or -1 when memory runs out. */
static int through(int32_t n_states,
                   const int32_t *st_link, const int32_t *st_exit, const double *st_head,
                   const double *st_rate,
                   const int32_t *en_ptr, const int32_t *en_state, const double *en_cost,
                   const int32_t *ar_ptr, const int32_t *ar_state,
                   const int32_t *sources, int32_t n_sources,
                   const int32_t *border, int32_t n_border,
                   const uint8_t *kept,
                   const int32_t *fb_ptr, const int32_t *fb_from, const int32_t *fb_to,
                   uint8_t *used_links) {
    int rc = 0;
    double *dist = (double *)malloc((size_t)(n_states ? n_states : 1) * sizeof(double));
    int32_t *prev = (int32_t *)malloc((size_t)(n_states ? n_states : 1) * sizeof(int32_t));
    int32_t *seen = (int32_t *)calloc((size_t)(n_states ? n_states : 1), sizeof(int32_t));
    int32_t *traced = (int32_t *)calloc((size_t)(n_states ? n_states : 1), sizeof(int32_t));
    Heap heap = {NULL, 0, 0};
    if (!dist || !prev || !seen || !traced) {
        rc = -1;
        goto done;
    }
    for (int32_t q = 0; q < n_sources; q++) {
        int32_t stamp = q + 1, source = sources[q];
        int64_t n = 0;
        heap.size = 0;
        for (int32_t k = en_ptr[source]; k < en_ptr[source + 1]; k++) {
            int32_t s = en_state[k];
            if (kept && !kept[st_link[s]])
                continue;
            dist[s] = en_cost[k];
            prev[s] = -1;
            seen[s] = stamp;
            if (push(&heap, en_cost[k], n++, s)) {
                rc = -1;
                goto done;
            }
        }
        while (heap.size > 0) {
            Item it = pop(&heap);
            int32_t s = it.s;
            if (it.d > dist[s])
                continue;
            int32_t link = st_link[s], node = st_exit[s];
            double h = st_head[s], rate = st_rate[s];
            int32_t f0 = fb_ptr ? fb_ptr[node] : 0, f1 = fb_ptr ? fb_ptr[node + 1] : 0;
            for (int32_t k = en_ptr[node]; k < en_ptr[node + 1]; k++) {
                int32_t t = en_state[k];
                if (st_link[t] == link || (kept && !kept[st_link[t]]))
                    continue;
                if (f1 > f0 && forbidden(fb_from, fb_to, f0, f1, link, st_link[t]))
                    continue;
                double nd = it.d + en_cost[k];
                nd = nd + bend(rate, h, st_head[t]);
                if (seen[t] != stamp || nd < dist[t]) {
                    dist[t] = nd;
                    prev[t] = s;
                    seen[t] = stamp;
                    if (push(&heap, nd, n++, t)) {
                        rc = -1;
                        goto done;
                    }
                }
            }
        }
        for (int32_t b = 0; b < n_border; b++) {
            int32_t target = border[b];
            if (target == source)
                continue;
            int32_t best = -1;
            for (int32_t k = ar_ptr[target]; k < ar_ptr[target + 1]; k++) {
                int32_t s = ar_state[k];
                if (kept && !kept[st_link[s]])
                    continue;
                if (seen[s] == stamp && (best < 0 || dist[s] < dist[best]))
                    best = s;
            }
            while (best >= 0 && traced[best] != stamp) {
                traced[best] = stamp;
                used_links[st_link[best]] = 1;
                best = prev[best];
            }
        }
    }
done:
    free(dist);
    free(prev);
    free(seen);
    free(traced);
    free(heap.items);
    return rc;
}

EXPORT int ntg1_through(int32_t n_nodes, int32_t n_states,
                        const int32_t *st_link, const int32_t *st_exit, const double *st_head,
                        const double *st_rate,
                        const int32_t *en_ptr, const int32_t *en_state, const double *en_cost,
                        const int32_t *ar_ptr, const int32_t *ar_state,
                        const int32_t *sources, int32_t n_sources,
                        const int32_t *border, int32_t n_border,
                        uint8_t *used_links) {
    (void)n_nodes;
    return through(n_states, st_link, st_exit, st_head, st_rate, en_ptr, en_state, en_cost, ar_ptr, ar_state,
                   sources, n_sources, border, n_border, NULL, NULL, NULL, NULL, used_links);
}

/* The same search in a part of the network: kept[link] is 0 for a link that is not
 * there (its states are passed over wherever they are listed, so what is left is the
 * network of the kept links, each node's states in their order). One set of arrays then
 * serves every part of a network (higher_levels.transit_marks). */
EXPORT int ntg1_through_kept(int32_t n_nodes, int32_t n_states,
                             const int32_t *st_link, const int32_t *st_exit, const double *st_head,
                             const double *st_rate,
                             const int32_t *en_ptr, const int32_t *en_state, const double *en_cost,
                             const int32_t *ar_ptr, const int32_t *ar_state,
                             const int32_t *sources, int32_t n_sources,
                             const int32_t *border, int32_t n_border,
                             const uint8_t *kept, uint8_t *used_links) {
    (void)n_nodes;
    return through(n_states, st_link, st_exit, st_head, st_rate, en_ptr, en_state, en_cost, ar_ptr, ar_state,
                   sources, n_sources, border, n_border, kept, NULL, NULL, NULL, used_links);
}

/* The same search with turn restrictions (Dec 25): fb_ptr has n_nodes + 1 entries, the
 * forbidden turns at each node as (fb_from, fb_to) link pairs; kept may be NULL. The
 * selection of the long-distance levels ignored them before, so a level could keep a
 * U-turn onto a slip road that the unit may not make and leave out the legal way
 * (Hodmezovasarhely, roads 47 and 45: an 11 km loop on Szeged - Debrecen). */
EXPORT int ntg1_through_turns_1(int32_t n_nodes, int32_t n_states,
                                const int32_t *st_link, const int32_t *st_exit, const double *st_head,
                                const double *st_rate,
                                const int32_t *en_ptr, const int32_t *en_state, const double *en_cost,
                                const int32_t *ar_ptr, const int32_t *ar_state,
                                const int32_t *sources, int32_t n_sources,
                                const int32_t *border, int32_t n_border,
                                const uint8_t *kept,
                                const int32_t *fb_ptr, const int32_t *fb_from, const int32_t *fb_to,
                                uint8_t *used_links) {
    (void)n_nodes;
    return through(n_states, st_link, st_exit, st_head, st_rate, en_ptr, en_state, en_cost, ar_ptr, ar_state,
                   sources, n_sources, border, n_border, kept, fb_ptr, fb_from, fb_to, used_links);
}

/* -- the same search on a plan -------------------------------------------------------
 *
 * ``through`` above reads a state's link, exit node, heading and rate, a node's list of
 * entered states and their costs, and a state's cost so far, predecessor and stamp from
 * nine arrays: every step of a search over a country touches five or six places far
 * apart in memory, and waits for each. A plan lays one part of a network (``kept``) out
 * for the search once:
 * - a state is entered at one node only, so the kept states are numbered node by node,
 *   in each node's order, and the states entered at a node are one run of numbers;
 * - a state's record (Entry) holds what a step reads of it: the cost of its link, its
 *   heading and rate, its link, and the run of the node where it leaves the link;
 * - what a search writes of a state (Reach: cost so far, predecessor, stamp) is a
 *   record of its own, in an array each call makes for itself: a plan is only read, so
 *   any number of threads search on one.
 * A step then reads one Entry, and the Entry and the Reach of each state of one run,
 * side by side. Poland's level 3 (1.28 million links): 1.5 times as fast (Dec 24).
 *
 * The steps and their order are those of ``through``: the states of a run stand in the
 * node's order, the queue goes by (cost, push number) and never by a state's number,
 * the arrivals at a target are tried in the caller's order. So the result is the same,
 * link for link (tests/test_search_plan.py; NTG1_SEARCH=both checks every call of a
 * build). A plan made with turn restrictions (``ntg1_plan_new_2``) holds each node's
 * forbidden turns and skips them as ``ntg1_through_turns_1`` does. */

typedef struct {
    double cost, head, rate;
    int32_t link, run, end, exit;   /* exit: the node where the state leaves its link */
} Entry;

typedef struct {
    double dist;
    int32_t prev, seen;
} Reach;

typedef struct {
    int32_t n_nodes, n_states;      /* n_states: the kept ones */
    Entry *entries;                 /* by the new numbers */
    int32_t *run;                   /* run[node] .. run[node + 1]: the states entered at the node */
    int32_t *ar_ptr, *ar_state;     /* as the caller's, with the new numbers and the kept states only */
    int32_t *fb_ptr, *fb_from, *fb_to;  /* the forbidden turns as the caller's, or NULL: none */
} Plan;

EXPORT void ntg1_plan_free_1(void *plan) {
    Plan *p = (Plan *)plan;
    if (!p)
        return;
    free(p->entries);
    free(p->run);
    free(p->ar_ptr);
    free(p->ar_state);
    free(p->fb_ptr);
    free(p->fb_from);
    free(p->fb_to);
    free(p);
}

/* The plan of the network of ``ntg1_through_kept``'s arguments (``kept`` NULL: all of
 * it), with the forbidden turns of ``ntg1_through_turns_1`` (fb_ptr NULL: none), in
 * *plan. Returns 0; -1 when memory runs out; -2 for a network whose states are not each
 * entered at one place of one node's list (the caller then searches with
 * ``ntg1_through_kept`` or ``ntg1_through_turns_1``). The caller's arrays are not needed
 * after the call. */
EXPORT int ntg1_plan_new_2(int32_t n_nodes, int32_t n_states,
                           const int32_t *st_link, const int32_t *st_exit, const double *st_head,
                           const double *st_rate,
                           const int32_t *en_ptr, const int32_t *en_state, const double *en_cost,
                           const int32_t *ar_ptr, const int32_t *ar_state,
                           const uint8_t *kept,
                           const int32_t *fb_ptr, const int32_t *fb_from, const int32_t *fb_to,
                           void **plan) {
    int rc = 0;
    int32_t m = 0, arrivals = 0;
    Plan *p = (Plan *)calloc(1, sizeof(Plan));
    int32_t *number = (int32_t *)malloc((size_t)(n_states ? n_states : 1) * sizeof(int32_t));
    *plan = NULL;
    if (!p || !number) {
        rc = -1;
        goto done;
    }
    for (int32_t s = 0; s < n_states; s++)
        number[s] = -1;
    p->n_nodes = n_nodes;
    p->run = (int32_t *)malloc((size_t)(n_nodes + 1) * sizeof(int32_t));
    p->ar_ptr = (int32_t *)malloc((size_t)(n_nodes + 1) * sizeof(int32_t));
    if (!p->run || !p->ar_ptr) {
        rc = -1;
        goto done;
    }
    for (int32_t node = 0; node < n_nodes; node++) {
        p->run[node] = m;
        for (int32_t k = en_ptr[node]; k < en_ptr[node + 1]; k++) {
            int32_t s = en_state[k];
            if (s < 0 || s >= n_states || st_exit[s] < 0 || st_exit[s] >= n_nodes) {
                rc = -2;
                goto done;
            }
            if (kept && !kept[st_link[s]])
                continue;
            if (number[s] >= 0) {       /* entered twice: no run can hold it */
                rc = -2;
                goto done;
            }
            number[s] = m++;
        }
    }
    p->run[n_nodes] = m;
    p->n_states = m;
    p->entries = (Entry *)calloc((size_t)(m ? m : 1), sizeof(Entry));
    if (!p->entries) {
        rc = -1;
        goto done;
    }
    for (int32_t node = 0; node < n_nodes; node++)
        for (int32_t k = en_ptr[node]; k < en_ptr[node + 1]; k++) {
            int32_t s = en_state[k];
            if (number[s] < 0)
                continue;
            Entry *e = &p->entries[number[s]];
            e->cost = en_cost[k];
            e->head = st_head[s];
            e->rate = st_rate[s];
            e->link = st_link[s];
            e->run = p->run[st_exit[s]];
            e->end = p->run[st_exit[s] + 1];
            e->exit = st_exit[s];
        }
    if (fb_ptr && fb_ptr[n_nodes] > 0) {
        size_t turns = (size_t)fb_ptr[n_nodes];
        p->fb_ptr = (int32_t *)malloc((size_t)(n_nodes + 1) * sizeof(int32_t));
        p->fb_from = (int32_t *)malloc(turns * sizeof(int32_t));
        p->fb_to = (int32_t *)malloc(turns * sizeof(int32_t));
        if (!p->fb_ptr || !p->fb_from || !p->fb_to) {
            rc = -1;
            goto done;
        }
        for (int32_t node = 0; node <= n_nodes; node++)
            p->fb_ptr[node] = fb_ptr[node];
        for (size_t k = 0; k < turns; k++) {
            p->fb_from[k] = fb_from[k];
            p->fb_to[k] = fb_to[k];
        }
    }
    /* the arrivals: a state that is not kept, or kept and entered nowhere, is never
     * reached, and ``through`` passes it over */
    for (int32_t k = 0; k < ar_ptr[n_nodes]; k++)
        if (ar_state[k] >= 0 && ar_state[k] < n_states && number[ar_state[k]] >= 0)
            arrivals++;
    p->ar_state = (int32_t *)malloc((size_t)(arrivals ? arrivals : 1) * sizeof(int32_t));
    if (!p->ar_state) {
        rc = -1;
        goto done;
    }
    arrivals = 0;
    for (int32_t node = 0; node < n_nodes; node++) {
        p->ar_ptr[node] = arrivals;
        for (int32_t k = ar_ptr[node]; k < ar_ptr[node + 1]; k++)
            if (ar_state[k] >= 0 && ar_state[k] < n_states && number[ar_state[k]] >= 0)
                p->ar_state[arrivals++] = number[ar_state[k]];
    }
    p->ar_ptr[n_nodes] = arrivals;
done:
    free(number);
    if (rc)
        ntg1_plan_free_1(p);
    else
        *plan = p;
    return rc;
}

/* ``ntg1_plan_new_2`` without turn restrictions (the library's first plan). */
EXPORT int ntg1_plan_new_1(int32_t n_nodes, int32_t n_states,
                           const int32_t *st_link, const int32_t *st_exit, const double *st_head,
                           const double *st_rate,
                           const int32_t *en_ptr, const int32_t *en_state, const double *en_cost,
                           const int32_t *ar_ptr, const int32_t *ar_state,
                           const uint8_t *kept, void **plan) {
    return ntg1_plan_new_2(n_nodes, n_states, st_link, st_exit, st_head, st_rate, en_ptr, en_state, en_cost,
                           ar_ptr, ar_state, kept, NULL, NULL, NULL, plan);
}

/* The bytes one call of ``ntg1_plan_search_1`` takes for itself while it runs (without
 * its queue, which stays small): what a thread more costs. */
EXPORT int64_t ntg1_plan_search_bytes_1(const void *plan) {
    const Plan *p = (const Plan *)plan;
    return (int64_t)(p->n_states ? p->n_states : 1) * (int64_t)(sizeof(Reach) + sizeof(int32_t));
}

/* ``ntg1_through_kept`` on a plan: sources, border and used_links as there (nodes and
 * links by the caller's numbers). Returns 0, or -1 when memory runs out. */
EXPORT int ntg1_plan_search_1(const void *plan,
                              const int32_t *sources, int32_t n_sources,
                              const int32_t *border, int32_t n_border,
                              uint8_t *used_links) {
    const Plan *p = (const Plan *)plan;
    const Entry *entries = p->entries;
    int rc = 0;
    size_t m = (size_t)(p->n_states ? p->n_states : 1);
    Reach *reach = (Reach *)calloc(m, sizeof(Reach));
    int32_t *traced = (int32_t *)calloc(m, sizeof(int32_t));
    Heap heap = {NULL, 0, 0};
    if (!reach || !traced) {
        rc = -1;
        goto done;
    }
    for (int32_t q = 0; q < n_sources; q++) {
        int32_t stamp = q + 1, source = sources[q];
        int64_t n = 0;
        heap.size = 0;
        for (int32_t s = p->run[source]; s < p->run[source + 1]; s++) {
            reach[s].dist = entries[s].cost;
            reach[s].prev = -1;
            reach[s].seen = stamp;
            if (push(&heap, entries[s].cost, n++, s)) {
                rc = -1;
                goto done;
            }
        }
        while (heap.size > 0) {
            Item it = pop(&heap);
            if (it.d > reach[it.s].dist)
                continue;
            const Entry *from = &entries[it.s];
            int32_t link = from->link, end = from->end;
            double h = from->head, rate = from->rate;
            int32_t f0 = p->fb_ptr ? p->fb_ptr[from->exit] : 0, f1 = p->fb_ptr ? p->fb_ptr[from->exit + 1] : 0;
            for (int32_t t = from->run; t < end; t++) {
                const Entry *e = &entries[t];
                if (e->link == link)
                    continue;
                if (f1 > f0 && forbidden(p->fb_from, p->fb_to, f0, f1, link, e->link))
                    continue;
                double nd = it.d + e->cost;
                nd = nd + bend(rate, h, e->head);
                Reach *r = &reach[t];
                if (r->seen != stamp || nd < r->dist) {
                    r->dist = nd;
                    r->prev = it.s;
                    r->seen = stamp;
                    if (push(&heap, nd, n++, t)) {
                        rc = -1;
                        goto done;
                    }
                }
            }
        }
        for (int32_t b = 0; b < n_border; b++) {
            int32_t target = border[b];
            if (target == source)
                continue;
            int32_t best = -1;
            for (int32_t k = p->ar_ptr[target]; k < p->ar_ptr[target + 1]; k++) {
                int32_t s = p->ar_state[k];
                if (reach[s].seen == stamp && (best < 0 || reach[s].dist < reach[best].dist))
                    best = s;
            }
            while (best >= 0 && traced[best] != stamp) {
                traced[best] = stamp;
                used_links[entries[best].link] = 1;
                best = reach[best].prev;
            }
        }
    }
done:
    free(reach);
    free(traced);
    free(heap.items);
    return rc;
}

/* -- the same search with runs of links joined -----------------------------------------
 *
 * A network of levels 2 and up is mostly runs: every side street cuts a main road into
 * links, and the side streets are not in it. Nine nodes in ten of Belgium's (Dec 31) are
 * plain: two links of the part meet there, no search starts or ends there and no turn
 * is forbidden there. A state entered at a plain node has one state before it, so its
 * cost follows from that state's alone, and no queue is needed to find it.
 *
 * A joined plan holds a part's states entered at the other nodes (heads), each with the
 * run of states that follows it up to the next such node (steps: cost and bend of each)
 * and the heads its last state leads into (edges). The search pops heads only; a run is
 * walked with the additions of ``ntg1_plan_search_1`` in their order, (d + cost) + bend
 * for each state, so every cost is that search's to the last bit. Belgium's level 3:
 * six times fewer records, the searches 5 to 8 times as fast.
 *
 * What the costs do not settle is the state before a head that two states reach at the
 * same cost: there the order of the queue decides in ``through`` (the first to reach it
 * stays), and a joined search pops in another order. But the order of that queue follows
 * from the costs as well. A state is popped by its cost and, among equal costs, by the
 * number of its push; it is pushed while the state before it is popped, a node's states
 * in their order. So of two states of one cost the first popped is the one whose state
 * before was popped first, or, with one state before both, the one that comes first at
 * its node; and a source's states, pushed before all others, come first in their order.
 * ``first`` goes back along both routes until the costs tell (each cost again with the
 * search's own additions). Where two states reach a head at the same cost (tie), both
 * are kept, and when a traced route passes the head, the one whose run's last state is
 * popped first is the state before it (``settle``). That is the route of ``through``,
 * link for link. Jan 1: without this a source with a tie on a route was given back to
 * ``ntg1_plan_search_1``, which was 1 % of the west disc's searches and all but 64 of
 * the 296,162 of the central disc's large network.
 *
 * A source is still given back (``redo``, nothing of it in ``used_links``) when the
 * comparisons take more steps than ``TIE_WORK`` or go deeper than ``TIE_DEPTH``, which
 * costs that no route could have (none or less than none) might do. Of equal arrivals
 * at a target the first in the caller's order is taken, as there.
 * (tests/test_search_joined.py; NTG1_SEARCH=both checks every call of a build.) */

typedef struct {
    double cost, bend;
} Step;                             /* a state of a run: its link's cost, the bend into it */

typedef struct {
    double cost, bend;
    int32_t to, pad;
} Edge;                             /* from a run's last state into a head */

typedef struct {
    double cost;                    /* of its own link */
    int32_t step, steps;            /* its run: steps[step .. step + steps) */
    int32_t edge, edges;            /* what the run's last state leads into */
    int32_t link, dead;             /* dead: the run ends where nothing goes on */
} Head;

typedef struct {
    double dist, tail;              /* the cost at the head, and at its run's last state */
    int32_t prev, seen;
    int32_t tie, pad;               /* tie: 1 + the first of its Tie records, 0: none, -1: being settled */
} Far;

typedef struct {
    int32_t from, next;             /* another head whose run reaches it at its cost; 1 + the next record, 0: none */
} Tie;

typedef struct {
    int32_t n_nodes, n_heads, n_steps, n_edges;
    int64_t states;                 /* the part's states: what a search of the caller's own takes goes by them */
    Head *heads;
    Step *steps;
    int32_t *step_link;
    Edge *edges;
    int32_t *run;                   /* run[node] .. run[node + 1]: the heads entered at the node */
    int32_t *ar_ptr, *ar_head;      /* the heads whose run arrives at the node, in the caller's order */
} Joined;

EXPORT void ntg1_joined_free_1(void *plan) {
    Joined *p = (Joined *)plan;
    if (!p)
        return;
    free(p->heads);
    free(p->steps);
    free(p->step_link);
    free(p->edges);
    free(p->run);
    free(p->ar_ptr);
    free(p->ar_head);
    free(p);
}

/* The joined plan of the network of ``ntg1_plan_new_2``'s arguments, in *plan. ``ends``:
 * every node a search on it will start from or end at (``ntg1_joined_search_1``'s
 * sources and border must be among them). Returns 0; -1 when memory runs out; -2 for a
 * network a plan cannot hold (as ``ntg1_plan_new_2``; the caller then searches as
 * before). The caller's arrays are not needed after the call. */
EXPORT int ntg1_joined_new_1(int32_t n_nodes, int32_t n_states,
                             const int32_t *st_link, const int32_t *st_exit, const double *st_head,
                             const double *st_rate,
                             const int32_t *en_ptr, const int32_t *en_state, const double *en_cost,
                             const int32_t *ar_ptr, const int32_t *ar_state,
                             const uint8_t *kept,
                             const int32_t *fb_ptr, const int32_t *fb_from, const int32_t *fb_to,
                             const int32_t *ends, int32_t n_ends,
                             void **plan) {
    int rc = 0;
    size_t states = (size_t)(n_states ? n_states : 1), nodes = (size_t)n_nodes + 1;
    Joined *p = (Joined *)calloc(1, sizeof(Joined));
    uint8_t *plain = (uint8_t *)calloc(nodes, 1);
    int32_t *head = (int32_t *)malloc(states * sizeof(int32_t));      /* a state's head number, -1: none */
    int32_t *last_of = (int32_t *)malloc(states * sizeof(int32_t));   /* the head a state is the last of */
    uint8_t *entered = (uint8_t *)calloc(states, 1);
    double *cost_of = (double *)malloc(states * sizeof(double));
    int32_t *state_of = NULL;
    int32_t h = 0, m = 0;
    *plan = NULL;
    if (!p || !plain || !head || !last_of || !entered || !cost_of) {
        rc = -1;
        goto done;
    }
    for (int32_t s = 0; s < n_states; s++)
        head[s] = last_of[s] = -1;
    for (int32_t k = 0; k < en_ptr[n_nodes]; k++) {
        int32_t s = en_state[k];
        if (s < 0 || s >= n_states || st_exit[s] < 0 || st_exit[s] >= n_nodes) {
            rc = -2;
            goto done;
        }
        if (kept && !kept[st_link[s]])
            continue;
        if (entered[s]) {               /* entered twice: as ``ntg1_plan_new_2`` */
            rc = -2;
            goto done;
        }
        entered[s] = 1;
        cost_of[s] = en_cost[k];
    }
    for (int32_t k = 0; k < ar_ptr[n_nodes]; k++)
        if (ar_state[k] < 0 || ar_state[k] >= n_states) {
            rc = -2;
            goto done;
        }
    for (int32_t k = 0; k < n_ends; k++)
        if (ends[k] < 0 || ends[k] >= n_nodes) {
            rc = -2;
            goto done;
        }
    /* the plain nodes: two links of the part, neither with both ends there, no forbidden turn */
    for (int32_t v = 0; v < n_nodes; v++) {
        int32_t l[3], n = 0, loop = 0;
        for (int32_t k = en_ptr[v]; k < en_ptr[v + 1] && n < 3; k++) {
            int32_t s = en_state[k], link = st_link[s], j = 0;
            if (kept && !kept[link])
                continue;
            if (st_exit[s] == v)
                loop = 1;
            while (j < n && l[j] != link)
                j++;
            if (j == n)
                l[n++] = link;
        }
        for (int32_t k = ar_ptr[v]; k < ar_ptr[v + 1] && n < 3; k++) {
            int32_t s = ar_state[k], link = st_link[s], j = 0;
            if (kept && !kept[link])
                continue;
            if (st_exit[s] != v)        /* not a state that leaves its link here: no run may pass */
                loop = 1;
            while (j < n && l[j] != link)
                j++;
            if (j == n)
                l[n++] = link;
        }
        plain[v] = (uint8_t)(n == 2 && !loop && !(fb_ptr && fb_ptr[v + 1] > fb_ptr[v]));
    }
    for (int32_t k = 0; k < n_ends; k++)
        plain[ends[k]] = 0;
    /* the heads: the part's states entered at a node that is not plain, node by node */
    p->n_nodes = n_nodes;
    p->run = (int32_t *)malloc(nodes * sizeof(int32_t));
    p->ar_ptr = (int32_t *)malloc(nodes * sizeof(int32_t));
    if (!p->run || !p->ar_ptr) {
        rc = -1;
        goto done;
    }
    for (int32_t v = 0; v < n_nodes; v++) {
        p->run[v] = h;
        for (int32_t k = en_ptr[v]; k < en_ptr[v + 1]; k++) {
            int32_t s = en_state[k];
            if (kept && !kept[st_link[s]])
                continue;
            p->states++;
            if (!plain[v])
                head[s] = h++;
        }
    }
    p->run[n_nodes] = h;
    p->n_heads = h;
    p->heads = (Head *)calloc((size_t)h + 1, sizeof(Head));
    state_of = (int32_t *)malloc(((size_t)h + 1) * sizeof(int32_t));
    if (!p->heads || !state_of) {
        rc = -1;
        goto done;
    }
    for (int32_t s = 0; s < n_states; s++)
        if (head[s] >= 0)
            state_of[head[s]] = s;
    /* the runs, twice: counted, then written */
    for (int pass = 0; pass < 2; pass++) {
        int64_t n_steps = 0, n_edges = 0;
        for (int32_t i = 0; i < h; i++) {
            int32_t cur = state_of[i], count = 0, dead = 0;
            Head *hd = &p->heads[i];
            if (pass) {
                hd->cost = cost_of[cur];
                hd->link = st_link[cur];
                hd->step = (int32_t)n_steps;
                hd->edge = (int32_t)n_edges;
            }
            while (plain[st_exit[cur]]) {
                int32_t v = st_exit[cur], next = -1;
                for (int32_t k = en_ptr[v]; k < en_ptr[v + 1]; k++) {
                    int32_t t = en_state[k];
                    if ((kept && !kept[st_link[t]]) || st_link[t] == st_link[cur])
                        continue;
                    next = t;
                    break;
                }
                if (next < 0 || count >= n_states) {    /* a one-way against it; or round and round */
                    dead = 1;
                    break;
                }
                if (pass) {
                    p->steps[n_steps].cost = cost_of[next];
                    p->steps[n_steps].bend = bend(st_rate[cur], st_head[cur], st_head[next]);
                    p->step_link[n_steps] = st_link[next];
                }
                n_steps++;
                count++;
                cur = next;
            }
            if (pass) {
                hd->steps = count;
                hd->dead = dead;
            }
            if (!dead) {
                int32_t z = st_exit[cur], link = st_link[cur];
                int64_t e0 = n_edges;
                int32_t f0 = fb_ptr ? fb_ptr[z] : 0, f1 = fb_ptr ? fb_ptr[z + 1] : 0;
                for (int32_t k = en_ptr[z]; k < en_ptr[z + 1]; k++) {
                    int32_t t = en_state[k];
                    if ((kept && !kept[st_link[t]]) || st_link[t] == link)
                        continue;
                    if (f1 > f0 && forbidden(fb_from, fb_to, f0, f1, link, st_link[t]))
                        continue;
                    if (pass) {
                        p->edges[n_edges].cost = cost_of[t];
                        p->edges[n_edges].bend = bend(st_rate[cur], st_head[cur], st_head[t]);
                        p->edges[n_edges].to = head[t];
                    }
                    n_edges++;
                }
                if (pass) {
                    hd->edges = (int32_t)(n_edges - e0);
                    last_of[cur] = i;
                }
            }
        }
        if (!pass) {
            if (n_steps > INT32_MAX - 1 || n_edges > INT32_MAX - 1) {
                rc = -2;
                goto done;
            }
            p->n_steps = (int32_t)n_steps;
            p->n_edges = (int32_t)n_edges;
            p->steps = (Step *)malloc(((size_t)n_steps + 1) * sizeof(Step));
            p->step_link = (int32_t *)malloc(((size_t)n_steps + 1) * sizeof(int32_t));
            p->edges = (Edge *)calloc((size_t)n_edges + 1, sizeof(Edge));
            if (!p->steps || !p->step_link || !p->edges) {
                rc = -1;
                goto done;
            }
        }
    }
    /* the arrivals at each node, in the caller's order, by the head whose run arrives */
    p->ar_head = (int32_t *)malloc(((size_t)ar_ptr[n_nodes] + 1) * sizeof(int32_t));
    if (!p->ar_head) {
        rc = -1;
        goto done;
    }
    for (int32_t v = 0; v < n_nodes; v++) {
        p->ar_ptr[v] = m;
        for (int32_t k = ar_ptr[v]; k < ar_ptr[v + 1]; k++) {
            int32_t s = ar_state[k];
            if ((kept && !kept[st_link[s]]) || last_of[s] < 0)
                continue;
            p->ar_head[m++] = last_of[s];
        }
    }
    p->ar_ptr[n_nodes] = m;
done:
    free(plain);
    free(head);
    free(last_of);
    free(entered);
    free(cost_of);
    free(state_of);
    if (rc)
        ntg1_joined_free_1(p);
    else
        *plan = p;
    return rc;
}

/* The bytes one call of ``ntg1_joined_search_1`` takes for itself while it runs. */
EXPORT int64_t ntg1_joined_search_bytes_1(const void *plan) {
    const Joined *p = (const Joined *)plan;
    return (int64_t)(p->n_heads ? p->n_heads : 1) * (int64_t)(sizeof(Far) + 2 * sizeof(int32_t));
}

/* what: 0 the heads, 1 the steps, 2 the edges, 3 the part's states (what a joined plan
 * holds, for the log and the tests). */
EXPORT int64_t ntg1_joined_size_1(const void *plan, int32_t what) {
    const Joined *p = (const Joined *)plan;
    return what == 0 ? p->n_heads : what == 1 ? p->n_steps : what == 2 ? p->n_edges : p->states;
}

#define TIE_WORK 4000000            /* the steps the comparisons of one source may take */
#define TIE_DEPTH 64                /* how deep a tie may ask for another to be settled */

typedef struct {
    const Joined *p;
    Far *reach;
    Tie *ties;
    int64_t work;
    int fail;
} Settling;

/* The cost at state k of head h's run (0: the head itself), as the search adds it up. */
static double cost_at(const Settling *t, int32_t h, int32_t k) {
    const Step *st = &t->p->steps[t->p->heads[h].step];
    double d = t->reach[h].dist;
    for (int32_t j = 0; j < k; j++) {
        d = d + st[j].cost;
        d = d + st[j].bend;
    }
    return d;
}

static void settle(Settling *t, int32_t h, int depth);

/* Whether ``ntg1_plan_search_1`` pops state kx of head hx's run before state ky of head
 * hy's (two states the search has reached; see above). Sets t->fail where it cannot tell. */
static int first(Settling *t, int32_t hx, int32_t kx, int32_t hy, int32_t ky, int depth) {
    const Head *heads = t->p->heads;
    for (;;) {
        t->work -= (int64_t)kx + ky + 1;
        if (t->fail || t->work < 0) {
            t->fail = 1;
            return 0;
        }
        double dx = cost_at(t, hx, kx), dy = cost_at(t, hy, ky);
        if (dx != dy)
            return dx < dy;
        if (hx == hy) {
            if (kx == ky)
                t->fail = 1;            /* one state: not asked for */
            return kx < ky;
        }
        /* one cost: the one pushed first, which is the one whose state before was popped first */
        if (!kx)
            settle(t, hx, depth + 1);
        if (!ky)
            settle(t, hy, depth + 1);
        if (t->fail)
            return 0;
        int32_t px = kx ? hx : t->reach[hx].prev, py = ky ? hy : t->reach[hy].prev;
        if (px < 0)                     /* a state of the source: pushed before all others, in their order */
            return py < 0 ? hx < hy : 1;
        if (py < 0)
            return 0;
        if (!kx && !ky && px == py)     /* one state before both: its node's states in their order */
            return hx < hy;
        if (kx) {
            kx--;
        } else {
            hx = px;
            kx = heads[px].steps;
        }
        if (ky) {
            ky--;
        } else {
            hy = py;
            ky = heads[py].steps;
        }
    }
}

/* The state before head h where several reach it at its cost: the one popped first. */
static void settle(Settling *t, int32_t h, int depth) {
    Far *r = &t->reach[h];
    int32_t k = r->tie;
    if (!k)
        return;
    if (k < 0 || depth > TIE_DEPTH) {   /* asked for while it is being settled: costs of nothing */
        t->fail = 1;
        return;
    }
    if (r->prev < 0) {                  /* a state of the source stays as it was pushed first */
        r->tie = 0;
        return;
    }
    r->tie = -1;
    int32_t best = r->prev;
    for (; k > 0 && !t->fail; k = t->ties[k - 1].next) {
        int32_t c = t->ties[k - 1].from;
        if (c != best && first(t, c, t->p->heads[c].steps, best, t->p->heads[best].steps, depth + 1))
            best = c;
    }
    r->prev = best;
    r->tie = 0;
}

/* ``ntg1_plan_search_1`` on a joined plan. redo[k] is set to 1 for a sources[k] whose
 * routes it could not settle, and nothing of that source is marked (the caller searches
 * it with ``ntg1_plan_search_1``). Returns 0, or -1 when memory runs out. */
EXPORT int ntg1_joined_search_1(const void *plan,
                                const int32_t *sources, int32_t n_sources,
                                const int32_t *border, int32_t n_border,
                                uint8_t *used_links, uint8_t *redo) {
    const Joined *p = (const Joined *)plan;
    const Head *heads = p->heads;
    int rc = 0;
    size_t m = (size_t)(p->n_heads ? p->n_heads : 1);
    Far *reach = (Far *)calloc(m, sizeof(Far));
    int32_t *traced = (int32_t *)calloc(m, sizeof(int32_t));
    int32_t *list = (int32_t *)malloc(m * sizeof(int32_t));
    Tie *ties = NULL;
    int32_t ties_cap = 0;
    Heap heap = {NULL, 0, 0};
    if (!reach || !traced || !list) {
        rc = -1;
        goto done;
    }
    for (int32_t q = 0; q < n_sources; q++) {
        int32_t stamp = q + 1, source = sources[q], count = 0, n_ties = 0;
        int64_t n = 0;
        heap.size = 0;
        for (int32_t s = p->run[source]; s < p->run[source + 1]; s++) {
            reach[s].dist = heads[s].cost;
            reach[s].prev = -1;
            reach[s].seen = stamp;
            reach[s].tie = 0;
            if (push(&heap, heads[s].cost, n++, s)) {
                rc = -1;
                goto done;
            }
        }
        while (heap.size > 0) {
            Item it = pop(&heap);
            if (it.d > reach[it.s].dist)
                continue;
            const Head *hd = &heads[it.s];
            const Step *st = &p->steps[hd->step];
            double d = it.d;
            for (int32_t k = 0; k < hd->steps; k++) {
                d = d + st[k].cost;
                d = d + st[k].bend;
            }
            reach[it.s].tail = d;
            const Edge *e = &p->edges[hd->edge], *end = e + hd->edges;
            for (; e < end; e++) {
                double nd = d + e->cost;
                nd = nd + e->bend;
                Far *r = &reach[e->to];
                if (r->seen != stamp || nd < r->dist) {
                    r->dist = nd;
                    r->prev = it.s;
                    r->seen = stamp;
                    r->tie = 0;
                    if (push(&heap, nd, n++, e->to)) {
                        rc = -1;
                        goto done;
                    }
                } else if (nd == r->dist) {
                    if (n_ties == ties_cap) {
                        int32_t cap = ties_cap ? 2 * ties_cap : 256;
                        Tie *grown = cap > ties_cap ? (Tie *)realloc(ties, (size_t)cap * sizeof(Tie)) : NULL;
                        if (!grown) {
                            rc = -1;
                            goto done;
                        }
                        ties = grown;
                        ties_cap = cap;
                    }
                    ties[n_ties].from = it.s;
                    ties[n_ties].next = r->tie;
                    r->tie = ++n_ties;
                }
            }
        }
        Settling t = {p, reach, ties, TIE_WORK, 0};
        for (int32_t b = 0; b < n_border && !t.fail; b++) {
            int32_t target = border[b];
            if (target == source)
                continue;
            int32_t best = -1;
            for (int32_t k = p->ar_ptr[target]; k < p->ar_ptr[target + 1]; k++) {
                int32_t s = p->ar_head[k];
                if (reach[s].seen == stamp && !heads[s].dead && (best < 0 || reach[s].tail < reach[best].tail))
                    best = s;
            }
            while (best >= 0 && traced[best] != stamp && !t.fail) {
                traced[best] = stamp;
                list[count++] = best;
                settle(&t, best, 0);
                best = reach[best].prev;
            }
        }
        if (t.fail) {
            redo[q] = 1;
            continue;
        }
        for (int32_t k = 0; k < count; k++) {
            const Head *hd = &heads[list[k]];
            const int32_t *links = &p->step_link[hd->step];
            used_links[hd->link] = 1;
            for (int32_t j = 0; j < hd->steps; j++)
                used_links[links[j]] = 1;
        }
    }
done:
    free(reach);
    free(traced);
    free(list);
    free(ties);
    free(heap.items);
    return rc;
}
