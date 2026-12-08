---
title: B00000_License_Checker 사용 순서 - 사용자 · 개발자
aliases: [License Checker 사용법, B00000 usage, 라이선스 발급 순서]
tags: [tool, maya-python, licensing, usage]
updated: 2026-12-08
---

# B00000_License_Checker 사용 순서

**라이선스를 받는 쪽(사용자)과 발급하는 쪽(개발자)이 처음부터 끝까지 무엇을 하는지.**
계획 · 결정은 [`plans/B00000_License_Checker_plan.md`](plans/B00000_License_Checker_plan.md).

화면 조작 · 결과 코드의 전체 표는 [`B00000_License_Checker.md`](B00000_License_Checker.md). 여기는 처음부터 끝까지의 순서만 적는다.

## 1. 사용자 (라이선스를 받는 쪽)

1. **창을 연다.**
   - 마야: `tools/B00000_License_Checker/__dragDrop_B00000.py` 를 뷰포트로 드래그&드롭 → 셸프의 `License` 버튼.
   - 마야 창 없이: `tools/B00000_License_Checker/run_standalone.bat` 더블클릭 (설치된 마야의 `mayapy` 를 찾아 띄운다).
2. **`Machine ID` 옆 `Copy` 를 눌러 개발자에게 보낸다.** 이 값이 이 PC 의 지문이고, 라이선스는 이 값에 묶여 발급된다.
3. **받은 `.jlic` 파일을 라이선스 폴더에 넣는다.** `Open License Folder` 가 그 폴더(`<Documents>\maya\JUN_License\`)를 열어 준다. 파일 내용은 고치지 않는다 (한 글자라도 바뀌면 `BAD_SIGNATURE`).
4. **`Search` 를 누른다.** 결과 띠가 초록 `VALID` 면 끝.
   - 노랑 `VALID (GRACE PERIOD)` = 만료됐지만 유예일 안. 갱신을 요청한다.
   - 노랑 `VALID (OFFLINE)` = 해지 목록을 받지 못했지만 최근(7일 이내) 온라인 확인 기록이 있다.
   - 빨강 `NOT VALID [코드]` = 띠의 문장과 코드를 개발자에게 알린다 ([결과 코드 표](B00000_License_Checker.md)).
5. (선택) **특정 툴이 열리는지 보려면** `Tool` 칸에 툴 폴더 이름(예: `A00410_SecondaryMotion`)을 넣는다. 비우면 라이선스 자체만 본다.
6. (선택) 폴더에 넣기 전에 파일만 확인하려면 `Browse...` 로 고른다.

## 2. 개발자 (발급하는 쪽)

`JUN_All` 에서 실행한다. 개인키는 `%USERPROFILE%\.jun_license\` 에 있다 (저장소 밖).

```
# 처음 한 번 - 키쌍 생성. 나온 공개키를 Framework/license/jun_license.py 의 TRUSTED_PUBLIC_KEYS 에 더한다
python dev/license_issuer/issue_license.py keygen

# 발급 - 사용자가 보낸 Machine ID 로
python dev/license_issuer/issue_license.py issue --licensee "studio-A" --machine 0F7D-8CA3-... --expires 2027-03-07

# 선택 인자
#   --tools "A00410_SecondaryMotion,A00110_animTool_V02"   특정 툴만 (기본 "*" = 전체)
#   --grace 7                                               만료 뒤 유예일 (기본 7)
#   --machine "*"                                           모든 PC
#   --id JLIC-...  --out studio-A.jlic                      라이선스 ID · 저장할 파일 이름

# 지금 개인키의 공개키가 코드에 박힌 목록에 있는지 확인
python dev/license_issuer/issue_license.py pubkey
```

- 발급이 끝나면 방금 쓴 파일을 검사 쪽 코드로 되읽어 결과를 한 줄 찍는다 (`OK - ...` 가 나와야 한다).
- 발급 내역은 개인키 폴더의 `issued.jsonl` 에 한 줄씩 쌓인다.
- **사용을 끊으려면 갱신 파일을 발급하지 않는다** — 만료일 + 유예일이 지나면 `EXPIRED` 가 된다. **즉시 끊으려면 해지한다** — 매니저에서 해지하고 해지 저장소(`revocation.json`)를 푸시하면 검사기 · 릴리즈 툴이 `REVOKED` 로 본다 (반영까지 최대 5분쯤, GitHub raw 캐시).
- 발급 PC 를 늘릴 때는 개인키를 복사하지 않고 그 PC 에서 `keygen` 을 따로 한 뒤 공개키만 목록에 더한다 ([계획서](plans/B00000_License_Checker_plan.md) L9).

## 3. 자주 나오는 경우

| 증상 | 원인 | 할 일 |
|------|------|-------|
| `NO LICENSE FILE` | 폴더에 `.jlic` 가 없다 | 로그의 `[found]` / `[missing]` 줄에서 실제로 찾은 폴더를 확인하고 그곳에 넣는다 |
| `WRONG_MACHINE` | 다른 PC 의 Machine ID 로 발급됐다 (PC 교체 · 윈도우 재설치 포함) | 이 PC 의 Machine ID 로 재발급 |
| `REVOKED` | 개발자가 해지 목록에 올렸다 | 개발자에게 문의 |
| `OFFLINE_STALE` | 해지 목록을 받지 못했고 온라인 확인 기록이 없거나 7일이 넘었다 | 인터넷에 연결하고 `Search` |
| `BAD_SIGNATURE` | 파일이 편집됐거나, 발급한 키가 코드의 공개키 목록에 없다 | 받은 원본을 다시 넣는다. 개발자는 `pubkey` 로 확인 |
| `TOOL_NOT_COVERED` | `Tool` 칸의 툴이 라이선스의 `tools` 에 없다 | 툴을 넣어 재발급, 또는 `Tool` 칸의 이름(툴 폴더 이름 그대로)을 확인 |
| bat 를 눌러도 창이 안 뜬다 | 마야(2022 이상)도 PySide6 가 깔린 `python` 도 없다 | 마야에서 셸프 버튼으로 연다 |
