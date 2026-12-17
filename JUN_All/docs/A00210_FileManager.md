# A00210_FileManager — 사용 안내

Maya 씬 파일(`.mb` / `.ma`)의 **버전·작업 기록 추적** 파이프라인 툴.
경로를 지정하면 그 폴더의 Maya 파일들이 **어떤 작업인지(작업자·기록)** 와 **썸네일** 로 보이고,
기록을 공유해 **어느 PC 에서나 동일하게 로그를 추적**한다. **원본 mb/ma 는 공유 대상이 아니다.**

기록을 공유하는 방식은 **Source Mode** 로 고른다(v01.23):
- **Remote (Git)** — 중앙 git 데이터 리포를 **Pull / Push** 로 동기화(기존 동작).
- **Local (Shared / NAS)** — NAS 같은 **공유 폴더를 git 없이 직접** 읽고 쓴다. 팀이 NAS 를 공유할 때
  매번 push/pull 하지 않고 **파일 서버가 동기화를 담당**하게 하는 방식.

> 이 툴은 Maya 안에서 도는 툴이 아니라 `A00080_KWI_creator_V02` 처럼 **Windows 에서 독립 실행되는
> PySide6 앱** 이다. Maya 설치/실행 없이 동작한다.

---

## 1. 핵심 개념

| 개념 | 설명 |
|------|------|
| **Project Root** | Maya 파일들이 모여 있는 작업 루트. 기록 키(key)를 이 기준 **상대경로**로 만든다. |
| **Source Mode** | 기록·썸네일을 어디서 읽고 쓸지: **Remote (Git)** = 중앙 git 데이터 리포(Pull/Push), **Local (Shared / NAS)** = 공유 폴더 직접 사용(git 미사용). 프로파일별로 저장(v01.23). |
| **Store Repo / Shared Folder** | 데이터 스토어 폴더 입력 **한 칸**(v01.26). Source Mode 에 따라 라벨/설명이 바뀐다 — Remote 면 **Store Repo**(중앙 git 데이터 리포의 로컬 clone, 예: `JUN_FileManager_data`), Local 이면 **Shared Folder**(git 없이 직접 쓰는 공유/NAS 폴더). 두 모드의 경로는 프로파일에 각각(`store_dir`/`local_dir`) 저장돼, 모드를 오가도 상대 경로가 지워지지 않는다. **v01.44~ 칸은 읽기 전용** — 붙여넣기 · 타이핑으로 바뀌지 않고 `Browse...` 로만 바꾼다(실수 방지, 선택 · 복사는 됨). |
| **Data Folder** (v01.45~) | 저장소 안 **`profiles/<이름>/`** — 이 프로파일의 records · thumbs · lineage · manifests 가 있는 폴더(**path_structures 는 v01.60 부터 저장소 루트 — 프로파일 무관, 4-C**). 편집 가능한 드롭다운(= `profiles/` 하위 폴더, 새 이름 = 새 폴더). 여러 프로파일이 같은 폴더를 써도 된다(예: 7개 프로파일이 `Dnable`). 예전에는 프로파일마다 **git 브랜치**로 나눴다 — 브랜치는 이제 `main` 하나 |
| **경로 표기** (v01.46~) | 화면의 경로는 전부 **슬래시(`/`)** 하나로 보인다 — `C:/Users/...`, NAS 는 `//172.30.1.93/...`. 프로파일 · 입력 칸 · Browse · 로그 · 툴팁 모두(`app/core/paths.py`). 역슬래시로 붙여 넣어도 입력을 마치면 바뀐다 |
| **key** | `Project Root` 기준 상대경로(예: `chars/charA_rig.mb`). PC 가 달라도(예: `P:/proj` vs `D:/work`) **같은 파일이 같은 기록**에 매핑된다. |
| **원본 제외** | 원본 mb/ma 는 데이터 스토어에 애초에 들어가지 않는다(git 모드는 `.gitignore` 로 `*.mb`/`*.ma` 이중 차단). |

> **데이터 스토어 폴더**(records/thumbs/lineage 의 부모)는 Source Mode 에 따라
> Store Repo(git) 또는 Shared Folder(local) 가 된다. 모든 탭이 활성 모드의 폴더를 자동으로 따른다 —
> **Path Structure 탭만 예외**(v01.60): 프로파일 · 모드와 무관하게 저장소 루트 `path_structures/` 를 쓴다(4-C).

스토어 레이아웃 (v01.45~, 브랜치 `main` 하나):
```
JUN_FileManager_data/                 # git repo (Private)
├── shared_profiles/<name>.json      # v01.68~ 공유 프로파일(설정) - 모든 PC 같은 값 (1-A)
├── path_structures/                  # v01.60~ Path Structure 라이브러리 - 모든 프로파일 공용 (4-C)
│   ├── _categories/<id>.json         # 카테고리 하나 = 파일 하나
│   └── <name>.json                   # 구조 (category = 카테고리 id)
└── profiles/
    ├── Dnable/                       # Data Folder = Dnable 인 프로파일들
    │   ├── records/<key>.json        # records/chars/charA_rig.mb.json
    │   ├── thumbs/<key>.png
    │   └── lineage/<name>.json
    ├── MUE/  SA/  src_rig/ ...
```
- **Push 는 자기 Data Folder 만** 커밋하고, 올리기 전에 받아서(`pull --rebase`) 이어 붙인다 — 프로파일 · PC 가 동시에 올려도 폴더가 달라 충돌하지 않는다.
- 클론이 옛 프로파일 브랜치(Dnable · SA · src_rig · MUE)에 있으면 Pull / Push 대신 **`Switch to main`** 이 보인다(미커밋 변경이 있으면 거부 — 옛 브랜치에서 먼저 Push).
- local 모드(Shared Folder)는 폴더 규칙 없이 Shared Folder 를 그대로 쓴다.
- 바꾼 이유와 옮긴 절차: [`plans/A00210_FileManager_data_folders_plan.md`](plans/A00210_FileManager_data_folders_plan.md).

PC 마다 다른 절대경로·작업자명은 git 으로 공유하지 않고 **로컬 prefs** 에 저장한다.
세팅은 **Profile(환경별 묶음)** 단위로 저장된다(v01.20): `%USERPROFILE%/.jun_filemanager/profiles/<name>.json`
+ `active.json`(마지막 활성 프로파일) — 모두 push 대상 아님. 구버전 단일 `prefs.json` 은 첫 실행 시
`Default` 프로파일로 1회 마이그레이션된다(원본은 `prefs.json.bak` 보존).

### 1-A. Local / Shared 프로파일 (v01.68)

`Profile` 은 두 종류다(`A00340_SelectionTool` 과 같은 방식). 같은 이름이 둘 다에 있어도 따로 다룬다.
콤보 순서는 **공유(`[Shared]`)가 맨 위**, 그 아래 로컬 — 각각 이름순(v01.69).

| 종류 | 파일 | 누가 보나 |
|------|------|-----------|
| **Local** | `~/.jun_filemanager/profiles/<name>.json` | 이 PC 만 |
| **Shared** (`[Shared]`) | `<데이터 저장소>/shared_profiles/<name>.json` + 이 PC 값 `~/.jun_filemanager/shared_local/<name>.json` | 모든 PC — **Push** 로 올리고 **Pull** 로 받는다 |

- **언제 Shared?** PC 마다 경로가 같은 프로파일 — 예: 정션으로 하위 경로를 맞춘 `C:/JUN` 을 Project Root 로 쓰는 프로파일.
  PC 마다 경로가 다르면 Local.
- **PC 마다 다른 값은 공유하지 않는다**: `Store Repo`(클론 위치 — 이 PC 에 값이 없으면 공유 저장소 자신), mayapy, Sync 탭의 PC 별 경로 · 화면 상태.
  나머지(Project Root · Scan Dir · Data Folder · Author · Source Mode · Remote · Export 설정 …)는 모든 PC 가 같다.
- **버튼**: `New`(이름 + Local / Shared) · `Rename` · `Delete`(공유는 "Push 뒤 다른 PC 에서도 사라진다" 경고) ·
  `Make Shared`(로컬 → 공유로 옮김) / `Make Local`(공유 → 로컬: **Move** 공유에서 빼기 / **Copy** 로컬 사본).
- **공유 저장소**(PC 별): 처음 공유할 때 지금 Store Repo 를 쓸지 묻는다. 설정이 없으면 로컬 프로파일들의 Store Repo 중
  `shared_profiles/` 가 있는 저장소를 자동으로 찾는다 — **새 PC 는 데이터 저장소를 Pull 만 하면 공유 프로파일이 보인다.**
  `File > Shared Profiles Repo...`(직접 고르기) · `File > Show Shared Profiles Folder`.
- 공유 프로파일을 고치면 `Push ●` 가 켜진다(Push 가 `shared_profiles/` 도 함께 올린다). 다른 PC 에서 바뀐 값은 Pull 하면 화면에 다시 읽힌다.
  창을 닫거나 프로파일을 바꿀 때는 **화면에서 바꾼 값이 있을 때만** 저장한다 — 받은 새 값을 창의 옛 값이 되덮지 않는다.

---

## 2. 실행

- **개발 실행**: `python JUN_All/tools/A00210_FileManager/launch.py`
- **exe 빌드**: 툴 폴더의 `build_exe.bat`(PyInstaller, `launch.spec`) → `dist/A00210_FileManager.exe`
- 필요 패키지: `PySide6`, `pyinstaller`. git sync 는 **시스템 git(PATH)** 을 사용한다(별도 패키지 없음).
- **작업표시줄 아이콘(v01.27)**: `icon/A00210_FileManager.ico`(16~256px 멀티 사이즈)를 앱/창 아이콘으로 쓴다.
  터미널에서 `python launch.py` 로 띄우면 프로세스가 `python.exe` 라 기본으로 python 아이콘이 뜨는데,
  `launch.py` 가 Windows **AppUserModelID**(`Dnable.JUN.A00210.FileManager`)를 지정해 **이 앱 아이콘**이
  작업표시줄에 뜨도록 한다. 아이콘 경로 해석은 dev·exe 양쪽 대응(`app/config/app_meta.py`).

### File > Add to Start Menu — 시작 메뉴 바로가기 (v01.39~)

**[A00240_PathTool](A00240_PathTool.md) · [A00220_BackupTool](A00220_BackupTool.md) 과 같은 기능.** `File > Add to Start Menu` 를
누르면 시작 메뉴에 이 툴의 바로가기(`JUN File Manager.lnk`, `%APPDATA%\Microsoft\Windows\Start Menu\Programs`)가 생기고
시작 화면 고정을 시도한다. 그 뒤로는 시작 메뉴 앱 목록 · 검색에서 **JUN File Manager** 로 바로 띄울 수 있다.
공용 모듈은 [`Framework/core/shell_integration`](Framework_shell_integration.md).

- 바로가기 대상은 **`pythonw.exe` + `launch.py`**(콘솔 창 없음). PyInstaller exe 로 돌리는 중이면 exe 자신.
  작업 폴더는 툴 폴더, 아이콘은 `icon/A00210_FileManager.ico`.
- 바로가기에 이 툴의 **AppUserModelID**(`Dnable.JUN.A00210.FileManager`)가 들어가므로 바로가기로 띄운 창도 터미널에서 띄운
  창과 같은 작업표시줄 버튼 · 같은 아이콘으로 묶인다.
- **툴 폴더를 옮겼으면 다시 누른다** — 같은 .lnk 를 덮어써 경로가 갱신된다.
- **Windows 10 · 11 공통.** 바로가기(앱 목록 · 검색)는 늘 만들어진다. "시작 화면에 고정" 은 Windows 가 그 셸 동사를
  보여 주는 환경에서만 자동으로 되고, 아니면 안내 창의 한 줄대로 앱 목록에서 우클릭 → **시작 화면에 고정** 하면 된다.
- 결과는 하단 로그 한 줄 + 안내 창. 실패하면 경고 창에 원인.

---

## 3. 화면 구성

```
┌ Profile ──────────────────────────────────────────────┐
│ Profile [ JUN [Shared] ▾] [New][Rename][Delete][Make Local]│
└────────────────────────────────────────────────────────┘
┌ Settings ─────────────────────────────────────────────┐
│ Source Mode  [ Remote (Git) ▾]                         │
│ Project Root [............] [Browse]                   │
│ Store Repo   [............] [Browse]   ← 라벨은 모드에  │
│  (Local 모드에선 'Shared Folder' 로 바뀜)   따라 전환   │
│ Scan Dir     [............] [Browse]                   │
│  [Recursive] [Show Recorded Only] [File Types ▾]  [Scan]│
│ Remote [..] Branch [..] Author [.....]  [Save Settings]│
└────────────────────────────────────────────────────────┘
 Name filter [................................]  [ Filter ]
┌ 파일 목록 ───────────┐ ┌ 상세 ───────────────────────┐
│ File / Author /      │ │ [ thumbnail 320x180 ]        │
│ Thumb / Record / 수정│ │ [Capture Region][Load Image] │
│ (우클릭 →            │ │ Author [...........]         │
│  Show in File        │ │ Log history (ro) [Edit][Expand]│
│  Explorer)           │ │ New note [...]               │
│ ...                  │ │ [Add Log Entry][Save Record] │
└──────────────────────┘ └──────────────────────────────┘
┌ Git Sync ────────────────────────────────────────────┐
│ [ Pull ● ] [ Push ● ]        Pull needed · Push needed │   ← local 모드에선 비활성
│ ⬇ New on GitHub: 1 commit (profiles/JUN 1) - Pull ... │   ← 알림 줄 (v01.67, 필요할 때만)
│                                  [Pull now] [Later]    │
└────────────────────────────────────────────────────────┘
( 하단 로그 출력 )
```

---

## 4. 사용 흐름

1. **설정**: `Source Mode` 를 고른 뒤 `Project Root`·`Author` 와 데이터 폴더 경로를 채우고 **Save Settings**.
   데이터 폴더 입력은 한 칸이며 모드에 따라 라벨이 바뀐다(v01.26).
   - **Remote (Git)**: 데이터 폴더 칸(**Store Repo**)에 로컬 clone 경로, `Remote`/`Branch`(필요 시 `Remote URL`)를 채운다.
   - **Local (Shared / NAS)**: 데이터 폴더 칸(**Shared Folder**)에 공유/NAS 폴더만 지정하면 된다(git 입력·Pull/Push 비활성).
     자세한 흐름은 **5-C** 참고.
   - 두 모드 경로는 각각 기억되므로 모드를 바꿔도 앞서 넣어둔 경로가 사라지지 않는다.
   - 처음이라면 **Pull**(또는 Push) 시 Store Repo 가 git repo 가 아니면 자동으로 `git init` + 스켈레톤(`records/`,
     `thumbs/`, `.gitignore`)을 만든다. 원격에서 받아오려면 Store Repo 를 비운 폴더로 두고 원격 URL 을 사용한다.
   - **Profile(v01.20)**: 상단 **Profile** 그룹의 콤보에서 환경(예: Home/Work)을 고르면 그 프로파일의 모든
     세팅(Source Mode·Project Root·Store Repo·Shared Folder·Scan Dir·Remote·Branch·Remote URL·Author·
     Recursive·Show Recorded Only)이 한 번에 로드된다. **New**(현재 세팅으로 새 프로파일)·**Rename**·**Delete**(최소 1개 유지). 프로파일을
     전환하면 현재 입력값이 **자동 저장**된 뒤 새 프로파일이 로드되고, Lineage/Path Structure 목록도 새
     Store Repo 기준으로 새로고침된다. 마지막 활성 프로파일은 다음 실행 때 복원된다.
2. **스캔**: `Scan Dir` 지정(보통 Project Root 하위) → **Scan**. **모든 확장자**의 파일 목록이 뜬다
   (`.mb`/`.ma` 뿐 아니라 `.fbx`/`.obj`/`.png` 등도 포함, v01.14).
   - `Thumb`/`Record` 열의 `O` 는 썸네일·기록 존재 표시. Project Root 밖 파일은 회색(`out of project root`)으로 비활성.
   - **Recursive**: 하위 폴더까지 재귀 스캔.
   - **Show Recorded Only**: 기록(Save Record)이 있는 파일만 남긴다 — 이 툴로 관리 중인 파일만 추리는 용도.
   - **File Types ▾**: 스캔에서 발견된 확장자 목록 중 **표시할 것만 체크**(All 포함). 메뉴는 여러 개를 연속
     토글해도 닫히지 않고, 버튼 라벨에 선택 요약(`File Types: mb, ma`)이 보인다.
   - **Name filter**: 파일 목록 위 입력란에 키워드를 넣고 **Filter**(또는 Enter) — **제목에 키워드가 포함된
     파일만** 표시(대소문자 무시), 비우면 전체.
   - 위 필터들은 **재스캔 없이 즉시 중첩 적용**된다(Recorded/Types 상태는 prefs 에 저장).
   - **우클릭 → Show in File Explorer**: 목록의 파일을 우클릭하면 그 파일을 **탐색기에서 선택 상태로** 연다.
   - 파일 선택 후 상세 패널의 **Log history** 가 길면 **Expand** 로 큰 창에서 볼 수 있다.
   - **Edit(v01.21)**: **Log history** 헤더의 **Edit** 버튼으로 *Edit Log History* 창을 열어 과거 기록의
     **작업자/메모를 수정**하거나 항목을 **삭제**한다(타임스탬프는 보존). OK 후 **Save Record** 로 저장.
     항목 단위 구조 편집이라 타임스탬프·항목 경계가 깨지지 않는다.
3. **기록 작성**: 파일을 선택 → 우측에서 **Author** 입력, **New note** 작성 후 **Add Log Entry**(타임스탬프 자동) →
   **Save Record**. `records/<key>.json` 이 생성/갱신된다.
4. **썸네일**: **Capture Region** → 화면이 **살짝 어두워지며(실제 화면은 비쳐 보임)** 드래그로 영역 선택
   (예: Maya 뷰포트, 뷰어 등 화면에 보이는 것). 드래그한 영역만 **또렷하게** 보여 캡쳐 범위를 확인할 수 있다
   (Win+Shift+S 와 유사, Windows 10/11 공통). 선택 즉시 `thumbs/<key>.png` 로 저장되고 미리보기가
   갱신된다. (`Esc` 취소)
   - 외부 이미지를 쓰려면 **Load Image...** 로 PNG/JPG 를 지정한다.
5. **공유(Push/Pull)**:
   - **Push**: `records`/`thumbs` 변경을 커밋 후 원격에 푸시. **원본 mb/ma 는 포함되지 않는다.**
   - **Pull**: 다른 PC 에서 같은 `Project Root` 를 지정하고 Pull 하면, 동일 상대경로 키로 기록·썸네일이 그대로 보인다.
   - **Pull / Push 알림 (v01.67)**: 툴이 백그라운드로 GitHub 와 비교해 알려 준다.
     - `Pull ●`(파랑) + `New on GitHub: ...` 알림 줄 = 다른 PC 가 올린 커밋이 있다 → `Pull now`.
     - `Push ●`(주황) + `Not on GitHub yet: ...` 알림 줄 = 이 데이터 폴더에 안 올린 기록(미커밋 파일 · 안 올라간 커밋)이 있다 → `Push now`.
       다른 데이터 폴더의 변경은 세지 않는다(Push 가 내 폴더만 올리므로). 둘 다면 Pull 을 먼저 띄운다.
     - `Later` = 수가 바뀔 때까지 알림 줄만 접는다(버튼의 ● 는 남는다). 버튼 툴팁에 받을 · 올릴 파일 목록.
     - 확인: 시작 · 20 초마다 로컬, 5 분마다 · 창을 다시 볼 때(1 분+) `git fetch`(30 초 제한, 자격증명 창 없이 — 실패하면 `Could not check GitHub`).

### 5-A. 배포받은 사용자: 원클릭 데이터 동기화 (v01.06)

툴(릴리즈본)을 git 으로 받은 사용자는 **데이터 리포를 따로 clone/설정하지 않아도** 동기화된다.
툴에 **중앙 데이터 리포의 URL·브랜치와 기본 clone 경로가 번들**돼 있기 때문이다
(`app/config/data_repo.py`). 

- **첫 Pull**: Store Repo 가 비어 있으면 번들된 **Remote URL** 을 기본 경로
  `~/.jun_filemanager/JUN_FileManager_data` 에 **자동 clone** 한 뒤 pull 한다. 사용자는 **Pull 한 번**이면 된다.
- **Settings** 의 `Store Repo`/`Remote`/`Branch`/`Remote URL` 은 번들 기본값으로 **미리 채워진다**(리포를
  포크/이전했다면 `Remote URL`/`Branch` 만 바꿔 Save). 데이터 리포 기본 브랜치는 **`main`**(v01.45~, 예전 `master`).
- **Branch** 입력은 **편집 가능한 드롭다운** — 펼치면 Store Repo 의 실제 git 브랜치(로컬 + 원격추적, 중복
  제거)를 보여줘 올바른 이름을 고를 수 있다(직접 타이핑도 가능). `main`/`master` 혼동 같은 브랜치명 불일치로
  생기는 `src refspec ... does not match any` push 오류를 줄인다.
- 이후 Push/Pull 은 기존과 동일하게 같은 중앙 리포로 동기화된다.

> **인증 주의**: 중앙 데이터 리포가 **private** 이면, clone 하려면 사용자에게 **그 GitHub 리포 접근 권한 +
> 캐시된 git 자격증명**(시스템 git)이 있어야 한다. 권한/네트워크 문제로 clone 이 실패하면 **로컬 init 으로
> 조용히 폴백하지 않고** 하단 로그에 오류를 표시한다(끊긴 빈 repo 가 생기지 않음).
> `Project Root`(각 PC 의 Maya 파일 위치)는 데이터 동기화와 무관 — 미설정이어도 lineage/records 는 정상
> pull 된다(로컬 파일/썸네일 링크 표시에만 영향).

> 여러 PC 가 같은 파일 기록을 동시에 수정하면 git 충돌이 날 수 있다. **Push 전에 Pull** 하는 습관을 권장한다.

### 5-C. Local (Shared / NAS) 모드 — git 없이 공유 폴더로 협업 (v01.23)

팀이 **NAS / 공유 드라이브**를 함께 쓸 때, 매번 git push/pull 하는 대신 **공유 폴더를 데이터 스토어로 직접**
쓰는 방식. 동기화는 **파일 서버(NAS)** 가 담당한다.

- **설정**: Settings 의 **Source Mode** 를 **Local (Shared / NAS)** 로 바꾸고, **Shared Folder** 에
  공유 경로(예: `\\NAS\team\JUN_FileManager_data` 또는 매핑 드라이브 `Z:\...JUN_FileManager_data`)를
  지정한다. git 입력(`Store Repo`/`Remote`/`Branch`/`Remote URL`)과 **Pull / Push** 버튼은 자동 비활성된다.
- **읽기/쓰기**: Scan·Save Record·썸네일·Lineage 모두 그 공유 폴더의 `records/`·`thumbs/`·
  `lineage/` 에 **바로** 읽고 쓴다(Path Structure 는 v01.60 부터 모드와 무관 — git 라이브러리, 4-C). 동료가 저장한 기록은 **Scan 으로 새로고침**해 본다
  (Pull 불필요).
- **자동 폴더 생성**: **빈 공유 폴더**라도 첫 저장 시 `records/`·`thumbs/`(및 필요한 하위 폴더)가 자동으로
  만들어진다 — 별도 초기화 불필요.
- **프로파일 분리 권장**: Source Mode·경로는 **프로파일별로 저장**되므로, 회사=Local(NAS)·집=Remote(Git)
  처럼 프로파일을 나눠 쓰면 한 번의 전환으로 환경이 바뀐다.

> **주의**: 여러 명이 **같은 파일 기록을 동시에** 저장하면 마지막 저장이 이긴다(git 같은 병합/충돌 처리
> 없음). 같은 에셋을 동시에 만지는 경우는 드물지만, 협업 규칙(담당 분리)을 권장한다. 원본 mb/ma 는 여기에도
> 저장하지 않는다(기록/썸네일/계보만).

---

## 4-B. Lineage 탭 — 파일 브랜치/병합 관계 (v01.04)

여러 리비전 폴더(예: `JP__Revision_00010`, `JP__Revision_00020_mgear`)에 흩어진 파일들 사이의
**브랜치/병합 관계(DAG)** 를 **직접 기록**하고 `git log --graph` 스타일의 **색상 레인 트리**로 본다.
예: `JP__LUN_rig_0140.mb` 에서 베리에이션 `JP__LUN_rig_0140_mgear_0010.mb` 를 만든 관계를 명시.
**파일 포맷은 무관** — `.mb`/`.ma` 뿐 아니라 `.fbx`/`.obj`/ZBrush/텍스처 등 어떤 파일도 노드가 된다.

```
│ *  JP__LUN_rig_0140_mgear_0030.mb (planned)
│ *  JP__LUN_rig_0140_mgear_0020.mb
* │  JP__LUN_rig_0140_mgear_0010.mb
│/
* JP__LUN_rig_0140.mb
* JP__LUN_rig_0130.mb
```

- **노드**: 마야 파일 1개(또는 **Planned** = 아직 안 만든 "제작 예정" placeholder). 캔버스에서 드래그로
  자유 이동(위치 저장). **색상은 토폴로지 레인에서 자동 계산** — 브랜치는 다른 색 컬럼, 병합은 레인 수렴.
- **관계 입력**: **Connect Mode** 를 켜고 노드(부모) → 노드(자식) 로 드래그해 선을 긋는다. 자기 연결·중복·
  **순환은 자동 거부**.
- **Reference 점선 엣지(v01.16)**: 한 마야 파일이 다른 파일을 **reference 로 불러오는 관계**를 계보와 별도로
  표현한다. **Connect Mode** 를 켠 상태에서 *Connect Mode* 버튼 옆 **엣지 종류 드롭다운**을 **`Reference
  (dashed)`** 로 바꾸고 **참조 대상(불러와지는 파일) → 참조하는 파일** 로 드래그하면 **회색 점선 화살표**(채운
  삼각 화살촉)가 생긴다. reference 는 계보(parents)와 **독립** — **레인/색/Auto Layout 에 영향을 주지 않고**
  자체 순환 검사를 가진다. 그래프 JSON 에 노드별 `references` 목록으로 저장(구버전 그래프도 그대로 로드).
  점선 엣지도 클릭 선택 후 Delete 로 지운다. (드롭다운 기본값 `Lineage (parent)` = 기존 실선 계보.)
- **노드/엣지 색 수동 지정(v01.16~17)**: 러버밴드로 **여러 노드·엣지를 선택**한 뒤 **`Set Color...`**(색
  선택창)로 **선택 대상 전부의 색을 한 번에** 바꾼다. **`Reset Color`** 는 기본색으로 되돌린다(노드=레인색,
  계보 엣지=자식 레인색, reference 엣지=회색). 노드 수동색은 노드별 `color`, **엣지 수동색은 그래프 JSON
  의 `edge_colors`**(`kind:src>dst` 키)로 저장된다. 끝점 노드를 지우면 관련 엣지 색도 정리된다. (v01.16 은
  노드 색만, **v01.17 부터 엣지 색도** 지정 가능.)
- **겹치는 화살표 분리(v01.17)**: 같은 두 노드 사이에 **계보 + reference 화살표가 동시에** 있으면 예전엔 같은
  앵커로 **포개져** 보였다. 이제 같은 노드쌍 엣지들을 **가로로 균등하게 벌려** 각 화살표·화살촉이 구분된다.
- **엣지 종류 즉시 변환(v01.18)**: 화살표(엣지)를 **선택한 상태에서** *Connect Mode* 옆 **엣지 종류 드롭다운**
  을 `Lineage (parent)` / `Reference (dashed)` 로 바꾸면 **선택된 화살표가 그 종류로 즉시 변환**된다(방향은
  유지, 모양도 실선 빈 V ↔ 점선 채운 삼각으로 바로 바뀜). 내부적으로 계보(`parents`)와 `references` 사이로
  관계를 옮기고, 지정해 둔 엣지 색도 함께 따라간다. 변환이 **순환을 만들면 거부**된다. (엣지를 선택하지 않은
  상태에서는 예전처럼 *새로 그릴* 엣지의 종류만 정한다.)
- **버전업 / 브랜치 지정(v01.03)**: 노드를 선택하면 **Node** 패널의 **Relation to parent** 에서 부모와의
  관계를 고른다 — `Auto`(토폴로지 기본: 생성 순서상 첫 자식이 메인 라인) / **Version-up (main line)**
  (부모와 **같은 색** = 버전업 라인 상속) / **Branch (variation)**(강제로 **새 레인 = 다른 색**). 같은
  부모에서 어느 자식을 버전업으로, 어느 자식을 브랜치로 볼지 추가 순서와 무관하게 직접 바꿀 수 있다.
  (루트 노드처럼 부모가 없으면 비활성.) 색은 항상 관계에서 파생되므로 의미와 색이 어긋나지 않는다.
- **캔버스 조작(v01.03)**: 마우스 **휠로 줌**(커서 기준, 0.15x~4.0x), **중간 버튼 드래그로 화면 이동(pan)**.
  좌클릭(선택·노드 드래그)·Connect Mode 와 충돌하지 않는다.
  - **팬 범위 무제한(v01.15)**: 예전엔 노드 영역 바깥 200px 에서 팬이 막혔다(스크롤바가 sceneRect 에 갇힘).
    이제 콘텐츠 둘레에 한 뷰포트 크기 이상의 여백을 두고, 가장자리로 끌수록 sceneRect 가 따라 넓어져
    노드 바깥으로도 자유롭게 이동할 수 있다(다음 렌더에서 콘텐츠 기준으로 다시 줄어 영구 부풀지 않음).
- **노드 우클릭 메뉴(v01.04, v01.19 갱신)**: 노드를 우클릭하면 **Reveal in File Explorer**. 파일이 **이
  PC 에 실제로 있으면** 예전처럼 탐색기로 폴더를 열고 **파일을 선택(하이라이트)** 한다(Windows
  `explorer /select,`, 팝업 없음). 파일이 **로컬에 없으면**(예: 다른 PC 에서 **A00211_RefLineage** 로 만든
  그래프) 그냥 실패하지 않고 그 노드 파일의 **경로를 팝업**으로 보여준다(마우스/키보드로 선택·복사 가능).
  메뉴는 노드에 **project-relative key 가 있으면 활성**(planned·루트 밖 노드만 비활성) — 이전처럼 "파일이
  로컬에 없다"는 이유로 회색 처리되지 않는다.
- **로그 기록 표시(v01.08)**: 노드를 선택하면 **Node** 패널 아래 **Log history (from record)** 에 그 노드
  파일의 작업 기록이 보인다 — **File Manager 탭의 Save Record 가 쓰는 `records/<key>.json` 을 그대로 읽어**
  같은 내용을 표시(읽기 전용). 노드 선택 시·Lineage 탭으로 돌아올 때마다 디스크에서 다시 읽어 **File Manager
  탭과 동기화**된다. record 가 매핑되는 노드에만 표시(planned·루트 밖 노드는 안내문).
- **노드·연결 삭제 / 다중 선택(v01.09)**: 노드뿐 아니라 **연결선(엣지)도 클릭으로 선택**해 지울 수 있다
  (얇은 곡선도 잘 잡히게 hit 영역을 넓혔고, 선택된 엣지는 흰색·굵게 강조). **Delete/Backspace** 로
  현재 선택(노드·연결 혼합)을 **확인 팝업 없이** 삭제 — 연결 삭제는 자식의 그 부모 링크만 제거하고,
  노드 삭제는 다른 노드의 고아 참조까지 정리한다. **빈 캔버스를 드래그하면 러버밴드 다중 선택**(사각형에
  **일부라도 걸친** 노드·연결 선택 — 전체를 감쌀 필요 없음, v01.10 부터 intersect). Connect Mode 중에는 선 긋기에 집중하도록 러버밴드를 끄고, 끄면 다시 켜진다.
  **Delete Node** 버튼도 선택된 **여러 노드를 한 번에**(팝업 없이) 삭제한다.
- **Auto Layout**: 레인(컬럼) × 토폴로지(행) 로 자동 정렬. 이후 드래그한 위치도 그대로 저장된다.
- **저장 단위**: 에셋별 **이름 붙인 그래프** — `<store_dir>/lineage/<name>.json`. 목록에서 New/Save/
  Delete. 기존 **Push/Pull 로 자동 git 동기화**(records/thumbs 와 함께).

**사용 흐름**:
1. (File Manager 탭에서) `Project Root`/`Store Repo` 설정.
2. Lineage 탭 → **New** → 이름 입력(예: `LUN_rig`).
3. 노드 추가 방법 3가지:
   - **Add Node from Scan...**: 폴더를 재귀 스캔(**모든 포맷**)해 목록에서 골라 추가. 다이얼로그 상단
     **Filter** 에 확장자(예: `mb ma fbx obj`)를 넣어 목록을 좁힐 수 있다(빈칸 = 전체). **Check/Uncheck
     Visible** 로 보이는 항목 일괄 토글. v01.31: Shift / Ctrl 로 여러 행을 골라 체크박스 한 번(또는 `Space`)으로 함께 켜고 끈다(Framework 공용 동작 [`MOD_checkList_qt`](Framework_MOD_checkList_qt.md)).
   - **Add File...**: 임의의 단일 파일을 포맷 무관하게 바로 노드로 추가.
   - **Add Planned Node**: 아직 없는 파일("제작 예정") placeholder 추가 후 **Node** 패널에서 이름 변경.
   - 스캔/파일 추가 시 파일이 Project Root 안이면 기존 record/썸네일에 자동 링크된다(밖이면 링크 없이 추가).
4. **Connect Mode** 로 부모 → 자식 선 긋기(0130→0140, 0140→0010, 0140→0020, 0020→0030…).
5. **Auto Layout** → 색상 레인 트리 확인. 노드 선택 시 우측 **Node** 패널에서 이름/Planned/**Relation to
   parent(버전업·브랜치)**/라벨/연결 키·썸네일 미리보기. 휠 줌·중간 버튼 팬으로 캔버스 탐색.
6. **Save** → **Push**(File Manager 탭) 로 다른 PC 와 공유.

> 노드의 **File name 변경은 표시 전용** — 연결된 기록(key)은 그대로다.

---

## 4-C. Path Structure 탭 — 폴더 구조 템플릿 (v01.01, 선택 기록 v01.07, 깊이·선택 재생성 v01.24, Rename·Recreate To v01.28, 파일 재생성 v01.29, Recreate To 독립 v01.32, Capture 경로 제약 없음 v01.33, 트리 루트 `.` v01.34, 해제한 폴더의 하위도 제외 v01.59, 라이브러리 독립 · 카테고리 v01.60, 체크 해제 = 저장 제외 · 정션 하위 건너뛰기 v01.70)

베이스 폴더의 **하위 폴더 구조**(v01.29~ **파일 목록도**)를 JSON 으로 저장
(`<Store Repo>/path_structures/<name>.json`, git 동기화)하고, 다른 PC 에서 **원하는 목적지 폴더**
(`Recreate To`) 안에 재생성한다.

### 라이브러리 — File Manager 프로파일과 독립 (v01.60)

**저장된 구조는 프로파일과 무관하게 전부 보인다.** v01.59 까지는 `<Store Repo>/profiles/<Data Folder>/path_structures/` 에
저장돼, 예를 들어 `Dnable_CH` 는 Data Folder 가 `Dnable` 인 프로파일(`Local_CH_D` 등)에서만 보였다.

- **저장 위치** = 데이터 저장소 **루트의 `path_structures/`**. 상단 Profile · Source Mode · Data Folder 를 바꿔도 목록 · 선택 ·
  Recreate To 가 그대로다.
- **Library 줄**(Saved Structures 맨 위): 라이브러리 위치 표시 + `Browse...`(데이터 저장소 클론 고르기) + **`Pull` / `Push`**.
  - **Push 는 `path_structures/` 만 커밋**한다 — File Manager 의 records 미커밋 변경은 섞이지 않는다(그건 File Manager 탭 Push).
  - **Pull 은 git 특성상 브랜치 전체를 받는다**(다른 PC 가 올린 records 도 같이 — File Manager Pull 과 같은 결과). 받은 뒤
    File Manager 파일 목록도 다시 읽는다. 거꾸로 File Manager 탭 Pull 뒤에도 이 목록을 다시 읽는다.
  - 받는 중 충돌(두 PC 가 같은 구조를 따로 고침)이면 rebase 를 **자동으로 되돌리고**(`rebase --abort`) 실패로 알린다 —
    로컬 파일은 그대로. 그때는 git 으로 직접 맞춘 뒤 다시 Push.
- 라이브러리 클론 경로와 `Recreate To` 는 **PC 단위 설정** `~/.jun_filemanager/structure_library.json`(push 안 됨).
  처음 실행할 때 활성 프로파일의 Store Repo · Recreate To 로 한 번 채워지고, 그 뒤로는 프로파일과 따로 간다.
- 옛 위치(`profiles/*/path_structures`)에 구조가 남아 있으면 로그에 경고가 한 번 뜬다 → 아래 **이전** 참고.

### 카테고리 (v01.60)

```
┌ Saved Structures ──────────────────────────────────────────────┐
│ Library  C:/.../JUN_FileManager_data/path_structures            │
│                                [Browse...] [Pull] [Push] Pull OK│
│ ▾ Dnable  (13)                                                  │  ← 카테고리 = 굵게 + 개수
│     Dnable_CH                                                   │
│ ▾ MUE  (5)                                                      │
│ ▸ Uncategorized  (1)                                            │  ← 카테고리 없는 구조가 있을 때만
│ [Refresh][New Category][Rename][Delete][Move To...] [Recreate]  │
```

- **New Category** — 이름(대소문자 무시 중복 불가, `Uncategorized` 예약). 빈 카테고리도 남는다.
- **Rename / Delete** — 고른 것이 카테고리면 카테고리, 구조면 구조에 동작. `Uncategorized` 는 바꾸거나 지울 수 없다.
- **카테고리 Delete** — 비었으면 확인만. 구조가 있으면 `Move to Uncategorized`(기본) / `Delete Structures Too` / `Cancel`.
- **Move To...** — Shift / Ctrl 로 고른 구조들을 다른 카테고리로.
- **Save 그룹 `Category`** — 저장할 카테고리. 기본 = 트리에서 지금 고른 카테고리(구조를 골랐으면 그 구조의 카테고리).
- 구조 이름은 **라이브러리 전체에서 유일**(다른 카테고리여도 같은 이름 불가).
- 파일: 카테고리 하나 = `path_structures/_categories/<id>.json`, 구조 JSON 의 `category` = 그 id.
  이름을 바꿔도 카테고리 파일 하나만 바뀌고, 두 PC 가 동시에 카테고리를 만들어도 git 충돌이 나지 않는다.
  카테고리가 지워진(모르는 id) 구조는 `Uncategorized` 에 보인다.

### 이전 — 한 번만 (v01.60)

옛 위치의 구조를 새 위치로 옮기는 스크립트(릴리즈에는 없음, 저장소에서 실행):

```
python JUN_All/tools/A00210_FileManager/dev/migrate_structure_library.py <Store Repo>            # 미리보기(dry-run)
python JUN_All/tools/A00210_FileManager/dev/migrate_structure_library.py <Store Repo> --apply    # 옮기고 로컬 커밋
```

- 옛 데이터 폴더 이름(Dnable · JUN · MUE · SA …) = 첫 카테고리. `git mv` 라 이력이 이어진다. 이름이 겹치면 `<이름>_<폴더>`.
- `path_structures` 만 스테이징 — records 등 다른 미커밋 변경은 건드리지 않는다. **푸시는 하지 않는다** → 탭의 `Push` 로 내보낸다(로컬 커밋 전부가 나간다).
- 다시 돌려도 안전(멱등) — 옛 버전 툴을 쓰는 PC 가 옛 위치에 새로 저장했으면 그것만 이어서 옮긴다.
- 다른 PC 는 새 버전 설치 후 Path Structure `Pull` 한 번이면 된다.

**Capture 는 어느 경로에서든 된다(v01.33~).** `Project Root`(File Manager 탭)가 비어 있어도, Base Folder 가
그 밖(위 · 옆 · 다른 드라이브)이어도 캡처한다. v01.32 까지는 루트가 비면 `Set Project Root first`,
루트 밖이면 `Base folder is outside the project root` 로 막았다.

- JSON 에는 캡처한 폴더의 절대경로 `base_path` 가 늘 기록된다(v01.33~).
- Base Folder 가 Project Root **안**이면 루트 기준 상대경로 `base_rel` 도 함께 기록된다 — 루트 위치가 다른
  PC 에서도 Preview 트리가 그 PC 의 실제 폴더를 찾는다. 루트 **밖**이면 `base_rel` 은 비고, Preview 는
  `base_path` 를 본다(다른 PC 에 그 경로가 없으면 기록된 폴더 · 파일만 보인다).
- 재생성은 `Recreate To` 칸만 쓰므로(v01.32~) 어디서 캡처했든 같다.

```
┌ Save Structure ───────────────────────────────────────┐
│ Base Folder [............................] [Browse...] │
│ Folders to record              [v] All     [ Scan ]   │
│ ┌──────────────────────────────────────────────────┐ │
│ │ [v] 00_asset                                       │ │  ← 최상위 폴더 + 체크박스
│ │ [ ] 01_shot                                        │ │     (체크된 것만 기록)
│ │ [v] 02_output                                      │ │
│ └──────────────────────────────────────────────────┘ │
│ Name [................]                                │
│ Capture Depth [1] [v] Include files                    │  ← Include files (v01.29, 기본 켬)
│     [ ] Skip junction contents         [Capture][Save] │  ← 같은 줄. Skip junction contents (v01.70, 기본 끔)
└────────────────────────────────────────────────────────┘
┌ Saved Structures ─────────────────────────────────────┐
│ (저장된 구조 목록)                                     │
│ [Refresh][Rename][Delete]              [ Recreate ]   │  ← Recreate=녹색, 우측 정렬
│ Recreate To [..................] [Browse...] [Paste]  │  ← 목적지 베이스 폴더 (v01.28), Paste (v01.61)
│ Preview       Depth[All] [ ] Create files [Expand]    │  ← Create files (v01.29, v01.61 부터 기본 끔)
│ ┌──────────────────────────────────────────────────┐ │
│ │ [v] 00_asset                                       │ │  ← 폴더·기록된 파일 = 체크박스
│ │   [v] char                                         │ │     (체크 해제 = Recreate 제외)
│ │   [v] test.ma                                      │ │  → test.ma__ 로 생성
│ │ [ ] 02_output                                      │ │
│ └──────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────┘
```

**선택 기록(v01.07)**: 베이스의 **모든** 경로가 아니라 **체크한 최상위 폴더만** 기록한다.

- **Folders to record**: Base 의 **최상위 하위 폴더 이름**이 체크박스와 함께 리스트업된다(파일 무시).
  Base 를 고르거나 바꾸면(또는 **Scan**) 목록이 채워지고, 재스캔해도 기존 체크 상태는 이름 기준으로 보존된다.
  v01.31: Shift / Ctrl 로 여러 폴더를 골라 체크박스 한 번(또는 `Space`)으로 함께 켜고 끈다.
- **All** 체크박스: 전체 폴더를 한 번에 선택/해제(= 전체 기록). 모든 항목이 체크돼 있을 때만 켜진 상태로 표시된다.
- **Capture Depth**(v01.24, 기존 *Recursive* 대체): base 기준 **몇 단계 깊이까지 캡처**할지 결정한다.
  **1 = 최상위 폴더만**, `2` = 그 아래 한 단계 더, **0 = All**(전체 트리). 기본값 1.
- **Include files**(v01.29, 기본 **켬**): 폴더뿐 아니라 **파일 이름도 기록**한다(JSON 의 `files`).
  **이름만 담고 내용은 담지 않는다** — 원본 mb/ma 를 공유하지 않는다는 이 툴의 원칙 그대로다.
  깊이·체크리스트 규칙은 폴더와 동일하니, `Capture Depth = 1` 이면 **base 바로 아래 파일만** 기록된다.
  단, **base 직속 파일은 최상위 폴더 체크리스트와 무관하게 항상 포함**된다(어느 최상위 폴더에도 속하지
  않는, base 폴더 자체의 내용물이라서).
- **Skip junction contents**(v01.70, 기본 **끔**): 켜고 Capture 하면 스캔 중 만난 **정션**(폴더 심볼릭 링크 포함)은
  **폴더 자신만 기록하고 그 아래 폴더 · 파일은 기록하지 않는다.** `C:/JUN` 처럼 하위가 다른 저장소 · 작업 폴더로 이어지는
  정션인 구조를 캡처할 때, 정션 너머의 내용이 통째로 딸려 오지 않게 한다.
  - 최상위 폴더(Folders to record)가 정션이어도 같다 — 그 이름만 기록된다. **Base Folder 자신이 정션인 것은 상관없다.**
  - 정션 자리는 구조에 **보통 폴더**로 남는다(Recreate 하면 빈 폴더가 생긴다). 필요 없으면 Preview 에서 체크를 풀고 Save.
  - 로그: `[Info] N junction(s) recorded as folders only - their contents were skipped: ...`
  - 값은 PC 단위 설정(`structure_library.json` 의 `skip_junctions`)에 기억된다.
- **Capture**: 체크된 폴더를 지정 깊이까지 모아 (미저장 상태로) Preview 트리에 보여준다. 폴더가 있는데
  하나도 체크 안 하면 경고. **Base Folder 는 어느 경로든 된다**(v01.33 — Project Root 와 무관). → **Name** · **Category** 고른 뒤 **Save** 로 JSON 저장(Saved Structures 의 **Push** 로 동기화, v01.60).
- **Save 는 Preview 에서 체크된 것만 저장한다**(v01.70). Capture 뒤 Preview 트리에서 필요 없는 경로의 체크를 풀고 Save 하면
  그 경로는 구조에 들어가지 않는다. Recreate 와 같은 규칙 — **폴더를 해제하면 그 아래 폴더 · 파일도 전부 저장되지 않는다**
  (아래가 체크돼 있어도, 트리에서 회색인 항목). 로그에 `[Info] N unchecked item(s) were not saved.`
  - v01.69 까지는 체크가 Recreate 에만 쓰여서, 해제해도 캡처한 전부가 저장됐다.
  - Preview 의 `Depth` · `Create files` 는 보기 옵션이라 저장 범위를 줄이지 않는다(범위 = `Capture Depth` · `Include files` + 체크).
    파일 하나만 빼려면 `Create files` 를 켜서 파일을 트리에 보이게 한 뒤 해제한다.
  - 이미 저장된 구조에서 체크를 푸는 것은 예전처럼 **Recreate 에서만** 제외다(저장된 JSON 은 안 바뀐다).

**Preview 트리뷰(v01.24)**: 선택한(또는 방금 Capture 한) 구조를 **트리 위젯**으로 보여준다
(A00240 PathTool 의 *Tree* 탭과 동일한 형태).

- **Depth**: Preview 에 보이는 **동시에 Recreate 가 생성하는** 폴더/파일 깊이 제한(0 = All).
- **Create files**(v01.29, 기본 **끔** - v01.61, 그 전엔 켬, 구 *Show files* 대체): 구조에 **기록된 파일**을 트리에 보여주고
  **Recreate 가 그 파일들을 생성**한다. Depth 와 같은 규칙 — **트리에 보이는 것이 만들어지는 것**이라,
  끄면 트리에서도 사라지고 생성도 안 된다(안 보이는데 만들어지는 항목은 없다).
  → 생성 규칙은 아래 **"파일 재생성"** 참고.
- **Expand**: 같은 트리를 **큰 창**으로 연다. 큰 창에서 바꾼 체크 상태는 탭에 그대로 반영된다.
- **트리 맨 위는 `.`** (v01.34~) — 베이스 폴더 이름이 아니다. 기록된 항목은 전부 베이스 기준 상대경로이고
  재생성은 `Recreate To` **바로 안**에 만들기 때문에, `.` = **Recreate To 폴더 자신**이다. 툴팁에 캡처한 원본 경로.
  ```
  A                (Base Folder)          .              <- Recreate To 폴더
  ├── B                                   ├── B
  │   ├── B_01          Capture ->        │   ├── B_01
  │   └── B_02                            │   └── B_02
  └── C                                   └── C
  ```
  v01.33 까지는 맨 위에 `A` 가 보여서 재생성 때 `A` 폴더가 새로 생긴다고 읽혔다(실제로는 안 생겼다).
- 각 **폴더·기록된 파일 항목의 체크박스**: 체크를 **해제하면 Recreate 에서 제외**된다(루트=base 는 항상 생성).
  방금 Capture 한 미저장 구조에서는 **Save 에서도 제외**된다(v01.70).
  **폴더를 해제하면 그 아래 폴더 · 파일도 전부 만들지 않는다**(v01.59) — 아래 항목이 체크돼 있어도.
  그런 항목은 트리에서 **회색**이 되고 툴팁 `Not created / not saved - a parent folder above it is unchecked.` 가 붙는다.
  하위의 체크 표시는 그대로 남아서, 상위를 다시 체크하면 원래대로 만들어진다.
  (v01.58 까지는 해제한 폴더 자신만 빠져서, 아래가 체크돼 있으면 그 상위 폴더까지 다시 생겼다.)
- **다중 선택 일괄 토글**: 트리에서 **Shift/Ctrl** 로 여러 행을 선택한 뒤 선택된 항목 중 하나의
  체크박스를 누르면 **선택된 항목 전체가 동시에 체크/해제**된다(폴더·파일 모두).

- **Recreate To**(v01.28, v01.32 독립): 재생성 **목적지 베이스 폴더**. 체크된 폴더가 **이 폴더 바로 안**에 생성된다.
  직접 입력하거나 **Browse** 로 고르거나 **Paste**(v01.61)로 클립보드의 경로를 붙여넣는다
  (첫 줄만 · 따옴표를 떼고 · 역슬래시는 슬래시로 · `file:///` 주소도 됨. 파일 경로면 그 폴더, 없는 폴더도 넣되 로그에 경고 - Recreate 때 만들지 묻는다). **File Manager 탭의 `Project Root` 와 무관하다**(v01.32) —
  구조를 선택하거나 목록이 새로고침돼도(프로파일 전환 포함) 이 칸은 **바뀌지도 지워지지도 않는다**.
  값은 다음 실행에 복원된다 — v01.60 부터 프로파일이 아니라 **PC 단위 설정**(`structure_library.json`)에 저장(v01.59 까지는 프로파일의 `recreate_to`).
  > v01.28~v01.31 은 구조를 선택할 때마다 칸을 `<Project Root>/<base_rel>` 로 **덮어써서**, 적어 둔 경로가
  > 모르는 새 바뀌고 구조가 Project Root 쪽에 생성됐다. v01.32 에서 자동 채움을 없앴다.
  목적지 폴더가 아직 없으면 만들지 확인을 묻는다.
- **Recreate**(v01.24, v01.28~ 우측 정렬·녹색): 저장된 구조를 선택해 **`Recreate To` 폴더 안**에,
  **Depth 이내 + 체크된 폴더만** 생성한다(이미 있으면 건너뜀). 실제로 폴더를 **생성**하는 버튼이라
  Refresh/Rename/Delete 와 색·위치로 구분된다.
- **Rename**(v01.28): 선택한 저장 구조의 이름을 바꾼다(JSON 파일명 + 내부 `name` 동기화). 이미 있는
  이름과 충돌하면 거부. 로컬 변경이므로 Saved Structures 의 **Push** 로 동기화한다(v01.60, 카테고리는 유지).

**사용 흐름**: Base 지정 → (Scan) → 기록할 폴더 체크(또는 **All**) → **Capture Depth** 지정 →
(**Include files** · **Skip junction contents** 확인) → **Capture** → (Preview 에서 저장하지 않을 경로 체크 해제) → **Name** · **Category** → **Save** → Saved Structures **Push**. 받는 PC 에서 같은 구조 선택 →
(**Recreate To** 확인/변경 · **Depth** 조절 · **Create files** 확인 · 필요 없는 항목 체크 해제) → **Recreate**.

> 구버전(이전 저장분)도 그대로 열린다: `recursive: true` → Depth **All**, `recursive: false` → Depth **최상위**.
> `files` 키가 없는 구버전 JSON 은 **파일 목록이 빈 것**으로 읽혀 **폴더만 재생성**된다(기존 동작 유지).

### 파일 재생성 (v01.29)

재생성되는 파일은 **0 바이트 빈 파일**이고, 이름 끝에 **`__` 표식**이 붙는다.

| 원본 | 재생성 결과 |
|------|-------------|
| `test.ma` | `test.ma__` |
| `char_rig_v03.mb` | `char_rig_v03.mb__` |
| `test.ma__` (이미 표식이 붙은 것) | `test.ma__` (덧붙이지 않음) |

- **왜 이름을 바꾸는가**: 구조를 재생성한 자리에 `test.ma` 가 그대로 생기면 **내용이 빈 껍데기를 진짜
  씬 파일로 오해**하기 쉽다. 확장자 **뒤에** 표식을 붙이면 원래 이름을 눈으로 그대로 읽으면서도
  탐색기·DCC 가 이 파일을 씬으로 열려 하지 않는다. "원본이냐 생성물이냐"가 이름만으로 구분된다.
- **표식은 중복되지 않는다**: 재생성된 트리를 다시 Capture → Recreate 해도 `____` 로 늘어나지 않는다.
- **기존 파일은 절대 건드리지 않는다**: 같은 이름의 파일이 이미 있으면 **덮어쓰거나 비우지 않고**
  "already existed" 로만 집계한다(배타적 생성 `open(..., "x")` — 검사와 생성 사이의 경쟁 상태에서도
  기존 내용이 날아가지 않는다).
- **파일의 부모 폴더는 필요하면 자동 생성**된다(Depth 로 잘렸어도). 단 체크 해제한 폴더 아래 파일은 만들지 않는다(v01.59).
- 결과는 로그와 완료 대화상자에 **폴더/파일 수를 따로** 표시한다
  (`N folder(s) created, M existed; P file(s) created, Q existed`).

> **주의**: 기록된 파일이 없는 구조(구버전, 또는 *Include files* 를 끄고 저장)에서 **Create files** 를
> 켜면, 트리는 대신 **base 폴더의 실제 파일**을 **회색·체크박스 없이** 보여준다. 참고용 표시일 뿐
> Recreate 대상이 아니라는 뜻이다.

---

## 4-D. Maya 탭 — Reference (v01.35)

**여러 마야 파일이 어떤 파일을 레퍼런스로 부르는지 보고, 고른 레퍼런스를 각 파일 안으로 임포트해 같은 파일에 저장**한다.
이 앱은 마야 밖에서 돌므로 **마야가 필요한 일은 `mayapy.exe` 를 백그라운드로 띄워** 한다(아래 "mayapy").

```
┌ Path Tree (공용 폴더 트리 + 파일 체크박스, File Types 기본 .ma .mb .fbx) ──────────┐
│ Path [..........] [Browse...]  Adaptive  Depth  Show files  File Types  [Build Tree] [Expand] │
│ ▸ 📁 Characters                                                                │
│     [v] File_01.mb   [v] File_03.ma   [ ] File_02.mb   (Shift 로 여러 행 고른 뒤 체크 하나로 전부) │
└────────────────────────────────────────────────────────────────────────────────┘
[Add Checked] [Browse...]  Checked in tree: 2
┌ Maya File ─────────────┐  ┌ Reference ──────────────────── Used by ─────────────┐
│ File_01.mb             │  │ [v] Ref_maya_01.mb              File_01.mb          │
│ File_03.ma             │  │   ▸   Ref_maya_02.mb (nested)                       │
│ [Del] [Clear]          │  │ [v] Ref_maya_02.mb              File_01.mb, File_03.ma │
│                        │  │ [ ] Ref_fbx_01.fbx              File_03.ma          │
└────────────────────────┘  │ [Check All] [Uncheck All]        Checked: 2 / 3     │
Scanned: File_01.mb, File_03.ma (2)
[x] Remove All Namespace  [x] Delete Display Layers  [x] Delete Anim Layers  [x] Backup     <- 레이어 둘은 v01.43
[Get Reference]                                   [Import Reference]
mayapy [C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe] [Browse...] [Detect]      <- v01.41 부터 Maya 탭 아래에 하나 (하위탭 공용)
```

### 흐름

1. **마야 파일 담기** — 위 트리에서 파일 행의 체크박스를 켜고 `Add Checked`(또는 `Browse...` 로 파일 다이얼로그).
   같은 이름이 다른 폴더에 있으면 `File_01.mb  (폴더명)` 으로 구분한다. `Del`(선택 행) · `Clear`(전부).
   트리는 [`A00240_PathTool` Tree 탭](A00240_PathTool.md#10-tree-탭--경로를-트리뷰로-보기) 과 같다(공용 위젯
   [`JUN_mod_fileTree_qt`](Framework_MOD_fileTree_qt.md)) — Shift / Ctrl 로 여러 행을 고른 뒤 체크 하나로 전부 체크/해제.
2. **`Get Reference`** — Maya File 에서 **선택한** 파일(선택이 없으면 전부)의 레퍼런스를 읽어 Reference 트리에 채운다.
   - 최상위 행 = 그 파일들이 **직접** 부르는 레퍼런스(경로로 중복 제거). `Used by` 열에 부르는 마야 파일들.
   - 행을 펼치면 **그 레퍼런스가 또 부르는 레퍼런스**(중첩, `(nested)` 회색). 기본은 전부 접힘. 중첩 행엔 체크박스가 없다 —
     부모를 임포트하면 중첩은 **자동으로 함께** 임포트된다.
   - 디스크에 없는 레퍼런스는 **빨강** + 체크 불가. 순환은 `[cycle]` 로 표시하고 더 내려가지 않는다.
   - `.ma` 는 파일 머리글만 **이 앱에서 바로** 읽는다. **`.mb` 가 하나라도 끼면(중첩 포함) mayapy 가 읽는다** — 마야 기동에
     몇 초가 걸리고 진행률 팝업이 `Starting mayapy...` 를 보인다.
3. **체크** — 임포트할 레퍼런스를 체크한다. `Check All` / `Uncheck All`. 다시 Get Reference 해도 같은 파일은 체크가 남는다.
4. **`Import Reference`** — 확인 팝업(파일 ← 레퍼런스 목록, Backup · Remove All Namespace · 레이어 옵션 상태) 뒤, mayapy 가 **스캔한 마야
   파일마다**: 백업 → 열기 → 그 파일이 부르는 **체크된** 레퍼런스를 임포트(언로드면 먼저 로드) → 올라온 중첩 레퍼런스도 임포트 →
   네임스페이스 병합 → 레이어 삭제(v01.43) → **원래 타입(.ma / .mb)으로 제자리 저장**. 진행률 팝업(파일 단위). Cancel 은 **지금 파일을 끝내고** 멈춘다
   (2분 안에 안 끝나면 프로세스를 끊는다). 체크한 레퍼런스를 안 부르는 파일은 건너뛴다. 실패한 파일은 **저장하지 않는다.**

| 옵션 (기본 ON) | 뜻 |
|---|---|
| `Remove All Namespace` | 임포트 뒤 **씬의 모든 네임스페이스**를 루트로 병합한다. 레퍼런스로 남는 것의 네임스페이스는 지울 수 없으니 건너뛰고 개수만 로그. 이름이 겹치면 마야가 끝 숫자를 올린다(`cube02` → `cube03`, 로그는 없다) |
| `Delete Display Layers` (v01.43) | 임포트 · 네임스페이스 정리 뒤 **씬의 디스플레이 레이어를 전부** 지운다(`defaultLayer` 는 마야 내부라 남는다). 오브젝트는 그대로, 레이어 소속만 풀린다. 임포트된 레퍼런스의 레이어도 지워지고, **레퍼런스로 남은 것의 레이어는 지울 수 없어** 남긴다(로그에 개수) |
| `Delete Anim Layers` (v01.43) | **애니메이션 레이어를 전부** 지운다 — MEL `delete BaseAnimation;` 과 같은 결과(A00110 v02.35 `Delete BaseAnimation` 과 같은 방식). **Base 레이어 커브만 남고 다른 레이어에만 있던 키는 사라진다.** 남은 레퍼런스의 레이어가 있으면 루트를 못 지우니 지울 수 있는 레이어만 하나씩 지운다 |
| `Backup` | 저장 전에 원본을 **그 파일 폴더의 `backup/`** 에 복사한다 — [`A00220_BackupTool`](A00220_BackupTool.md) 과 **같은 폴더**. A00220 은 `<이름>_BU.mb` / `_BU_NN`, 이 툴은 **`<이름>_REF_NN.mb`**(빈 다음 번호, 지우지 않음). `log.txt` 에 한 줄 |

### mayapy

- `mayapy` 칸이 비어 있으면 `Program Files\Autodesk\Maya*\bin\mayapy.exe` 중 **가장 새 버전**을 쓴다. `Detect` 가 같은 탐색을
  해서 칸에 넣고, `Browse...` 로 직접 고를 수 있다. 값은 **프로파일에 저장**된다(`mayapy_path`).
- mayapy 는 `app/maya/core/maya_worker.py` 를 실행한다. 워커는 표준 출력으로 `JUNMSG {json}` 줄(로그 · 진행률 · 결과 · 에러)을
  보내고, 결과는 임시 작업 폴더(`%TEMP%\jun_fm_maya_*`)의 `result.json` 에 쓴다. 마야 자체 출력은 같은 폴더의 `raw.log` 에만
  남는다 — 실패하면 로그에 그 경로가 찍힌다.
- mayapy 가 없으면(마야 미설치 PC) `.ma` 머리글 읽기만 되고, `.mb` 읽기 · 임포트는 안내만 하고 멈춘다.

### 우클릭 · 더블클릭

트리 · Maya File · Reference 전부 **`Reveal in File Explorer`**(폴더를 열고 파일 선택) · **`Copy file path`**, 더블클릭 = Reveal —
A00240 Tree 탭과 같다(공용 `Framework/qt/path_context.py`).

### 알아 둘 것

- **임포트는 파일을 덮어쓴다.** Backup 을 켜 두는 것이 기본이다. 실패한 파일은 저장하지 않지만, 성공한 파일은 되돌릴 방법이
  백업본뿐이다.
- 체크하지 않은 레퍼런스는 **손대지 않는다** — 로드 상태도 저장될 때 그대로다(원래 언로드였으면 언로드로).
- 레퍼런스 경로가 끊긴 파일은 체크할 수 없다. 경로를 고치는 기능은 없다(다음 하위탭 후보).
- 코드는 `app/maya/` 한 폴더(core/ui)에 있고 폴더 밖 의존은 Framework 와 prefs 뿐이다 — 나중에 **독립 툴로 뗄 수 있게** 한 배치다.
  계획 · 결정 · 실측은 [`plans/A00210_FileManager_maya_reference_plan.md`](plans/A00210_FileManager_maya_reference_plan.md).
  (같은 날 A00480_FileTool 에 먼저 만들었다가 옮겼다 — A00480 은 그대로다.)

---

## 4-E. Maya 탭 — Export (v01.41)

**마야 파일 여러 개 중 규칙에 맞는 세트(예 `Bake`)가 있는 파일을 솎아내고, 파일마다 재생 범위 · fps · 저장 버전을 보인 뒤,
세트 안 오브젝트와 그 하위의 translate · rotate · scale 을 베이크해 파일마다 FBX 하나로 내보낸다**(또는 베이크 없이 FBX 만).
아바타의 최상위 본을 `Bake` 세트에 넣어 두고 전 본을 베이크 → 언리얼 임포트가 목적이다. 마야 일은 전부 **mayapy 워커**가 하고
**원본 마야 파일은 저장하지 않는다**(베이크 · 레퍼런스 임포트는 메모리에서만). 계획 · 결정 · 실측은
[`plans/A00210_FileManager_maya_export_plan.md`](plans/A00210_FileManager_maya_export_plan.md).

```
┌ Path Tree (공용 폴더 트리 + 파일 체크박스) ─────────────────────────────────────────────┐
[Add Checked] [Browse...]  Checked in tree: 0
┌ Maya File ───────────┐ ┌ Rule ───────────────────────────────────────────────────────────┐
│ anim_01.mb           │ │ [Bake ▾] [New] [Edit] [Rename] [Delete] [Rules Folder...]        │
│ anim_02.mb           │ │ set "Bake" · exact · ignore namespace  -  avatar root bone set    │
│ anim_03.mb   [Clear] │ │ [Check Sets]                                                      │
┌ Files ──────────────────────────────────────────────────────────────────────────────────────┐
│ ☑ │ File       │ Set            │ Start │ End  │ FPS │ Ver  │ Output            │ Status   │
│ ☑ │ anim_01.mb │ Bake (1 -> 78) │ 0     │ 6000 │ 30  │ 2024 │ bake_anim_01.fbx  │ ready    │
│ ☐ │ anim_02.mb │ -              │ 2     │ 5000 │ 30  │ 2024 │ bake_anim_02.fbx  │ no set   │
│ ☑ │ anim_03.mb │ Bake (1 -> 78) │ 0     │ 7000 │ 30  │ 2023 │ bake_anim_03.fbx  │ ready    │
│ Range [Timeline (per file) ▾]  Custom Start [0] End [100]                                   │
┌ Naming ─ Find [    ] Replace [    ] [x] Case  /  Insert [Token ▾] after token [0] text [bake] ┐
│ Preview: anim_01.mb  ->  bake_anim_01.fbx                                                   │
Export Folder [D:/out                       ] [Browse...] [Open]
Bake [x] Translate [x] Rotate [x] Scale   [x] Joints Only   [ ] Euler Filter
[x] Import References & Remove Namespaces
Resources: CPU AMD Ryzen 7 7800X3D 8C/16T · RAM 31 GB · GPU NVIDIA GeForce RTX 5070
[        Bake & Export        ]  [        Export Only        ]
mayapy [C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe] [Browse...] [Detect]      <- Maya 탭 공용 (Reference 와 같은 칸)
```

### 흐름

1. **마야 파일 담기** — Reference 하위탭과 같은 트리 · `Add Checked` · `Browse...`. 담기면 Files 표에 행이 생기고 `Output`(FBX 이름)이
   바로 보인다. `Set · Start · End · FPS · Ver` 는 아직 `-`.
2. **규칙 고르기** — `Rule` 콤보. 규칙 = **어떤 이름의 objectSet 을 찾을지**. **규칙 하나 = json 파일 하나**(`Rules Folder`, 기본
   `~/.jun_filemanager/export_rules/`, 폴더를 복사하면 다른 PC 와 공유 · `Rules Folder...` 로 NAS 등 공유 폴더를 가리킬 수 있다 — 프로파일에
   저장). `New` / `Edit` : Name · Set name · Match(`Exact` / `Contains` / `Regex`) · `Ignore namespace` · Description. `Rename` 은 json 의
   이름과 파일 이름을 함께, `Delete` 는 확인 뒤 파일을 지운다. 비어 있으면 기본 규칙 `Bake` 가 만들어진다.
   세트는 **최상위든 다른 세트의 자식이든** 씬의 모든 objectSet 을 잎 이름으로 맞춘다(레퍼런스 안의 `CHN:Bake` 도 `Ignore namespace` 로).
   규칙을 바꾸면 `Set` 열이 비워진다 — 다시 Check Sets.
3. **`Check Sets`** — 파일마다 mayapy 가 열어(저장된 레퍼런스 로드 상태 그대로, 스크립트 노드는 실행하지 않음) 세트 유무(`Bake (멤버 -> 트랜스폼
   수)`) · 재생 범위 · fps · 저장한 마야 버전을 읽어 표를 채운다. **세트가 없는 파일은 체크가 꺼지고 `no set`** — 그대로 넘어간다. 열지 못한
   파일은 `failed (...)`. 2023 미만 버전은 노랑. 로그에 `anim_01.mb : Bake (1 -> 78) | 0 - 6000 @ 30 fps | Maya 2024` 한 줄씩.
4. **범위** — `Range` 콤보: `Timeline (per file)`(파일의 재생 범위 min/max, 기본) · `Animation range (per file)`(ast/aet) ·
   `Custom (all files)`(두 스핀 값을 전부에). 그 뒤 `Start` · `End` 셀을 손으로 고칠 수 있다.
5. **이름** — `Naming`: ① `Find` / `Replace`(평문, 전부, `Case`) → ② `Insert` — `Token` 모드는 `_` 로 나눈 토큰 사이에 새 토큰으로
   (`after token 0` = 맨 앞, `k` = k 번째 토큰 뒤, `-1` = 끝), `Char` 모드는 글자 자리(A00330 Insert 와 같은 규칙: 0 앞 · n 앞 n 글자 뒤 · −1 끝).
   기본 `Token · 0 · bake` → `anim_01` → **`bake_anim_01.fbx`**. 글자는 바꿀 수 있다. `Output` 열이 라이브 미리보기 — 두 파일의 결과가
   같으면 두 행이 빨강 + `name collision`, 금지 문자면 `invalid name`(둘 다 실행이 막힌다).
6. **`Export Folder`** — 비어 있으면 **원본 옆**. `Open` 으로 탐색기.
7. **옵션** — `Bake` 채널(Translate · Rotate · Scale, 기본 전부) · `Joints Only`(기본 ON: joint 아래의 메시 · 로케이터 · 그룹과 그 아래를
   베이크 · FBX 에서 뺀다. 컨스트레인트 노드는 늘 뺀다) · `Euler Filter`(베이크한 회전 커브에 `filterCurve`) ·
   `Import References & Remove Namespaces`(기본 ON — 아래 "알아 둘 것").
8. **`Bake & Export`** / **`Export Only`** — Check Sets 를 안 한 체크 파일이 있으면 먼저 하라고 막는다. **이미 있는 출력 FBX 가 있으면 경고
   팝업**(목록, `Overwrite` / `Cancel`). 확인 팝업(파일 · 범위 · 출력 이름 · 폴더 · 옵션) 뒤 mayapy 가 파일마다:
   열기 → (레퍼런스 임포트 · 네임스페이스 제거) → 세트 찾기 → 멤버 + 자손 수집 → 재생 범위 = Start/End → **`bakeResults` 한 호출**
   (translate/rotate/scale, `simulation`, 매 프레임) → **최상위 본이 그룹의 자식이면 마야 최상위로 뺀다**(월드 궤적 그대로, 아래) →
   FBX 선택 내보내기. `Export Only` 는 베이크만 건너뛴다(파일 안 키가 그대로 나간다 — 컨스트레인트로만 움직이는 본은 애니가 없다,
   `[WARN]`). 진행률 팝업은 파일 단위 + 파일 안 단계(open · import · bake · export). **베이크는 한 호출이라 그 안의 진행은 안 보이고 경과
   시간만 간다**(78 본 × 6000 프레임 ≈ 41 초, mayapy 2024 실측 — 실제 리그는 더 걸릴 수 있다). Cancel 은 **지금 파일을 끝내고** 멈춘다
   (30 분 안에 안 끝나면 프로세스를 끊는다). 끝나면 표 `Status` 에 `exported` / `skipped` / `failed (사유)`, 로그 요약, 보고서
   `<Export Folder>/_bake_export_report_<시각>.json`(파일 · 세트 · 범위 · 노드 수 · 단계별 초 · 상태).

### 알아 둘 것

- **원본 마야 파일은 저장하지 않는다.** 베이크 · 임포트 · 루트 이동은 mayapy 메모리 안에서 끝나고 다음 파일을 열면 사라진다.
- **`Import References & Remove Namespaces` 기본 ON 인 이유**(실측): ① 레퍼런스 노드를 그대로 내보내면 FBX 본 이름에 네임스페이스가
  남는다(`CHN:root` → 언리얼 스켈레톤 매칭 실패) ② 레퍼런스 노드에 6000 프레임을 베이크하면 레퍼런스 **편집**이 수만 개 생긴다.
  언로드 레퍼런스는 손대지 않는다(노드가 없다).
- **최상위 본을 월드로** (사용자 결정): 세트에서 모은 루트가 어떤 그룹의 자식이면 두 단계로 뺀다 — 월드 로케이터를 루트에 constraint 해
  함께 베이크 → 루트 `parent -w` → 로케이터에 constraint → 루트만 재베이크 → 임시 삭제. 그룹이 애니되어 있어도 루트의 **월드 궤적이
  그대로** FBX 에 담긴다(실측 1e-13, 단순 unparent 는 틀린다). `Export Only` 는 `parent -w` 만 하고, 그 부모가 애니 · 연결돼 있으면 `[WARN]`.
- `Joints Only` 는 joint 밑 **그룹 안의 joint 도 그룹과 함께 뺀다**(계층을 재배치하지 않는다, A00480 과 같은 규칙). 그런 리그면 끈다.
- FBX 의 타임스팬(언리얼 "Exported Time")은 Start/End 다. 키는 매 프레임(`preserveOutsideKeys` 끔).
- `Resources` 줄은 읽기 전용이다. 조인트 베이크는 CPU 단일 스레드 DG 평가라 GPU 는 쓰이지 않는다 — 자원 선택 · mayapy 병렬은 다음 버전.
- 검증: 순수 파이썬 50 · mayapy 워커 31(실제 워커 프로세스 · FBX 재임포트 · 월드 행렬 동치 · 취소) · 오프스크린 UI 32 항목.
  **실제 애니 파일 · 언리얼 임포트는 사용자 확인 예정.**

---

## 4-G. File Date 탭 — 수정한 날짜만 바꾸기 (v01.54, 최상위 탭 · `.uasset` v01.65)

**체크한 `.ma` · `.mb` · `.fbx` · `.uasset` 파일의 "수정한 날짜"만 바꾼다. 파일 내용 · 크기는 그대로다.** 기본은 **오늘**.
마야를 쓰지 않는다(mayapy 없이 바로 끝난다).

> v01.54 에 `Maya` 탭의 하위탭으로 생겼고, **v01.65 에 최상위 탭**이 됐다(`Maya` 와 `Sync` 사이). 언리얼 `.uasset` 도 다루게 되면서 Maya 아래에 둘 이유가 없어졌다.

```
Change only the modified date of the checked files - the contents stay as they are.
┌ Path Tree (공용 폴더 트리 + 파일 체크, File Types 기본 .ma .mb .fbx .uasset) ─────────────────┐
│ Path [..........] [Browse...]  Adaptive  Depth  Show files  File Types  [Build Tree] [Expand] │
│ ▸ 📁 Anim     [v] walk_01.ma   [ ] run_02.mb   [v] jump_03.fbx                               │
└──────────────────────────────────────────────────────────────────────────────────────┘
┌ Checked Files ─────────────────────────────────────────────────────────────────────┐
│ File          Folder              Modified now          Will be                     │
│ walk_01.ma    D:\...\Anim          2026-10-02 14:31:07   2026-11-20 14:31:07          │
│ jump_03.fbx   D:\...\Anim          2026-09-28 09:12:44   2026-11-20 09:12:44          │
│ 2 file(s)                                                       [Uncheck All]       │
└────────────────────────────────────────────────────────────────────────────────────┘
┌ New Modified Date ─────────────────────────────────────────────────────────────────┐
│ Date [2026-11-20 ▾] [Today]                                                        │
│ Time (•) Keep each file's time  ( ) Set time [14:00:00]                              │
│ [        Set Date (2 file(s))        ] [ Undo Last ]                                │
└────────────────────────────────────────────────────────────────────────────────────┘
```

### 흐름

1. 트리에 경로를 넣고 **Build Tree** → 바꿀 파일을 체크한다(Shift 로 여러 행을 고른 뒤 체크 하나로 전부).
2. **Checked Files** 표에 지금 수정한 날짜와 **바뀔 날짜(Will be)** 가 바로 보인다. 날짜 · 시각을 바꾸면 미리보기도 바로 바뀐다.
3. **Date** — 기본 오늘. 달력에서 고르거나 `Today` 로 오늘로 되돌린다.
4. **Time** — `Keep each file's time`(기본) = 날짜만 바꾸고 파일마다 원래 시:분:초 유지 · `Set time` = 모든 파일을 같은 시각으로.
5. **Set Date** → 확인 창 → 바꾼다. 로그에 `[OK]` · 실패는 `[FAIL]` · 대상 아닌 체크 파일은 `[SKIP]`.
6. **Undo Last** — 마지막 Set Date 가 바꾼 파일을 원래 수정 시각으로 되돌린다.

### 알아 둘 것

- 바꾸는 것은 **수정한 날짜(mtime)** 하나다. 접근 시각은 원래대로 두고, **만든 날짜(Windows creation time)는 건드리지 않는다.**
  파일을 열어 쓰지 않는다(`os.utime`) — 내용 해시 · 크기 그대로(시험으로 확인).
- 대상 확장자는 `.ma` · `.mb` · `.fbx` · `.uasset`(대소문자 무관). 트리에서 다른 확장자를 켜고 체크해도 표에서 빠지고 `[SKIP]` 로 알린다.
- 읽기 전용 파일도 바뀐다(Windows 의 읽기 전용은 내용 쓰기만 막는다).
- **Sync 탭 주의**: Sync 는 수정 시각이 바뀌면 그 파일을 다시 해시한다(판정은 해시라 결과는 그대로, 다음 스캔만 조금 느려진다).
- 표 우클릭 = Reveal in File Explorer / Copy file path, 더블클릭 = Reveal.
- 코어 `app/core/file_dates.py`(UI 비의존) · UI `app/ui/file_date_tab.py` · 시험 `tests/test_file_date.py`(41 항목).

### 언리얼 `.uasset` (v01.65)

`.uasset` 의 수정한 날짜도 FBX 와 **같은 방법**으로 바뀐다. 진단 결과:

| 확인한 것 | 결과 |
|-----------|------|
| 날짜만 옮긴 뒤 내용(SHA-256) · 크기 | **동일** |
| 만든 날짜(creation time) | 그대로 |
| 읽기 전용 파일(체크아웃 안 한 파일) | 바뀐다 |
| 다른 프로세스가 공유 없이 읽기로 잡고 있는 파일 | 바뀐다 (속성 쓰기 권한만 쓴다) |
| SVN — 날짜만 바꾼 파일의 `svn status` | **수정됨으로 잡히지 않는다** (임시 저장소 시험) |

- 바꾸는 시험은 전부 **사본 · 임시 파일**로 했다. 실제 프로젝트 폴더는 읽기만 했다(탭에서 13개가 표에 뜨는 것까지).
- **확인하지 않은 것**: 언리얼 에디터가 떠 있는 동안 바꿨을 때의 에디터 반응. 에디터를 닫고 쓰는 쪽이 안전하다.
- `.umap` 은 대상이 아니다(요청 범위 밖). 필요하면 `file_dates.EXTENSIONS` 에 한 줄이다.
- 언리얼 콘텐츠 브라우저는 디스크의 수정한 날짜를 보여 주지 않는다 — 바뀐 날짜는 탐색기 · SVN 클라이언트의 파일 목록에서 보인다.

---

## 4-F. Sync 탭 — PC 간 작업 파일 동기화 추적 (v01.47)

여러 PC 가 같은 경로(예: 정션 `C:\JUN\JUN_MUE`)로 작업할 때 **어느 PC 의 파일이 최신이고, 어느 PC 에 파일이 없거나 옛것인지** 를
파일마다 보여 준다. 파일 자체는 옮기지 않는다 — 각 PC 가 **가진 파일 목록(매니페스트)** 만 데이터 폴더로 주고받는다.
계획서: [`plans/A00210_FileManager_sync_tracker_plan.md`](plans/A00210_FileManager_sync_tracker_plan.md)

```
<데이터 폴더>/manifests/                 (Git 모드 = <Store Repo>/profiles/<Data Folder>/manifests)
    _sync_settings.json                  모든 PC 공유: 루트 · 루트별 제외 경로 · 무시 패턴
    <root id>/<PC 이름>.json             PC 마다 하나 - 자기 것만 쓴다(git 충돌 없음)
```

### 흐름

1. 작업한 PC: **Status > `Scan & Push`** — 루트 아래 파일을 훑어 바뀐 파일만 SHA-256, 이 PC 매니페스트를 저장하고 푸시.
2. 다른 PC: **`Pull & Compare`** — 다른 PC 매니페스트를 받아 비교. 예: 저 PC 가 `00010_cleanup_KANA_00080.mb` 를 만들었으면
   여기서 `Missing (get from <PC>)` 로 뜬다. 구글 드라이브 등으로 받아 같은 경로에 넣고 다시 `Scan & Push`.
3. 받은 쪽이 스캔해 올리면 보낸 쪽에서도 `OK` 가 된다.

| 상태 | 뜻 | 할 일 |
|------|----|-------|
| `Missing` | 다른 PC 에 있고 이 PC 에 없다 | 받아 온다 |
| `Outdated` | 이 PC 버전이 다른 PC 의 이력에 있다(저쪽이 그 뒤에 또 고침) | 받아 온다 |
| `Ahead` | 이 PC 것이 최신, 다른 PC 가 없거나 옛것 | 보낸다 |
| `Only here` | 이 PC 에만 있다 | 보낸다 |
| `Conflict` | 양쪽이 따로 고쳤다 | 사람이 고른다 |
| `OK` | 모든 PC 가 같다 | — |

- **판정은 해시 + 이력**(PC 마다 경로별 최근 해시 10개). 구글 드라이브 웹 다운로드는 수정 시각을 받은 시각으로 바꾸므로 시각은 표시용이다.
  처음 보는 파일인데 내용이 다르면 수정 시각으로 '아마' 를 정하고 상태 끝에 `?` 를 붙인다.
- 크기 · 수정 시각이 지난 스캔과 같은 파일은 다시 해시하지 않는다(재스캔은 거의 즉시). 해시 중 크기가 바뀐 파일(마야 저장 중)은 건너뛰고 다음 스캔에.
- **PC 이름(v01.50)**: 위쪽 `PC Names...` 에서 PC 마다 툴 안 이름을 붙인다(예: `P4T7MBN` → `Office`). 빈 칸 = 컴퓨터 이름.
  모든 화면(This PC · PCs 줄 · PC 열 · `get from …` 등)이 이 이름으로 보인다. `_sync_settings.json` 의 `pc_names` 라 **푸시하면 모든 PC 가 같은 이름**을 본다.
  매니페스트 파일은 컴퓨터 이름 그대로라 이름을 바꿔도 이력은 이어진다.
- 위쪽 `PCs:` 줄에 PC 마다 마지막 스캔 시각 — 24시간 넘으면 `stale`(그 PC 결과는 믿지 말 것). 스캔을 안 하면 매니페스트가 낡는다.

### Status

- `Compare`: **This PC**(이 PC 사본 기준) / **All PCs**(어느 PC 에서든 어긋난 파일 전부, 상태 칸에 `Missing: PCB` 처럼).
- `Show`: Missing · Outdated · Conflict · Ahead / Only here · OK · Excluded — **기본은 전부 체크**(v01.49). `Filter`: 경로 단어(공백 = 모두 포함).
- **`File Types`(v01.52)**: File Manager 탭과 같은 확장자 체크 메뉴(`.mb (120)` · `All`). 끈 확장자는 이 PC 프로파일에 기억, 새 확장자는 켜진 채.
  고르는 중엔 빈 폴더 줄은 숨기고, 폴더 줄 상태는 아래 모든 파일로 센다.
- PC 열은 매니페스트 수만큼(이 PC 먼저, 셀 = 수정 시각, 툴팁 = 크기 · 해시). **PC 가 5대 이상이면 요약 열** `This PC · Latest on · Missing on · Outdated on`.
- **빈 폴더(v01.51)**: 파일이 없는 폴더도 트리에 — 모든 PC 에 있으면 `Empty folder`, 이 PC 에 없으면 `Missing`, 다른 PC 에 없으면 `Only here`.
  매니페스트 `empty_dirs`(가장 안쪽 빈 폴더만)로 판정하므로 **업데이트 뒤 각 PC 에서 한 번 다시 스캔**해야 그 PC 의 빈 폴더가 비교에 들어간다.
- 트리: **처음엔 전부 접힘**(v01.49). 화살표로 펼치면 한 단계만, **Shift + 펼치기 / 접기 = 아래 전부**(공용 `JUN_mod_treeExpand_qt_v01`, v01.48 — 모든 트리 공통).
  펼쳐 둔 폴더는 필터 · Show 를 바꿔도 그대로, 필터 글자가 있으면 맞는 곳까지 펼친다.
- **순서(v01.53)**: 단계마다 추적 폴더 → 추적 파일 → 제외 폴더 → 제외 파일(흐린 색), 각 무리 안은 이름 순(대소문자 무시).
- `Status` 열은 경로 바로 옆. **폴더 줄 = 그 아래 모든 파일의 상태**(가장 급한 것부터 `Missing (1) · Ahead (2)`, 다 같으면 `OK`) — 위로 재귀라
  맨 위 폴더만 봐도 아래에 빠진 파일이 있는지 보인다. OK 행을 숨겨도 폴더 줄은 실제 상태로 센다.
- 색: Missing 연한 빨강 · Outdated 노랑 · Conflict 밝은 하늘색 · OK 초록 · Ahead / Only here 보라.
- Status 를 볼 때 창 세로가 길다(다른 탭의 약 2.2 배, 모니터 높이까지). `Copy Paths` · `Export List...`(txt) · `Reveal in Explorer`(이 PC 에 없으면 가장 가까운 폴더).
- 우클릭: `Exclude from Sync (All PCs)` · `Exclude on This PC Only` · (제외 항목) `Include Again`.

### Roots — 추적 루트 여러 개

- 루트 = 이름 + 공유 기본 경로. **PC 마다 경로가 다르면 `Set Path on This PC...`**(이 PC 프로파일에만 저장), 되돌리기는 `Use Shared Default`.
  경로가 없는 PC 는 그 루트를 스캔하지 않는다.
- 처음 열면 File Manager 의 **Project Root 를 첫 루트로 제안**한다(첫 스캔 · 편집 때 저장).
- 한 루트가 다른 루트 안이면 추가할 때 안쪽을 바깥 루트의 제외 경로로 넣을지 묻는다(이중 추적 방지). 같은 경로는 거부.
- 루트 **안의** 정션 · 심볼릭 링크 폴더도 **기본으로 따라 들어간다**(v01.55 — `C:\JUN` 처럼 하위가 정션인 구조). 끄려면 `Skip junctions inside this root`.
  같은 실제 폴더는 한 번만 센다 — 순환 정션 · 같은 대상을 가리키는 두 경로를 막고, **얕은 경로 · 이름 순**이 이긴다(PC 마다 같은 경로). 건너뛴 것은 스캔 로그에.
  정션 폴더는 Status · Excluded 트리에서 **연한 빨강**(A00240 Tree 와 같다), 툴팁에 가리키는 경로.
- `Rename` 은 이름만(폴더 id 는 그대로), `Remove` 는 추적만 멈춘다(파일 · 저장된 매니페스트는 그대로).
- **`Preview`** (v01.57, Status 의 Scan 앞): 스캔 전에 루트 아래 **폴더 · 파일이 있는지만** 빠르게 본다 — 상태 진단(해시 · 비교) 없이 A00240 Tree 와 같은 트리
  (폴더를 펼칠 때 읽기 · 정션 연한 빨강 · Filter · File Types · Reveal). 스캔보다 훨씬 빠르다(시험 200 MB: 0.01 초 vs 0.94 초).
- **`Scan depth`** (v01.56): 루트 아래 몇 단계 폴더까지 스캔할지 — `All`(기본) · 1 = 루트와 그 바로 아래 폴더의 파일 · 2 = 한 단계 더 ….
  루트마다 정하고 **모든 PC 가 공유**한다(비교가 맞게). 비교도 그 깊이로 거르므로 줄이면 Status 가 바로 좁혀진다. 늘렸으면 각 PC 에서 다시 Scan.
  Status 탭 버튼 줄에도 같은 칸이 있다(v01.58 — 같은 설정, 서로 맞춰진다).

### Excluded — 제외 경로 · 무시 패턴

- **왼쪽 트리(v01.49)**: 이 PC 의 루트 폴더 · 파일을 펼쳐 가며 체크 → `Exclude Checked (All PCs)` / `Exclude Checked (This PC)`.
  여러 행을 Shift / Ctrl 로 골라 체크 하나로 전부. 체크한 폴더 아래의 체크는 폴더 하나로 합친다. 이미 제외 · 무시된 항목은 회색 기울임.
  탐색기로 고르는 `Add Folder...` / `Add File...` 도 그대로 있다.
- 루트별. 폴더를 넣으면 **그 아래 전부**, 파일은 그 파일만. 경계는 `/` 까지 본다(`0010_test/` 가 `0010_test_02/` 를 빼지 않음).
- `All PCs (shared)` = `_sync_settings.json`(푸시해야 다른 PC 에 전해진다), `This PC only` = 이 PC 프로파일.
- **스캔과 비교 둘 다** 적용 — 다른 PC 가 아직 다시 스캔하지 않았어도 결과에서 빠진다. 제외를 풀면 다음 스캔부터 다시 추적.
- 무시 패턴(모든 루트, 공유): 기본 `**/backup/**` · `**/incrementalSave/**` · `**/.mayaSwatches/**` · `**/*.swatches` · `**/Thumbs.db` · `**/desktop.ini` · `**/~$*`.

### 알아 둘 것

- `Scan & Push` 의 푸시는 기존 Git Sync 와 같다 — 이 프로파일 데이터 폴더(`profiles/<folder>`)째 커밋한다(records 변경도 함께).
- 실측(이 PC, `C:/JUN/JUN_MUE`): 320 파일 · 13.9 GB 첫 스캔 10.9 s(디스크 캐시 상태 — 콜드 디스크는 더 걸림), 재스캔 0.03 s, 매니페스트 106 KB.
- 다음 단계(계획서 5장): 지운 파일 추적(`Deleted elsewhere`) · 툴 시작 시 자동 스캔 · PC 별명 · 마야 열 때 경고 · 드라이브 업로드 / 다운로드 보조.
- 검증: 코어 53 · 오프스크린 UI 52 항목. **GUI 실사용 확인 아직.**

---

## 5. 구조 (개발자용)

```
A00210_FileManager/
├── launch.py            # main(): QApplication → ThemeManager(green_dark, 파이프라인/유틸 카테고리) → MainWindow → exec
├── launch.spec          # PyInstaller
├── build_exe.bat
├── requirements.txt
├── CHANGELOG.md
├── tests/               # test_export_core (python) · test_export_worker (mayapy, 실제 워커) · test_export_ui (오프스크린)
└── app/
    ├── config/version.py    # VERSION, LAST_UPDATE
    ├── config/data_repo.py  # 번들 데이터 리포 기본값(URL/branch/기본 clone 경로) — 배포에 포함
    ├── core/                # 순수 로직 (Qt/Maya 비의존)
    │   ├── models.py        # FileRecord, LogEntry
    │   ├── store.py         # MetaStore: 키 산출, record JSON / 썸네일 read·write
    │   ├── scanner.py       # 디렉터리 .mb/.ma 수집 + 기록 조인
    │   ├── prefs.py         # PC 로컬 설정 저장/로드
    │   ├── git_sync.py      # GitSync: ensure/clone, pull, push (subprocess git)
    │   ├── path_structure.py# 폴더 구조 템플릿 캡처/재생성
    │   ├── structure_library.py # v01.60 라이브러리(<repo>/path_structures) + 카테고리
    │   ├── library_settings.py  # v01.60 PC 단위 설정 structure_library.json (repo_dir · recreate_to)
    │   ├── sync_settings.py # Sync: 공유 설정(루트 · 제외 경로 · 무시 패턴), is_excluded / is_ignored (v01.47)
    │   ├── sync_manifest.py # Sync: PC 매니페스트 스캔(해시 캐시 · 저장 중 건너뜀 · 정션) · 저장 / 읽기
    │   ├── sync_compare.py  # Sync: 매니페스트 비교 -> 파일마다 PC 별 상태 (순수 함수)
    │   ├── file_dates.py    # File Date: 수정한 날짜만 바꾸기 (os.utime, .ma/.mb/.fbx/.uasset) - v01.65 에 maya/core 에서 옮김
    │   └── lineage.py       # 브랜치/병합 DAG 모델 + 레인/색상 계산 (compute_lanes)
    ├── ui/
    │   ├── main_window.py   # MainWindow(QWidget) 조립 + 핸들러
    │   ├── file_table.py    # 파일 목록 위젯
    │   ├── region_capture.py# 화면 영역 캡쳐 오버레이
    │   ├── path_structure_tab.py # Path Structure 탭
    │   ├── lineage_tab.py   # Lineage 탭 (QGraphicsView 캔버스 + 노드/엣지 아이템)
    │   ├── file_date_tab.py # File Date 탭 (트리 체크 -> 표 미리보기 -> Set Date / Undo Last) - v01.65 최상위 탭
    │   └── sync_tab.py      # Sync 탭 (Status · Roots · Excluded, 스캔은 QThread) (v01.47)
    └── maya/                # Maya 탭 (v01.35, Export v01.41) - 이 폴더가 통째로 분리 단위 (밖은 Framework · prefs 만 본다)
        ├── core/            # Qt 없음. maya.cmds 를 쓰는 모듈은 mayapy 워커 안에서 돈다
        │   ├── ma_parser.py     # .ma 머리글의 file -r / -rdi 문장 파싱 (여러 줄)
        │   ├── ref_scanner.py   # 마야 파일들 -> 레퍼런스 트리 (.ma 파싱 / .mb 는 열어서, 중첩 재귀, 순환 가드, needs_maya)
        │   ├── ref_importer.py  # 파일마다 백업 -> 열기 -> 체크된 레퍼런스(+중첩) 임포트 -> 네임스페이스 -> 저장 · import_loaded_references (Export 가 씀)
        │   ├── backup.py        # backup/<이름>_REF_NN (A00220 과 같은 폴더)
        │   ├── set_rules.py     # (Export) 세트 규칙 json - 규칙 하나 = 파일 하나, exact/contains/regex, ignore namespace, 매칭 (순수 파이썬)
        │   ├── export_naming.py # (Export) 출력 이름 - Find/Replace -> Insert(Token/Char) -> .fbx, 미리보기 · 충돌 · 금지 문자 (순수 파이썬)
        │   ├── export_jobs.py   # (Export) UI 설정 -> probe / export job dict · 검사 (순수 파이썬)
        │   ├── set_match.py     # (Export) 씬에서 규칙에 맞는 세트 · 멤버 펼치기 · 자손 수집(Framework.core.maya_fbx) · 루트
        │   ├── scene_probe.py   # (Export) 파일 열어 버전 · fps · 재생 범위(sceneConfigurationScriptNode 파싱) · 세트
        │   ├── bake_export.py   # (Export) 열기 -> 레퍼런스 임포트 · ns 제거 -> bakeResults -> 루트 월드 이동 -> FBX (원본 저장 안 함)
        │   ├── hw_info.py       # (Export) Resources 한 줄 (PowerShell Get-CimInstance, 읽기 전용)
        │   ├── mayapy_runner.py # (v01.40 재노출) 본체는 Framework/core/mayapy_runner.py - mayapy 찾기 · job.json · 명령줄 · JUNMSG 프로토콜 파싱
        │   └── maya_worker.py   # mayapy 가 실행하는 워커 (scan / import / probe / export) - launch.spec datas 로 exe 에도 실린다 (Framework/core · jali 함께)
        └── ui/
            ├── maya_tab.py      # 하위탭 컨테이너 + MayapyBar 하나 (다음 하위탭은 여기에 addTab)
            ├── mayapy_bar.py    # mayapy 칸 (Browse / Detect, prefs mayapy_path) - 하위탭 공용 (v01.41)
            ├── maya_file_picker.py # 폴더 트리 + Add Checked / Browse + Maya File TSL - 하위탭 공용 (v01.41)
            ├── reference_tab.py # Reference 하위탭 (흐름 · 확인 팝업)
            ├── reference_tree.py# Reference 트리 (Reference | Used by, 체크, 중첩 접힘)
            ├── export_tab.py    # Export 하위탭 (규칙 · Check Sets · 표 · Range · Naming · 옵션 · Bake & Export / Export Only · Overwrite 팝업)
            ├── export_table.py  # Files 표 (☑ File Set Start End FPS Ver Output Status)
            ├── set_rule_dialog.py # 규칙 New / Edit 대화상자
            └── mayapy_process.py# (v01.40 재노출) 본체는 Framework/qt/MOD_mayapyProcess_qt_v01.py - QProcess 로 워커를 띄우고 진행률 팝업 · 로그에 잇는다 (Cancel = 플래그 파일)
```

- **core 는 Qt/Maya 를 import 하지 않는다** → 단위 테스트·exe 빌드 용이. 화면 캡쳐만 Qt(`QScreen.grabWindow`)에 의존.
- Qt 바인딩은 `Framework/qt/qt.py`(PySide6→2 폴백), 테마는 `Framework/themes/theme_manager.py`(`green_dark.qss`, 파이프라인/유틸 카테고리) 재사용.

---

## 6. 주의

- git 은 PATH 의 시스템 `git` 을 사용한다. 미설치/원격 미설정/인증 실패/충돌은 하단 로그에 메시지로 표시되며 앱이
  죽지 않는다. 인증은 캐시된 git 자격증명에 의존한다.
- Store Repo 는 **이 프로젝트 repo 와 별개**의 전용 데이터 리포를 쓴다(예: `JUN_FileManager_data`).
- 화면 캡쳐는 멀티 모니터/DPI 환경의 좌표를 고려한다. 캡쳐 시 앱 오버레이는 잠깐 숨겨져 자기 창은 찍히지 않는다.
  캡쳐 오버레이는 **투명 배경(`WA_TranslucentBackground`)** 으로 실제 화면을 비춰 보여준다 — 풀스크린 '상태'
  대신 가상 데스크탑 geometry 로 전체 모니터를 덮는다(Windows 10/11 공통, 풀스크린+반투명의 단일모니터
  스냅/합성 깨짐 회피). (v01.05)
- UI 텍스트·로그·git 커밋 메시지는 영어, 주석/문서는 한국어(프로젝트 관례).

---

## Shrink · Pin (v01.37, Pinned 색 v01.39) + 애니메이션 (Folder v01.38 · Log Replay v01.62)

탭 위 오른쪽에 체크형 버튼 둘 — 다른 Qt 툴([A00220_BackupTool](A00220_BackupTool.md) · [A00240_PathTool](A00240_PathTool.md) ·
[A00370_ToolLauncher](A00370_ToolLauncher.md))과 같은 자리 · 크기(72 x 28).

- **Pin** — 이 창을 다른 창들보다 **항상 위**에 둔다(라벨 `Pinned`). 다시 누르면 해제. standalone 앱이라 OS 의 다른 창들 위에 선다.
  켜진 동안 버튼이 **연한 빨강**(v01.39~) — 다른 세 툴과 같은 공용 [`Framework/qt/pin_style`](Framework_pin_style.md).
- **Shrink** — 메뉴 바 · 탭 · 로그를 감추고 창을 **272 x 155 px** 로 줄인다. 줄었을 때는 **`Pin` 이 `Shrunk` 아래**로 내려간다.
  다시 누르면 줄이기 전 크기(가로 · 세로 둘 다)로 돌아간다. 감추는 것은 화면뿐이라 프로파일 · 스캔 결과 · 로그는 그대로다.
  **줄인 크기는 기억한다**(v01.64~) — 줄어든 창 크기를 바꾸면 다음 Shrink 도 그 크기다(처음은 272 x 155, 다시 켜도 그대로).

```
┌──────────────────────── [ Shrunk ] ┐
│      ┌────────┐         [  Pin   ] │
│      │ ▦ ──   │  ← 기록 카드가      │
│      │ ────   │     폴더에서 오르내림 │
│   ┌──┴────────┴──┐                 │
│   │  폴더     (↻) │ ← 동기화 뱃지    │
│   └──────────────┘                 │
└────────────────────────────────────┘
```

**폴더 애니메이션 (v01.38~)** — 줄어든 동안 버튼 왼쪽 자리에서 이 툴 아이콘(`icon/A00210_FileManager.svg`)의
폴더 · 기록 카드 · 동기화 뱃지가 움직이기를 **무한 반복**한다. 한 바퀴 **3.0초**:

| 구간 | 시간 | 모습 |
|------|------|------|
| 올라온다 | 0.0 ~ 0.5초 | 폴더 앞판 뒤에 숨어 있던 기록 카드가 위로 올라온다(끝에서 느려짐) |
| 채워진다 | 0.5 ~ 1.4초 | 카드에 썸네일 · 제목 → 작업자 → 로그 두 줄이 0.3초 간격으로 들어온다 |
| 동기화 | 1.4 ~ 2.2초 | 폴더 오른쪽 아래 뱃지의 화살표 호 둘이 링을 따라 한 바퀴 돈다 |
| 내려간다 | 2.2 ~ 2.7초 | 카드가 폴더 안으로 돌아간다(점점 빨라짐) |
| 쉼 | 2.7 ~ 3.0초 | 닫힌 폴더만 — 그리고 처음부터 |

- Shrink 를 켤 때마다 **닫힌 폴더에서 처음부터** 재생되고, 끄면 멈춘다.
- 코드로 그린 30 x 32 칸 비트맵(`app/ui/folder_anim.py`). 카드 몸체는 **테마 글자색**, 폴더 · 로그 줄 · 뱃지는
  아이콘의 파랑 그대로 — A00220 공룡 · A00240 파일 트리 · A00370 로켓과 같은 방식이라 외부 에셋이 없고 exe 에도 그대로 실린다.
- 모습이 바뀔 때만 다시 그린다(쉬는 구간엔 그리지 않는다).
- v01.62 부터는 `View > Shrink Animation` 에서 **`Folder`** 를 골랐을 때 나온다.

**Log Replay 애니메이션 (v01.62~, 기본)** — "파일에 기록된 로그를 보고, **열기 전에** 파일을 이해한다". 로그 재생(Event Sourcing):
기록을 차례로 적용해 파일의 모습을 다시 만든다.

```
┌ log tape ┐   ┌ file card ┐     ┌─┐
│ ─ ● ▬▬▬  │   │ ▦▦▦░░░    │     │▫│  ← 완성된 카드 기둥 (위로 흐름)
│═● ▬▬▬▬═══╪══▶│ ▦▦░░░░    │     │▫│
│ ─ ● ▬▬   │   │ ▬▬▬  ●●●  │     └─┘
│ ▣ ▬▬▬▬   │   └───────────┘
└──────────┘   읽기 선(═)을 지나는 줄마다 빛이 날아가 타일을 채운다
```

- 왼쪽 **로그 테이프**가 끝없이 위로 흐른다 — 줄마다 날짜 막대 · 작업자 색 점 · 글줄, 파일이 바뀌는 곳엔 **머리 줄**(카드 색 파일 아이콘).
- 가운데 **읽기 선**을 지나는 줄마다 작업자 색 **빛 알갱이**가 카드로 날아가 썸네일 타일 묶음을 채운다(대각선 순서). 제목 줄 · 작업자 점도 하나씩 붙는다.
- 다 되살아나면 테두리가 금색으로, 빛이 훑고 **✓** — 오른쪽 기둥으로 작아져 들어가고 기둥은 계속 위로 흐른다.
  그 순간 다음 파일의 머리 줄이 읽혀 새 카드가 테이프 쪽에서 나온다. **바퀴가 없어 끝없이 이어진다**(카드 하나 3.2초).
- Shrink 를 켤 때마다 다른 파일들로 시작한다. 배경은 테마와 무관하게 **짙은 자두색**(v01.63 — [A00240](A00240_PathTool.md) Path Search 의 남색 · A00220 Marble 의 숲 녹색과 구분).
- 툴별 애니메이션이 어떤 알고리즘을 표현하는지: [`Shrink_Animations.md`](Shrink_Animations.md).

**애니메이션 고르기 (v01.62~)** — 메뉴 **`View > Shrink Animation`** 에서 `Log Replay`(기본) / `Folder`(기존).
고른 값은 이 PC 의 `~/.jun_filemanager/ui_state.json` 에 기억된다(프로파일 · Push 와 무관).

---

## 창 크기 (v01.36)

창은 **처음 열 때의 크기 그대로** 뜨되, 가장자리를 끌어 **자유롭게 줄이고 늘릴 수 있다.** 내용보다 작게 줄이면 스크롤바가 생긴다.

> **구현 메모** — `QTabWidget` 의 최소 크기는 **안 보이는 페이지까지 포함한** 모든 페이지 최소 크기의 최댓값이다
> (File Manager 탭이 세로를, Lineage 탭이 가로를 정했다). 그래서 창이 그 크기에 붙어 줄지 않았고, 화면만큼 크면 늘지도
> 않았다. 탭을 `QScrollArea` 에 담아 최소 크기를 작게 하고, `fit_to_content()`(첫 showEvent 다음 이벤트 루프)가 예전과
> 같은 자연 크기(탭 최소 크기 + 로그 + 여백)를 모니터 작업 영역까지로 잘라 연다. A00480 v01.07 과 같은 방법.

---

## 로그창 (v01.30)

로그창은 **공용 위젯 `JUN_mod_log_qt_v01`** 이다. 오른쪽 위에 작은 버튼 셋이 붙어 있다.

| 버튼 | 동작 |
|------|------|
| `Expand` | 로그를 **별도 창으로 옮겨** 크게 본다. 확장 중에 들어온 로그도 같은 곳에 쌓이고, 창을 닫으면 제자리로 돌아온다 |
| `Clear` | 로그를 비운다 |
| `Copy` | 로그 **전문**을 클립보드로 |

자세한 것은 [`Framework_MOD_log_qt.md`](Framework_MOD_log_qt.md).

---

## 메뉴 바 (v01.32)

창 위에 **공용 메뉴 바 `JUN_mod_menuBar_qt_v01`** 이 붙는다. `Help` 메뉴에는 모든 툴이 공통으로 가진 항목
(`Copy Tool Name` — 툴 폴더 이름을 클립보드로 등)이 저절로 들어간다. 공통 항목 목록은
`Framework/core/tool_menu.py` 의 `COMMON_MENUS` 에 있다. 자세한 것은
[`Framework_MOD_menuBar_qt.md`](Framework_MOD_menuBar_qt.md).

## 창 높이 자동 맞춤 (v01.42~)

탭(중첩 포함)을 바꾸면 창 높이가 **지금 보이는 페이지**에 맞게 늘거나 줄어 스크롤 없이 다 보인다. 페이지가 모니터 작업 영역보다
길면 화면 높이에서 멈추고(스크롤 영역이 있는 페이지는 그 페이지만 스크롤), 창 아래가 화면 밖이면 위로 올린다. 폭은 건드리지 않는다(처음 여는 크기는 예전 `fit_to_content` 그대로, 그 뒤 높이만 따라간다).
공용 [`JUN_mod_tabFit_qt_v01`](Framework_MOD_tabFit_qt.md) — A00275 v01.38 과 같은 방식. **마야 GUI 확인 아직.**

**v01.43 — 실제로 동작하게 고침 + 탭 축소.** A00210 은 PySide6 로 도는데, v01.42 의 tabFit 은 PySide6 enum 을 `int()` 로 바꾸다 매번
`fit skipped` 로 끝나 **한 번도 높이를 맞추지 않았다**(창이 처음 크기에 머물러 긴 탭이 스크롤됐다). Framework 에서 고쳤고, 리스트 · 트리의
기본 sizeHint(192px)를 짧게(트리 110 · Maya File 90 · Reference 100 · Export 표 120 · Log history 100) 바꿔 탭을 짧게 연다 — 창을 키우면 늘어난다.
실화면(작업 영역 2560x1552) 실측 창 높이: File Manager 1348 · Path Structure 1160 · Lineage 1157 · Maya > Reference 987 · Export 1363, **전부 스크롤바 없음.**
모니터가 이보다 낮으면 화면 높이에서 멈추고 그 탭만 스크롤된다.
