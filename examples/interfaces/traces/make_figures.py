#!/usr/bin/env python3
"""Turn the logic analyzer recordings (*.vcd) of the serial interface examples
into TikZ figures for the slides (Lecture/figures/serial/*.tex).

The recordings come from wokwi-cli --vcd-file (see README.md in this folder).
Channels as in diagram.json: D0 UART TX (GP0), D1 SDA (GP4), D2 SCL (GP5),
D3 SCK (GP18), D4 COPI (GP19), D5 LATCH (GP17); uart_echo.vcd has D7 on
UART RX (GP1), spi_q_outputs.vcd / err_spi_latch_early.vcd have the 74HC595
outputs Q0, Q1, Q2, Q3, Q7 on D0, D1, D2, D6, D7.

Run:  python3 make_figures.py      (pure Python, no packages needed)
It also prints the measured values that the slides and notes quote.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'figures', 'serial'))


# --------------------------------------------------------------------------
# VCD reading and protocol decoders
# --------------------------------------------------------------------------
def load(name):
    """Return ({channel: [(t_ns, level), ...]}, [(t_ns, channel, level), ...]).
    Events keep the file order (Wokwi writes simultaneous changes in the
    order they happened)."""
    ids, ch, ev, t = {}, {}, [], 0
    for line in open(os.path.join(HERE, name)):
        line = line.strip()
        if line.startswith('$var'):
            p = line.split()
            ids[p[3]] = p[4]
            ch[p[4]] = []
        elif line.startswith('#'):
            t = int(line[1:])
        elif line and line[0] in '01' and line[1:] in ids:
            n, v = ids[line[1:]], int(line[0])
            if not ch[n] or ch[n][-1][1] != v:
                ch[n].append((t, v))
                ev.append((t, n, v))
    return ch, ev


def level(ch, t):
    v = ch[0][1]
    for tt, vv in ch:
        if tt <= t:
            v = vv
        else:
            break
    return v


def uart_decode(ch, bit_ns):
    """Receiver model: wait for a falling edge, sample in the middle of each
    bit. Returns [(t_start, byte, stop_ok)]."""
    out, busy_until = [], -1
    for t, v in ch:
        if v != 0 or t == 0 or t < busy_until:
            continue
        bits = [level(ch, t + bit_ns * (k + 1.5)) for k in range(8)]
        stop = level(ch, t + bit_ns * 9.5)
        out.append((t, sum(b << k for k, b in enumerate(bits)), stop == 1))
        busy_until = t + bit_ns * 9.5
    return out


def i2c_decode(ev, sda='D1', scl='D2'):
    """Returns transfers [{'t0','t1','items'}]; items are ('S'|'Sr'|'P', t) or
    (byte, ack, t_first_bit, t_ack_bit) with t = SCL rising edges."""
    # Wokwi writes a peripheral's SDA change before the simultaneous SCL fall:
    # order equal timestamps as SCL fall -> SDA -> SCL rise.
    e = sorted(((t, (0 if v == 0 else 2) if n == scl else 1, n, v)
                for t, n, v in ev if n in (sda, scl)), key=lambda x: x[:2])
    st, trans, cur = {sda: 1, scl: 1}, [], None
    for t, _, n, v in e:
        if t == 0:
            st[n] = v
            continue
        if n == sda and st[scl] == 1:
            if v == 0:
                if cur is None:
                    cur = {'t0': t, 'seq': []}
                cur['seq'].append(('Sr' if cur['seq'] else 'S', t))
            elif cur:
                cur['t1'] = t
                cur['seq'].append(('P', t))
                trans.append(cur)
                cur = None
        if n == scl and v == 1 and cur is not None:
            cur['seq'].append(('b', t, st[sda]))
        st[n] = v
    for tr in trans:
        items, bits, tb = [], [], None
        for x in tr['seq']:
            if x[0] == 'b':
                if not bits:
                    tb = x[1]
                bits.append(x[2])
                if len(bits) == 9:
                    byte = sum(b << (7 - i) for i, b in enumerate(bits[:8]))
                    items.append((byte, bits[8] == 0, tb, x[1]))
                    bits = []
            else:
                items.append((x[0], x[1]))
                bits = []
        tr['items'] = items
    return trans


def rising(ch):
    return [t for t, v in ch if v == 1 and t > 0]


# --------------------------------------------------------------------------
# TikZ helpers
# --------------------------------------------------------------------------
class Fig:
    def __init__(self, t0, t1, width=16.0, x0=0.0):
        self.t0, self.t1, self.w, self.x0 = t0, t1, width, x0
        self.lines = []

    def x(self, t):
        return self.x0 + (t - self.t0) / (self.t1 - self.t0) * self.w

    def add(self, s):
        self.lines.append(s)

    def wave(self, ch, y, h=0.55, name=None, style='thick,rwuviolet'):
        lv = level(ch, self.t0)
        pts = [(self.x(self.t0), y + lv * h)]
        for t, v in ch:
            if self.t0 < t < self.t1 and v != lv:
                xx = self.x(t)
                pts += [(xx, y + lv * h), (xx, y + v * h)]
                lv = v
        pts.append((self.x(self.t1), y + lv * h))
        self.add(r'\draw[%s] %s;' % (style, ' -- '.join('(%.3f,%.3f)' % p for p in pts)))
        if name:
            self.add(r'\node[left,font=\sffamily\small] at (%.3f,%.3f) {%s};'
                     % (self.x0 - 0.1, y + h / 2, name))

    def axis(self, y, step_ns, fmt, label):
        self.add(r'\draw[gray] (%.3f,%.3f) -- (%.3f,%.3f);' % (self.x0, y, self.x0 + self.w, y))
        t = math.ceil(self.t0 / step_ns) * step_ns
        while t <= self.t1 + 1:
            xx = self.x(t)
            self.add(r'\draw[gray] (%.3f,%.3f) -- ++(0,-0.12) node[below,font=\sffamily\scriptsize,black] {%s};'
                     % (xx, y, fmt(t)))
            t += step_ns
        self.add(r'\node[right,font=\sffamily\scriptsize] at (%.3f,%.3f) {%s};'
                 % (self.x0 + self.w + 0.05, y - 0.3, label))

    def save(self, name, extra_before='', extra_after=''):
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, name), 'w') as f:
            f.write('%% generated by examples/interfaces/traces/make_figures.py -- do not edit\n')
            f.write('\\begin{tikzpicture}[>=Stealth,scale=%g]\n' % SCALE + extra_before)
            f.write('\n'.join(self.lines) + '\n' + extra_after + '\\end{tikzpicture}\n')


def chr_label(b):
    if b == 13:
        return r'\textbackslash r'
    if b == 10:
        return r'\textbackslash n'
    if b == 32:
        return r'\textvisiblespace'
    return "`%s'" % chr(b)


US = 1000.0  # ns per µs
# geometry is drawn at this scale, text keeps its size: larger text on the slide
SCALE = 0.78
FACTS = []


def fact(s):
    FACTS.append(s)
    print(s)


# --------------------------------------------------------------------------
# UART
# --------------------------------------------------------------------------
BIT = 1e9 / 115200


def fig_uart_echo():
    ch, _ = load('uart_echo.vcd')
    tx, rx = ch['D0'], ch['D7']
    ftx, frx = uart_decode(tx, BIT), uart_decode(rx, BIT)
    t0, t1 = 1765.5 * US, 2300 * US
    f = Fig(t0, t1)
    f.wave(rx, 2.0, name='RX (GP1)')
    f.wave(tx, 0.0, name='TX (GP0)')
    for frames, y, col in ((frx, 2.0, 'rwucyan'), (ftx, 0.0, 'rwuviolet')):
        for ts, b, ok in frames:
            if ts < t0 or ts > t1:
                continue
            xa, xb = max(f.x(ts), 0), min(f.x(ts + 10 * BIT), f.w)
            f.add(r'\draw[%s,fill=%s!12] (%.3f,%.3f) rectangle (%.3f,%.3f);' % (col, col, xa, y + 0.7, xb, y + 1.2))
            f.add(r'\node[font=\sffamily\small] at (%.3f,%.3f) {%s};' % ((xa + xb) / 2, y + 0.95, chr_label(b)))
    a_rx = [fr for fr in frx if fr[1] == ord('a')][0]
    a_tx = [fr for fr in ftx if fr[1] == ord('A')][-1]   # the echo, not the A of "UART"
    rx_end = a_rx[0] + 9.5 * BIT          # receiver has the byte after the stop bit sample
    d = (a_tx[0] - rx_end) / US
    f.add(r'\draw[->,thick,rwucyandark] (%.3f,1.95) -- (%.3f,1.25);' % (f.x(rx_end), f.x(a_tx[0]) + 0.05))
    f.add(r'\node[left,font=\sffamily\scriptsize,align=right,rwucyandark] at (%.3f,1.55) {received `a\textquotesingle: toupper(),\\then into the TX FIFO};' % (f.x(rx_end) - 0.1))
    f.add(r'\draw[<->,rwucyandark] (%.3f,-0.35) -- node[below,font=\sffamily\scriptsize] {waits %.0f\,\textmu s: TX is still busy with \textbackslash r\textbackslash n} (%.3f,-0.35);'
          % (f.x(rx_end), d, f.x(a_tx[0])))
    f.axis(-1.15, 50 * US, lambda t: '%.2f' % (t / 1e6), 'ms')
    f.save('uart_echo.tex')
    gaps = [(ftx[i + 1][0] - ftx[i][0]) / US for i in range(len(ftx) - 1)]
    fact('UART: bit %.2f us, frame %.1f us, TX frame spacing min/max %.2f/%.2f us, echo delay after RX stop sample %.1f us'
         % (BIT / US, 10 * BIT / US, min(gaps), max(gaps), d))
    banner = ftx[:[fr[1] for fr in ftx].index(10) + 1]
    fact('UART: "UART echo ready\\r\\n" = %d bytes in %.3f ms (%.0f bytes/s)'
         % (len(banner), (banner[-1][0] + 10 * BIT - banner[0][0]) / 1e6, 115200 / 10))


def fig_uart_frame():
    ch, _ = load('uart_echo.vcd')
    tx = ch['D0']
    ts = [fr for fr in uart_decode(tx, BIT) if fr[1] == ord('A')][-1][0]
    f = Fig(ts - 1.0 * BIT, ts + 11.0 * BIT)
    names = ['start'] + ['D%d' % i for i in range(8)] + ['stop']
    for k in range(11):
        xx = f.x(ts + k * BIT)
        f.add(r'\draw[gray!60,dashed] (%.3f,-0.25) -- (%.3f,1.45);' % (xx, xx))
    for k, n in enumerate(names):
        xc = f.x(ts + (k + 0.5) * BIT)
        v = level(tx, ts + (k + 0.5) * BIT)
        f.add(r'\node[font=\sffamily\small] at (%.3f,1.25) {%s};' % (xc, n))
        f.add(r'\fill[rwucyan] (%.3f,%.3f) circle (0.07);' % (xc, v * 0.8))
        f.add(r'\node[font=\sffamily\small\bfseries] at (%.3f,-0.5) {%d};' % (xc, v))
    f.wave(tx, 0.0, h=0.8, name='TX')
    f.add(r'\node[left,font=\sffamily\scriptsize] at (-0.1,-0.5) {value};')
    xa, xb = f.x(ts + BIT), f.x(ts + 2 * BIT)
    f.add(r'\draw[<->] (%.3f,-1.0) -- node[below,font=\sffamily\scriptsize] {%.2f\,\textmu s} (%.3f,-1.0);' % (xa, BIT / US, xb))
    xa, xb = f.x(ts), f.x(ts + 10 * BIT)
    f.add(r'\draw[decorate,decoration={brace,amplitude=5pt,mirror}] (%.3f,-1.5) -- node[below=4pt,font=\sffamily\scriptsize] {one frame = 10 bits = %.1f\,\textmu s $\Rightarrow$ at most 11\,520 bytes/s} (%.3f,-1.5);'
          % (xa, 10 * BIT / US, xb))
    f.add(r'\node[right,font=\sffamily\scriptsize,rwucyandark] at (%.3f,0.4) {\textbullet\ sample point};' % (f.w + 0.1))
    f.save('uart_frame.tex')


def fig_uart_baud():
    ch, _ = load('err_uart_108000.vcd')
    tx = ch['D0']
    btx = 1e9 / 108000
    ts, ch0, _ = uart_decode(tx, btx)[1]    # 2nd frame: 'e' = 0x65
    f = Fig(ts - 0.6 * btx, ts + 10.8 * btx, width=15.5)
    names = ['start'] + ['D%d' % i for i in range(8)] + ['stop']
    for k in range(11):
        xx = f.x(ts + k * btx)
        f.add(r'\draw[gray!60,dashed] (%.3f,-2.35) -- (%.3f,1.4);' % (xx, xx))
    for k, n in enumerate(names):
        f.add(r'\node[font=\sffamily\small] at (%.3f,1.2) {%s};' % (f.x(ts + (k + 0.5) * btx), n))
    f.wave(tx, 0.0, h=0.8, name='TX 108\\,000 bd')
    rows = ((-0.85, btx, 'RX 108\\,000 bd'), (-1.85, BIT, 'RX 115\\,200 bd'))
    for y, b, lab in rows:
        f.add(r'\node[left,font=\sffamily\small] at (-0.1,%.2f) {%s};' % (y, lab))
        for k in range(10):
            t = ts + (k + 0.5) * b
            v = level(tx, t)
            # which transmitter bit cell is under the sample point?
            cell = int((t - ts) // btx)
            want = 0 if k == 0 else 1 if k == 9 else (ch0 >> (k - 1)) & 1
            ok = (cell == k) or (v == want)
            col = 'rwucyan' if cell == k else ('orange' if ok else 'red!80!black')
            f.add(r'\node[circle,fill=%s,inner sep=1.6pt,label={[font=\sffamily\scriptsize]below:%d}] at (%.3f,%.2f) {};'
                  % (col, v, f.x(t), y + 0.25))
    f.add(r'\node[right,font=\sffamily\scriptsize,align=left] at (%.3f,-1.3) {\textcolor{rwucyan}{\textbullet} in its bit\\\textcolor{orange}{\textbullet} wrong bit, same value\\\textcolor{red!80!black}{\textbullet} wrong value};' % (f.w + 0.15))
    f.save('uart_baud.tex')
    r = uart_decode(tx, BIT)
    fact('UART 108000 -> 115200 receiver: first bytes %s, framing errors %d of %d'
         % (' '.join('%02X' % x[1] for x in r[:6]), sum(not x[2] for x in r), len(r)))
    r2 = uart_decode(load('err_uart_112000.vcd')[0]['D0'], BIT)
    fact('UART 112000 -> 115200 receiver: %r, framing errors %d'
         % (''.join(chr(x[1]) for x in r2[:21]), sum(not x[2] for x in r2)))
    # sweep: the captured echo stream decoded with a wrong receiver clock
    echo = load('uart_echo.vcd')[0]['D0']
    ref = [x[1] for x in uart_decode(echo, BIT)]
    rows = []
    for e in (2, 4, 5, 6, 8):
        res = []
        for s in (-1, 1):
            d = uart_decode(echo, BIT / (1 + s * e / 100))
            good = sum(1 for x in d if x[2]) == len(ref) and [x[1] for x in d] == ref
            res.append(good)
        rows.append((e, res))
    fact('UART sweep (receiver clock error -> stream ok? [slower, faster]): %s' % rows)


def fig_uart_start():
    ch, _ = load('uart_echo.vcd')
    tx = ch['D0']
    first_high = [t for t, v in tx if v == 1][0]
    f = Fig(0, 760 * US, width=15.5)
    f.wave(tx, 0.0, h=0.8, name='TX (GP0)')
    f.add(r'\draw[decorate,decoration={brace,amplitude=5pt,mirror}] (%.3f,-0.15) -- node[below=5pt,font=\sffamily\scriptsize,align=center] {pin is still a GPIO input with pull-down: line low for %.0f\,\textmu s\\receiver sees a \textbf{break}: start bit, 0x00, no stop bit $\rightarrow$ framing error} (%.3f,-0.15);'
          % (f.x(0), first_high / US, f.x(first_high)))
    f.add(r'\draw[->,rwucyandark] (%.3f,1.5) node[above,font=\sffamily\scriptsize] {uart\_init(): line high} -- (%.3f,0.85);' % (f.x(first_high) - 0.6, f.x(first_high)))
    f.add(r'\node[font=\sffamily\scriptsize,align=center] at (%.3f,1.25) {first frames follow\\after %.2f\,\textmu s idle};' % (f.x(700 * US), (uart_decode(tx, BIT)[0][0] - first_high) / US))
    f.axis(-1.35, 100 * US, lambda t: '%.1f' % (t / 1e6), 'ms')
    f.save('uart_start.tex')
    fact('UART start: TX low for %.1f us before uart_init, first start bit %.2f us later'
         % (first_high / US, (uart_decode(tx, BIT)[0][0] - first_high) / US))


def fig_uart_overrun():
    # model: a byte every 86.8 µs, the loop is busy for 5 ms, FIFO 32 bytes
    frame, busy, depth = 10 * BIT / US, 5000.0, 32
    W, H = 15.5, 3.2
    sx, sy = W / 6000.0, H / 40.0
    L = []
    L.append(r'\draw[->] (0,0) -- (%.2f,0) node[right,font=\sffamily\scriptsize] {ms};' % (W + 0.3))
    L.append(r'\draw[->] (0,0) -- (0,%.2f) node[above,font=\sffamily\scriptsize] {bytes};' % (H + 0.3))
    for ms in range(7):
        L.append(r'\draw (%.2f,0) -- ++(0,-0.1) node[below,font=\sffamily\scriptsize] {%d};' % (ms * 1000 * sx, ms))
    for b in (0, 16, 32):
        L.append(r'\draw (0,%.2f) -- ++(-0.1,0) node[left,font=\sffamily\scriptsize] {%d};' % (b * sy, b))
    L.append(r'\fill[rwuviolet!8] (0,0) rectangle (%.2f,%.2f);' % (busy * sx, H))
    L.append(r'\node[font=\sffamily\scriptsize,rwuviolet,align=center] at (%.2f,%.2f) {loop busy for 5\,ms\\(sleep\_ms(5), printing,\\a slow sensor \ldots)};' % (4000 * sx, 12 * sy))
    L.append(r'\draw[dashed,red!80!black] (0,%.2f) -- (%.2f,%.2f) node[below left,font=\sffamily\scriptsize] {RX FIFO full (32 bytes)};' % (depth * sy, W, depth * sy))
    pts, lost, n, t = [(0, 0)], 0, 0, 0.0
    while t < busy:
        t += frame
        if t > busy:
            break
        if n < depth:
            pts += [(t, n), (t, n + 1)]
            n += 1
        else:
            lost += 1
            L.append(r'\node[red!80!black,font=\sffamily\scriptsize] at (%.2f,%.2f) {$\times$};' % (t * sx, (depth + 2) * sy))
    pts.append((busy, n))
    pts += [(busy + 40, 0), (6000, 0)]
    L.append(r'\draw[thick,rwucyandark] ' + ' -- '.join('(%.3f,%.3f)' % (a * sx, b * sy) for a, b in pts) + ';')
    t_full = depth * frame
    L.append(r'\draw[->] (%.2f,%.2f) node[left,font=\sffamily\scriptsize,align=center] {full after\\32 $\times$ %.1f\,\textmu s = %.2f\,ms} -- (%.2f,%.2f);'
             % (t_full * sx - 2.2, (depth - 6) * sy, frame, t_full / 1000, t_full * sx - 0.05, depth * sy))
    L.append(r'\node[above,font=\sffamily\scriptsize,red!80!black] at (%.2f,%.2f) {%d bytes lost (overrun)};' % ((t_full + busy) / 2 * sx, (depth + 2.5) * sy, lost))
    with open(os.path.join(OUT, 'uart_overrun.tex'), 'w') as fo:
        fo.write('%% generated by examples/interfaces/traces/make_figures.py -- do not edit\n\\begin{tikzpicture}[>=Stealth,scale=%g]\n' % SCALE)
        fo.write('\n'.join(L) + '\n\\end{tikzpicture}\n')
    fact('UART overrun model: FIFO full after %.2f ms, %d bytes lost in %.0f ms' % (t_full / 1000, lost, busy / 1000))


# --------------------------------------------------------------------------
# I2C
# --------------------------------------------------------------------------
def i2c_labels(f, tr, y, names):
    """Annotate one decoded transfer: S/Sr/P marks and one box per byte."""
    k = 0
    half = 1.25 * US
    for it in tr['items']:
        if len(it) == 2:
            xx = f.x(it[1])
            f.add(r'\node[font=\sffamily\scriptsize\bfseries,rwucyandark] at (%.3f,%.2f) {%s};' % (xx, y + 0.35, it[0]))
            f.add(r'\draw[rwucyandark,densely dotted] (%.3f,%.2f) -- (%.3f,-0.1);' % (xx, y + 0.2, xx))
            continue
        b, ack, tb, ta = it
        xa, xb = f.x(tb - half), f.x(ta - half)
        name = names[k] if k < len(names) else '0x%02X' % b
        k += 1
        f.add(r'\draw[rwuviolet,fill=rwuviolet!10] (%.3f,%.2f) rectangle (%.3f,%.2f);' % (xa, y, xb, y + 0.5))
        f.add(r'\node[font=\sffamily\scriptsize] at (%.3f,%.2f) {%s};' % ((xa + xb) / 2, y + 0.25, name))
        xc, xd = xb, f.x(ta + half)
        col = 'rwucyan' if ack else 'red!80!black'
        f.add(r'\draw[%s,fill=%s!15] (%.3f,%.2f) rectangle (%.3f,%.2f);' % (col, col, xc, y, xd, y + 0.5))
        f.add(r'\node[font=\sffamily\scriptsize] at (%.3f,%.2f) {%s};' % ((xc + xd) / 2, y + 0.25, 'A' if ack else 'N'))


def fig_i2c_whoami():
    ch, ev = load('i2c_mpu6050.vcd')
    tr = i2c_decode(ev)[0]
    f = Fig(tr['t0'] - 3 * US, tr['t1'] + 3 * US, width=16.5)
    f.wave(ch['D2'], 1.0, h=0.5, name='SCL')
    f.wave(ch['D1'], 0.0, h=0.5, name='SDA')
    i2c_labels(f, tr, 1.85, ['0x68 + W', 'reg 0x75', '0x68 + R', 'data 0x68'])
    f.axis(-0.45, 10 * US, lambda t: '%.0f' % (t / US), '\\textmu s')
    f.save('i2c_whoami.tex')
    scl = rising(ch['D2'])
    per = [(scl[i + 1] - scl[i]) / US for i in range(len(scl) - 1) if scl[i + 1] - scl[i] < 5 * US]
    fact('I2C WHO_AM_I: %s, %.1f us, SCL period typ %.2f us (max %.2f after ACK)'
         % (' '.join(str(i[0]) if len(i) == 2 else '%02X/%s' % (i[0], 'A' if i[1] else 'N') for i in tr['items']),
            (tr['t1'] - tr['t0']) / US, sorted(per)[len(per) // 2], max(per)))


def fig_i2c_burst():
    ch, ev = load('i2c_mpu6050.vcd')
    trs = i2c_decode(ev)
    tr = trs[2]
    t0, t1 = tr['t0'], tr['t1']
    W = 16.0
    sx = W / (t1 - t0)
    L = []
    names = ['0x68+W', 'reg 0x3B', '0x68+R', 'X high', 'X low', 'Y high', 'Y low', 'Z high', 'Z low']
    k = 0
    for it in tr['items']:
        if len(it) == 2:
            xx = (it[1] - t0) * sx
            L.append(r'\node[font=\sffamily\scriptsize\bfseries,rwucyandark] at (%.3f,1.05) {%s};' % (xx, it[0]))
            L.append(r'\draw[rwucyandark] (%.3f,0) -- (%.3f,0.85);' % (xx, xx))
            continue
        b, ack, tb, ta = it
        xa, xb = (tb - 1.25 * US - t0) * sx, (ta + 1.25 * US - t0) * sx
        data = k >= 3
        col = 'rwuviolet' if data else 'rwucyan'
        L.append(r'\draw[%s,fill=%s!%d] (%.3f,0.1) rectangle (%.3f,0.75);' % (col, col, 25 if data else 12, xa, xb))
        L.append(r'\node[font=\sffamily\scriptsize,align=center] at (%.3f,0.43) {%s\\0x%02X};' % ((xa + xb) / 2, names[k], b))
        k += 1
    L.append(r'\draw[<->] (0,-0.3) -- node[below,font=\sffamily\scriptsize] {%.1f\,\textmu s at 400\,kHz for 6 data bytes (%.0f SCL clocks, 48 of them data)} (%.3f,-0.3);'
             % ((t1 - t0) / US, len(rising(ch['D2'])) and sum(1 for t in rising(ch['D2']) if t0 < t < t1), W))
    with open(os.path.join(OUT, 'i2c_burst.tex'), 'w') as fo:
        fo.write('%% generated by examples/interfaces/traces/make_figures.py -- do not edit\n\\begin{tikzpicture}[>=Stealth,scale=%g]\n' % SCALE)
        fo.write('\n'.join(L) + '\n\\end{tikzpicture}\n')
    zh = [i for i in tr['items'] if len(i) == 4][7][0]
    zl = [i for i in tr['items'] if len(i) == 4][8][0]
    az = (zh << 8 | zl)
    fact('I2C burst: %.1f us, az raw %d = %.3f g, repeated every %.0f ms'
         % ((t1 - t0) / US, az, az / 16384, (trs[3]['t0'] - trs[2]['t0']) / 1e6))
    fact('I2C wake write (PWR_MGMT_1): %.1f us' % ((trs[1]['t1'] - trs[1]['t0']) / US))


def fig_i2c_nack():
    ch, ev = load('err_i2c_address.vcd')
    tr = i2c_decode(ev)[0]
    f = Fig(tr['t0'] - 3 * US, tr['t1'] + 3 * US, width=9.5)
    f.wave(ch['D2'], 1.0, h=0.5, name='SCL')
    f.wave(ch['D1'], 0.0, h=0.5, name='SDA')
    i2c_labels(f, tr, 1.85, ['0x69 + W'])
    ta = [i for i in tr['items'] if len(i) == 4][0][3]
    f.add(r'\draw[<-,red!80!black] (%.3f,0.55) -- (%.3f,0.55) node[right,font=\sffamily\scriptsize,align=left] {9th clock: nobody pulls SDA low\\$\Rightarrow$ NACK, controller sends STOP};' % (f.x(ta), f.w + 0.4))
    f.axis(-0.45, 5 * US, lambda t: '%.0f' % (t / US), '\\textmu s')
    f.save('i2c_nack.tex')
    fact('I2C wrong address: %s in %.1f us' % (' '.join(str(i[0]) if len(i) == 2 else '%02X/%s' % (i[0], 'A' if i[1] else 'N') for i in tr['items']), (tr['t1'] - tr['t0']) / US))


def fig_i2c_rise():
    # computed: RC charging of the bus capacitance through the pull-up
    C = 100e-12
    W, H = 10.5, 3.3
    tmax = 2.5e-6
    sx, sy = W / tmax, H / 3.3
    L = [r'\draw[->] (0,0) -- (%.2f,0) node[right,font=\sffamily\scriptsize] {\textmu s};' % (W + 0.3),
         r'\draw[->] (0,0) -- (0,%.2f) node[above,font=\sffamily\scriptsize] {V};' % (H + 0.3)]
    for us in (0, 0.5, 1.0, 1.5, 2.0, 2.5):
        L.append(r'\draw (%.2f,0) -- ++(0,-0.1) node[below,font=\sffamily\scriptsize] {%.1f};' % (us * 1e-6 * sx, us))
    for v in (0, 1, 2, 3.3):
        L.append(r'\draw (0,%.2f) -- ++(-0.1,0) node[left,font=\sffamily\scriptsize] {%g};' % (v * sy, v))
    L.append(r'\fill[rwucyan!10] (0,0) rectangle (%.2f,%.2f);' % (1.25e-6 * sx, H))
    L.append(r'\node[font=\sffamily\scriptsize,rwucyandark,align=center] at (%.2f,%.2f) {SCL high half period at 400\,kHz};' % (1.25e-6 * sx / 2, H + 0.15))
    L.append(r'\draw[dashed,gray] (0,%.2f) -- (%.2f,%.2f) node[below left,font=\sffamily\scriptsize,black] {$V_{IH}$ = 0.7\,$V_{DD}$};' % (0.7 * 3.3 * sy, W, 0.7 * 3.3 * sy))
    cols = {'2.2': 'rwucyandark', '4.7': 'rwuviolet', '10': 'orange!90!black', '50': 'red!80!black'}
    res = []
    for r in ('2.2', '4.7', '10', '50'):
        R = float(r) * 1e3
        tau = R * C
        pts = []
        for i in range(0, 201):
            t = tmax * i / 200
            pts.append((t * sx, 3.3 * (1 - math.exp(-t / tau)) * sy))
        lab = r + r'\,k$\Omega$' + (' (internal)' if r == '50' else '')
        L.append(r'\draw[thick,%s] %s;' % (cols[r], ' -- '.join('(%.3f,%.3f)' % p for p in pts)))
        yl = H - 0.45 * len(res)
        L.append(r'\draw[thick,%s] (%.2f,%.2f) -- ++(0.5,0) node[right,font=\sffamily\scriptsize,black] {$R_P$ = %s: $t_r$ = %.0f\,ns};' % (cols[r], W + 0.9, yl, lab, 0.8473 * tau * 1e9))
        tr = 0.8473 * tau
        res.append('%s k: t_r(30-70%%) = %.0f ns' % (r, tr * 1e9))
    L.append(r'\node[font=\sffamily\scriptsize,align=left,anchor=north west] at (%.2f,%.2f) {$C_{bus}$ = 100\,pF (pins + wires)\\rise time 30\,\%%$\rightarrow$70\,\%%: $t_r = 0.85\,R_P C_{bus}$\\fast mode (400\,kHz) allows $t_r \le$ 300\,ns};' % (W + 0.9, H - 2.0))
    with open(os.path.join(OUT, 'i2c_rise.tex'), 'w') as fo:
        fo.write('%% generated by examples/interfaces/traces/make_figures.py -- do not edit\n\\begin{tikzpicture}[>=Stealth,scale=%g]\n' % SCALE)
        fo.write('\n'.join(L) + '\n\\end{tikzpicture}\n')
    fact('I2C rise times at 100 pF: ' + ', '.join(res))


# --------------------------------------------------------------------------
# SPI
# --------------------------------------------------------------------------
def spi_transfers(ch):
    """Group SCK rising edges into transfers; return [(rises, latch_rise)]."""
    r = rising(ch['D3'])
    lat = rising(ch['D5'])
    groups, g = [], [r[0]]
    for t in r[1:]:
        if t - g[-1] > 5 * US:
            groups.append(g)
            g = [t]
        else:
            g.append(t)
    groups.append(g)
    out = []
    for g in groups:
        la = [t for t in lat if t > g[0] - 2 * US]
        out.append((g, la[0] if la else None))
    return out


def fig_spi_byte():
    ch, _ = load('spi_shift_register.vcd')
    tf = spi_transfers(ch)
    g, lat = tf[2]                       # third transfer: pattern 0x04
    t0, t1 = g[0] - 1.2 * US, lat + 3.6 * US
    f = Fig(t0, t1, width=15.0)
    for i, t in enumerate(g):
        xx = f.x(t)
        f.add(r'\draw[gray!60,dashed] (%.3f,-0.15) -- (%.3f,3.0);' % (xx, xx))
        f.add(r'\node[font=\sffamily\scriptsize] at (%.3f,3.15) {b%d};' % (xx, 7 - i))
    f.wave(ch['D3'], 2.0, h=0.55, name='SCK')
    f.wave(ch['D4'], 1.0, h=0.55, name='COPI')
    f.wave(ch['D5'], 0.0, h=0.55, name='LATCH')
    per = (g[-1] - g[0]) / (len(g) - 1)
    fl = [t for t, v in ch['D3'] if v == 0 and t > g[-1]][0]
    lw = [t for t, v in ch['D5'] if v == 0 and t > lat][0] - lat
    f.add(r'\draw[<->] (%.3f,2.75) -- (%.3f,2.75) node[right,font=\sffamily\scriptsize] {%.2f\,\textmu s per bit};' % (f.x(g[-2]), f.x(g[-1]), per / US))
    f.add(r'\draw[<-,rwucyandark] (%.3f,0.3) -- ++(0.5,0) node[right,font=\sffamily\scriptsize,align=left] {latch pulse only %.0f\,ns wide,\\%.2f\,\textmu s after the last clock};' % (f.x(lat), lw, (lat - fl) / US))
    f.axis(-0.45, 1 * US, lambda t: '%d' % round((t - g[0]) / US), '\\textmu s')
    f.save('spi_byte.tex')
    first_copi = [t for t, v in ch['D4'] if v == 1 and t > g[0] - US][0]
    idx = min(range(len(g)), key=lambda i: abs(g[i] - first_copi))
    fact('SPI: %d clocks, period %.3f us (%.2f MHz; spi_init reports 1000000), byte %.2f us, latch %.0f ns wide, %.2f us after last SCK fall; COPI changes %.0f ns from SCK rise #%d; transfers every %.1f ms'
         % (len(g), per / US, 1e3 / per, (g[-1] - g[0] + per) / US, lw, (lat - fl) / US, first_copi - g[idx], idx + 1,
            (tf[3][0][0] - tf[2][0][0]) / 1e6))


def shift_model(patterns):
    """74HC595 when the latch comes right after the first of 8 clocks:
    the latch copies the old content shifted by one bit + the new MSB."""
    reg, shown = 0, []
    for p in patterns:
        reg = ((reg << 1) | (p >> 7)) & 0xFF
        shown.append(reg)
        for i in range(1, 8):
            reg = ((reg << 1) | ((p >> (7 - i)) & 1)) & 0xFF
    return shown


def fig_spi_latch_early():
    ch, _ = load('err_spi_latch_early.vcd')
    tf = spi_transfers(ch)
    g, lat = tf[7]                       # pattern 0x80
    t0, t1 = g[0] - 1.0 * US, g[-1] + 1.0 * US
    f = Fig(t0, t1, width=9.0)
    for i, t in enumerate(g):
        xx = f.x(t)
        f.add(r'\draw[gray!60,dashed] (%.3f,-0.15) -- (%.3f,3.0);' % (xx, xx))
        f.add(r'\node[font=\sffamily\scriptsize] at (%.3f,3.15) {b%d};' % (xx, 7 - i))
    f.wave(ch['D3'], 2.0, h=0.55, name='SCK')
    f.wave(ch['D4'], 1.0, h=0.55, name='COPI')
    f.wave(ch['D5'], 0.0, h=0.55, name='LATCH')
    f.add(r'\draw[<-,red!80!black] (%.3f,0.3) -- ++(0.4,0) node[right,font=\sffamily\scriptsize] {latch right after the first clock};' % f.x(lat))
    f.axis(-0.45, 1 * US, lambda t: '%d' % round((t - g[0]) / US), '\\textmu s')
    # LED rows: sent vs. shown, checked against the recorded outputs
    pats = [0x01 << i for i in range(8)] + [0x40 >> i for i in range(7)]
    shown = shift_model(pats)
    taps = (('D0', 0), ('D1', 1), ('D2', 2), ('D6', 3), ('D7', 7))
    for (gg, la), s in zip(tf, shown):
        for n, bit in taps:
            assert level(ch[n], la + 1000) == (s >> bit) & 1, 'model does not match the recording'
    # columns: sent LEDs | sent hex | shown LEDs | shown hex (Q7 left)
    XS, XH, XR, XG, d = 10.6, 12.25, 12.9, 14.55, 0.19
    f.add(r'\node[font=\sffamily\scriptsize] at (%.2f,3.15) {sent};' % (XS + 3.5 * d))
    f.add(r'\node[font=\sffamily\scriptsize] at (%.2f,3.15) {latched};' % (XR + 3.5 * d))
    for j, (p, s) in enumerate(zip(pats[:8], shown[:8])):
        y = 2.75 - j * 0.42
        for i in range(8):
            want = (p >> (7 - i)) & 1
            f.add(r'\fill[%s] (%.3f,%.3f) circle (0.07);' % ('rwuviolet' if want else 'gray!30', XS + i * d, y))
            on = (s >> (7 - i)) & 1
            col = 'red!80!black' if on != want else ('rwuviolet' if on else 'gray!30')
            f.add(r'\fill[%s] (%.3f,%.3f) circle (0.07);' % (col, XR + i * d, y))
        f.add(r'\node[font=\ttfamily\scriptsize] at (%.2f,%.3f) {%02X};' % (XH, y, p))
        f.add(r'\node[font=\ttfamily\scriptsize%s] at (%.2f,%.3f) {%02X};' % (',red!80!black' if s != p else '', XG, y, s))
    f.save('spi_latch_early.tex')
    fact('SPI latch early: latch %.0f ns after 1st SCK rise; shown %s for sent %s (model checked against Q0-3,Q7)'
         % (lat - g[0], ' '.join('%02X' % s for s in shown), ' '.join('%02X' % p for p in pats)))


def fig_spi_mode():
    """Constructed (no recording): controller in mode 1, peripheral in mode 0."""
    L = []
    W, n, x0 = 13.0, 8, 0.5
    per = W / (n + 1)
    def sck(y):
        pts = [(0, y)]
        for i in range(n):
            xa = x0 + i * per
            pts += [(xa + per / 2, y), (xa + per / 2, y + 0.5), (xa + per, y + 0.5), (xa + per, y)]
        pts.append((W, y))
        return r'\draw[thick,rwuviolet] ' + ' -- '.join('(%.3f,%.3f)' % p for p in pts) + ';'
    def data(y, shift, col):
        s = []
        bnd = [x0 + i * per + shift for i in range(n + 1)]
        for i in range(n):
            a, b = bnd[i], bnd[i + 1]
            s.append(r'\draw[thick,%s] (%.3f,%.2f) -- (%.3f,%.2f) -- (%.3f,%.2f) -- (%.3f,%.2f) -- (%.3f,%.2f) -- (%.3f,%.2f) -- cycle;'
                     % (col, a, y + 0.25, a + 0.08, y + 0.5, b - 0.08, y + 0.5, b, y + 0.25, b - 0.08, y, a + 0.08, y))
            s.append(r'\node[font=\sffamily\scriptsize] at (%.3f,%.2f) {b%d};' % ((a + b) / 2, y + 0.25, 7 - i))
        return s
    L.append(sck(2.6))
    L.append(r'\node[left,font=\sffamily\small] at (-0.1,2.85) {SCK};')
    L += data(1.2, 0.0, 'rwucyandark')
    L.append(r'\node[left,font=\sffamily\small,align=right] at (-0.1,1.45) {COPI mode 0\\(changes on falling edge)};')
    L += data(-0.6, per / 2, 'red!80!black')
    L.append(r'\node[left,font=\sffamily\small,align=right] at (-0.1,-0.35) {COPI mode 1\\(changes on rising edge)};')
    for i in range(n):
        xx = x0 + i * per + per / 2
        L.append(r'\draw[gray,dashed] (%.3f,-0.8) -- (%.3f,3.3);' % (xx, xx))
        L.append(r'\fill[rwucyan] (%.3f,1.7) circle (0.07);' % xx)
        L.append(r'\node[red!80!black,font=\sffamily\small\bfseries] at (%.3f,0.1) {?};' % xx)
    L.append(r'\node[font=\sffamily\scriptsize] at (%.3f,3.5) {the mode 0 peripheral samples on every rising edge (dashed)};' % (W / 2))
    with open(os.path.join(OUT, 'spi_mode.tex'), 'w') as fo:
        fo.write('%% generated by examples/interfaces/traces/make_figures.py -- do not edit\n\\begin{tikzpicture}[>=Stealth,scale=%g]\n' % SCALE)
        fo.write('\n'.join(L) + '\n\\end{tikzpicture}\n')


if __name__ == '__main__':
    fig_uart_echo()
    fig_uart_frame()
    fig_uart_baud()
    fig_uart_start()
    fig_uart_overrun()
    fig_i2c_whoami()
    fig_i2c_burst()
    fig_i2c_nack()
    fig_i2c_rise()
    fig_spi_byte()
    fig_spi_latch_early()
    fig_spi_mode()
    with open(os.path.join(HERE, 'measured.txt'), 'w') as fo:
        fo.write('# measured by make_figures.py from the recordings in this folder\n')
        fo.write('\n'.join(FACTS) + '\n')
