# 영상 프롬프트 모음 (video-prompts)

AI 영상 프롬프트 아카이브 [vflow.live](https://vflow.live/)의 공개 프롬프트를
한국어 요약과 함께 검색·필터링하는 정적 사이트입니다.
배포 주소: **https://prompts.zestfulpulse.com** ([zestfulpulse.com](https://zestfulpulse.com/)의 하위 사이트)

## 내용

- vflow 공개 색인 프롬프트 **1,519개** (전체 15,171개 중, 2026-12-18 수집)
- 모든 카드에 메타데이터 기반 **한국어 자동 요약** (전문 번역이 아님)
- 모델·카테고리·카메라 무브 필터, 한국어 검색, 정렬, 즐겨찾기(localStorage)
- 크리에이터 TOP 60 (전체 458명 중)
- 프롬프트 전문은 포함하지 않으며, 각 카드에서 vflow 원본과 X 원본으로 링크합니다.
  각 프롬프트의 권리는 원작자에게 있습니다.

출처 스레드: https://x.com/VibeEverything/status/2133574368341246253

## 배포 (GitHub Pages)

1. GitHub Pages가 이 저장소의 `main` 브랜치 루트에서 배포합니다
   (Settings → Pages → Deploy from a branch, main / (root)).
   `main`에 푸시하면 자동으로 다시 배포됩니다.
2. 커스텀 도메인은 저장소 루트의 `CNAME` 파일(`prompts.zestfulpulse.com`)로 지정됩니다.
3. DNS에 아래 레코드를 추가해야 합니다.

   | 타입 | 이름 | 값 |
   |---|---|---|
   | CNAME | `prompts` | `<repo-owner>.github.io` |

   (예: 저장소가 `cwoneday/video-prompts`이면 `cwoneday.github.io`,
   `ZestfulPulse/video-prompts`이면 `ZestfulPulse.github.io`)
4. DNS 전파 후 GitHub 저장소 Settings → Pages에서 **Enforce HTTPS**를 켭니다.

## 데이터 갱신 (자동 업데이트)

`data/prompts.json`과 `data/creators.json`이 사이트 데이터입니다.
초기 데이터는 vflow 사이트맵(`sitemap-videos.xml`, `sitemap-creators.xml`)과
각 프롬프트 페이지의 공개 메타데이터(JSON-LD·스펙)에서 수집했으며,
한국어 요약은 그 메타데이터만으로 생성했습니다.

이후 갱신은 소스 레지스트리 기반으로 자동화되어 있습니다.

- **소스 목록**: 저장소 루트의 `sources.json`이 소스 레지스트리입니다.
  지금은 vflow.live(`vflow-sitemap`) 하나가 활성화되어 있습니다.
- **자동 실행**: `.github/workflows/update.yml`이 매일 03:17 UTC
  (한국 시간 12:17)에 `scripts/update_sources.py`를 실행합니다.
  새 프롬프트가 있으면 `data/prompts.json`을 커밋·푸시하고,
  GitHub Pages(main 브랜치 배포)가 자동으로 다시 배포합니다.
  새 항목이 없으면 아무것도 커밋하지 않습니다.
- **수동 실행**: GitHub 저장소의 Actions 탭 → "Update prompt sources" →
  "Run workflow"를 누르거나, 로컬에서
  `python3 scripts/update_sources.py`를 실행하면 됩니다.
  `--dry-run`을 붙이면 쓰지 않고 추가될 항목만 보여줍니다.
- **새 항목의 한국어 요약**: 카테고리·모델·길이와 원본 설명 속 키워드로
  규칙 기반 자동 생성합니다. 창작자 정보처럼 사이트맵에 없는 값은
  지어내지 않고 비워 둡니다. 기존 항목과 요약은 건드리지 않습니다.
- **한 번에 추가되는 양**: 소스별 `maxNewPerRun`(기본 300)까지 최신순으로
  추가합니다. 남은 신규 항목은 다음 실행에서 이어서 추가됩니다.

### 새 소스 추가하기

1. `sources.json`의 `sources` 배열에 항목을 하나 추가합니다.
   비활성 예시 항목(`example-future-source`)을 복사해 값만 바꾸면 됩니다.
2. `type`이 `vflow-sitemap` 또는 `generic-sitemap`이면 코드 수정 없이
   동작합니다. 다른 형식의 소스라면 `scripts/update_sources.py`에
   어댑터 함수를 추가하고 `ADAPTERS`에 등록해야 합니다.
3. `enabled`를 `true`로 바꾸면 다음 자동 실행부터 수집합니다.
   비활성 항목과 알 수 없는 `type`은 건너뛰므로, 미리 등록해 두어도
   업데이트가 깨지지 않습니다.
