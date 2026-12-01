# SCHOOL_TOOLS_PDF 0.1.46

- 修复：页面墨迹层 ContentControl 未绑定 Content，模板内 DataContext 为 null，笔迹写进画布临时集合而非页模型，保存时盘点为 0。现绑定 Content，并加 ContentPresenter 祖先兜底。
- 说明：升级前只存在于旧画布局部集合里的笔迹无法跨进程恢复，0.1.46 起新写的墨迹正常归页、保存与再次打开。
