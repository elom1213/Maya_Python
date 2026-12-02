# maya_ui — 마야 전체 UI 용 qss

`A00660_MayaUITheme` 이 **마야 전체**(`QApplication`)에 거는 스타일. 상위 폴더의 같은 이름 qss(툴 창용)에서 만든다.

- 내용 = 원본 테마의 **색 선언만** + **상태 규칙**(토글 버튼 켜짐 / 꺼짐 · hover · 비활성 글자 · 선택 행).
  툴 창용 qss 에는 버튼의 `:checked` 규칙이 없어 마야 토글 버튼이 두 상태에서 같은 모양이 되기 때문에 따로 둔다.
- **손으로 고쳐도 된다.** 머리 주석의 해시와 본문이 달라지면 다시 생성해도 덮지 않는다.
- 다시 생성 (`JUN_All` 에서): `python -m tools.A00660_MayaUITheme.app.core.maya_qss` — `--force` 는 고친 파일도 덮는다.
- 스핀박스 화살표 그림은 `url(@STYLES@/../sb_up_light.png)` — 상위 폴더의 png 를 쓴다.

자세한 것: `JUN_All/docs/A00660_MayaUITheme.md` §1-B.
