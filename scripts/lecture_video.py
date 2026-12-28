"""Preview and render a Korean lecture video from a structured script."""

import argparse
import json
import math
import re
import subprocess
import tempfile
import wave
from pathlib import Path

from artwork import ACCENTS, FPS, HEIGHT, ICONS, WIDTH, Fonts, beat_art, paint, scene_base


def read_script(path):
    script = json.loads(path.read_text(encoding="utf-8"))

    def required_text(item, key):
        if not isinstance(item.get(key), str) or not item[key].strip():
            raise ValueError(f"{key}에 문구를 넣어 주세요.")

    required_text(script, "title")
    if not script.get("scenes"):
        raise ValueError("장면을 한 개 이상 넣어 주세요.")
    rules = script.get("pronunciations", {})
    if not isinstance(rules, dict) or any(
        not key or not isinstance(value, str) for key, value in rules.items()
    ):
        raise ValueError("pronunciations에는 원래 표기와 읽을 표기를 문자열로 넣어 주세요.")
    for scene in script["scenes"]:
        required_text(scene, "topic")
        required_text(scene, "heading")
        if not scene.get("beats"):
            raise ValueError("장면마다 내레이션을 한 문장 이상 넣어 주세요.")
        for beat in scene["beats"]:
            required_text(beat, "subtitle")
            required_text(beat, "summary")
            if "spoken" in beat:
                required_text(beat, "spoken")
            if not isinstance(beat.get("supplement", False), bool):
                raise ValueError("supplement에는 true 또는 false를 넣어 주세요.")
            if beat.get("connector", "arrow") not in ("arrow", "or"):
                raise ValueError("connector에는 arrow 또는 or를 넣어 주세요.")
            if not 1 <= len(beat.get("nodes", [])) <= 3:
                raise ValueError("문장마다 도식 카드를 1~3개 넣어 주세요.")
            for node in beat["nodes"]:
                required_text(node, "label")
                if node.get("icon") not in ICONS:
                    raise ValueError(f"지원하지 않는 그림: {node.get('icon')}")
    return script


def artwork(script, fonts):
    for scene_index, scene in enumerate(script["scenes"]):
        base = scene_base(fonts, script["title"], script["scenes"], scene_index)
        for beat_index, beat in enumerate(scene["beats"]):
            accent = ACCENTS[scene_index % len(ACCENTS)]
            yield (scene_index, beat_index, beat_art(fonts, base, beat, accent))


def preview(script, fonts, directory):
    directory.mkdir(parents=True, exist_ok=True)
    for scene_index, beat_index, art in artwork(script, fonts):
        target = directory / f"{scene_index + 1:02d}-{beat_index + 1:02d}.png"
        paint(art, 0.8).save(target)
    print(f"미리보기: {directory}", flush=True)


def narration(script, args, scratch):
    from supertonic import TTS

    tts = TTS(model="supertonic-3", intra_op_num_threads=4, inter_op_num_threads=1)
    voice = tts.get_voice_style(args.voice)
    rules = script.get("pronunciations", {})
    pattern = re.compile("|".join(re.escape(key) for key in sorted(rules, key=len, reverse=True))) if rules else None
    voice_path = scratch / "sentence.wav"
    counts = []
    expected_format = None
    with wave.open(str(scratch / "narration.wav"), "wb") as joined:
        for scene_index, scene in enumerate(script["scenes"]):
            for beat_index, beat in enumerate(scene["beats"]):
                spoken = beat.get("spoken", beat["subtitle"])
                if pattern and "spoken" not in beat:
                    spoken = pattern.sub(lambda match: rules[match.group()], spoken)
                audio, _ = tts.synthesize(spoken, voice, total_steps=10,
                                          speed=args.speed, lang="ko")
                tts.save_audio(audio, str(voice_path))
                with wave.open(str(voice_path), "rb") as source:
                    rate = source.getframerate()
                    audio_format = (source.getnchannels(), source.getsampwidth(), rate)
                    if expected_format is None:
                        expected_format = audio_format
                        joined.setnchannels(audio_format[0])
                        joined.setsampwidth(audio_format[1])
                        joined.setframerate(rate)
                    if audio_format != expected_format:
                        raise ValueError("문장별 음성의 WAV 형식이 일치하지 않습니다.")
                    voice_samples = source.getnframes()
                    if voice_samples == 0:
                        raise ValueError("빈 음성이 합성되었습니다.")
                    voice_bytes = source.readframes(voice_samples)

                lead = round(0.16 * rate)
                tail = round((0.68 if beat_index == len(scene["beats"]) - 1 else 0.40) * rate)
                beats_so_far = sum(counts)
                frame_count = math.ceil((lead + voice_samples + tail) * FPS / rate)
                samples = (round((beats_so_far + frame_count) * rate / FPS)
                           - round(beats_so_far * rate / FPS))
                sample_bytes = audio_format[0] * audio_format[1]
                joined.writeframesraw(b"\0" * (lead * sample_bytes))
                joined.writeframesraw(voice_bytes)
                joined.writeframesraw(b"\0" * ((samples - lead - voice_samples) * sample_bytes))
                counts.append(frame_count)
                print(f"음성 {scene_index + 1}.{beat_index + 1} · {frame_count / FPS:.2f}초", flush=True)
    return counts


def encode(script, fonts, counts, scratch, output):
    duration = sum(counts) / FPS
    command = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{WIDTH}x{HEIGHT}",
        "-framerate", str(FPS), "-i", "pipe:0", "-i", str(scratch / "narration.wav"),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "fast",
        "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-af", f"loudnorm=I=-18:TP=-2:LRA=7,atrim=duration={duration:.6f}", "-ar", "44100",
        "-metadata:s:a:0", "language=kor",
        "-movflags", "+faststart", str(output)
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        try:
            for (_, _, art), count in zip(artwork(script, fonts), counts, strict=True):
                moving = min(count, math.ceil(0.56 * FPS))
                for index in range(moving):
                    process.stdin.write(paint(art, (index + 1) / FPS).tobytes())
                if moving < count:
                    still = paint(art, 1).tobytes()
                    for _ in range(count - moving):
                        process.stdin.write(still)
        finally:
            process.stdin.close()
        if process.wait() != 0:
            raise ValueError("FFmpeg가 MP4를 만들지 못했습니다.")


def probe(video):
    command = ["ffprobe", "-v", "error", "-show_entries",
               "format=duration:stream=codec_name,codec_type,width,height,duration:stream_tags=language",
               "-of", "json", str(video)]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    info = json.loads(result.stdout)
    video_stream, audio_stream = info["streams"]
    if (video_stream["codec_type"], video_stream["width"], video_stream["height"]) != ("video", WIDTH, HEIGHT):
        raise ValueError("완성본 영상 트랙의 해상도가 예상과 다릅니다.")
    if audio_stream["codec_type"] != "audio":
        raise ValueError("완성본에 음성 트랙이 없습니다.")
    print(result.stdout, flush=True)


def capture(script, counts, video, directory):
    directory.mkdir(parents=True, exist_ok=True)
    first_frame = 0
    first_beat = 0
    for scene_index, scene in enumerate(script["scenes"]):
        scene_frames = counts[first_beat:first_beat + len(scene["beats"])]
        selected = len(scene_frames) // 2
        timestamp = (first_frame + sum(scene_frames[:selected]) + scene_frames[selected] // 2) / FPS
        target = directory / f"{scene_index + 1:02d}.png"
        subprocess.run(
            ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
             "-ss", f"{timestamp:.6f}", "-i", str(video), "-frames:v", "1",
             "-update", "1", str(target)], check=True
        )
        if not target.is_file() or target.stat().st_size == 0:
            raise ValueError(f"완성본 캡처를 만들지 못했습니다: {target}")
        print(f"완성본 캡처 {timestamp:.2f}초: {target}", flush=True)
        first_frame += sum(scene_frames)
        first_beat += len(scene_frames)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("preview", "render"):
        mode = commands.add_parser(name)
        mode.add_argument("script", type=Path)
        mode.add_argument("--fonts", type=Path, required=True)
        mode.add_argument("--output", type=Path, required=True)
        if name == "render":
            mode.add_argument("--voice", default="F1")
            mode.add_argument("--speed", type=float, default=1.0)
            mode.add_argument("--captures", type=Path)
    args = parser.parse_args()
    try:
        script = read_script(args.script)
        fonts = Fonts(args.fonts)
        if args.command == "preview":
            preview(script, fonts, args.output)
            return
        if args.output.suffix.lower() != ".mp4":
            raise ValueError("렌더 결과의 확장자는 .mp4여야 합니다.")
        if not math.isfinite(args.speed) or args.speed <= 0:
            raise ValueError("--speed에는 0보다 큰 수를 넣어 주세요.")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".lecture-video-", dir=args.output.parent) as work:
            scratch = Path(work)
            counts = narration(script, args, scratch)
            temp_video = scratch / "video.mp4"
            encode(script, fonts, counts, scratch, temp_video)
            probe(temp_video)
            temp_video.replace(args.output)
        if args.captures:
            capture(script, counts, args.output, args.captures)
    except (OSError, ValueError, subprocess.CalledProcessError, AttributeError, TypeError) as error:
        parser.exit(1, f"오류: {error}\n")


if __name__ == "__main__":
    main()
