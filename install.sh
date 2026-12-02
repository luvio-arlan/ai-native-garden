#!/usr/bin/env sh
set -eu

REPO_SLUG="luvio-arlan/ai-native-garden"
REPO_URL="https://github.com/${REPO_SLUG}.git"
SKILL_NAME="ai-native-garden"
SATELLITES="garden-review garden-audit garden-transform"
VERSION="4.0.0"

MODE="global"
PROJECT_DIR="."
AGENTS="auto"
USE_LINK=0
WITH_RUST=0
DRY_RUN=0
UNINSTALL=0
BIN_DIR="${GARDEN_BIN_DIR:-${HOME}/.local/bin}"
SOURCE_DIR=""
TMP_DIR=""

usage() {
  cat <<'EOF'
ai-native-garden · Universal One-Click Agent Skill Installer

Usage:
  ./install.sh [options]
  curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh
  curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh -s -- --with-rust

Options:
  --agent <list>   Comma-separated targets: auto (default), all,
                   antigravity, agents, claude, codex, cursor, gemini, opencode,
                   windsurf, cline, roo, kiro
  --all            Install to every supported agent directory
  --with-rust      Also install native Rust accelerator `garden-audit` into ~/.local/bin
  --project [dir]  Install into project-local skill directories (default: .)
  --link           Symlink from local checkout instead of copying (dev mode)
  --uninstall      Remove installed ai-native-garden skill from selected targets
  --dry-run        Print planned actions without changing files
  -h, --help       Show this help
EOF
}

cleanup() {
  if [ -n "${TMP_DIR}" ] && [ -d "${TMP_DIR}" ]; then
    rm -rf "${TMP_DIR}"
  fi
}
trap cleanup EXIT INT TERM

while [ "$#" -gt 0 ]; do
  case "$1" in
    --agent)
      [ "$#" -ge 2 ] || { echo "Error: --agent requires a value" >&2; exit 2; }
      AGENTS="$2"
      shift 2
      ;;
    --all)
      AGENTS="all"
      shift
      ;;
    --project)
      MODE="project"
      if [ "$#" -ge 2 ] && [ "${2#-}" = "$2" ]; then
        PROJECT_DIR="$2"
        shift 2
      else
        shift
      fi
      ;;
    --link)
      USE_LINK=1
      shift
      ;;
    --with-rust)
      WITH_RUST=1
      shift
      ;;
    --uninstall)
      UNINSTALL=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

resolve_source() {
  script_path="${0:-}"
  if [ -n "${script_path}" ] && [ -f "${script_path}" ]; then
    script_dir="$(CDPATH= cd -- "$(dirname -- "${script_path}")" && pwd)"
    if [ -f "${script_dir}/SKILL.md" ] && [ -d "${script_dir}/scripts" ]; then
      SOURCE_DIR="${script_dir}"
      return
    fi
  fi

  if [ -f "./SKILL.md" ] && [ -d "./scripts" ]; then
    SOURCE_DIR="$(pwd)"
    return
  fi

  if [ "${USE_LINK}" -eq 1 ]; then
    echo "Error: --link requires running inside a local ai-native-garden checkout" >&2
    exit 2
  fi

  if [ "${DRY_RUN}" -eq 1 ]; then
    SOURCE_DIR="<remote:${REPO_SLUG}>"
    return
  fi

  TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/ai-native-garden.XXXXXX")"
  if command -v git >/dev/null 2>&1; then
    git clone --depth 1 --quiet "${REPO_URL}" "${TMP_DIR}/repo"
    SOURCE_DIR="${TMP_DIR}/repo"
  elif command -v curl >/dev/null 2>&1 && command -v tar >/dev/null 2>&1; then
    curl -fsSL "https://github.com/${REPO_SLUG}/archive/refs/heads/main.tar.gz" | tar -xz -C "${TMP_DIR}"
    SOURCE_DIR="${TMP_DIR}/${SKILL_NAME}-main"
  else
    echo "Error: git or curl+tar is required to fetch ${REPO_SLUG}" >&2
    exit 2
  fi
}

global_dir_for() {
  case "$1" in
    antigravity) printf '%s\n' "${HOME}/.gemini/config/skills" ;;
    agents)      printf '%s\n' "${HOME}/.agents/skills" ;;
    claude)      printf '%s\n' "${HOME}/.claude/skills" ;;
    codex)       printf '%s\n' "${HOME}/.codex/skills" ;;
    cursor)      printf '%s\n' "${HOME}/.cursor/skills" ;;
    gemini)      printf '%s\n' "${HOME}/.gemini/skills" ;;
    opencode)    printf '%s\n' "${HOME}/.config/opencode/skills" ;;
    windsurf)    printf '%s\n' "${HOME}/.codeium/windsurf/skills" ;;
    cline)       printf '%s\n' "${HOME}/.cline/skills" ;;
    roo)         printf '%s\n' "${HOME}/.roo/skills" ;;
    kiro)        printf '%s\n' "${HOME}/.kiro/skills" ;;
    *)           return 1 ;;
  esac
}

project_dir_for() {
  base="$2"
  case "$1" in
    antigravity) printf '%s\n' "${base}/.gemini/skills" ;;
    agents)      printf '%s\n' "${base}/.agents/skills" ;;
    claude)      printf '%s\n' "${base}/.claude/skills" ;;
    codex)       printf '%s\n' "${base}/.codex/skills" ;;
    cursor)      printf '%s\n' "${base}/.cursor/skills" ;;
    gemini)      printf '%s\n' "${base}/.gemini/skills" ;;
    opencode)    printf '%s\n' "${base}/.opencode/skills" ;;
    windsurf)    printf '%s\n' "${base}/.windsurf/skills" ;;
    cline)       printf '%s\n' "${base}/.cline/skills" ;;
    roo)         printf '%s\n' "${base}/.roo/skills" ;;
    kiro)        printf '%s\n' "${base}/.kiro/skills" ;;
    *)           return 1 ;;
  esac
}

agent_detected() {
  a="$1"
  if [ "${MODE}" = "project" ]; then
    d="$(project_dir_for "${a}" "${PROJECT_DIR}")"
    p="$(dirname "${d}")"
    [ "${a}" = "agents" ] || [ -d "${d}" ] || [ -d "${p}" ]
    return
  fi

  d="$(global_dir_for "${a}")"
  p="$(dirname "${d}")"
  if [ -d "${d}" ] || [ -d "${p}" ]; then
    return 0
  fi
  case "${a}" in
    antigravity) [ -d "${HOME}/.gemini/antigravity" ] ;;
    gemini)      command -v gemini >/dev/null 2>&1 ;;
    opencode)    [ -d "/Applications/OpenCode.app" ] || command -v opencode >/dev/null 2>&1 ;;
    claude)      command -v claude >/dev/null 2>&1 ;;
    codex)       command -v codex >/dev/null 2>&1 ;;
    cursor)      [ -d "/Applications/Cursor.app" ] || command -v cursor >/dev/null 2>&1 ;;
    *)           return 1 ;;
  esac
}

ALL_AGENTS="antigravity agents claude codex cursor gemini opencode windsurf cline roo kiro"

select_targets() {
  if [ "${AGENTS}" = "all" ]; then
    printf '%s\n' "${ALL_AGENTS}"
    return
  fi

  if [ "${AGENTS}" = "auto" ]; then
    found=""
    for a in ${ALL_AGENTS}; do
      if agent_detected "${a}"; then
        found="${found} ${a}"
      fi
    done
    if [ -z "${found}" ]; then
      found="agents"
    fi
    printf '%s\n' "${found# }"
    return
  fi

  parsed="$(printf '%s' "${AGENTS}" | tr ',' ' ')"
  for a in ${parsed}; do
    if ! global_dir_for "${a}" >/dev/null 2>&1; then
      echo "Error: unknown agent '${a}'. Valid: ${ALL_AGENTS}" >&2
      exit 2
    fi
  done
  printf '%s\n' "${parsed}"
}

copy_payload() {
  dest="$1"
  rm -rf "${dest}"
  mkdir -p "${dest}"
  cp "${SOURCE_DIR}/SKILL.md" "${dest}/SKILL.md"
  [ -f "${SOURCE_DIR}/LICENSE" ] && cp "${SOURCE_DIR}/LICENSE" "${dest}/LICENSE"
  if [ -d "${SOURCE_DIR}/references" ]; then
    cp -R "${SOURCE_DIR}/references" "${dest}/references"
  fi
  if [ -d "${SOURCE_DIR}/scripts" ]; then
    mkdir -p "${dest}/scripts"
    cp "${SOURCE_DIR}/scripts/audit-slop.py" "${dest}/scripts/audit-slop.py"
    if [ -d "${SOURCE_DIR}/scripts/garden_audit" ]; then
      cp -R "${SOURCE_DIR}/scripts/garden_audit" "${dest}/scripts/garden_audit"
    fi
    find "${dest}/scripts" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find "${dest}/scripts" -type f -name "*.pyc" -delete 2>/dev/null || true
    chmod +x "${dest}/scripts/audit-slop.py"
  fi
  if [ -f "${SOURCE_DIR}/hooks/garden_hook.py" ]; then
    mkdir -p "${dest}/hooks"
    cp "${SOURCE_DIR}/hooks/garden_hook.py" "${dest}/hooks/garden_hook.py"
    chmod +x "${dest}/hooks/garden_hook.py"
  fi
}

is_managed_satellite() {
  sat_dest="$1"
  sat="$2"
  if [ -f "${sat_dest}/.garden-managed" ]; then
    return 0
  fi
  if [ -L "${sat_dest}" ]; then
    target="$(readlink "${sat_dest}" 2>/dev/null || true)"
    case "${target}" in
      *"/skills/${sat}"|*"ai-native-garden"*) return 0 ;;
    esac
  fi
  return 1
}

install_satellites() {
  base_dir="$1"
  agent="$2"
  for sat in ${SATELLITES}; do
    sat_dest="${base_dir}/${sat}"
    if [ "${UNINSTALL}" -eq 1 ]; then
      if [ "${DRY_RUN}" -eq 1 ]; then
        printf '[dry-run] remove %s (%s)\n' "${sat_dest}" "${agent}"
      elif [ -e "${sat_dest}" ] || [ -L "${sat_dest}" ]; then
        if is_managed_satellite "${sat_dest}" "${sat}"; then
          rm -rf "${sat_dest}"
        else
          printf '  preserved %-11s %s (not managed by ai-native-garden)\n' "${agent}" "${sat_dest}" >&2
        fi
      fi
      continue
    fi
    sat_src="${SOURCE_DIR}/skills/${sat}"
    if [ "${DRY_RUN}" -eq 1 ]; then
      action="copy"
      [ "${USE_LINK}" -eq 1 ] && action="link"
      printf '[dry-run] %s %-12s -> %s\n' "${action}" "${agent}" "${sat_dest}"
      continue
    fi
    if [ -f "${sat_src}/SKILL.md" ]; then
      if [ -e "${sat_dest}" ] || [ -L "${sat_dest}" ]; then
        if ! is_managed_satellite "${sat_dest}" "${sat}"; then
          printf '  preserved %-11s %s (existing unmanaged directory)\n' "${agent}" "${sat_dest}" >&2
          continue
        fi
        rm -rf "${sat_dest}"
      fi
      if [ "${USE_LINK}" -eq 1 ]; then
        ln -s "${sat_src}" "${sat_dest}"
      else
        mkdir -p "${sat_dest}"
        cp "${sat_src}/SKILL.md" "${sat_dest}/SKILL.md"
        printf 'ai-native-garden %s\n' "${VERSION}" > "${sat_dest}/.garden-managed"
      fi
    fi
  done
}

install_one() {
  agent="$1"
  if [ "${MODE}" = "project" ]; then
    base_dir="$(project_dir_for "${agent}" "${PROJECT_DIR}")"
  else
    base_dir="$(global_dir_for "${agent}")"
  fi
  dest="${base_dir}/${SKILL_NAME}"

  if [ "${UNINSTALL}" -eq 1 ]; then
    if [ "${DRY_RUN}" -eq 1 ]; then
      printf '[dry-run] remove %s (%s)\n' "${dest}" "${agent}"
    elif [ -e "${dest}" ] || [ -L "${dest}" ]; then
      rm -rf "${dest}"
      printf '  removed  %-12s %s\n' "${agent}" "${dest}"
    else
      printf '  absent   %-12s %s\n' "${agent}" "${dest}"
    fi
    install_satellites "${base_dir}" "${agent}"
    return
  fi

  if [ "${DRY_RUN}" -eq 1 ]; then
    action="copy"
    [ "${USE_LINK}" -eq 1 ] && action="link"
    printf '[dry-run] %s %-12s -> %s\n' "${action}" "${agent}" "${dest}"
    install_satellites "${base_dir}" "${agent}"
    return
  fi

  mkdir -p "${base_dir}"
  if [ "${USE_LINK}" -eq 1 ]; then
    rm -rf "${dest}"
    ln -s "${SOURCE_DIR}" "${dest}"
    printf '  linked   %-12s %s -> %s\n' "${agent}" "${dest}" "${SOURCE_DIR}"
  else
    copy_payload "${dest}"
    printf '  installed %-11s %s\n' "${agent}" "${dest}"
  fi
  install_satellites "${base_dir}" "${agent}"
}

rust_target() {
  os="$(uname -s 2>/dev/null || printf unknown)"
  arch="$(uname -m 2>/dev/null || printf unknown)"
  case "${os}:${arch}" in
    Darwin:arm64|Darwin:aarch64) printf 'aarch64-apple-darwin\n' ;;
    Darwin:x86_64)               printf 'x86_64-apple-darwin\n' ;;
    Linux:x86_64)                printf 'x86_64-unknown-linux-gnu\n' ;;
    Linux:aarch64|Linux:arm64)   printf 'aarch64-unknown-linux-gnu\n' ;;
    *)                           return 1 ;;
  esac
}

verify_sha256() {
  archive="$1"
  sumfile="$2"
  expected="$(awk '{print $1}' "${sumfile}" 2>/dev/null || true)"
  [ -n "${expected}" ] || return 1
  if command -v sha256sum >/dev/null 2>&1; then
    actual="$(sha256sum "${archive}" | awk '{print $1}')"
  elif command -v shasum >/dev/null 2>&1; then
    actual="$(shasum -a 256 "${archive}" | awk '{print $1}')"
  else
    return 1
  fi
  [ "${actual}" = "${expected}" ]
}

install_rust_binary() {
  bin_dest="${BIN_DIR}/garden-audit"
  if [ "${UNINSTALL}" -eq 1 ]; then
    if [ "${DRY_RUN}" -eq 1 ]; then
      printf '[dry-run] remove rust-bin    %s\n' "${bin_dest}"
    elif [ -e "${bin_dest}" ] || [ -L "${bin_dest}" ]; then
      rm -f "${bin_dest}"
      printf '  removed  %-12s %s\n' "rust-bin" "${bin_dest}"
    else
      printf '  absent   %-12s %s\n' "rust-bin" "${bin_dest}"
    fi
    return
  fi

  if [ "${DRY_RUN}" -eq 1 ]; then
    printf '[dry-run] install %-10s -> %s\n' "rust-bin" "${bin_dest}"
    return
  fi

  mkdir -p "${BIN_DIR}"
  local_bin="${SOURCE_DIR}/rust/target/release/garden-audit"
  if [ -x "${local_bin}" ]; then
    cp "${local_bin}" "${bin_dest}.tmp"
    chmod +x "${bin_dest}.tmp"
    mv "${bin_dest}.tmp" "${bin_dest}"
    printf '  installed %-11s %s (local build)\n' "rust-bin" "${bin_dest}"
    return
  fi

  if target="$(rust_target)" && command -v curl >/dev/null 2>&1 && command -v tar >/dev/null 2>&1; then
    tag="${GARDEN_RELEASE_TAG:-v${VERSION}}"
    dl_dir="$(mktemp -d "${TMPDIR:-/tmp}/garden-bin.XXXXXX")"
    base_url="https://github.com/${REPO_SLUG}/releases/download/${tag}"
    archive="${dl_dir}/garden-audit-${target}.tar.gz"
    sumfile="${archive}.sha256"
    if curl -fsSL "${base_url}/garden-audit-${target}.tar.gz" -o "${archive}" 2>/dev/null \
      && curl -fsSL "${base_url}/garden-audit-${target}.tar.gz.sha256" -o "${sumfile}" 2>/dev/null \
      && verify_sha256 "${archive}" "${sumfile}" \
      && tar -xzf "${archive}" -C "${dl_dir}" 2>/dev/null \
      && [ -f "${dl_dir}/garden-audit" ]; then
      cp "${dl_dir}/garden-audit" "${bin_dest}.tmp"
      chmod +x "${bin_dest}.tmp"
      mv "${bin_dest}.tmp" "${bin_dest}"
      rm -rf "${dl_dir}"
      printf '  installed %-11s %s (%s %s verified)\n' "rust-bin" "${bin_dest}" "${target}" "${tag}"
      return
    fi
    rm -rf "${dl_dir}"
  fi

  if [ -f "${SOURCE_DIR}/rust/Cargo.toml" ] && command -v cargo >/dev/null 2>&1; then
    cargo build --release --manifest-path "${SOURCE_DIR}/rust/Cargo.toml"
    cp "${local_bin}" "${bin_dest}.tmp"
    chmod +x "${bin_dest}.tmp"
    mv "${bin_dest}.tmp" "${bin_dest}"
    printf '  installed %-11s %s (cargo build)\n' "rust-bin" "${bin_dest}"
    return
  fi

  printf '  skipped  %-12s no verified prebuilt release or cargo found (using zero-dep Python engine)\n' "rust-bin" >&2
}

main() {
  if [ "${UNINSTALL}" -eq 0 ]; then
    resolve_source
  fi
  targets="$(select_targets)"

  if [ "${UNINSTALL}" -eq 1 ]; then
    printf 'ai-native-garden · Uninstalling (%s)\n' "${MODE}"
  else
    printf 'ai-native-garden · Installing (%s) from %s\n' "${MODE}" "${SOURCE_DIR}"
  fi

  count=0
  for agent in ${targets}; do
    install_one "${agent}"
    count=$((count + 1))
  done

  if [ "${WITH_RUST}" -eq 1 ]; then
    install_rust_binary
  fi

  if [ "${UNINSTALL}" -eq 0 ] && [ "${DRY_RUN}" -eq 0 ]; then
    printf '\nDone (%s target(s)). Trigger in any agent:\n' "${count}"
    printf '  "用 ai-native-garden 体检并改造这个仓库"\n'
    printf '  "Audit and garden this repository with ai-native-garden"\n'
  fi
}

main
