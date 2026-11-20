export class ExecutionCoordinator {
  private tail: Promise<void> = Promise.resolve();
  pending = 0;

  async runExclusive<T>(task: () => T | Promise<T>): Promise<T> {
    if (typeof task !== "function") throw new TypeError("task must be a function");

    const predecessor = this.tail;
    let release!: () => void;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    this.tail = predecessor.then(
      () => gate,
      () => gate
    );
    this.pending += 1;

    await predecessor.catch(() => {});
    try {
      return await task();
    } finally {
      this.pending -= 1;
      release();
    }
  }
}
