# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-30
# Framework - 뷰포트 refresh 억제(suspend) 공용 헬퍼.
#
# 2026-11-30 : diagnose_viewport / fix_viewport / format_viewport_report 추가 (A00110_V02 v02.65).
#   "그래프 에디터 커브를 끌어도 뷰포트가 안 따라오고, 프레임을 옮겨야 보인다" 가 suspend 말고도
#   생긴다(EM parallel 평가 그래프 낡음 · 레이어 blend 사슬 · 캐시 · DG 컨텍스트 누수 · Pause 추정).
#   진단 → 단계적 복구(전부 무해, undo 큐 밖) → 재진단. 기존 force_refresh() 는 그대로 둔다(다른 툴 동작 불변).
#   계획서 docs/plans/A00110_animTool_V02_viewport_live_update_plan.md
# 2026-12-01 : R0 - 새어 나간 undo chunk 닫기 · 꺼진 undo 기록 켜기 (A00110_V02 v02.67). 사용자 GUI 확인:
#   v02.65 버튼도, Evaluation mode DG <-> Parallel 전환도 안 풀렸다 → EM 그래프 낡음(C1) 아님.
#   EM 과 무관하게 "매 편집 뒤 재그리기" 를 끊는 세션 전역 상태로 열린 undo chunk 를 의심(C6).
#
# cmds.refresh(suspend=True) 는 "씬 전역(session-wide)" 토글이다. 켜진 채로 남으면
# 커브/어트리뷰트를 편집해도 화면이 갱신되지 않고, 프레임을 옮겨야(currentTime 변경이
# 강제 재평가) 결과가 보인다. 따라서 suspend=True 를 쓴 코드는 어떤 예외/조기 종료에도
# 반드시 suspend=False 로 되돌려야 한다.
#
# 과거 버그: 베이크 finally 에서 cmds.delete(임시 컨스트레인트) 가 suspend 복원보다
# "먼저" 실행돼, delete 가 예외를 던지면 suspend=False 가 건너뛰어지고 세션 전체가
# 프리즈됐다. 이 모듈의 컨텍스트 매니저는 복원을 "항상 가장 먼저" 보장한다.

import contextlib

import maya.cmds as cmds
import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma


@contextlib.contextmanager
def suspend_refresh():
    """블록 동안 뷰포트 refresh 를 억제하고, 종료 시 "항상 먼저" 복원한다.

    사용 예:
        with suspend_refresh():
            ... 대량 키 작업 / 베이크 ...
        # 여기서 호출부의 delete/currentTime 등 다른 정리를 해도
        # suspend=False 는 이미 끝나 있으므로 그 정리가 실패해도 프리즈되지 않는다.

    주의: cmds.refresh(suspend=...) 는 카운팅이 아니라 단일 불리언 토글이다. 중첩하면
    안쪽 종료에서 바깥쪽이 끝나기 전에 refresh 가 켜질 수 있으나(성능만 손해), 누수는
    없다. 누수의 유일한 원인은 suspend=False 미실행이므로 이 매니저로 그것을 막는다.
    """
    cmds.refresh(suspend=True)
    try:
        yield
    finally:
        # 어떤 예외에도 무조건, 그리고 호출부의 다른 정리보다 먼저 실행된다.
        cmds.refresh(suspend=False)


def force_refresh():
    """복구용: 어딘가에서 막혀버린 전역 suspend 를 풀고 한 번 강제로 그린다.

    뷰포트가 멈춰(커브 편집이 프레임 이동 전까지 안 보임) 있을 때 호출하면 즉시 풀린다.
    suspend 가 이미 꺼져 있어도 무해하다(False 를 다시 줄 뿐).
    """
    cmds.refresh(suspend=False)
    cmds.refresh()


# ======================================================================
# 뷰포트 실시간 반영 진단 · 복구 (2026-11-30)
# ======================================================================

#: 키 채널과 컨트롤러 사이에 끼어 평가가 낡을 수 있는 노드 (레이어 blend · pairBlend)
_BLEND_PREFIX = "animBlendNode"
_EXTRA_BLEND_TYPES = ("pairBlend",)

#: A00630 MotionPathEditor 플러그인 노드 타입 (플러그인 이름 대신 노드 타입 등록 여부로 판단)
_A00630_NODE_TYPE = "junMotionPath"

#: 상류를 더듬는 최대 깊이 (레이어 수 + 여유)
_MAX_DEPTH = 64


def _safe(func, default=None):
    try:
        return func()
    except Exception:                                      # noqa: BLE001
        return default


def _is_blend(node_type):
    return node_type.startswith(_BLEND_PREFIX) or node_type in _EXTRA_BLEND_TYPES


def collect_upstream(nodes):
    """nodes 의 키 채널 상류에서 animCurve · blend 노드를 모은다. 반환: (curves, blends) 정렬 리스트.

    blend 노드를 만나면 그 상류를 계속 따라간다(레이어마다 blend 하나씩 사슬). animCurve 에서 멈춘다.
    컨스트레인트 · 다른 리그 노드 너머로는 가지 않는다(커브 → 컨트롤러 경로만 다시 계산 표시하면 된다).
    """
    curves, blends = set(), set()
    frontier = [n for n in (nodes or []) if cmds.objExists(n)]
    seen = set(frontier)
    depth = 0
    while frontier and depth < _MAX_DEPTH:
        depth += 1
        nxt = []
        for node in frontier:
            srcs = cmds.listConnections(node, source=True, destination=False,
                                        skipConversionNodes=True) or []
            for src in set(srcs):
                if src in seen:
                    continue
                seen.add(src)
                ntype = _safe(lambda s=src: cmds.nodeType(s), "") or ""
                if ntype.startswith("animCurve"):
                    curves.add(src)
                elif _is_blend(ntype):
                    blends.add(src)
                    nxt.append(src)
        frontier = nxt
    return sorted(curves), sorted(blends)


def diagnose_viewport(nodes=None):
    """뷰포트 실시간 반영에 관계된 전역 상태를 읽는다(변경 없음). 반환: dict.

    nodes 가 None 이면 현재 선택. 질의가 실패하거나 None 을 주면(mayapy standalone 의
    refresh -q -suspend · ogs -q -pause) 값은 None = "모름" 으로 둔다.
    """
    if nodes is None:
        nodes = cmds.ls(selection=True, long=True) or []
    em_mode = _safe(lambda: cmds.evaluationManager(q=True, mode=True))
    if isinstance(em_mode, (list, tuple)):
        em_mode = em_mode[0] if em_mode else None
    node_types = set(_safe(lambda: cmds.ls(nodeTypes=True), []) or [])
    a00630_loaded = _A00630_NODE_TYPE in node_types
    a00630_nodes = len(_safe(lambda: cmds.ls(type=_A00630_NODE_TYPE), []) or []) if a00630_loaded else 0
    curves, blends = collect_upstream(nodes)
    return {
        # 2026-12-01: undo 기록 상태 · 열린 undo chunk(이름 있는 것만 질의로 보인다, 없으면 "")
        "undo_on": _safe(lambda: bool(cmds.undoInfo(q=True, state=True))),
        "open_chunk": _safe(lambda: cmds.undoInfo(q=True, chunkName=True) or ""),
        "em_mode": em_mode,
        "cache": _safe(lambda: bool(cmds.evaluator(name="cache", q=True, enable=True))),
        "suspended": _safe(lambda: cmds.refresh(q=True, suspend=True)),
        "paused": _safe(lambda: cmds.ogs(q=True, pause=True)),
        "context_normal": _safe(lambda: bool(om.MDGContext.current().isNormal())),
        "nodes": list(nodes),
        "curves": curves,
        "blends": blends,
        "a00630_loaded": a00630_loaded,
        "a00630_nodes": a00630_nodes,
    }


@contextlib.contextmanager
def _no_undo():
    """undo 기록만 잠시 끈다(큐는 비우지 않는다). 복구가 사용자의 마지막 편집 Ctrl+Z 를 덮지 않게."""
    on = cmds.undoInfo(q=True, state=True)
    if on:
        cmds.undoInfo(stateWithoutFlush=False)
    try:
        yield
    finally:
        if on:
            cmds.undoInfo(stateWithoutFlush=True)


def _reevaluate_current_frame():
    """같은 프레임을 다시 평가: 한 프레임 옆에 갔다가 돌아온다(MAnimControl = undo 큐 밖).

    cmds.currentTime 은 호출마다 undo 항목이 생기므로 쓰지 않는다. 같은 프레임 setCurrentTime 은
    마야가 평가를 건너뛸 수 있어 옆 프레임을 한 번 거친다.
    """
    keep = oma.MAnimControl.currentTime()
    away = om.MTime(keep.value + 1.0, keep.unit)
    try:
        oma.MAnimControl.setCurrentTime(away)
    finally:
        oma.MAnimControl.setCurrentTime(keep)


def _scene_blends():
    """씬의 모든 blend 노드 (선택이 없을 때 R3 대상)."""
    found = set()
    for ntype in ("animBlendNodeBase",) + _EXTRA_BLEND_TYPES:
        found.update(_safe(lambda t=ntype: cmds.ls(type=t), []) or [])
    return sorted(found)


#: 새어 나간 undo chunk 를 닫는 최대 횟수. 남는 closeChunk 는 무해하다(mayapy 실측 2026-12-01).
_MAX_CHUNK_CLOSE = 64


def close_leaked_undo_chunks():
    """열린 채 남은 undo chunk 를 전부 닫는다. 반환: 닫기 전 바깥 chunk 이름("" = 이름 없음 또는 없음).

    어떤 툴이 openChunk 뒤 예외로 closeChunk 를 건너뛰면 chunk 가 세션 내내 열려 있다. 그러면 그 뒤
    모든 편집이 "끝나지 않은 한 명령" 안에 쌓여, 그래프 에디터 드래그 같은 인터랙티브 편집 뒤의
    재그리기가 빠지고(프레임을 옮기면 보임), Ctrl+Z 도 이상해진다. EM 모드와 무관하다.
    이름 없는 chunk 는 질의로 안 보이므로 항상 여러 번 닫는다. 남는 closeChunk 는 아무 일도 안 하고,
    닫힌 chunk 는 undo 항목 하나가 된다(Ctrl+Z 한 번에 그동안의 편집). 버튼 클릭 중엔 정상 chunk 가 없다.
    """
    name = _safe(lambda: cmds.undoInfo(q=True, chunkName=True) or "", "")
    for _ in range(_MAX_CHUNK_CLOSE):
        cmds.undoInfo(closeChunk=True)
    return name


def fix_viewport(nodes=None):
    """진단 → 단계적 복구 → 재진단. 반환: {"before", "after", "actions", "errors"}.

    단계(전부 무해 · 조건이 맞을 때만, R0 뒤로는 undo 큐 밖):
      R0 새어 나간 undo chunk 닫기 · 꺼진 채 남은 undo 기록 켜기 (2026-12-01, v02.67)
      R1 refresh suspend 해제 · Pause 해제   R2 DG 컨텍스트 normal 로
      R3 선택(없으면 씬 전체 blend 노드)의 상류 커브 · blend · 대상 dgdirty
      R4 EM 이 off 가 아니면 평가 그래프 재구축(invalidate)   R5 캐시가 켜져 있으면 비움
      R6 현재 프레임 재평가(옆 프레임 갔다 오기) + 강제 그리기
    현재 프레임 · 선택 · EM 모드 · 캐시 켜짐 여부는 바꾸지 않는다.
    """
    before = diagnose_viewport(nodes)
    actions, errors = [], []

    def step(name, func):
        try:
            func()
            actions.append(name)
        except Exception as exc:                           # noqa: BLE001
            errors.append("{0}: {1}".format(name, str(exc).strip()))

    # R0 - undo 쪽 누수. _no_undo 보다 먼저(undo 가 켜진 상태에서 닫아야 chunk 가 큐에 정리된다).
    if before["undo_on"] is False:
        step("undo recording turned back on", lambda: cmds.undoInfo(stateWithoutFlush=True))
    try:
        leaked = close_leaked_undo_chunks()
        actions.append("leaked undo chunk '{0}' closed".format(leaked) if leaked else "undo chunks closed (if any)")
    except Exception as exc:                               # noqa: BLE001
        errors.append("close undo chunks: {0}".format(str(exc).strip()))

    with _no_undo():
        # R1 - 기존 force_refresh 와 같은 해제. Pause 는 토글이라 켜져 있다고 확인될 때만.
        step("refresh suspend cleared", lambda: cmds.refresh(suspend=False))
        if before["paused"] is True:
            step("viewport pause cleared", lambda: cmds.ogs(pause=True))
        # R2
        if before["context_normal"] is False:
            step("DG context reset to normal", lambda: om.MDGContext.kNormal.makeCurrent())
        # R3
        blends = list(before["blends"]) if before["nodes"] else _scene_blends()
        dirty = [n for n in before["nodes"] + list(before["curves"]) + blends if cmds.objExists(n)]
        if dirty:
            step("dgdirty {0} node(s)".format(len(dirty)), lambda: cmds.dgdirty(dirty))
        # R4
        if before["em_mode"] and before["em_mode"] != "off":
            step("evaluation graph rebuilt", lambda: cmds.evaluationManager(invalidate=True))
        # R5
        if before["cache"]:
            step("playback cache flushed", lambda: cmds.cacheEvaluator(flushCache="destroy"))
        # R6
        step("current frame re-evaluated", _reevaluate_current_frame)
        step("viewport redrawn", lambda: cmds.refresh(force=True))

    after = diagnose_viewport(before["nodes"])
    return {"before": before, "after": after, "actions": actions, "errors": errors}


def _fmt(value, yes="yes", no="no"):
    if value is None:
        return "unknown"
    return yes if value else no


def _abnormal(d, prefix):
    out = []
    if d.get("open_chunk"):
        out.append("undo chunk '" + d["open_chunk"] + "' " + prefix + " left open")
    if d.get("undo_on") is False:
        out.append("undo recording " + prefix + " off")
    if d["suspended"]:
        out.append("refresh " + prefix + " suspended")
    if d["paused"]:
        out.append("viewport " + prefix + " paused")
    if d["context_normal"] is False:
        out.append("DG context " + prefix + " not normal")
    return out


def format_viewport_report(report, diagnose_only=False):
    """diagnose_viewport() 결과(diagnose_only) 또는 fix_viewport() 결과를 영어 로그 줄로."""
    d = report if diagnose_only else report["before"]
    lines = [
        "[Viewport] EM mode: {0} | cache: {1} | refresh suspended: {2} | paused: {3} | DG context: {4}".format(
            d["em_mode"] or "unknown", _fmt(d["cache"], "on", "off"), _fmt(d["suspended"]),
            _fmt(d["paused"]), _fmt(d["context_normal"], "normal", "NOT NORMAL")),
        "[Viewport] Selected: {0} node(s) | upstream: {1} curve(s), {2} blend node(s)".format(
            len(d["nodes"]), len(d["curves"]), len(d["blends"])),
        "[Viewport] A00630: {0}".format(
            "plugin loaded, {0} junMotionPath node(s)".format(d["a00630_nodes"])
            if d["a00630_loaded"] else "plugin not loaded"),
        "[Viewport] Undo recording: {0} | open undo chunk: {1}".format(
            _fmt(d.get("undo_on"), "on", "OFF"),
            ("'" + d["open_chunk"] + "'") if d.get("open_chunk") else
            ("none named" if d.get("open_chunk") is not None else "unknown")),
    ]
    abnormal = _abnormal(d, "was")
    if diagnose_only:
        lines.append("[Viewport] Abnormal: " + (", ".join(abnormal) if abnormal else
                     "none found (EM graph staleness can not be queried - click without Shift to rebuild)"))
        return lines
    lines.append("[Viewport] Done: " + (", ".join(report["actions"]) or "nothing"))
    for err in report["errors"]:
        lines.append("[Warning] Viewport step failed - " + err)
    still = _abnormal(report["after"], "still")
    if still:
        lines.append("[Warning] " + ", ".join(still))
    if abnormal and not still:
        lines.append("[Viewport] Fixed: " + ", ".join(abnormal) + ".")
    else:
        lines.append("[Viewport] Nothing abnormal found; undo chunks closed and evaluation refreshed anyway. "
                     "Drag a Graph Editor key now - if the viewport still does not follow, report this log.")
    return lines
