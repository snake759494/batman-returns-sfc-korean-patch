# 배트맨 리턴즈 (SFC) 비공식 한글패치

슈퍼 패미컴 북미판 **Batman Returns** 비공식 한국어 패치입니다. 이 저장소에는 제작 도구와 기술 문서만 있고, 패치 파일(xdelta)은 [Releases](../../releases)에서 받을 수 있습니다. 게임 원본·영어 원문·번역 대본은 포함하지 않습니다.

![타이틀](docs/images/01_title.png)

## 게임 소개

『배트맨 리턴즈』는 코나미가 1993년에 슈퍼 패미컴으로 낸 벨트스크롤 액션 게임입니다. 팀 버튼 감독의 1992년 영화를 바탕으로 합니다. 크리스마스를 앞둔 고담 시티에서 배트맨이 펭귄과 캣우먼, 붉은 삼각 서커스단에 맞섭니다. 적을 잡아 던지거나 서로 부딪치게 하고, 배터랭과 그래플링 건을 쓰며 싸웁니다. 배트모빌로 달리는 장면도 있습니다.

## 적용 방법
1. 아래 해시와 일치하는 **원본 롬** 을 준비합니다. (헤더 없는 1MB `.sfc`)
   - PowerShell: `Get-FileHash -Algorithm MD5 -LiteralPath '.\Batman Returns (USA).sfc'`
2. xdeltaUI 같은 도구로 xdelta를 적용합니다. (Patch = xdelta, Source File = 원본 롬, Output File = 새 파일명)
   - 명령줄:
     ```
     xdelta3 -d -s "Batman Returns (USA).sfc" BatmanReturns_KO_v1.1.xdelta "Batman Returns (Korean).sfc"
     ```
3. 만들어진 `.sfc` 를 에뮬레이터(Snes9x, bsnes, Mesen 등)에서 실행합니다. (롬이 2MB로 늘어납니다.)

| 항목 | 값 |
| --- | --- |
| 원본 롬 크기 | 1,048,576 바이트 |
| 원본 롬 MD5 | `5ef8e1f3e88c86f149838c569a0c0328` |
| 원본 롬 SHA-1 | `087f414d51c999e25ced561fe21503c559d8050f` |
| xdelta 크기 | 42,977 바이트 |
| xdelta SHA-256 | `e3baf6fc880f5a44ff8793c062d62c483fc9b45d5b9a80c794282cf467d9cff0` |
| 결과 롬 크기 | 2,097,152 바이트 |
| 결과 롬 MD5 | `6e3d5ff6656f182e16e1c926d35c3cba` |
| 결과 롬 SHA-256 | `07efb832421c99134b9e93303b840a3cad071636e89e463d567c8a2ed43602cb` |

## 주의
- 원본에서 만든 **상태저장(세이브 스테이트)** 은 쓰지 마세요. 새로 시작하세요.
- xdelta는 압축하지 않은 형식입니다.

## 한글화 내용
- 오프닝·막간 이야기, 캐릭터 소개, 장면 제목, 컷신 대사, 엔딩 문장 등 **게임 안 문장 전체** 직접 번역 (기계 번역 사용하지 않음)
- 타이틀 메뉴(게임 시작·옵션)와 옵션 화면 전체
- 16픽셀 한글 글꼴(서울한강체), 장면 번호 큰 글씨, 타이틀·옵션용 작은 글씨(갈무리7)
- 그림 글자: HUD 라벨(시험관·배트맨·점수), 적·아이템 이름표 24종, 「게임 오버」 로고, 계속하기/그만두기, 「HOWEVER」 페이지, 캐릭터 소개 자막(배트맨·캣우먼·펭귄), 스태프 롤 직함
- 타이틀 로고 아래 작은 한글 부제 「배트맨 리턴즈」 (원본 로고는 가리지 않음)

## 그대로 둔 것
- 타이틀 로고(BATMAN RETURNS), 코나미 로고와 저작권 화면
- 스태프 롤의 사람 이름

## 검증 범위
에뮬레이터에서 타이틀·옵션, 오프닝 전체, 장면 1 진행과 HUD·적 이름표, 여러 구역(치트로 진입)의 장면 제목과 보스 이름표, 컷신, 게임 오버·계속하기, 엔딩 문장과 스태프 롤을 확인했습니다. 구역 전환(박쥐 마크) 효과 뒤의 HUD는 치트로 모든 구역 번호에서 확인했습니다. 스테이지를 정상적으로 끝까지 클리어하는 흐름은 직접 확인하지 못했습니다. 문제를 발견하면 Issues에 알려 주세요.

## 스크린샷
| | |
| --- | --- |
| ![오프닝](docs/images/02_intro.png) | ![HOWEVER](docs/images/03_however.png) |
| ![캐릭터 소개](docs/images/04_characters.png) | ![장면 제목](docs/images/05_scene.png) |
| ![게임 화면](docs/images/06_gameplay.png) | ![컷신](docs/images/07_cutscene.png) |
| ![옵션](docs/images/08_options.png) | |

## 문서
- [CHANGELOG.md](CHANGELOG.md) — 변경 기록
- [docs/TECHNICAL.md](docs/TECHNICAL.md) — 구조와 한글화 방법
- [docs/BUILD.md](docs/BUILD.md) — 직접 빌드하는 방법
- [docs/FONT_CREDITS.md](docs/FONT_CREDITS.md) — 글꼴
- [RIGHTS.md](RIGHTS.md) — 권리 및 외부 자료
