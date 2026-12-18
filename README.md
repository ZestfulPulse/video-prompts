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

1. 이 저장소의 `main` 브랜치에 푸시하면 `.github/workflows/pages.yml`이
   GitHub Pages로 배포합니다 (`configure-pages` enablement 포함).
2. 커스텀 도메인은 저장소 루트의 `CNAME` 파일(`prompts.zestfulpulse.com`)로 지정됩니다.
3. DNS에 아래 레코드를 추가해야 합니다.

   | 타입 | 이름 | 값 |
   |---|---|---|
   | CNAME | `prompts` | `<repo-owner>.github.io` |

   (예: 저장소가 `cwoneday/video-prompts`이면 `cwoneday.github.io`,
   `ZestfulPulse/video-prompts`이면 `ZestfulPulse.github.io`)
4. DNS 전파 후 GitHub 저장소 Settings → Pages에서 **Enforce HTTPS**를 켭니다.

## 데이터 갱신

`data/prompts.json`과 `data/creators.json`이 사이트 데이터입니다.
vflow 사이트맵(`sitemap-videos.xml`, `sitemap-creators.xml`)과 각 프롬프트
페이지의 공개 메타데이터(JSON-LD·스펙)에서 수집했으며, 한국어 요약은
그 메타데이터만으로 생성했습니다.
