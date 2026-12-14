/* sh3emu_ata.c: the DVD drive of the navigation computer, as the software sees it through
 * the FPGA ("ISFPGA", the driver's name for it). Included by sh3emu.c.
 *
 * The FPGA sits between the CPU and an ATAPI drive. Its registers are 16 bits wide, at
 * 0xB8300000 plus:
 *   0x90  flags: bit 0 a data word waits, bit 4 registers can be read, bits 4+5 registers
 *         can be written, bit 7 no room for a data word
 *   0xB8  device control (write) / alternate status (read)
 *   0xC0  data, 0xC4 features / error, 0xC8 sector count, 0xCC sector number,
 *   0xD0  cylinder low, 0xD4 cylinder high, 0xD8 device/head, 0xDC command / status
 * A register read carries the value in its low byte, bit 15 says the value is there, bit 14
 * reports an error. Data from the drive is fetched by the FPGA on request: the software writes
 * the number of words to 0x80 (low 16 bits) and 0x94 (high bits) and reads the data register
 * once to start the fetch; that read returns nothing. Only then do data words wait, and the
 * software lets DMA channel 1 collect them. The other registers (power, reset line at 0x84
 * and 0x88) are left to the caller, which keeps what was written.
 *
 * The drive is an ATAPI DVD-ROM written from the ATA/ATAPI and MMC standards. It serves
 * 2048-byte sectors from an image file; without a file it is a drive with no disc. Commands
 * finish at once. Every command is printed ("[dvd] ..."), so a run shows what the software
 * reads from the disc.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define ATA_ERR  0x01
#define ATA_DRQ  0x08
#define ATA_DSC  0x10
#define ATA_DRDY 0x40
#define ATA_BUF  (32 * 2048)

typedef struct Ata {
    FILE *iso;
    uint64_t sectors;                   /* size of the disc, 0: no disc */
    uint8_t feat, err, sc, sn, cl, ch, dh, stat, devctl;
    int packet_n;                       /* bytes of the command packet received, -1: none expected */
    uint8_t packet[12];
    uint8_t buf[ATA_BUF];
    uint32_t len, pos, block_end;       /* data for the host: all of it, read so far, end of this block */
    uint32_t limit;                     /* most bytes per block, set by the host */
    uint32_t lba, blocks;               /* sectors still to load after buf */
    uint32_t out_left;                  /* bytes the host still sends (MODE SELECT), then the command ends */
    uint8_t key, asc, ascq;             /* sense data */
    int attention;                      /* the disc was changed: reported once */
    int intrq;                          /* the drive's interrupt line; reading the status register drops it */
    uint32_t rx_set, rx_left;           /* FPGA: words asked for, words it may still fetch */
    int rx_armed;                       /* the count was written, the starting read is still to come */
    int quiet;
    uint64_t commands, sectors_read;
} Ata;

static void ata_signature(Ata *a)
{
    a->err = 1; a->sc = 1; a->sn = 1; a->cl = 0x14; a->ch = 0xEB; a->dh = 0;
    a->stat = 0; a->intrq = 0; a->rx_left = 0; a->rx_armed = 0;
    a->packet_n = -1; a->len = a->pos = a->block_end = 0; a->blocks = 0; a->out_left = 0;
}

static void ata_init(Ata *a)
{
    memset(a, 0, sizeof *a);
    ata_signature(a);
}

static int ata_open(Ata *a, const char *path)
{
    a->iso = fopen(path, "rb");
    if (!a->iso) return -1;
    fseeko(a->iso, 0, SEEK_END);
    a->sectors = (uint64_t)ftello(a->iso) / 2048;
    a->attention = 1;
    return 0;
}

static void ata_done(Ata *a)                        /* command finished without error */
{
    a->stat = ATA_DRDY | ATA_DSC; a->err = 0; a->sc = 3;
    a->len = a->pos = a->block_end = 0; a->blocks = 0;
    a->intrq = 1;
}

static void ata_fail(Ata *a, int key, int asc, int ascq)
{
    a->key = (uint8_t)key; a->asc = (uint8_t)asc; a->ascq = (uint8_t)ascq;
    a->stat = ATA_DRDY | ATA_ERR; a->err = (uint8_t)(key << 4); a->sc = 3;
    a->len = a->pos = a->block_end = 0; a->blocks = 0;
    a->intrq = 1;
    if (!a->quiet) printf("[dvd]   -> error, sense %x/%02x/%02x\n", key, asc, ascq);
}

static void ata_abort(Ata *a)                       /* a command this drive does not have */
{
    a->stat = ATA_DRDY | ATA_ERR; a->err = 0x04;
    a->intrq = 1;
}

static void ata_next_block(Ata *a)                  /* offer the next block of data, or finish */
{
    if (a->pos >= a->len) {
        if (!a->blocks) { ata_done(a); return; }
        uint32_t n = a->blocks > ATA_BUF / 2048 ? ATA_BUF / 2048 : a->blocks;
        memset(a->buf, 0, (size_t)n * 2048);
        /* pread, not fseek + fread: copies of the machine made with fork() share the file's offset */
        if (pread(fileno(a->iso), a->buf, (size_t)n * 2048, (off_t)a->lba * 2048) != (ssize_t)n * 2048) {
            ata_fail(a, 3, 0x11, 0);                /* medium error: unrecovered read error */
            return;
        }
        a->lba += n; a->blocks -= n; a->sectors_read += n;
        a->len = n * 2048; a->pos = 0;
    }
    uint32_t n = a->len - a->pos;
    if (n > a->limit) n = a->limit;
    if (n > 2048) n -= n % 2048;                    /* as drives do: whole sectors per block */
    a->block_end = a->pos + n;
    a->cl = (uint8_t)n; a->ch = (uint8_t)(n >> 8);
    a->sc = 2;                                      /* data, to the host */
    a->stat = ATA_DRDY | ATA_DSC | ATA_DRQ;
    a->intrq = 1;
}

static void ata_reply(Ata *a, uint32_t length, uint32_t wanted)     /* buf holds a reply of this length */
{
    a->len = length < wanted ? length : wanted;
    a->pos = 0; a->blocks = 0;
    ata_next_block(a);
}

static void ata_be16(uint8_t *p, uint32_t v) { p[0] = (uint8_t)(v >> 8); p[1] = (uint8_t)v; }
static void ata_be32(uint8_t *p, uint32_t v) { ata_be16(p, v >> 16); ata_be16(p + 2, v); }
static uint32_t ata_get16(const uint8_t *p) { return (uint32_t)p[0] << 8 | p[1]; }
static uint32_t ata_get32(const uint8_t *p) { return ata_get16(p) << 16 | ata_get16(p + 2); }

static void ata_msf(uint8_t *p, uint32_t lba)
{
    lba += 150;
    p[0] = 0; p[1] = (uint8_t)(lba / 75 / 60); p[2] = (uint8_t)(lba / 75 % 60); p[3] = (uint8_t)(lba % 75);
}

static void ata_packet(Ata *a)                      /* the 12-byte command packet is complete */
{
    const uint8_t *c = a->packet;
    uint8_t *b = a->buf;
    int op = c[0];
    if (!a->quiet && op != 0x28 && op != 0xA8) {
        printf("[dvd] packet");
        for (int i = 0; i < 12; i++) printf(" %02x", c[i]);
        printf("\n");
    }
    memset(b, 0, 2048 + 8);
    if (op == 0x03) {                               /* REQUEST SENSE */
        b[0] = 0x70; b[2] = a->key; b[7] = 10; b[12] = a->asc; b[13] = a->ascq;
        a->key = a->asc = a->ascq = 0;
        ata_reply(a, 18, c[4]);
        return;
    }
    if (op == 0x12) {                               /* INQUIRY */
        b[0] = 0x05; b[1] = 0x80; b[3] = 0x32; b[4] = 31;
        memcpy(b + 8, "FJ-TEN  DVD-ROM DV-01   1.00", 28);
        ata_reply(a, 36, c[4]);
        return;
    }
    if (op == 0x4A) {                               /* GET EVENT STATUS NOTIFICATION */
        if (!(c[1] & 1)) { ata_fail(a, 5, 0x24, 0); return; }
        if (c[4] & 0x10) {                          /* media */
            ata_be16(b, 4); b[2] = 4; b[3] = 0x10;
            b[4] = a->attention ? 2 : 0;            /* new media / no change */
            b[5] = a->sectors ? 2 : 0;              /* media present */
        } else { b[2] = 0x80; b[3] = 0x10; }
        ata_reply(a, 8, ata_get16(c + 7));
        return;
    }
    if (op == 0x46) {                               /* GET CONFIGURATION: a DVD-ROM drive */
        ata_be32(b, 16); ata_be16(b + 6, a->sectors ? 0x10 : 0);
        b[10] = 3; b[11] = 8;                       /* the profile list */
        ata_be16(b + 12, 0x10); b[14] = a->sectors ? 1 : 0;
        ata_be16(b + 16, 0x08);
        ata_reply(a, 20, ata_get16(c + 7));
        return;
    }
    if (op == 0x5A) {                               /* MODE SENSE(10) */
        int page = c[2] & 0x3F;
        uint32_t n = 8;
        b[2] = a->sectors ? 0x41 : 0x70;            /* medium type: 120 mm DVD-ROM / no disc */
        if (page == 0x01 || page == 0x3F) { b[n] = 0x01; b[n + 1] = 6; b[n + 3] = 5; n += 8; }
        if (page == 0x0D || page == 0x3F) { b[n] = 0x0D; b[n + 1] = 6; b[n + 3] = 1; b[n + 5] = 60; b[n + 7] = 75; n += 8; }
        if (page == 0x0E || page == 0x3F) { b[n] = 0x0E; b[n + 1] = 14; b[n + 2] = 4; n += 16; }
        if (page == 0x2A || page == 0x3F) {         /* capabilities and mechanical status */
            b[n] = 0x2A; b[n + 1] = 18; b[n + 2] = 0x0B; b[n + 4] = 0x71; b[n + 6] = 0x29;
            ata_be16(b + n + 8, 5632); ata_be16(b + n + 10, 2); ata_be16(b + n + 12, 512); ata_be16(b + n + 14, 5632);
            n += 20;
        }
        if (n == 8) { ata_fail(a, 5, 0x24, 0); return; }
        ata_be16(b, n - 2);
        ata_reply(a, n, ata_get16(c + 7));
        return;
    }
    if (op == 0x55) {                               /* MODE SELECT(10): taken and ignored */
        a->out_left = ata_get16(c + 7);
        if (!a->out_left) { ata_done(a); return; }
        a->cl = (uint8_t)a->out_left; a->ch = (uint8_t)(a->out_left >> 8);
        a->sc = 0; a->stat = ATA_DRDY | ATA_DSC | ATA_DRQ;
        a->intrq = 1;
        return;
    }
    if (op == 0xBD) { b[5] = 1; ata_reply(a, 8, ata_get16(c + 8)); return; }    /* MECHANISM STATUS */
    if (op == 0x1B || op == 0x1E || op == 0xBB) { ata_done(a); return; }        /* START STOP, PREVENT ALLOW, SET SPEED */
    /* everything below needs a disc */
    if (!a->sectors) { ata_fail(a, 2, 0x3A, 0); return; }                       /* not ready: medium not present */
    if (a->attention) { a->attention = 0; ata_fail(a, 6, 0x28, 0); return; }    /* medium may have changed */
    switch (op) {
    case 0x00: case 0x2B: case 0x35:                /* TEST UNIT READY, SEEK, SYNCHRONIZE CACHE */
        ata_done(a); return;
    case 0x25:                                      /* READ CAPACITY */
        ata_be32(b, (uint32_t)a->sectors - 1); ata_be32(b + 4, 2048);
        ata_reply(a, 8, 8); return;
    case 0x28: case 0xA8: {                         /* READ(10), READ(12) */
        uint32_t lba = ata_get32(c + 2), count = op == 0x28 ? ata_get16(c + 7) : ata_get32(c + 6);
        if (!a->quiet) printf("[dvd] read %u +%u\n", lba, count);
        if ((uint64_t)lba + count > a->sectors) { ata_fail(a, 5, 0x21, 0); return; }
        a->lba = lba; a->blocks = count; a->len = a->pos = 0;
        ata_next_block(a); return;
    }
    case 0x43: {                                    /* READ TOC: one data track */
        int msf = c[1] & 2, format = c[2] & 15 ? c[2] & 15 : c[9] >> 6;
        if (format == 0) {
            uint32_t n = 4;
            b[2] = 1; b[3] = 1;
            if (c[6] <= 1) {
                b[n + 1] = 0x14; b[n + 2] = 1;
                if (msf) ata_msf(b + n + 4, 0);
                n += 8;
            }
            b[n + 1] = 0x16; b[n + 2] = 0xAA;
            if (msf) ata_msf(b + n + 4, (uint32_t)a->sectors); else ata_be32(b + n + 4, (uint32_t)a->sectors);
            n += 8;
            ata_be16(b, n - 2);
            ata_reply(a, n, ata_get16(c + 7));
        } else if (format == 1) {
            ata_be16(b, 10); b[2] = 1; b[3] = 1; b[5] = 0x14; b[6] = 1;
            ata_reply(a, 12, ata_get16(c + 7));
        } else ata_fail(a, 5, 0x24, 0);
        return;
    }
    case 0x51:                                      /* READ DISC INFORMATION */
        ata_be16(b, 32); b[2] = 0x0E; b[3] = 1; b[4] = 1; b[5] = 1; b[6] = 1; b[7] = 0x20;
        ata_reply(a, 34, ata_get16(c + 7)); return;
    case 0xAD:                                      /* READ DVD STRUCTURE */
        if (c[7] == 0) {                            /* physical format: one layer, read only */
            ata_be16(b, 2048 + 2);
            b[4] = 1; b[5] = 0x0F; b[6] = 1;
            ata_be32(b + 8, 0x30000); ata_be32(b + 12, 0x30000 + (uint32_t)a->sectors - 1);
            ata_reply(a, 2048 + 4, ata_get16(c + 8));
        } else if (c[7] == 1) { ata_be16(b, 6); ata_reply(a, 8, ata_get16(c + 8)); }     /* no copy protection */
        else if (c[7] == 4) { ata_be16(b, 2048 + 2); ata_reply(a, 2048 + 4, ata_get16(c + 8)); }
        else ata_fail(a, 5, 0x24, 0);
        return;
    default:
        if (!a->quiet) printf("[dvd]   packet %02x is not modelled\n", op);
        ata_fail(a, 5, 0x20, 0); return;            /* illegal request: invalid command */
    }
}

static void ata_identify(Ata *a)                    /* IDENTIFY PACKET DEVICE */
{
    static const char model[41] = "FJ-TEN DVD-ROM DV-01                    ";
    uint8_t *b = a->buf;
    memset(b, 0, 512);
    b[0] = 0xC0; b[1] = 0x85;                       /* word 0: ATAPI, CD/DVD, removable, 12-byte packets */
    for (int i = 0; i < 20; i++) b[20 + (i ^ 1)] = (uint8_t)"SH3EMU00000000000001"[i];
    for (int i = 0; i < 8; i++) b[46 + (i ^ 1)] = (uint8_t)"1.00    "[i];
    for (int i = 0; i < 40; i++) b[54 + (i ^ 1)] = (uint8_t)model[i];
    b[99] = 0x02;                                   /* word 49: LBA */
    b[106] = 0x02;                                  /* word 53: words 64-70 hold */
    b[128] = 0x03;                                  /* word 64: PIO modes 3 and 4 */
    b[130] = 180; b[132] = 180; b[134] = 0x2C; b[135] = 0x01; b[136] = 180;     /* words 65-68: cycle times */
    b[160] = 0x1E;                                  /* word 80: ATA/ATAPI-1 to 4 */
    a->len = 512; a->pos = 0; a->block_end = 512; a->blocks = 0;
    a->sc = 2; a->stat = ATA_DRDY | ATA_DSC | ATA_DRQ;
    a->intrq = 1;
}

static void ata_command(Ata *a, int cmd)
{
    a->commands++;
    if (!a->quiet && cmd != 0xA0) printf("[dvd] command %02x, device %d\n", cmd, a->dh >> 4 & 1);
    if (a->dh & 0x10) return;                       /* there is no second device */
    a->packet_n = -1; a->out_left = 0;
    switch (cmd) {
    case 0x08: case 0x90: ata_signature(a); break;  /* DEVICE RESET, EXECUTE DEVICE DIAGNOSTIC */
    case 0xA0:                                      /* PACKET */
        a->limit = (uint32_t)a->ch << 8 | a->cl;
        if (a->limit == 0 || a->limit > 0xFFFE) a->limit = 0xFFFE;
        a->limit &= ~1u;
        a->packet_n = 0; a->sc = 1;                 /* command, from the host */
        a->stat = ATA_DRDY | ATA_DSC | ATA_DRQ;
        break;
    case 0xA1: ata_identify(a); break;
    case 0xEC: ata_signature(a); ata_abort(a); break;       /* IDENTIFY DEVICE: an ATAPI drive answers with its signature */
    case 0xE0: case 0xE1: case 0xE2: case 0xE3: case 0xE6: case 0xEF:           /* power modes, SET FEATURES */
        a->stat = ATA_DRDY | ATA_DSC; a->err = 0; a->intrq = 1; break;
    case 0xE5: a->sc = 0xFF; a->stat = ATA_DRDY | ATA_DSC; a->err = 0; a->intrq = 1; break;     /* CHECK POWER MODE: active */
    default: ata_abort(a); break;
    }
}

static int ata_data_waits(const Ata *a)             /* a data word for the host is ready */
{
    return a->rx_left && (a->stat & ATA_DRQ) && (a->sc & 2) && a->pos < a->block_end;
}

/* One register access, offset from the FPGA port's base. Returns 0 when the register is not the drive's.
   Data words: the FPGA swaps the two bytes of each ATA word, so that a 16-bit store on this big-endian
   CPU puts the disc's bytes into memory in their order. */
static int ata_read(Ata *a, uint32_t offset, uint32_t *value)
{
    int other = a->dh & 0x10;                       /* the missing second device reads as zeros */
    uint32_t v;
    switch (offset) {
    case 0x90: *value = 0x30 | (uint32_t)ata_data_waits(a); return 1;
    case 0xC0:
        if (a->rx_armed) { a->rx_armed = 0; a->rx_left = a->rx_set; *value = 0; return 1; }
        if (!ata_data_waits(a)) { *value = 0; return 1; }
        *value = (uint32_t)a->buf[a->pos] << 8 | (uint32_t)a->buf[a->pos + 1];
        a->pos += 2; a->rx_left--;
        if (a->pos >= a->block_end) ata_next_block(a);
        return 1;
    case 0xDC: a->intrq = 0; /* fall through */
    case 0xB8: v = other ? 0 : a->stat; break;
    case 0xC4: v = other ? 0 : a->err; break;
    case 0xC8: v = other ? 0 : a->sc; break;
    case 0xCC: v = other ? 0 : a->sn; break;
    case 0xD0: v = other ? 0 : a->cl; break;
    case 0xD4: v = other ? 0 : a->ch; break;
    case 0xD8: v = a->dh; break;
    default: return 0;
    }
    *value = 0x8000 | v;
    return 1;
}

static int ata_write(Ata *a, uint32_t offset, uint32_t v)
{
    switch (offset) {
    case 0xC0:
        if (a->packet_n >= 0 && a->packet_n < 12) {
            a->packet[a->packet_n++] = (uint8_t)(v >> 8); a->packet[a->packet_n++] = (uint8_t)v;
            if (a->packet_n == 12) { a->packet_n = -1; ata_packet(a); }
        } else if (a->out_left) {
            a->out_left = a->out_left > 2 ? a->out_left - 2 : 0;
            if (!a->out_left) ata_done(a);
        }
        return 1;
    case 0xB8:
        if ((v & 4) && !(a->devctl & 4)) { if (!a->quiet) printf("[dvd] software reset\n"); ata_signature(a); }
        a->devctl = (uint8_t)v; return 1;
    case 0xC4: a->feat = (uint8_t)v; return 1;
    case 0xC8: a->sc = (uint8_t)v; return 1;
    case 0xCC: a->sn = (uint8_t)v; return 1;
    case 0xD0: a->cl = (uint8_t)v; return 1;
    case 0xD4: a->ch = (uint8_t)v; return 1;
    case 0xD8: a->dh = (uint8_t)v; return 1;
    case 0xDC: ata_command(a, (int)(v & 0xFF)); return 1;
    case 0x80: a->rx_set = (a->rx_set & 0xFF0000u) | (v & 0xFFFF); a->rx_armed = 1; return 0;
    case 0x94: a->rx_set = (a->rx_set & 0xFFFFu) | (v & 0xFF) << 16; a->rx_armed = 1; return 0;
    case 0x88:                                      /* bit 7 holds the drive's reset line; the caller keeps the value */
        if (v & 0x80) ata_signature(a);
        return 0;
    default: return 0;
    }
}
