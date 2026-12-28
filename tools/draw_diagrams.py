"""Draw the two diagrams that accompany the report. Adapted from Zhu and Guan [1]."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon, Circle, Arc, FancyArrowPatch, FancyBboxPatch
from figure_style import fonts
root = Path(__file__).resolve().parents[1]
dest = root / 'recomputed/images'
ink = '#172F44'
navy = '#174265'
blue = '#215478'
green = '#076863'
soft = '#E7F2F1'
pale = '#EBF1F7'
gray = '#4B6478'
dim = '#718696'


def canvas(width, height):
    global ax, fig, pt_scale
    # Scale to a 12-point label at the two insertion widths used in the report.
    pt_scale = width / ((16.1 if height == 141 else 15.8) * 72 / 2.54)
    fig = plt.figure(figsize=(width / 72, height / 72), dpi=144)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis('off')
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.set_aspect('equal')


def render(s):
    fig.savefig(dest / f'{s}.png', dpi=420, facecolor='white')
    plt.close(fig)


def text(x, y, label, col=ink, b=False, **kw):
    return ax.text(x, y, label, fontsize=12 * pt_scale, ha='center', va='center', color=col, weight='bold' if b else 'normal', **kw)


def ln(pts, col=blue, w=1.4, **kw):
    ax.plot(*zip(*pts), color=col, lw=w, solid_joinstyle='round', solid_capstyle='round', **kw)


def arrow(x, y, xx, yy, col=blue, w=1.1, dashed=False):
    a = FancyArrowPatch((x, y), (xx, yy), shrinkA=0, shrinkB=0, arrowstyle='-|>', mutation_scale=9.2, color=col, lw=w, ls=(0, (3, 3)) if dashed else 'solid')
    ax.add_patch(a)


def poly(pts, c=blue, fill=pale, lw=1.5):
    ax.add_patch(Polygon(pts, fc=fill, ec=c, lw=lw, joinstyle='round'))


def dot(x, y, r, fill, col='none', lw=1):
    ax.add_patch(Circle((x, y), r, fc=fill, ec=col, lw=lw))


def rect(x, y, w, h, col, fill='white', lw=1.5, r=1.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fill, ec=col, lw=lw))


def authority(x, y):
    poly([(x - 20, y - 7), (x, y - 18), (x + 20, y - 7)])
    dot(x, y - 11, 1.6, blue)
    for i in [-14, -5, 5, 14]:
        rect(x + i - 1.6, y - 4, 3.2, 15, blue, pale, 1.1, 0.2)
    ln([(x - 18, y + 11), (x + 18, y + 11)], blue, 1.6)
    ln([(x - 21, y + 15), (x + 21, y + 15)], blue, 1.8)


def vehicle(x, y):
    poly([(x - 17, y + 1), (x - 11, y - 11), (x + 10, y - 11), (x + 17, y + 1)], green, soft)
    rect(x - 19, y - 1, 38, 11, green, soft, 1.6, 3.0)
    for k in [-13, 13]:
        rect(x + k - 2.5, y + 10.4, 5, 4, green, green, 1, 1.2)
        dot(x + k, y + 4, 1.9, 'white', green, 1)
    ln([(x - 5, y + 6), (x + 5, y + 6)], green, 1.2)
    for d in [5, 9]:
        ax.add_patch(Arc((x, y - 8), d * 2, d * 2, angle=0, theta1=227, theta2=313, lw=1.1, color=green))


def tower(x, y):
    for m in [8, 13, 18]:
        for start in [-40, 140]:
            ax.add_patch(Arc((x, y - 6), m * 2, m * 2, theta1=start, theta2=start + 80, color=green, lw=1.4))
    poly([(x - 9, y + 16), (x, y - 6), (x + 9, y + 16)], green, soft)
    ln([(x - 5, y + 7), (x + 5, y + 7)], green, 1.1)
    dot(x, y - 6, 3, green)
    ln([(x - 14, y + 16), (x + 14, y + 16)], green, 1.7)


def server(x, y):
    for k in [-15, -4, 7]:
        rect(x - 17, y + k, 34, 8.5, blue, pale, 1.25)
        dot(x - 11, y + k + 4.25, 1.5, blue)
        ln([(x - 4, y + k + 4.25), (x + 11, y + k + 4.25)], blue, 1.0)


def architecture():
    canvas(465, 141)
    x = [45, 170, 295, 420]
    ln([(420, 39), (420, 13), (326, 13)], dim, 1.05, ls=(0, (3, 3)))
    ln([(139, 13), (45, 13)], dim, 1.05, ls=(0, (3, 3)))
    arrow(45, 13, 45, 35, dim, 1.05, True)
    text(232.5, 12, '必要時由TA依假名查詢註冊身分', gray)
    for xp, icon, role, desc, col in zip(x, [authority, vehicle, tower, server], ['可信任機構', '車載單元', '路側單元', '應用伺服器'], ['TA', 'OBU', 'RSU', 'AS'], [blue, green, green, blue]):
        icon(xp, 62)
        text(xp, 98, desc, col, True)
        text(xp, 118, role, ink)
    arrow(144, 51, 71, 51, blue)
    arrow(71, 68, 144, 68, green)
    text(107.5, 39, '金鑰申請', navy)
    text(107.5, 80, '部分私鑰', green)
    for x0, x1, lab in [(196, 269, '簽章訊息'), (321, 394, '聚合簽章')]:
        arrow(x0, 62, x1, 62, green)
        text((x0 + x1) / 2, 49, lab, green)
    render('architecture')


def verification():
    canvas(465, 108)
    for yy, c, fill, lab in [(25, navy, pale, '逐筆驗章'), (82, green, soft, '聚合驗章')]:
        rect(2, yy - 16, 74, 32, c, fill, 1.0, 2)
        text(39, yy, lab, c, True)
        arrow(80, yy, 98, yy, c)
        arrow(205, yy, 227, yy, c)
        arrow(339, yy, 366, yy, c)
        for x, y, w in [(101, yy, 100), (230, yy, 105), (369, yy, 94)]:
            ln([(x, y + 20), (x + w, y + 20)], c, 0.93)
    for yy, c, labels in [(25, navy, [('接收端逐筆', '檢查時效與範數'), ('以A分別乘', '每個回應向量'), ('分別判定', '每筆簽章')]), (82, green, [('RSU篩選後', '加總回應向量'), ('AS以A乘', '加總後的向量'), ('判定整批', '聚合簽章')])]:
        for xx, (s, t) in zip([151, 282.5, 416], labels):
            text(xx, yy - 8, s, c, True)
            text(xx, yy + 7, t, ink)
    render('verification')


def main():
    dest.mkdir(exist_ok=True, parents=True)
    plt.rcParams["font.family"] = fonts()
    architecture()
    verification()
    print('[PASS] Wrote architecture.png and verification.png in', dest)


if __name__ == "__main__":
    main()
