# 属性 setter 里程碑异常与限定恢复

1. write-native-build-v1未通过Werror：共享NoteTarget/attr_state被已有NOTES编译分支隐藏，且setter工具一处同行if触发misleading-indentation。将目标解析器作为NOTES/ATTRIBUTE_WRITE共同依赖、修正排版后v2构建通过。失败编译未生成可用helper、未进入宿主。
2. write-reads-live-v1原生快照与文件通过，但工具getter投影漏了`muted:false`。真实官方getter显式输出两bool，v2修正预期后raw/file/official一致；独立93检查。首次未调用setter，native所有操作终态，原始report保留failed/restored:false。
3. write-live-v1中sparse/full和6次C undo/redo均通过；empty-object成功VOID但history游标0保持0。工具错误预期1，因此停止。原始请求/响应和native恢复原件未修改。
4. 失败恢复经已核验native open重载同一字节副本，恢复后的属性和业务内容正确，但工具比较了musicalScaleRaw.model/typed中的旧Group地址，报清理失败。write-failure-replay-v1独立42检查确认原始最终native输出的业务模型、属性、clean history和源/副本哈希正确。新工具业务比较仅移除这两项身份地址；原始身份值仍保留供检查，不删除其它字段。
5. 新矩阵对真实无变化输入要求“不新增历史”，并为两次undo使用不同步骤标签。write-live-v2全部16步终态，5 setter/9 history/15 getter，经866独立检查通过。没有重试未知完成状态的native操作，未触及源工程/recovery/singer文件。

这些异常属于证据工具或错误预期，均不作为宿主崩溃/ABI失败记录。未覆盖的非空→空、bounds/NaN/invalid tags、detached/pending等单独保留待核验。
