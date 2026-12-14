#!/bin/bash

export LANG=C LC_ALL=C

L=146

# Full box: 0 to 146. For a zoomed-in view of a vortex,
# set e.g. XMIN=50 XMAX=90 YMIN=50 YMAX=90 (and xtics/ytics to 5).
XMIN=0
XMAX=146
YMIN=0
YMAX=146

mkdir -p .pbc_frames .png_frames
rm -f .pbc_frames/* .png_frames/*

frames=$(find . -maxdepth 1 -type f -name 'fort.[0-9]*' |
    awk -F/ '$NF ~ /^fort\.[0-9]+$/ {print $NF}' |
    sort -t. -k2,2n)

(
    echo "set term pngcairo enhanced font 'Arial,16' size 2000,2000 background rgb '#ffffff'"
    echo "set size square"
    echo "set xrange [$XMIN:$XMAX]"
    echo "set yrange [$YMIN:$YMAX]"
    echo "set xtics 20"
    echo "set ytics 20"
    echo "set border lw 1.5"
    echo "set tmargin 3"

    idx=0
    for data in $frames; do
        [ -s "$data" ] || continue

        tiled=".pbc_frames/${data}.dat"

        awk -v L="$L" -v xmin="$XMIN" -v xmax="$XMAX" -v ymin="$YMIN" -v ymax="$YMAX" '
        NF >= 4 {
            for (i = -1; i <= 1; i++)
                for (j = -1; j <= 1; j++) {
                    px = $1 + i*L
                    py = $2 + j*L
                    if (px >= xmin-2 && px <= xmax+2 && py >= ymin-2 && py <= ymax+2)
                        printf "%.12g %.12g %.12g %.12g\n", px, py, $3, $4
                }
        }' "$data" > "$tiled"

        [ -s "$tiled" ] || continue

        printf "set output '.png_frames/frame_%05d.png'\n" "$idx"
        echo "set title 'Frame: $data'"
        printf "plot '%s' u 1:2 w points pt 7 ps 0.55 lc rgb '#0047AB' notitle, " "$tiled"
        printf "'%s' u 1:2:(\$3*1.35):(\$4*1.35) w vectors head filled size 0.55,25,60 lw 1.6 lc rgb '#E60000' notitle\n" "$tiled"

        idx=$((idx + 1))
    done

    echo "unset output"
) | gnuplot >/dev/null 2>&1

# Assemble sharp GIF without grainy dithering or terminal output
ffmpeg -y -v quiet -framerate 10 -i .png_frames/frame_%05d.png \
    -vf "split[s0][s1];[s0]palettegen=max_colors=256[p];[s1][p]paletteuse=dither=none" \
    simulation_movie.gif

rm -rf .pbc_frames .png_frames
