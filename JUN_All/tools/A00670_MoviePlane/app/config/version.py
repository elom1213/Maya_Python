# -*- coding: utf-8 -*-
# A00670_MoviePlane - version info
#
# 01.00  첫 버전 (계획서 docs/plans/A00670_MoviePlane_plan.md).
#        mp4 를 고르면(드래그 또는 Browse) Create 한 번으로 현재 카메라에 이미지 플레인이 붙고,
#        마야 프레임마다 영상의 그 시각 한 장이 보인다.
#        - ffmpeg 로 jpg 시퀀스 캐시 : 영상 폴더 아래 movie_cache/ (같은 영상 · 같은 옵션이면 재사용)
#        - Timing : Retime to scene fps(기본) / Set scene fps to video / Every video frame (1:1)
#        - 시간 연결은 frame expression (자동 unitConversion 은 만들 때 fps 로 굳어 fps 를 바꾸면 틀린 장)
#        - 시작 프레임 = 숫자 하나 (재추출 없음), 소리(wav) · 재생 범위 함께, Manage 탭에서 수정 · 삭제 · Relink · Rebuild

VERSION = "01.00"
LAST_UPDATE = "2026-12-03"
