# Python Script by Ji Hun Park
# last Update date : 2026-07-03
# A00220_BackupTool - version info

# 01.22  상태 애니메이션 "Marble" - 옵저버 패턴 + 디바운스를 ReactiveX 마블 다이어그램으로(파일 레인 · 저장 구슬 · debounce 시계 링 · 백업 별).
#        View > Status Animation 에서 Marble(기본) / Dino, prefs.json 의 status_anim. 평소 자리 · Shrink 자리 모두.

# 01.23  줄인 창 크기 기억 - Shrink 한 뒤 사용자가 바꾼 창 크기를 기억해 다음 Shrink 도 그 크기(전엔 늘 272 x 155 로 돌아감, 사용자 요청).
#        prefs.json 의 shrunk_size 에 남아 다시 켜도 그대로. 펼 때는 예전처럼 줄이기 전 크기.

# 01.24  줄인 창을 가로로 늘리면 애니메이션이 끝까지 따라 커진다(전엔 220px 에서 멈춤 - 헤더 행 빈 공간이 남는 폭을 가져감).
#        Marble: 저장 순간 화면 전체가 살짝 밝게 반짝(0.45초, 옅은 민트빛 흰색).

VERSION = "01.24"
LAST_UPDATE = "2026-12-02"
