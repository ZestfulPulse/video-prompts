#!/usr/bin/env python3
"""sources.json에 등록된 소스에서 새 프롬프트를 가져와 data/prompts.json을 갱신한다.

- 표준 라이브러리만 사용한다 (Python 3.9+).
- 기존 항목과 한국어 요약은 절대 건드리지 않고, 새 항목만 추가한다.
- 새 항목의 한국어 요약은 카테고리·모델·길이·설명 속 키워드로 규칙 기반
  자동 생성한다 (전문 번역이 아니며, 창작자 정보를 지어내지 않는다).
- 가져오기/파싱에 실패하면 데이터를 건드리지 않고 0이 아닌 코드로 종료한다.

사용법:
    python3 scripts/update_sources.py            # 실제 갱신
    python3 scripts/update_sources.py --dry-run  # 무엇이 추가될지만 출력
"""

import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES_PATH = os.path.join(ROOT, "sources.json")
DATA_PATH = os.path.join(ROOT, "data", "prompts.json")
USER_AGENT = "video-prompts-updater/1.0 (+https://prompts.zestfulpulse.com)"

CATEGORY_KO = {
    "cinematic-showcase": "시네마틱 쇼케이스",
    "brand-commercial": "브랜드 광고",
    "short-film": "단편 영화",
    "cinematic-realistic": "시네마틱 실사",
    "3d-cartoon": "3D 카툰",
    "social-lifestyle": "소셜·라이프스타일",
    "anime": "애니메이션",
    "cyberpunk-scifi": "사이버펑크·SF",
    "ugc-talking-head": "UGC 토킹헤드",
    "music-video": "뮤직비디오",
    "fantasy-magical": "판타지·마법",
    "sports-action": "스포츠·액션",
    "game-cinematic": "게임 시네마틱",
    "abstract-vfx": "추상 VFX",
    "explainer-tutorial": "설명·튜토리얼",
    "person-character": "인물·캐릭터",
    "travel": "여행",
    "product": "제품",
    "animal-pet": "동물·반려동물",
    "stop-motion": "스톱모션",
    "food-drink": "음식·음료",
    "surreal-dreamlike": "초현실·몽환",
    "storyboard": "스토리보드",
    "channel-intro": "채널 인트로",
    "vintage-retro": "빈티지·레트로",
    "vehicle": "탈것",
    "nature-landscape": "자연·풍경",
    "documentary": "다큐멘터리",
    "architecture-interior": "건축·인테리어",
    "cityscape-urban": "도시 풍경",
    "chinese-ink": "수묵화",
}

MODEL_KO = {
    "seedance-2-5": "Seedance 2.5",
    "seedance-2-0": "Seedance 2.0",
    "minimax-h3": "MiniMax H3",
    "grok-imagine": "Grok Imagine",
    "opus-5-5": "Claude Opus 5.5",
    "veo-3": "Veo 3",
    "sora-2": "Sora 2",
    "kling": "Kling",
    "happy-horse": "Happy Horse",
    "magi-2": "MAGI-2",
    "gemini-omni-1-2-flash": "Gemini Omni 1.2 Flash",
    "wan-3": "Wan 3.0",
}

# 영어 설명에서 자주 나오는 소재·장면 단어 -> 한국어. 요약 문장에 끼워 넣는다.
KEYWORD_KO = {
    "cat": "고양이", "kitten": "새끼 고양이", "dog": "강아지", "puppy": "강아지",
    "horse": "말", "bird": "새", "fish": "물고기", "dragon": "드래곤",
    "robot": "로봇", "girl": "소녀", "boy": "소년", "woman": "여성", "man": "남성",
    "child": "아이", "baby": "아기", "dancer": "댄서", "dance": "춤", "dancing": "춤추는 장면",
    "singer": "가수", "musician": "음악가", "warrior": "전사", "knight": "기사",
    "samurai": "사무라이", "ninja": "닌자", "astronaut": "우주비행사", "alien": "외계인",
    "city": "도시", "street": "거리", "neon": "네온", "night": "밤", "sunset": "노을",
    "sunrise": "일출", "ocean": "바다", "sea": "바다", "beach": "해변", "forest": "숲",
    "mountain": "산", "snow": "눈", "rain": "비", "desert": "사막", "island": "섬",
    "castle": "성", "village": "마을", "market": "시장", "cafe": "카페", "coffee": "커피",
    "car": "자동차", "motorcycle": "오토바이", "train": "기차", "airplane": "비행기",
    "spaceship": "우주선", "space": "우주", "planet": "행성", "moon": "달", "star": "별",
    "fashion": "패션", "dress": "드레스", "model": "모델", "runway": "런웨이",
    "perfume": "향수", "watch": "시계", "shoes": "신발", "sneaker": "스니커즈",
    "food": "음식", "burger": "버거", "pizza": "피자", "cake": "케이크", "cooking": "요리",
    "chef": "셰프", "kitchen": "주방", "restaurant": "레스토랑",
    "soccer": "축구", "football": "축구", "basketball": "농구", "boxing": "복싱",
    "race": "레이스", "racing": "레이싱", "skateboard": "스케이트보드", "surfing": "서핑",
    "fight": "전투", "battle": "전투", "war": "전쟁", "explosion": "폭발",
    "fire": "불꽃", "water": "물", "underwater": "수중", "sky": "하늘", "cloud": "구름",
    "drone": "드론 촬영", "aerial": "항공 촬영", "close-up": "클로즈업", "closeup": "클로즈업",
    "slow motion": "슬로모션", "slow-motion": "슬로모션", "timelapse": "타임랩스",
    "time-lapse": "타임랩스", "cinematic": "시네마틱한 연출", "vintage": "빈티지한 분위기",
    "retro": "레트로 감성", "futuristic": "미래적인 분위기", "cyberpunk": "사이버펑크 분위기",
    "magical": "마법 같은 분위기", "dream": "꿈같은 장면", "surreal": "초현실적인 장면",
    "luxury": "럭셔리한 분위기", "elegant": "우아한 분위기", "cute": "귀여운 분위기",
    "funny": "유쾌한 장면", "emotional": "감성적인 장면", "nostalgic": "향수 어린 분위기",
    "love": "사랑", "wedding": "결혼식", "school": "학교", "office": "사무실",
    "game": "게임", "anime": "애니메이션", "cartoon": "카툰", "pixel": "픽셀 아트",
    "clay": "클레이", "lego": "레고", "toy": "장난감", "product": "제품",
    "commercial": "광고", "brand": "브랜드", "logo": "로고", "intro": "인트로",
    "travel": "여행", "journey": "여정", "adventure": "모험", "treasure": "보물",
    "magic": "마법", "wizard": "마법사", "princess": "공주", "king": "왕", "queen": "여왕",
    "monster": "몬스터", "ghost": "유령", "vampire": "뱀파이어", "zombie": "좀비",
    "superhero": "슈퍼히어로", "hero": "영웅", "villain": "악당",
    "portrait": "인물 클로즈업", "face": "얼굴", "eyes": "눈빛", "smile": "미소",
    "winter": "겨울", "summer": "여름", "spring": "봄", "autumn": "가을", "fall": "가을",
    "christmas": "크리스마스", "halloween": "할로윈", "birthday": "생일",
    "garden": "정원", "flower": "꽃", "tree": "나무", "river": "강", "lake": "호수",
    "bridge": "다리", "building": "건물", "skyscraper": "마천루", "temple": "사원",
    "palace": "궁전", "museum": "박물관", "library": "도서관", "hospital": "병원",
}


def fetch(url, retries=3, timeout=30):
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (urllib.error.URLError, TimeoutError, OSError) as err:
            last_err = err
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"fetch failed: {url} ({last_err})")


def local(tag):
    return tag.rsplit("}", 1)[-1]


def child_text(elem, name):
    for child in elem:
        if local(child.tag) == name and child.text:
            return child.text.strip()
    return ""


def parse_sitemap(xml_bytes):
    """사이트맵 XML에서 url 항목 목록을 뽑는다. video: 확장 필드도 함께."""
    root = ET.fromstring(xml_bytes)
    items = []
    for url_elem in root:
        if local(url_elem.tag) != "url":
            continue
        item = {"loc": child_text(url_elem, "loc")}
        if not item["loc"]:
            continue
        for child in url_elem:
            name = local(child.tag)
            if name == "video":
                for vchild in child:
                    vname = local(vchild.tag)
                    if vchild.text and vchild.text.strip():
                        item[vname] = vchild.text.strip()
            elif name in ("lastmod",) and child.text:
                item[name] = child.text.strip()
        items.append(item)
    return items


def slug_title(url):
    path = urllib.parse.urlparse(url).path.rstrip("/")
    slug = path.rsplit("/", 1)[-1] if path else ""
    slug = re.sub(r"-\d{6,}$", "", slug)
    words = [w for w in slug.split("-") if w]
    return " ".join(w.capitalize() for w in words) or url


def make_summary_ko(category, model, duration_sec, title, description):
    cat_ko = CATEGORY_KO.get(category, category.replace("-", " ") if category else "영상")
    model_ko = MODEL_KO.get(model, model)
    text = f"{title} {description}".lower()
    found = []
    for en, ko in KEYWORD_KO.items():
        if re.search(r"(?<![a-z])" + re.escape(en) + r"(?![a-z])", text):
            if ko not in found:
                found.append(ko)
        if len(found) >= 3:
            break
    subject = "·".join(found)
    if subject:
        first = f"{cat_ko} 카테고리의 {model_ko} 영상 프롬프트로, {subject} 소재의 장면을 다룬다."
    else:
        first = f"{cat_ko} 카테고리의 {model_ko} 영상 프롬프트다."
    if duration_sec:
        second = f"약 {duration_sec}초 분량이며, 원본 설명을 바탕으로 자동 요약했다."
    else:
        second = "원본 설명을 바탕으로 자동 요약했으며, 전문은 원본 링크에서 확인할 수 있다."
    return f"{first} {second}"


def vflow_item(raw):
    """vflow 사이트맵 항목 -> 사이트 데이터 항목. 형식이 다르면 None."""
    loc = raw["loc"]
    path = urllib.parse.urlparse(loc).path.strip("/").split("/")
    if len(path) < 4 or path[0] != "prompts":
        return None
    model, category = path[1], path[2]
    title = raw.get("title") or slug_title(loc)
    description = raw.get("description", "")
    duration = raw.get("duration", "")
    duration_sec = int(duration) if duration.isdigit() else None
    published = (raw.get("publication_date") or raw.get("lastmod") or "")[:10]
    return {
        "sourceUrl": loc,
        "model": model,
        "category": category,
        "title": title,
        "description": description,
        "publishedDate": published,
        "creatorName": "",
        "creatorHandle": "",
        "xUrl": "",
        "thumb": raw.get("thumbnail_loc", ""),
        "durationSec": duration_sec,
        "camera": [],
        "lighting": "",
        "aspectRatio": "",
        "summaryKo": make_summary_ko(category, model, duration_sec, title, description),
    }


def generic_item(raw):
    """일반 사이트맵 항목 -> 사이트 데이터 항목 (제목은 주소에서 추정)."""
    loc = raw["loc"]
    title = raw.get("title") or slug_title(loc)
    description = raw.get("description", "")
    published = (raw.get("publication_date") or raw.get("lastmod") or "")[:10]
    return {
        "sourceUrl": loc,
        "model": "",
        "category": "",
        "title": title,
        "description": description,
        "publishedDate": published,
        "creatorName": "",
        "creatorHandle": "",
        "xUrl": "",
        "thumb": raw.get("thumbnail_loc", ""),
        "durationSec": None,
        "camera": [],
        "lighting": "",
        "aspectRatio": "",
        "summaryKo": make_summary_ko("", "", None, title, description),
    }


ADAPTERS = {
    "vflow-sitemap": vflow_item,
    "generic-sitemap": generic_item,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="쓰지 않고 결과만 출력")
    args = parser.parse_args()

    with open(SOURCES_PATH, encoding="utf-8") as f:
        registry = json.load(f)
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)

    prompts = data["prompts"]
    known = {p["sourceUrl"] for p in prompts}
    meta = data.setdefault("meta", {})
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()

    new_items = []
    source_totals = {}
    for source in registry.get("sources", []):
        sid = source.get("id", "?")
        if not source.get("enabled"):
            print(f"[{sid}] 비활성 소스, 건너뜀")
            continue
        adapter = ADAPTERS.get(source.get("type", ""))
        if adapter is None:
            print(f"[{sid}] 알 수 없는 type '{source.get('type')}', 건너뜀 "
                  f"(scripts/update_sources.py에 어댑터 추가 필요)")
            continue
        raw_items = parse_sitemap(fetch(source["url"]))
        converted = [it for it in (adapter(r) for r in raw_items) if it]
        source_totals[sid] = len(converted)
        fresh = [it for it in converted if it["sourceUrl"] not in known]
        fresh.sort(key=lambda it: it["publishedDate"], reverse=True)
        cap = int(source.get("maxNewPerRun") or 300)
        taken = fresh[:cap]
        for it in taken:
            known.add(it["sourceUrl"])
        new_items.extend(taken)
        print(f"[{sid}] 사이트맵 {len(converted)}개, 신규 {len(fresh)}개, "
              f"이번 실행 추가 {len(taken)}개 (상한 {cap})")

    if not source_totals:
        print("활성 소스가 없어 아무것도 하지 않음")
        return 0

    new_meta = dict(meta)
    new_meta["indexed"] = len(prompts) + len(new_items)
    if "vflow" in source_totals:
        # 사이트맵은 vflow 전체(홈페이지 표기 수)의 부분집합일 수 있어,
        # 이미 아는 전체 수보다 작아지면 덮어쓰지 않는다.
        new_meta["totalOnVflow"] = max(
            int(meta.get("totalOnVflow") or 0), source_totals["vflow"])
    new_meta["sourceTotals"] = source_totals
    new_meta["summarized"] = (
        sum(1 for p in prompts if p.get("summaryKo"))
        + sum(1 for p in new_items if p.get("summaryKo"))
    )
    new_meta["asOf"] = today

    changed = bool(new_items) or new_meta != meta
    print(f"전체 색인 {len(prompts)} -> {new_meta['indexed']}개, "
          f"한국어 요약 {new_meta['summarized']}개, 기준일 {today}")

    if args.dry_run:
        for it in new_items[:5]:
            print(f"  + {it['publishedDate']} {it['title']} ({it['sourceUrl']})")
        print("dry-run: 파일을 쓰지 않음")
        return 0
    if not changed:
        print("변경 없음: 파일을 쓰지 않음")
        return 0

    data["meta"] = new_meta
    data["prompts"] = new_items + prompts
    tmp_path = DATA_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    os.replace(tmp_path, DATA_PATH)
    print(f"{DATA_PATH} 갱신 완료 ({os.path.getsize(DATA_PATH)} bytes)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as err:  # 실패 시 데이터는 건드리지 않은 상태로 종료
        print(f"오류: {err}", file=sys.stderr)
        sys.exit(1)
