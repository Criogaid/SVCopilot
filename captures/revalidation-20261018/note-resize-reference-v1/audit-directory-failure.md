# 首轮审计输出目录错误

首次执行 `tools/revalidate_live_readonly.py --out captures/revalidation-20261018/note-resize-reference-v1/host-before-v1.json` 时，输出父目录尚不存在。终端返回 `FileNotFoundError`（persist/write_text），命令终态1；没有产生v1 JSON。根据异常所在的循环首条响应持久化位置，已完成只读session.status，未继续bridge.ping；没有宿主修改或pending native操作。

创建目录后使用新文件名 `host-before-v2.json` 重新审计并通过。保留这个失败说明，不把不存在的v1 JSON算作证据；原始异常在本会话终端输出中。
