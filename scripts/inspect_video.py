#!/usr/bin/env python3
"""Inspect a local Muse MP4 and emit metadata for posting decisions."""

import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path
import subprocess


def video_metadata(video_path):
    if video_path.suffix.lower() != ".mp4" or not video_path.is_file():
        raise ValueError("完成済みの MP4 ファイルを指定してください。")
    initial_stat = video_path.stat()
    try:
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "V:0",
                "-show_streams", "-show_format", "-of", "json",
                "-i", str(video_path.resolve()),
            ],
            capture_output=True,
            check=True,
            text=True,
            timeout=30,
        )
    except FileNotFoundError as error:
        raise ValueError("ffprobe が必要です。") from error
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise ValueError("MP4 を読み取れません。書き出しが完了したファイルを確認してください。") from error

    data = json.loads(probe.stdout)
    container = data.get("format", {})
    streams = data.get("streams", [])
    if "mp4" not in container.get("format_name", "").split(",") or not streams:
        raise ValueError("MP4 内に映像トラックが見つかりません。")

    stream = streams[0]
    width, height = stream.get("width", 0), stream.get("height", 0)
    if min(width, height) <= 0:
        raise ValueError("映像の解像度を特定できません。")
    duration_text = container.get("duration")
    if duration_text in (None, "N/A"):
        duration_text = stream.get("duration")
    duration = float(duration_text) if duration_text not in (None, "N/A") else 0
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("動画の長さを特定できません。")

    rotation = next(
        (side_data["rotation"] for side_data in stream.get("side_data_list", [])
         if "rotation" in side_data),
        stream.get("tags", {}).get("rotate", 0),
    )
    aspect_ratio = Fraction(width, height)
    aspect_text = stream.get("display_aspect_ratio")
    if aspect_text and aspect_text not in ("N/A", "0:1"):
        aspect_ratio = Fraction(aspect_text.replace(":", "/"))
    if round(float(rotation)) % 180 == 90:
        width, height = height, width
        aspect_ratio = 1 / aspect_ratio

    digest = hashlib.sha256()
    with video_path.open("rb") as video:
        for chunk in iter(lambda: video.read(1024 * 1024), b""):
            digest.update(chunk)
    final_stat = video_path.stat()
    if (initial_stat.st_ino, initial_stat.st_size, initial_stat.st_mtime_ns) != (
        final_stat.st_ino, final_stat.st_size, final_stat.st_mtime_ns
    ):
        raise ValueError("読み取り中にファイルが変わりました。書き出し完了後に実行してください。")

    if aspect_ratio == 1:
        orientation = "square"
    elif aspect_ratio < 1:
        orientation = "portrait"
    else:
        orientation = "landscape"

    return {
        "bytes": final_stat.st_size,
        "sha256": digest.hexdigest(),
        "duration_seconds": duration,
        "display_width": width,
        "display_height": height,
        "display_aspect_ratio": f"{aspect_ratio.numerator}:{aspect_ratio.denominator}",
        "orientation": orientation,
        "video_codec": stream.get("codec_name"),
        "youtube_shorts_candidate": duration <= 180 and aspect_ratio <= 1,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    args = parser.parse_args()
    try:
        metadata = video_metadata(args.video)
    except (OSError, ValueError, ZeroDivisionError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
