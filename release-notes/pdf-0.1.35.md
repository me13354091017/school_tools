# SCHOOL_TOOLS_PDF 0.1.35 发布说明

## .uink 内嵌整份 PDF

- 另存为 `.uink` 时，整份原始 PDF 的字节一起写进同一个文件，不再只保存墨迹。
- 打开 `.uink` 直接还原原 PDF 与全部批注，不按画布尺寸新建空白页。
- 带打开密码的 PDF 会把密码一并记在私有扩展，下次打开免重输。
- ICC-CE 等只读墨迹的软件照常打开，内嵌 PDF 会被安全跳过，不会判成无效文件。
- 文件仍是单文件，体积随 PDF 变大，属正常现象。

## 下载

GitHub Release v0.1.35：`SCHOOL_TOOLS_PDF_x64_setup.exe`
