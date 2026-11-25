export function buildRockTemplateCommand({ clear = true } = {}) {
  return {
    type: "create_rock_template",
    clearExisting: clear !== false && clear !== "false"
  };
}

export function buildUndoCommand({ count = 1 } = {}) {
  const numeric = Number(count);
  if (!Number.isInteger(numeric) || numeric < 1 || numeric > 100) {
    throw new Error("Undo count must be an integer between 1 and 100.");
  }

  return {
    type: "undo",
    count: numeric
  };
}

export function buildListProjectsCommand() {
  return { type: "list_projects" };
}

function projectTabTarget(label, { index, name } = {}) {
  const hasIndex = index !== undefined && index !== null && index !== "" && index !== true;
  const hasName = typeof name === "string" && name.trim() !== "";
  if (hasIndex === hasName) {
    throw new Error(`${label} needs exactly one of --index <n> or --name <text>.`);
  }
  if (hasIndex) {
    const numeric = Number(index);
    if (!Number.isInteger(numeric) || numeric < 1) {
      throw new Error("Project tab index must be an integer starting at 1.");
    }
    return { index: numeric };
  }
  return { name: name.trim() };
}

export function buildSwitchProjectCommand(options = {}) {
  return { type: "switch_project", ...projectTabTarget("switch-project", options) };
}

export function buildCloseProjectCommand({ save, ...options } = {}) {
  const command = { type: "close_project", ...projectTabTarget("close-project", options) };
  if (save === true || save === "true") command.save = true;
  return command;
}
