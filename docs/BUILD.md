# 직접 빌드하기

## 준비물
- 원본 롬 (README의 해시와 일치): `Batman Returns (USA).sfc` 를 작업 폴더 상위에 둡니다.
- Python 3.12 이상, `pip install pillow numpy`
- 글꼴: `docs/FONT_CREDITS.md` 참고
- 번역 대본 `work/tools/ko.py` (저장소 미포함). 문장 목록과 그림 글자용 문자열(HUD_LABELS, HUD_NAMES, HOWEVER, TITLECARDS, TITLE_SUB, GAMEOVER, CREDIT_HEAD)을 담은 파이썬 모듈
- 검수용: snes9x libretro 코어(`tools/libretro/snes9x_libretro.dll`, 저장소 미포함)

## 순서
1. `tools/*` 를 `work/tools/` 에 복사합니다.
2. 빌드: `work/tools` 에서 `python build.py` → 작업 폴더 상위에 `Batman Returns (USA) (한글).sfc`
3. xdelta: `xdelta3 -e -0 -S none -s 원본.sfc 결과.sfc 패치.xdelta`

## 검수 도구
- `emu.py` — 창 없는 snes9x(libretro) 래퍼, `pl.py`·`mode.py`·`areas.py`·`bot.py` — 부팅·모드/구역 강제 진입·자동 플레이
- `cpu65.py`·`trace.py` — 65816 추적 실행, `dis65.py` — 역어셈블
- `lz.py` — 원본 압축 해제/압축, `desc.py`·`match.py` — 그래픽 스트림 목록과 VRAM 대조, `vt.py` — 타일 보기
