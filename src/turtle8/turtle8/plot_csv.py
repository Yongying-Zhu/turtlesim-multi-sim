#!/usr/bin/env python3
"""Render a static summary from a CSV written by pose_logger.

Left:  the spatial trace, coloured by time.
Right: x(t), y(t), theta(t).
"""

import csv
import sys

import matplotlib
import matplotlib.pyplot as plt

CANVAS = (0.0, 11.09)


def load(path):
    """Read the CSV. Odometer columns are optional (older logs lack them)."""
    cols = {'t': [], 'x': [], 'y': [], 'theta': [],
            'lap_distance': [], 'total_distance': []}
    with open(path, newline='') as fh:
        reader = csv.DictReader(fh)
        have = set(reader.fieldnames or [])
        for row in reader:
            for k in cols:
                if k in have:
                    cols[k].append(float(row[k]))
    return cols


def render(path, save=''):
    c = load(path)
    t, x, y, th = c['t'], c['x'], c['y'], c['theta']
    if not t:
        sys.exit(f'{path} has no samples')

    if save:
        matplotlib.use('Agg')   # no display needed when only saving

    # Right-hand panels: always x/y/theta, plus the odometer if it was logged.
    panels = [(x, 'x'), (y, 'y'), (th, 'theta')]
    if c['lap_distance']:
        panels.append((c['lap_distance'], 'lap dist'))
    if c['total_distance']:
        panels.append((c['total_distance'], 'total dist'))

    fig = plt.figure(figsize=(12, 1.5 * len(panels) + 1.5))
    gs = fig.add_gridspec(len(panels), 2, width_ratios=[1.1, 1.0])

    ax = fig.add_subplot(gs[:, 0])
    sc = ax.scatter(x, y, c=t, s=6, cmap='viridis')
    ax.plot(x[0], y[0], 'o', ms=10, mfc='none', mec='k', label='start')
    ax.set_xlim(*CANVAS)
    ax.set_ylim(*CANVAS)
    ax.set_aspect('equal')
    ax.grid(alpha=0.3)
    ax.set_xlabel('x')
    ax.set_ylabel('y')
    ax.set_title('spatial trace (colour = time)')
    ax.legend(loc='upper right')
    fig.colorbar(sc, ax=ax, label='t [s]', fraction=0.046)

    last = len(panels) - 1
    for i, (series, name) in enumerate(panels):
        sub = fig.add_subplot(gs[i, 1])
        sub.plot(t, series, lw=1.3)
        sub.set_ylabel(name)
        sub.grid(alpha=0.3)
        if i == last:
            sub.set_xlabel('t [s]')
        else:
            sub.tick_params(labelbottom=False)

    total = c['total_distance'][-1] if c['total_distance'] else None
    extra = f', {total:.2f} units travelled' if total is not None else ''
    fig.suptitle(f'{path}   ({len(t)} samples, {t[-1]:.1f}s{extra})')
    fig.tight_layout()

    if save:
        fig.savefig(save, dpi=140)
        print(f'saved {save}')
    else:
        plt.show()


def main(args=None):
    """Plain CLI -- no ROS needed, this only reads a file.

    Usage: plot_csv [CSV] [PNG]
    """
    argv = sys.argv[1:]
    path = argv[0] if argv else 'turtle_pose.csv'
    save = argv[1] if len(argv) > 1 else ''
    render(path, save)


if __name__ == '__main__':
    main()
