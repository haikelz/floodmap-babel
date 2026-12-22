import { animate } from "motion";

const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Slides a panel in from below (phones) or the side (wider screens) when it mounts. */
export function enter(from: "bottom" | "left" | "top") {
  return (node: HTMLElement) => {
    if (reduced()) return;
    const offset = {
      bottom: { y: [48, 0] },
      left: { x: [-24, 0] },
      top: { y: [-12, 0] },
    }[from];
    animate(
      node,
      { ...offset, opacity: [0, 1] },
      { type: "spring", stiffness: 420, damping: 36 },
    );
  };
}

/** Grows a bar from zero to its set width when it mounts. */
export function grow(node: HTMLElement) {
  if (reduced()) return;
  animate(
    node,
    { scaleX: [0, 1] },
    { duration: 0.5, ease: [0.22, 1, 0.36, 1] },
  );
}
