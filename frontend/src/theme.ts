// Chart colours: the dark steps of the validated categorical palette (dataviz skill, references/palette.md), in its
// fixed slot order. A run keeps the colour it was given (colour follows the run, not its position).
export const RUN_COLORS = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef"];
export const MEASURED = "#d6d6d6"; // measured shot: neutral ink, so it never competes with a run's hue
export const SURFACE = "#15171a";
export const TEXT = "#e8e8e8";
export const TEXT_2 = "#9a9ea6";
export const GRID = "#2a2e34";
export const AXIS = "#3a3f47";

export function alpha(hex: string, a: number) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}
