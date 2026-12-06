// The steps of the flow, in order. Back / Continue walk this list; a later version
// inserts "contents" after "regions" (docs/APP.md section 11.6).
export const STEPS = ["start", "disc", "regions", "save", "building", "done"];

export function next(step, steps = STEPS) {
  const i = steps.indexOf(step);
  return i >= 0 && i < steps.length - 1 ? steps[i + 1] : step;
}

export function prev(step, steps = STEPS) {
  const i = steps.indexOf(step);
  return i > 0 ? steps[i - 1] : step;
}

export function index(step, steps = STEPS) {
  return steps.indexOf(step);
}
