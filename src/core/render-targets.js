import fs from "node:fs";
import path from "node:path";

// Characters Windows does not allow in file names; REAPER replaces them when it expands $track.
const ILLEGAL = /[\\/:*?"<>|]/g;

// Files a render_audio command will write: <dir>/<name>.wav, or <dir>/<name>_<track>.wav per stem.
// Only absolute dirs are checked (a relative dir is resolved by REAPER against the project folder).
export function renderTargets(command) {
  const dir = command?.dir;
  if (!dir || !path.isAbsolute(dir)) return [];
  const name = command.name || "render";
  if (Array.isArray(command.stems) && command.stems.length > 0) {
    const files = new Set();
    for (const stem of command.stems) {
      files.add(`${name}_${String(stem).replace(ILLEGAL, "_")}.wav`);
    }
    return [...files].map((file) => path.join(dir, file));
  }
  return [path.join(dir, `${name}.wav`)];
}

// REAPER asks "File already exists" in a modal dialog that freezes the bridge until someone clicks it.
// Before queueing a render, move any existing target into <dir>/_reemplazados/<timestamp>/ (never delete),
// so renders always run unattended and the previous version stays available for A/B.
export function moveExistingRenderTargets(command, now = new Date()) {
  const existing = renderTargets(command).filter((file) => fs.existsSync(file));
  if (existing.length === 0) return [];
  const stamp = now.toISOString().replace(/[:.]/g, "-");
  const dest = path.join(command.dir, "_reemplazados", stamp);
  fs.mkdirSync(dest, { recursive: true });
  return existing.map((from) => {
    const to = path.join(dest, path.basename(from));
    try {
      fs.renameSync(from, to);
    } catch (error) {
      throw new Error(`render_audio: ${from} already exists and could not be moved aside (${error.code}). ` +
        "Use another render name; REAPER would block on its overwrite dialog.");
    }
    return { from, to };
  });
}
