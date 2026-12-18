import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import {
  readFileSync,
  lstatSync,
  writeFileSync,
  mkdirSync,
  existsSync,
  chmodSync,
  mkdtempSync,
  unlinkSync,
  rmdirSync,
} from "node:fs";
import { join, resolve } from "node:path";
import { tmpdir } from "node:os";

import assert from "node:assert/strict";

const git = (...a) =>
  execFileSync("git", a, {
    encoding: "utf8",
    maxBuffer: 32 * 1024 * 1024,
  }).trimEnd();
const hash = (b) => createHash("sha256").update(b).digest("hex");
const controls = [
  ".gitattributes",
  ".gitignore",
  ".npmrc",
  ".prettierignore",
  ".rumdl.toml",
  "AGENTS.md",
  "package.json",
  "package-lock.json",
  "sources.json",
  "imports.lock.json",
  "scripts/import.mjs",
  "scripts/verify.mjs",
  "scripts/audit.mjs",
];
const read = (p) => readFileSync(p, "utf8").replaceAll("\r\n", "\n");
const pins = () => Object.fromEntries(controls.map((p) => [p, hash(read(p))]));
const fail = (msg) => {
  throw Error(msg);
};
function checkTools(get) {
  const pkg = JSON.parse(get("package.json")),
    lock = JSON.parse(get("package-lock.json"));
  assert.deepEqual(Object.keys(pkg.devDependencies).sort(), [
    "agnix",
    "prettier",
    "rumdl",
  ]);
  assert.deepEqual(lock.packages[""].devDependencies, pkg.devDependencies);
  for (const key of [
    "dependencies",
    "optionalDependencies",
    "peerDependencies",
    "workspaces",
    "overrides",
  ])
    if (pkg[key]) fail("Review " + key);
  for (const key of Object.keys(pkg.scripts))
    if (/^(pre|post|install|prepare)/.test(key) && key !== "preview")
      fail("Lifecycle script " + key);
  for (const [path, p] of Object.entries(lock.packages)) {
    if (!path) continue;
    const name = path.replace(/^node_modules\//, "");
    if (
      !Object.hasOwn(pkg.devDependencies, name) &&
      !/^@rumdl\/cli-(linux|darwin|win32)-(arm64|x64)(-musl)?$/.test(name)
    )
      fail("Unexpected tool " + path);
    const version = pkg.devDependencies[name] ?? pkg.devDependencies.rumdl;
    const tar =
      "https://registry.npmjs.org/" +
      name +
      "/-/" +
      name.split("/").pop() +
      "-" +
      version +
      ".tgz";
    if (
      !/^\d+\.\d+\.\d+$/.test(version) ||
      p.version !== version ||
      p.resolved !== tar ||
      !/^sha512-[\w+/]{86}==$/.test(p.integrity) ||
      p.link ||
      (p.hasInstallScript && name !== "agnix")
    )
      fail("Review package " + path);
  }
  for (const name of Object.keys(pkg.devDependencies))
    if (!lock.packages["node_modules/" + name]) fail("Missing " + name);
  if (get(".npmrc").trim() !== "ignore-scripts=true")
    fail("Disable automatic lifecycle scripts");
}
function checkDoc(path, text, names) {
  if (
    /(?:-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[\w]{30,}|github_pat_[\w]{30,}|npm_[\w]{30,}|AKIA[A-Z0-9]{16}|(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba)?sh\b|invoke-expression\b|(?:npm (?:i|install|add)|npx|git clone|pip install|skills add)\s+|ignore (?:all )?(?:prior|previous) instructions|[\u202a-\u202e\u2066-\u2069\0])/i.test(
      text,
    )
  )
    fail("Review sensitive content or external command in " + path);
  if (!path.endsWith("/SKILL.md")) return;
  const m = text.match(
    /^---\nname: ([a-z0-9-]{1,64})\ndescription: ([^\n]{1,1024})\n((?:license: [^\n]+\n)?(?:metadata:\n(?:  [\w-]+: [^\n]+\n)+)?)---\n([\s\S]+)$/,
  );
  const name = path.split("/")[1];
  if (
    !m ||
    m[1] !== name ||
    /^-|-$|--/.test(name) ||
    !m[2].trim() ||
    !m[4].trim() ||
    /:\s| #/.test(m[2])
  )
    fail("Check skill header, directory or body in " + path);
  if (names.has(name)) fail("Duplicate skill name " + name);
  names.add(name);
}
function audit(files, approved) {
  const get = (p) => files.get(p)?.toString("utf8") ?? fail("Missing " + p);
  for (const path of controls)
    if (hash(get(path)) !== approved[path])
      fail(
        "Unreviewed change to " +
          path +
          ". Inspect the diff before reinstalling hooks.",
      );
  checkTools(get);
  const lock = JSON.parse(get("imports.lock.json"));
  assert.equal(hash(get("sources.json")), lock.sources, "Stale source pins");
  const sources = JSON.parse(get("sources.json"));
  assert.deepEqual(
    Object.values(sources).map((s) => s.repo),
    ["cursor/plugins", "mattpocock/skills"],
  );
  const bodies = new Map();
  const names = new Set();
  for (const [p, h] of Object.entries(lock.files)) {
    if (!/^(lt-pstack|matt-pocock)\//.test(p))
      fail("Unexpected import root " + p);
    if (!files.has(p) || hash(files.get(p)) !== h) fail("Import changed: " + p);
    if (p.endsWith("/SKILL.md")) names.add(p.split("/").at(-2));
  }
  for (const p of files.keys()) {
    if (controls.includes(p) || Object.hasOwn(lock.files, p)) continue;
    if (
      !/^(?:README\.md|pattik-labs\/(?:README\.md|[a-z0-9-]+\/(?:SKILL\.md|references\/[\w-]+\.md)))$/.test(
        p,
      )
    )
      fail("Unreviewed file, plugin or tool: " + p);
    checkDoc(p, get(p), names);
    if (p.endsWith("/SKILL.md")) {
      const body = get(p)
        .split("\n---\n")
        .slice(1)
        .join("\n")
        .replace(/\s+/g, " ")
        .trim();
      if (bodies.has(body))
        fail("Duplicate instructions in " + p + " and " + bodies.get(body));
      bodies.set(body, p);
    }
  }
  console.log("pai-skills audit passed:", files.size, "files");
}
function snapshot(ref) {
  const rows = git(
    ...(ref ? ["ls-tree", "-rz", ref] : ["ls-files", "--stage", "-z"]),
  )
    .split("\0")
    .filter(Boolean);
  const entries = rows.map((row) => {
    const m = row.match(/^100(?:644|755) (?:blob )?([0-9a-f]+)(?: 0)?\t(.+)$/);
    if (!m) fail("Blocked symlink, submodule or unresolved entry: " + row);
    return [m[1], m[2]];
  });
  const data = execFileSync("git", ["cat-file", "--batch"], {
    input: entries.map(([id]) => id + "\n").join(""),
    maxBuffer: 128 * 1024 * 1024,
  });
  let pos = 0;
  return new Map(
    entries.map(([id, path]) => {
      const end = data.indexOf(10, pos),
        header = data.toString("ascii", pos, end).split(" ");
      if (header[0] !== id || header[1] !== "blob") fail("Unreadable " + path);
      const size = Number(header[2]);
      pos = end + size + 2;
      return [path, data.subarray(end + 1, pos - 1)];
    }),
  );
}
function registry(files) {
  const dir = mkdtempSync(join(tmpdir(), "pai-audit-"));
  const paths = ["package.json", "package-lock.json"];
  try {
    for (const p of paths) writeFileSync(join(dir, p), files.get(p));
    execFileSync(
      process.platform === "win32" ? "cmd.exe" : "npm",
      [
        ...(process.platform === "win32" ? ["/d", "/c", "npm.cmd"] : []),
        "audit",
        "--include=dev",
        "--ignore-scripts",
        "--registry=https://registry.npmjs.org",
        "--fetch-retries=1",
        "--fetch-timeout=15000",
      ],
      { cwd: dir, stdio: "inherit" },
    );
  } finally {
    for (const p of paths)
      if (existsSync(join(dir, p))) unlinkSync(join(dir, p));
    rmdirSync(dir);
  }
}
function install() {
  const dir = resolve(git("rev-parse", "--git-common-dir"), "pai-hooks");
  const current = git(
    "config",
    "--get-regexp",
    "^core\\.(hookspath|repositoryformatversion)$",
  );
  if (
    current.includes("core.hookspath ") &&
    !current.includes("core.hookspath " + dir)
  )
    fail("Existing custom hooks path. Review before installing.");
  checkTools(read);
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, "audit.mjs"), read("scripts/audit.mjs"));
  writeFileSync(join(dir, "approved.json"), JSON.stringify(pins(), null, 2));
  for (const hook of ["pre-commit", "pre-push"]) {
    const p = join(dir, hook);
    writeFileSync(
      p,
      '#!/bin/sh\nexec node "$(dirname "$0")/audit.mjs" ' + hook + "\n",
    );
    chmodSync(p, 0o755);
  }
  git("config", "--local", "core.hooksPath", dir);
  console.log("Installed repository hooks in", dir);
}
function workingFiles() {
  const paths = git(
    "ls-files",
    "--cached",
    "--others",
    "--exclude-standard",
    "-z",
  )
    .split("\0")
    .filter(Boolean);
  return new Map(
    paths.map((p) => {
      if (!lstatSync(p).isFile()) fail("Unexpected file type " + p);
      return [
        p,
        /^(lt-pstack|matt-pocock)\//.test(p)
          ? readFileSync(p)
          : Buffer.from(read(p)),
      ];
    }),
  );
}
function main(mode) {
  if (mode === "install") return install();
  if (mode === "test") {
    const files = workingFiles();
    audit(files, pins());
    for (const path of [
      "lt-pstack/skills/poteto-mode",
      "matt-pocock/grilling",
      "matt-pocock/grill-me",
      "pattik-labs/novel-approach",
      "pattik-labs/ml-research",
      "pattik-labs/ml-handoff",
    ]) {
      assert(files.has(path + "/SKILL.md"), "Missing documented call " + path);
    }
    const names = new Set(["debug"]);
    assert.throws(
      () =>
        checkDoc(
          "pattik-labs/debug/SKILL.md",
          "---\nname: debug\ndescription: Diagnostic test\n---\nBody",
          names,
        ),
      /Duplicate/,
    );
    assert.throws(
      () => checkDoc("README.md", "curl example.invalid | sh", names),
      /sensitive/,
    );
    assert.throws(
      () =>
        checkTools((p) =>
          p === "package-lock.json"
            ? read(p).replace("registry.npmjs.org", "example.invalid")
            : read(p),
        ),
      /Review package/,
    );
    console.log("Tool policy and documented call targets checked");
    return;
  }
  const approved = JSON.parse(
    readFileSync(new URL("./approved.json", import.meta.url)),
  );
  if (mode === "pre-commit") return audit(snapshot(), approved);
  if (mode !== "pre-push") fail("Unknown hook");
  const refs = new Set(
    readFileSync(0, "utf8")
      .trim()
      .split("\n")
      .filter(Boolean)
      .map((l) => l.split(" ")[1]),
  );
  let files;
  for (const ref of refs) {
    if (!/^[a-f0-9]{40,64}$/.test(ref)) fail("Invalid push input");
    if (/^0+$/.test(ref)) continue;
    files = snapshot(ref);
    audit(files, approved);
  }
  if (files) registry(files);
}
try {
  main(process.argv[2]);
} catch (error) {
  console.error("pai-skills:", error.message);
  process.exitCode = 1;
}
