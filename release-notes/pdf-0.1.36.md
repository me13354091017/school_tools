# SCHOOL_TOOLS_PDF 0.1.36

## 新增：保存为 UInk 1.1

- 文件菜单新增「另存为 UInk 1.1（新标准）」。
- 原来的「另存为 UInk 墨迹」保存对话框下拉框可选：
  - `UInk 1.0（兼容 ICC-CE）`（默认）
  - `UInk 1.1（新标准）`
- 1.1 按规范写 `Header.version = 11`，并按当前屏幕 DPI 将墨迹坐标换算为设备像素，Inkeys 等 1.1 读取器可读。
- ICC-CE 旧读取器仍只接受 10，因此默认保持 1.0；需要给 ICC-CE 用时不要选 1.1。

## 保留

- 整份 PDF 内嵌 `.uink`、PDF 密码记忆、单文件携带。
- 1.0 / 1.1 都保留上述内嵌 PDF 能力。

## 下载

GitHub Release v0.1.36：`SCHOOL_TOOLS_PDF_x64_setup.exe`
