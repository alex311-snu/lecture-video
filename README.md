# Lecture Video

강의 PDF나 필기에서 한국어 내레이션과 자막이 있는 설명 영상을 만든다. Codex가 자료를 읽어 대본을 쓰고, 로컬에서 음성과 그림을 합성해 1920×1080 MP4로 저장한다.

## 준비

1. Python 3.10 이상과 FFmpeg를 설치한다. 터미널에서 `ffmpeg -version`과 `ffprobe -version`이 실행되는지 확인한다. FFmpeg는 H.264 인코더 `libx264`와 AAC 인코더가 있는 빌드를 쓴다. PDF를 읽을 때는 Poppler의 `pdftotext`와 `pdftoppm`을 쓴다.
2. 프로젝트 폴더에서 가상 환경을 만든다. 이미 아래 패키지가 있는 환경이라면 그 환경을 사용해도 된다.

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install 'supertonic==1.3.1' 'Pillow==13.0.0'
   ```

   Windows PowerShell에서는 `.venv\Scripts\Activate.ps1`로 활성화한다. Supertonic은 첫 음성 합성에 필요한 모델을 내려받고, 이후 음성은 기기에서 합성한다.
3. Pretendard 배포본에서 `Pretendard-Regular.otf`와 `Pretendard-Bold.otf`를 같은 폴더에 둔다. 확장자가 `.ttf`인 정적 글꼴도 쓸 수 있다.
4. `lecture-video` 폴더를 프로젝트의 `.agents/skills/`에 복사하고 Codex에서 그 프로젝트를 연다. 스킬을 따로 설치하지 않고 `SKILL.md` 경로를 Codex에 알려 줘도 된다.

## 사용

자료 파일 경로를 알려 주고 이렇게 요청한다.

> $lecture-video로 이 필기를 처음 배우는 학생에게 설명하는 1분 영상으로 만들어 줘. 장면은 4개로 하고, 원자료에 없는 설명에는 (보충)을 붙여 줘. 미리보기와 완성본 캡처도 저장해 줘.

대본을 직접 수정한 뒤에는 스킬 폴더에서 아래 명령을 실행한다. 각 경로는 내 파일 위치에 맞춘다.

```sh
python scripts/lecture_video.py preview "대본.json" --fonts "글꼴" --output "미리보기"
python scripts/lecture_video.py render "대본.json" --fonts "글꼴" --output "설명영상.mp4" --captures "캡처"
```

미리보기에는 문장마다 한 장씩 PNG가 나온다. 렌더 명령은 `--captures`를 지정하면 완성본에서 장면마다 중간 프레임을 뽑는다. 기본 목소리는 `F1`이고 `--voice M1`로 바꿀 수 있다. `--speed 1.10`처럼 읽기 속도를 정할 수 있다. 기본값은 `1.0`이다.

## 사용하는 도구와 글꼴

- **Supertonic Python 패키지**는 MIT, **Supertonic 3 모델**은 사용 조건이 포함된 BigScience Open RAIL-M이다. [패키지 라이선스](https://github.com/supertone-oss-archive/supertonic-py/blob/main/LICENSE) · [모델 라이선스](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE)
- **Pillow 13.0.0**은 MIT-CMU 라이선스로 배포된다. [Pillow 라이선스](https://github.com/python-pillow/Pillow/blob/13.0.0/LICENSE)
- **FFmpeg**는 기본 LGPL 2.1 이상이며 `libx264`를 포함한 GPL 빌드는 GPL이 적용된다. 사용 중인 빌드 조건은 `ffmpeg -L`에서 확인한다. [FFmpeg 라이선스](https://ffmpeg.org/legal.html)
- **Poppler** 배포본에는 GPL 버전 2 전문이 들어 있다. PDF에서 텍스트를 꺼낼 때 선택해서 사용한다. [Poppler 배포 정보](https://poppler.freedesktop.org/) · [라이선스 정보](https://gitlab.freedesktop.org/poppler/poppler/-/blob/master/COPYING)
- **Pretendard**는 SIL Open Font License 1.1이다. [Pretendard 라이선스](https://github.com/orioncactus/pretendard/blob/main/LICENSE)
- **Python**은 Python Software Foundation License를 따른다. [Python 라이선스](https://docs.python.org/3/license.html)

도구, 모델, 글꼴은 별도로 설치한다. 이 폴더에는 스킬 문서와 렌더 스크립트가 들어 있다.
