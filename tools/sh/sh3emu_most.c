/* sh3emu_most.c: the MOST network transceiver of the navigation computer (OS8104), as the
 * software's network layer (MOST NetServices) uses it. Included by sh3emu.c.
 *
 * The chip is a set of byte registers behind an address pointer; the FPGA port that carries
 * the accesses is in sh3emu.c. Register names and bits as in the NetServices header
 * mostreg.h:
 *   80 XCR   transceiver control        81 XSR   status (bit 0: lock error)
 *   85 MSGC  message control (write)    86 MSGS  message status
 *   87 NPR   node position              88 IE    interrupt enable
 *   8E CM2   bit 6: activity on the ring (light at the receiver)
 *   90 MPR   number of nodes            96 SBC   synchronous bandwidth, set by the timing master
 *   A0..    received control message    C0..    control message to send, D5 XTS its result
 * After reset the first three data bytes of the transmit buffer (C4..C6) hold the chip's
 * revision; the software refuses a chip that reports zeros there.
 *
 * What is modelled is what the software needs to bring its side of the network up. With the
 * ring off (the default) the registers read as written and the software waits for light,
 * then shuts the box down after about 20 seconds, as a real one does when the car's network
 * sleeps. With the ring on, a timing master is assumed: light, no lock error, a bandwidth
 * value, this node at position 1 of 2. The software then reaches its "network on" state and
 * stays on. A control message the software sends is printed (or kept for the caller, see
 * most_take) and reported as delivered. A message for the software (most_receive) waits in a
 * queue until the chip's receive buffer is free. Who sends such messages (network master,
 * head unit) is not part of this file. The chip's interrupt line (most_int) is active while
 * a message status bit is set whose interrupt the software has enabled (IE, 88).
 *
 * How the software reads the bits was taken from its behaviour, not from the data sheet
 * (which was not at hand): activity is CM2 bit 6 set, lock is XSR bit 0 clear, and the
 * network counts as up when SBC reads above 5. The revision bytes are invented.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define MOST_XCR  0x80
#define MOST_XSR  0x81
#define MOST_MSGC 0x85
#define MOST_MSGS 0x86
#define MOST_NPR  0x87
#define MOST_IE   0x88
#define MOST_CM2  0x8E
#define MOST_MPR  0x90
#define MOST_SBC  0x96
#define MOST_RCMB 0xA0
#define MOST_XCMB 0xC0
#define MOST_XTS  0xD5

#define MOST_MSGS_MRX 0x01
#define MOST_MSGS_MTX 0x02
#define MOST_MSGS_ERR 0x04              /* error, or power-on: set after reset */
#define MOST_MSGS_ALC 0x08
#define MOST_MSGS_TXR 0x40              /* the last transmission was delivered */
#define MOST_MSGC_STX 0x80

typedef struct Most {
    uint8_t reg[0x400];                 /* four pages of 256 */
    uint32_t ptr;
    int ring;                           /* a timing master keeps the ring alive */
    int quiet;
    uint64_t sent, received;
    uint8_t rx[64][20];                 /* waiting for the receive buffer: type, source, 17 data bytes */
    unsigned rx_head, rx_count;
    int rx_free;                        /* the software has taken the last one ("receive buffer enable") */
    uint8_t tx[64][21];                 /* sent, not yet taken by the caller: priority, type, target, 17 data bytes */
    unsigned tx_head, tx_count;
} Most;

static void most_init(Most *t)
{
    memset(t, 0, sizeof *t);
    t->reg[MOST_XCMB + 4] = 0x12; t->reg[MOST_XCMB + 5] = 0x06; t->reg[MOST_XCMB + 6] = 0x02;
    t->reg[MOST_MSGS] = MOST_MSGS_ERR;
    t->rx_free = 1;
}

/* The next waiting message goes into the receive buffer when the software has freed it. */
static void most_deliver(Most *t)
{
    if (!t->ring || !t->rx_free || !t->rx_count) return;
    memcpy(t->reg + MOST_RCMB, t->rx[t->rx_head], 20);
    t->rx_head = (t->rx_head + 1) % 64; t->rx_count--;
    t->rx_free = 0; t->received++;
    t->reg[MOST_MSGS] |= MOST_MSGS_MRX;
}

/* A control message from the ring for this node. 0, or -1 when the queue is full. */
static int most_receive(Most *t, const uint8_t message[20])
{
    if (t->rx_count == 64) return -1;
    memcpy(t->rx[(t->rx_head + t->rx_count++) % 64], message, 20);     /* most_line delivers it */
    return 0;
}

/* The interrupt line: 1 while active. */
static int most_int(const Most *t)
{
    return (t->reg[MOST_MSGS] & t->reg[MOST_IE] & 0x0F) != 0;
}

/* The oldest message the software has sent and the caller has not seen. 1, or 0 when there is none. */
static int most_take(Most *t, uint8_t out[21])
{
    if (!t->tx_count) return 0;
    memcpy(out, t->tx[t->tx_head], 21);
    t->tx_head = (t->tx_head + 1) % 64; t->tx_count--;
    return 1;
}

static uint8_t most_read(Most *t)
{
    uint32_t a = t->ptr++ & 0x3FF;
    uint8_t v = t->reg[a];
    if (!t->ring) return v;
    switch (a) {
    case MOST_XSR: return v & 0xF0;                 /* the masks as written, no error captured */
    case MOST_CM2: return (uint8_t)((v & 0x3F) | 0x40);
    case MOST_NPR: return 1;
    case MOST_MPR: return 2;
    case MOST_SBC: return 0x0A;
    default: return v;
    }
}

static void most_write(Most *t, uint8_t v)
{
    uint32_t a = t->ptr++ & 0x3FF;
    if (a == MOST_MSGS) return;                     /* read only */
    if (a != MOST_MSGC) { t->reg[a] = v; return; }
    t->reg[a] = v & 0x40;                           /* only "receive buffer enable" stays */
    t->reg[MOST_MSGS] &= (uint8_t)~(v & 0x0F);      /* bits 0-3 reset the status bits of the same place */
    if (v & 0x40) t->rx_free = 1;       /* the next one comes when the line is down (most_line) */
    if (v & MOST_MSGC_STX) {
        const uint8_t *x = t->reg + MOST_XCMB;      /* priority, type, target, 17 data bytes */
        t->sent++;
        if (t->tx_count == 64) { t->tx_head = (t->tx_head + 1) % 64; t->tx_count--; }
        memcpy(t->tx[(t->tx_head + t->tx_count++) % 64], x, 21);
        if (!t->quiet) {
            printf("[most] send to %02x%02x, type %02x:", x[2], x[3], x[1]);
            for (int i = 4; i < 21; i++) printf(" %02x", x[i]);
            printf("%s\n", t->ring ? "" : "  (ring off: not delivered)");
        }
        t->reg[MOST_XTS] = t->ring ? 0x10 : 0x00;
        t->reg[MOST_MSGS] = (uint8_t)((t->reg[MOST_MSGS] & ~MOST_MSGS_TXR) | MOST_MSGS_MTX | (t->ring ? MOST_MSGS_TXR : 0));
    }
}
