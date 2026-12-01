# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-08-18
# A00440_SetTool - 연산 실행 (검증 -> 계산 -> 씬 반영)
#
# UI 는 여기 있는 run_* 만 부르고 결과 리포트를 로그에 뿌린다.
# 씬을 바꾸는 연산은 전부 undo_chunk 로 묶어 Ctrl+Z 한 번에 되돌아가게 한다.

import maya.cmds as cmds

from tools.A00440_SetTool.app.core import maya_sets, set_ops


class OpResult(object):
    """연산 한 번의 결과. UI 는 이것만 보고 로그를 그린다."""

    def __init__(self, ok, message, created=None, warnings=None, members=None,
                 created_many=None, detail=None):
        self.ok = ok
        self.message = message
        self.created = created          # 새로 만들어진 세트 이름 (없으면 None)
        self.warnings = warnings or []
        self.members = members or []    # 결과 원소
        self.created_many = created_many or []   # 여러 개를 만든 연산의 결과 이름들
        # 연산마다 다른 부가 정보. Find 는 {세트: [그 세트에 든 입력 오브젝트]} 를 담는다.
        self.detail = detail or {}

    def __repr__(self):
        return "OpResult(ok={0}, message={1!r}, created={2!r})".format(
            self.ok, self.message, self.created)


def _fail(message):
    return OpResult(False, message)


def _validate_sets(set_names, minimum):
    """세트 이름들을 검사한다. (에러 메시지, 경고 목록) 를 돌려준다."""
    if len(set_names) < minimum:
        return "Need at least {0} sets, got {1}.".format(minimum, len(set_names)), []

    warnings = []

    for name in set_names:
        if not name:
            return "Empty set name in the list.", warnings

        # 세트가 지워졌거나 이름이 바뀐 경우
        if not maya_sets.is_object_set(name):
            return "'{0}' is not an object set (missing or wrong node type).".format(name), warnings

        nested = maya_sets.nested_sets(name)
        if nested:
            # 세트 안의 세트는 펼치지 않고 원소 하나로 센다. 조용히 넘어가지 않도록 알린다.
            warnings.append(
                "'{0}' contains {1} nested set(s); each counts as a single element: {2}".format(
                    name, len(nested), ", ".join(nested)))

    return None, warnings


def _type_warnings(labelled_groups):
    """묶음마다 컴포넌트 종류를 보고, 섞여 있으면 경고를 만든다.

    지금은 "모든 세트가 같은 종류" 를 가정하지만, 섞여도 연산 자체는 성립하므로
    막지 않고 **알리기만** 한다.
    """
    warnings = []

    for name, members in labelled_groups:
        if set_ops.is_mixed(members):
            warnings.append("'{0}' mixes component types: {1}".format(
                name, set_ops.type_summary(members)))

    groups = [members for _name, members in labelled_groups if members]

    if groups and set_ops.common_type(groups) is None:
        warnings.append(
            "Sets do not share one component type ({0}). "
            "The result is still mathematically correct, but check that it is what you want.".format(
                " / ".join("{0}: {1}".format(n, set_ops.type_summary(m))
                           for n, m in labelled_groups)))

    return warnings


def _gather(set_names):
    """[(세트이름, 정규화된 멤버)] 목록."""
    return [(name, maya_sets.set_members(name)) for name in set_names]


def _run_binary(set_names, result_name, operation, symbol):
    """union / intersection / difference 공통 흐름."""
    error, warnings = _validate_sets(set_names, minimum=2)

    if error:
        return _fail(error)

    labelled = _gather(set_names)
    warnings.extend(_type_warnings(labelled))

    groups = [members for _name, members in labelled]
    result = operation(*groups)

    with maya_sets.undo_chunk():
        created = maya_sets.create_set(result, result_name)

    message = "{0}  {1}  ->  '{2}' ({3} elements, {4})".format(
        symbol,
        " , ".join("{0}[{1}]".format(n, len(m)) for n, m in labelled),
        created,
        len(result),
        set_ops.type_summary(result),
    )

    return OpResult(True, message, created=created, warnings=warnings, members=result)


# ==========================================================================
# 공개 연산
# ==========================================================================

def run_union(set_names, result_name):
    """A ∪ B ∪ ..."""
    return _run_binary(set_names, result_name, set_ops.union, "Union ( ∪ )")


def run_intersection(set_names, result_name):
    """A ∩ B ∩ ..."""
    return _run_binary(set_names, result_name, set_ops.intersection, "Intersection ( ∩ )")


def run_difference(set_names, result_name):
    """A ∖ B ∖ ... — **리스트의 첫 항목이 감수(minuend)** 다."""
    return _run_binary(set_names, result_name, set_ops.difference, "Difference ( ∖ )")


def run_split(set_name, result_name, remove_from_source=True, picked=None):
    """A 와 선택 S 로 A∖S / A∩S 를 만든다.

    picked 를 주지 않으면 실행 시점의 씬 선택을 쓴다. UI 는 리스트 클릭으로 씬 선택이
    바뀌는 것을 피하려고 미리 붙잡아 둔 S 를 넘긴다.

    remove_from_source=True 면 A 에서 A∩S 를 실제로 빼내 A 를 A∖S 로 만든다
    (= A 를 두 조각으로 분할). False 면 A 는 그대로 두고 B = A∩S 만 만든다(복사).
    """
    error, warnings = _validate_sets([set_name], minimum=1)

    if error:
        return _fail(error)

    members = maya_sets.set_members(set_name)

    # 넘어온 S 도 정규화한다 — 호출자가 어떤 형태로 모았든 비교가 되도록.
    picked = maya_sets.canonicalize(picked) if picked else maya_sets.current_selection()

    if not picked:
        return _fail("Nothing is selected in the scene. Select the elements to extract first.")

    warnings.extend(_type_warnings([(set_name, members), ("<scene selection>", picked)]))

    kept, extracted = set_ops.split(members, picked)

    if not extracted:
        return _fail(
            "None of the {0} selected element(s) belong to '{1}'. Nothing to extract.".format(
                len(picked), set_name))

    with maya_sets.undo_chunk():
        created = maya_sets.create_set(extracted, result_name)

        if remove_from_source:
            maya_sets.remove_from_set(set_name, extracted)

    if remove_from_source:
        message = ("Split  '{0}' [{1}]  by scene selection [{2}]  ->  "
                   "'{0}' keeps {3}, new '{4}' takes {5} ({6})").format(
            set_name, len(members), len(picked), len(kept), created, len(extracted),
            set_ops.type_summary(extracted))
    else:
        message = ("Copy  '{0}' ∩ selection  ->  '{1}' ({2} elements, {3})  "
                   "-- source set left untouched").format(
            set_name, created, len(extracted), set_ops.type_summary(extracted))

    if not kept and remove_from_source:
        warnings.append(
            "'{0}' is now empty (every element was extracted). The set node still exists.".format(
                set_name))

    return OpResult(True, message, created=created, warnings=warnings, members=extracted)


def run_create_per_object(objects, suffix=maya_sets.SET_SUFFIX):
    """오브젝트 **하나마다** 그것만 담은 세트를 만든다. 이름은 `<오브젝트 이름>_Set`.

    세트 개수 = 오브젝트 개수다. 전체가 **undo 한 스텝**.

    ★ **요청한 이름과 실제로 붙은 이름이 다를 수 있다.** 같은 이름이 이미 있으면 마야가
      뒤에 번호를 붙인다(`pCube1_Set` -> `pCube1_Set1`). 세트가 아닌 노드가 그 이름을
      쓰고 있어도 마찬가지다. 밀린 것은 **하나하나 경고로 짚는다** - 이름을 보고 찾을
      사람에게는 조용히 밀리는 것이 가장 나쁘다.

    ★ **경로와 네임스페이스는 이름에서 뗀다** (`set_name_for`). 남겨 두면 마야가 그
      네임스페이스 **안에** 세트를 만든다.
    """
    objects = [o for o in (objects or []) if o]
    if not objects:
        return _fail("The list is empty. Add the objects to make sets from.")

    warnings = []
    missing = [o for o in objects if not cmds.objExists(o)]
    if missing:
        warnings.append("{0} item(s) are not in the scene and were skipped: {1}".format(
            len(missing), ", ".join(missing)))
    objects = [o for o in objects if cmds.objExists(o)]
    if not objects:
        return OpResult(False, "Nothing in the list is in the scene.", warnings=warnings)

    created = []
    with maya_sets.undo_chunk():
        for obj in objects:
            wanted = maya_sets.set_name_for(obj, suffix)
            made = maya_sets.create_set([obj], wanted)
            created.append(made)
            if made != wanted:
                warnings.append(
                    "'{0}' was taken, so the set for {1} is '{2}'.".format(
                        wanted, obj.split("|")[-1], made))

    message = "Create  {0} object(s)  ->  {1} set(s) : {2}".format(
        len(objects), len(created), ", ".join(created))

    return OpResult(True, message, warnings=warnings, created_many=created,
                    members=list(created))


#: 여러 오브젝트를 한 세트로 묶을 때 이름을 안 주면 쓰는 이름.
GROUP_SET_NAME = "objects" + maya_sets.SET_SUFFIX


def run_create_one_set(objects, name=None):
    """리스트의 오브젝트 **전부를 담은 세트 하나**를 만든다 (v01.05~).

    `run_create_per_object` 와 짝이다 - 그쪽은 오브젝트마다 세트 하나(N 개),
    이쪽은 **N 개를 담은 세트 하나**. 전체가 undo 한 스텝.

    name 을 비우면 `objects_Set`. 준 이름도 `set_name_for` 로 다듬는다 - 마야가
    이름을 조용히 고치거나(문자 치환) 네임스페이스 안에 세트를 만드는 것을 막는다.
    """
    objects = [o for o in (objects or []) if o]
    if not objects:
        return _fail("The list is empty. Add the objects to put in the set.")

    warnings = []
    missing = [o for o in objects if not cmds.objExists(o)]
    if missing:
        warnings.append("{0} item(s) are not in the scene and were skipped: {1}".format(
            len(missing), ", ".join(missing)))
    objects = [o for o in objects if cmds.objExists(o)]
    if not objects:
        return OpResult(False, "Nothing in the list is in the scene.", warnings=warnings)

    wanted = maya_sets.set_name_for(name, suffix="") if name else GROUP_SET_NAME

    with maya_sets.undo_chunk():
        created = maya_sets.create_set(objects, wanted)

    if created != wanted:
        warnings.append("'{0}' was taken, so the new set is '{1}'.".format(wanted, created))

    message = "Create  {0} object(s)  ->  one set '{1}'".format(len(objects), created)

    return OpResult(True, message, created=created, warnings=warnings,
                    created_many=[created], members=list(objects))


#: Add Objects to Sets 의 짝 규칙 (v01.08)
ADD_MODE_N_N = "n_n"        # 행 순서 1:1 (세트가 하나면 전부 그 하나에) - 원래 규칙
ADD_MODE_1_N = "1_n"        # 오브젝트 전부를 **모든 세트**에 (오브젝트 하나 -> 세트 n 개)


def pair_objects_with_sets(set_names, objects, mode=ADD_MODE_N_N):
    """`(짝 목록, 메모 목록)` - Add 연산이 무엇을 어디에 넣을지 정하는 규칙.

    mode = ADD_MODE_N_N (원래 규칙, 요청 그대로):
      - 세트가 **하나**면 그 하나에 **오브젝트 전부**를 넣는다.
      - 세트가 여럿이면 **행 순서로 1:1** (`objects[i] -> sets[i]`).
        개수가 다르면 **적은 쪽만큼**만 짝이 된다.
    mode = ADD_MODE_1_N (v01.08, 사용자 요청 - "1 -> n"):
      - **오브젝트 전부가 모든 세트에** 들어간다. 오브젝트가 하나면 그 하나가 세트 n 개에.

    돌려주는 짝은 `[(세트, [오브젝트, ...]), ...]`.
    """
    notes = []

    if not set_names or not objects:
        return [], notes

    if mode == ADD_MODE_1_N:
        return [(name, list(objects)) for name in set_names], notes

    if len(set_names) == 1:
        return [(set_names[0], list(objects))], notes

    count = min(len(set_names), len(objects))
    if len(set_names) != len(objects):
        notes.append(
            "{0} set(s) and {1} object(s) - pairing the first {2} by row order.".format(
                len(set_names), len(objects), count))

    return [(set_names[i], [objects[i]]) for i in range(count)], notes


def run_add_objects_to_sets(set_names, objects, mode=ADD_MODE_N_N):
    """리스트의 오브젝트를 리스트의 세트에 **넣는다** (v01.05~).

    짝짓는 규칙은 `pair_objects_with_sets` - mode n_n: 세트가 하나면 전부 그 하나에,
    여럿이면 행 순서로 1:1(개수가 다르면 적은 쪽만큼). mode 1_n (v01.08): 오브젝트 전부를 모든 세트에.

    이미 그 세트에 들어 있는 것은 중복되지 않는다(마야가 무시한다). 몇 개가 새로 들어갔고
    몇 개가 이미 있었는지 세어서 알린다 - 눌렀는데 아무 일도 안 일어난 것처럼 보이는 일이
    없도록. 전체가 undo 한 스텝.
    """
    set_names = [s for s in (set_names or []) if s]
    objects = [o for o in (objects or []) if o]

    if not set_names:
        return _fail("The Sets list is empty. Add the set(s) to put the objects in.")
    if not objects:
        return _fail("The Objects list is empty. Add the objects to put in the set(s).")

    error, warnings = _validate_sets(set_names, minimum=1)
    if error:
        return _fail(error)

    missing = [o for o in objects if not cmds.objExists(o)]
    if missing:
        warnings.append("{0} item(s) are not in the scene and were skipped: {1}".format(
            len(missing), ", ".join(missing)))
    objects = [o for o in objects if cmds.objExists(o)]
    if not objects:
        return OpResult(False, "Nothing in the Objects list is in the scene.",
                        warnings=warnings)

    pairs, notes = pair_objects_with_sets(set_names, objects, mode)
    warnings.extend(notes)

    if not pairs:
        return _fail("Nothing to add.")

    detail = {}
    added_total = 0
    already_total = 0

    with maya_sets.undo_chunk():
        for set_name, members in pairs:
            before = set(maya_sets.set_members(set_name))
            fresh = [m for m in members
                     if not set(maya_sets.canonicalize([m])) & before]
            already = len(members) - len(fresh)

            maya_sets.add_to_set(set_name, members)

            detail[set_name] = list(members)
            added_total += len(fresh)
            already_total += already

    message = "Add  {0} object(s)  ->  {1} : {2}".format(
        len(objects), "1 set" if len(pairs) == 1 else "{0} sets".format(len(pairs)),
        " , ".join("{0}[+{1}]".format(name, len(members))
                   for name, members in pairs))

    if already_total:
        message += "  ({0} were already members)".format(already_total)

    return OpResult(True, message, warnings=warnings, members=list(objects),
                    detail=detail)


def run_find_sets(objects, include_shapes=True, include_render=False,
                  include_parents=False, include_default=False):
    """리스트의 오브젝트들이 **속해 있는 세트를 전부** 찾는다. 씬은 건드리지 않는다.

    오브젝트마다 `listSets` 로 묻고, 나온 순서대로 중복 없이 모은다. 어느 세트에 어느
    오브젝트가 들어 있었는지도 함께 들고 와서(`detail`) UI 가 `setA : 3 / 5` 로 보여 준다.

    - `include_shapes`  : 트랜스폼이면 **셰이프에 걸린 세트도** 본다. 컴포넌트 세트와
                          셰이딩 그룹은 트랜스폼이 아니라 셰이프에 붙으므로 이게 기본이다.
    - `include_render`  : 셰이딩 그룹처럼 `objectSet` 이 아닌 렌더링 세트까지 담을지.
    - `include_parents` : 찾은 세트를 **멤버로 갖는** 세트까지 위로 따라갈지
                          (A ∈ setB ∈ setC 면 setC 도).
    - `include_default` : `initialShadingGroup` · `defaultLightSet` 같은 마야 기본 세트.
    """
    objects = [o for o in (objects or []) if o]

    if not objects:
        return _fail("The list is empty. Add the objects to look up.")

    warnings = []

    missing = [o for o in objects if not cmds.objExists(o)]
    if missing:
        warnings.append("{0} item(s) are not in the scene and were skipped: {1}".format(
            len(missing), ", ".join(missing)))

    objects = [o for o in objects if cmds.objExists(o)]
    if not objects:
        return OpResult(False, "Nothing in the list is in the scene.", warnings=warnings)

    # 순서 보존을 위해 dict 를 쓴다(판정에만 set) — 이 툴의 다른 연산과 같은 규칙.
    owners = {}
    for obj in objects:
        for name in maya_sets.sets_of(obj, include_shapes=include_shapes):
            owners.setdefault(name, []).append(obj)

    if include_parents:
        for name in maya_sets.parent_sets(list(owners)):
            owners.setdefault(name, [])

    found = _filter_sets(owners, include_render, include_default)

    if not found:
        return OpResult(
            False,
            "None of the {0} object(s) belong to a set.".format(len(objects)),
            warnings=warnings)

    message = "Find  {0} object(s)  ->  {1} set(s) : {2}".format(
        len(objects), len(found),
        ", ".join("{0}[{1}]".format(n, len(m)) for n, m in found.items()))

    return OpResult(True, message, warnings=warnings, created_many=list(found),
                    members=list(found), detail=found)


def _filter_sets(owners, include_render, include_default):
    """Find 결과에서 렌더링 세트 / 마야 기본 세트를 걸러낸다(순서 유지).

    `initialShadingGroup` 은 **둘 다**다 — 렌더링 세트이면서 마야 기본 노드. 두 스위치가
    서로를 막지 않도록 **렌더링 세트는 렌더 스위치 하나로만** 판정한다(그쪽을 켜는 사람은
    `initialShadingGroup` 을 보려고 켠 것이다). 기본 스위치는 `defaultLightSet` 처럼
    렌더링 세트가 아닌 기본 세트에만 걸린다.
    """
    kept = {}

    for name, members in owners.items():
        if maya_sets.is_render_set(name):
            if not include_render:
                continue
        elif not include_default and maya_sets.is_default_set(name):
            continue

        kept[name] = members

    return kept


def describe_set(set_name):
    """리스트에 곁들일 한 줄 설명. 세트가 아니면 사유를 돌려준다.

    셰이딩 그룹처럼 `objectSet` 에서 파생된 세트도 멤버를 세어 준다(Find 탭이 그것들을
    리스트에 올릴 수 있다). 대신 어떤 타입인지 꼬리에 붙인다.
    """
    if not set_name or not cmds.objExists(set_name) or not cmds.ls(set_name, type="objectSet"):
        return "not an object set"

    members = maya_sets.set_members(set_name)
    summary = "{0} elements ({1})".format(len(members), set_ops.type_summary(members))

    if maya_sets.is_render_set(set_name):
        summary += " - {0}".format(cmds.nodeType(set_name))

    return summary
