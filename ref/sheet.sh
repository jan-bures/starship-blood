#!/bin/bash
# Contact sheet: ref/sheet.sh out.png columns width a.png b.png ...
o=$1; c=$2; w=$3; shift 3; n=$#; r=$(( (n + c - 1) / c )); I=(); F=""; k=0
for f in "$@"; do I+=(-i "$f"); F+="[$k:v]scale=$w:-2:flags=lanczos,setsar=1[v$k];"; k=$((k+1)); done
for ((k=0;k<n;k++)); do F+="[v$k]"; done
if [ $n = 1 ]; then ffmpeg -y -v error "${I[@]}" -vf scale=$w:-2 -frames:v 1 "$o"; exit; fi
L=""; for ((k=0;k<n;k++)); do x=0; y=0; for ((j=0;j<k%c;j++)); do x="$x+w0"; done; for ((j=0;j<k/c;j++)); do y="$y+h0"; done; L+="${x}_${y}|"; done
ffmpeg -y -v error "${I[@]}" -filter_complex "${F}xstack=inputs=$n:layout=${L%|}:fill=white" -frames:v 1 "$o"
