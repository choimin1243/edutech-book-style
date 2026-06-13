# edutech-book-style

교사용 에듀테크(제미나이/AI 활용) 책 원고를 출판 서식에 맞춰 다듬어 **HWPX(한글)** 로 만드는 Claude/Codex 스킬입니다.

두서없이 적어 둔 단원 아이디어·실습 순서·프롬프트 메모를 받아, 책 챕터 형식
(단원 제목 → 네모박스 도입 에피소드 → 도입 → Step + ①②③ 소주제 → 【프롬프트】 → [이렇게도 활용할 수 있어요!])
으로 재구성하고 완성된 `.hwpx` 파일을 출력합니다.

## 구성

- `SKILL.md` — 스킬 설명 및 작업 순서
- `references/style_rules.md` — 문체·서식 규칙과 예시
- `references/chapter_schema.md` — `chapter.json` 스키마
- `scripts/build_hwpx.py` — JSON → HWPX 생성기
- `assets/template/` — 원본 책에서 추출한 HWPX 서식 패키지

## 사용법

```bash
python scripts/build_hwpx.py chapter.json 출력파일.hwpx
```

## 설치 (Codex/Claude)

이 저장소 주소를 에이전트에게 주고 "이 깃허브 스킬을 설치해 줘"라고 요청하면 됩니다.
