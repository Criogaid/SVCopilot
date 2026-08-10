export function appendWarningOnce<T extends { code: string }>(warnings: T[], warning: T): void {
  if (!warnings.some((item) => item.code === warning.code)) warnings.push(warning);
}
