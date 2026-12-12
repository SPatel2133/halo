// Design tokens: colour, layout, timing and easing. Every scene reads these; none invents its own.
import { Easing } from "remotion";

export const C = { bg: "#000000", surface: "#0a0a0a", line: "#222222", heading: "#efefef", text: "#ffffff", body: "#c6c9cd",
  secondary: "#7e8186", tertiary: "#6f6f74", danger: "#FF72C9", success: "#8CE99A", blue: "#73BBFF", violet: "#C572FF",
  indigo: "#7287FF" };
export const M = 128; // side gutter, px

// Scene starts in frames at 30 fps (94 s).
export const S = { hook: 0, title: 390, guide: 540, attack: 660, question: 870, matrix: 1110, method: 1410, dots: 1830,
  forest: 2130, reprise: 2370, end: 2640 };
export const TOTAL = 2820;

export const enter = Easing.bezier(0.22, 1, 0.36, 1);
export const transform = Easing.bezier(0.65, 0, 0.35, 1);
// A headline that replaces another starts after the old one's 9-frame exit, never during it.
export const SWAP_GAP = 12;
