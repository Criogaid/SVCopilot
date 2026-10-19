Controller generation stopped at an exact-replacement guard before any host call:

```text
AssertionError: ("            exact('stable captured Automation reads',result['before']['automation'],result['after']['automation'])", 0)
```

The broad features-list replacement also changed matching Automation dictionary indexing in the in-memory derived text. The replacement is now anchored to the helper-features check. The transient controller had not been written; the normal controller was regenerated before use. The following py_compile command consequently reported the missing transient file. This was a generation failure, not an ABI or host failure.
