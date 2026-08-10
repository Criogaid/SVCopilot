export const TECHNIQUE_SECOND_QUANTUM = 1e-9;
export const TECHNIQUE_CENT_QUANTUM = 1e-6;

export function sameTechniqueSeconds(left: number, right: number): boolean {
  return Math.abs(left - right) <= TECHNIQUE_SECOND_QUANTUM;
}

export function sameTechniqueCents(left: number, right: number): boolean {
  return Math.abs(left - right) <= TECHNIQUE_CENT_QUANTUM;
}
