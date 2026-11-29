# SCHOOL_TOOLS_PDF 0.1.34

## 修复

- 修复 ICC-CE 打开 .uink 提示「无效文件」：ICC-CE 只接受 Header.version = 10，本程序之前写 11；现在统一按 UInk 1.0（version 10）写出。
- 修复打开 .uink 时页数读取字段错误：Header[6] 是时间戳，页数应取 Header[5] pageNum。
- 另存 .uink 成功提示标注「UInk v10，ICC-CE 可直接打开」。

## 兼容性说明

- ICC-CE 可正常打开并导入本程序保存的 .uink。
- Inkeys / 其他 UInk 读取器允许读取 version 10–19，v10 文件仍可读。
- ICC-CE 导入时会把墨迹统一按半透明圆头笔渲染，荧光笔粗细/笔尖可能与本程序略有差异，属于其导入策略。

## 下载

GitHub Release v0.1.34：`SCHOOL_TOOLS_PDF_x64_setup.exe`
