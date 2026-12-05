#!/bin/bash
# Blocks dangerous bash operations before they run.
# Claude Code sends the PreToolUse payload as JSON on stdin (the command is tool_input.command,
# the session's working directory is cwd).
# Exit code 2 = block the command and show the stderr message to Claude.
# Anything this script cannot read lets the command through (fail-open): a guard that breaks
# every Bash call is worse than no guard. Tests: python3 cortex/hooks/test_claude_hooks.py
#
# Branch guard: the main checkout stays on main and each worktree stays on its own
# branch. On 10/11/2026 a fix session ran `git checkout -b` in the main checkout and carried another
# session's work with it, so the guard now reads where a command runs, not only what it says.
# It acts only inside this hook's own repo (same git common dir as CLAUDE_PROJECT_DIR).
# Needs git 2.31 or later (`rev-parse --path-format=absolute`); on an older git the branch guard
# is silently off and only the pattern list above it runs (known gap: cortex/hooks/RULES.md).
# Heredoc bodies are text, not commands; `bash -c`, `sh -c` and `eval` scripts are read as
# commands; `env -i`, `timeout 5`, `nice -n 5`, `xargs -n 1` and their options are skipped; a
# subshell's `cd` ends with the subshell. A backtick separates like `;`, `\<newline>` joins the line,
# and `cd -` with no earlier `cd` leaves an unknown place, read as the main checkout. In the main
# checkout `git branch -m/-M/-d/-D`, `git update-ref` and a writing `git symbolic-ref` count as moves,
# and `git stash pop|apply|branch`, `git read-tree -u` and a restore from a revision off main's line
# (`restore --source=<rev>`, `checkout <rev> -- <path>`) are refused; `cd -`'s refusal says why.
# The force push and the raw-disk writes are read per parsed command (quoted text and heredoc
# bodies never match), with `--force*`, a `-…f` flag and a `+refspec` refused, and a redirect to a
# disk or a `dd … of=<disk>` refused whatever its quotes; for these two, a `$(…)` or backtick
# inside double quotes or an unquoted heredoc body is read as the command it runs. sudo's `-h`, `-a` and `-c` are read both
# as a flag and as taking a value, and a command refused either way is refused.

HOOK_INPUT="$(cat)" python3 - <<'PY'
import json
import os
import re
import shlex
import subprocess
import sys

try:
    payload = json.loads(os.environ.get('HOOK_INPUT', ''))
    command = payload['tool_input']['command']
except (ValueError, KeyError, TypeError):
    sys.exit(0)

if not isinstance(command, str):
    sys.exit(0)

END = r'(?=\s|$|[;&|)"\'])'
# A whole disk on Linux or macOS. `dd … of=<disk>` writes one too: only the redirect was read
# until the F32 review (16/11/2026), though CLAUDE.md said the guard blocks raw-disk writes.
RAW_DISK = r'(sd[a-z]|hd[a-z]|vd[a-z]|xvd[a-z]|nvme\d|mmcblk\d|r?disk\d)'
DISK = '/dev/' + RAW_DISK

# Each entry: (what the message names, pattern). `rm -rf /` must not match `rm -rf /tmp/x`,
# so the root and home forms only match when nothing but `/`, `/*` or `~/` follows.
# The force push and the raw-disk writes are not patterns: they are read per parsed command
# (`danger`, below). As text patterns they spanned quotes and newlines and refused a heredoc that
# mentioned a push and a later `-f`, or a commit message naming `of=/dev/sda` (16/11/2026); they
# stay only as the fallback for a command shlex cannot split (an optional quote: `of='/dev/sda'`).
BLOCKED = [
    ('rm -rf /', r'\brm\s+-[a-zA-Z]*[rR][a-zA-Z]*\s+(--no-preserve-root\s+)?/\*?' + END),
    ('rm -rf ~', r'\brm\s+-[a-zA-Z]*[rR][a-zA-Z]*\s+~/?\*?' + END),
    ('drop table', r'(?i)\bdrop\s+table\b'),
]
TEXT_FALLBACK = [
    ('git push --force',
     r'\bgit\b[^;&|]*\bpush\b[^;&|]*\s(--force\S*|-[a-zA-Z]*f[a-zA-Z]*|\+\S+)' + END),
    ('> /dev/sda', r'>\s*[\'"]?' + DISK),
    ('dd of=/dev/sda', r'\bof=[\'"]?' + DISK),
]


def refuse(label):
    print(f'BLOCKED: Dangerous command pattern detected: {label}', file=sys.stderr)
    sys.exit(2)


for label, pattern in BLOCKED:
    if re.search(pattern, command):
        refuse(label)


# ---- Branch guard -----------------------------------------------------------------------------

# The backtick separates too: ``echo `git commit` `` runs the commit (an unquoted one only; inside
# double quotes the substitution is read as text, like the rest of a quoted argument).
SEPARATOR = re.compile(r'\|\||&&|;;|\|&|[;&|()\n`]')
PUNCTUATION = ';&|()\n`'
SHELLS = {'bash', 'sh', 'zsh', 'dash', 'ksh'}


def drop_heredoc_bodies(text):
    """Remove each heredoc body (the lines after `<<[-]['"]WORD['"]` up to the `WORD` line).

    A body is text written to a file, not commands: a doc quoting `git switch main` was refused.
    The body stays when the command reading it is a shell (`bash <<EOF`), or when no line closes it.
    """
    lines = text.split('\n')
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        pending, quote, j = [], None, 0
        while j < len(line):
            ch = line[j]
            if quote:
                if ch == '\\' and quote == '"':
                    j += 1
                elif ch == quote:
                    quote = None
            elif ch in '\'"':
                quote = ch
            elif ch == '\\':
                j += 1
            elif line.startswith('<<', j) and not line.startswith('<<<', j):
                m = re.match(r'<<(-?)\s*([\'"]?)([A-Za-z_][A-Za-z0-9_]*)\2', line[j:])
                if m:
                    pending.append((m.group(3), m.group(1) == '-'))
                    j += m.end() - 1
            j += 1
        first = line.split()[0] if line.split() else ''
        if not pending or os.path.basename(first) in SHELLS:
            continue
        for word, strip_tabs in pending:
            end = next((k for k in range(i, len(lines))
                        if (lines[k].lstrip('\t') if strip_tabs else lines[k]) == word), None)
            if end is None:
                return '\n'.join(out + lines[i:])
            i = end + 1
    return '\n'.join(out)


def tokens(text):
    """Words and separators, honouring quotes. A separator comes out as ('sep', '&&') and the like."""
    # `\<newline>` is a line continuation: the shell drops both, so `git commit\` + newline + ` -m x`
    # is one `commit` word, not `commit` glued to a newline.
    text = drop_heredoc_bodies(text).replace('\\\n', '')
    lexer = shlex.shlex(text, posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace = ' \t\r'
    lexer.whitespace_split = True
    # shlex ends the line at any `#`, bash only at one that starts a word: `echo a#b; git commit` hid
    # the commit. With no comment character a real comment is read as words, which can only block more.
    lexer.commenters = ''
    for token in lexer:
        if token and set(token) <= set(PUNCTUATION):
            for sep in SEPARATOR.findall(token):
                yield ('sep', sep)
        else:
            yield ('word', token)


def simple_commands(text):
    """(words, separator before, separator after) per simple command, plus ('(',) and (')',) marks."""
    current, before = [], None
    for kind, value in tokens(text):
        if kind == 'word':
            current.append(value)
            continue
        if current:
            yield current, before, value
            current = []
        if value in '()':
            yield value
            before = None
        else:
            before = value
    if current:
        yield current, before, None


# Shell words that can stand before a command (`if true; then git commit`).
KEYWORDS = {'if', 'then', 'elif', 'else', 'while', 'until', 'do', '!', '{', 'command', 'exec',
            'rtk', 'proxy', 'nohup'}
ASSIGNMENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*=')
# Per wrapper: options that take the next word as their value. Any other `-x` is a flag.
WRAPPER_VALUE_OPTIONS = {
    'env': {'-u', '--unset', '-C', '--chdir', '-S', '--split-string', '-P'},
    'nice': {'-n', '--adjustment'},
    'time': {'-f', '--format', '-o', '--output'},
    'timeout': {'-s', '--signal', '-k', '--kill-after'},
    'xargs': {'-I', '-i', '-n', '-L', '-l', '-P', '-d', '-E', '-e', '-s', '-a', '--arg-file',
              '--delimiter', '--max-args', '--max-lines', '--max-procs', '--max-chars', '--replace'},
    # `sudo`/`doas` run the rest as another user: a force push behind them is still one (the
    # per-command reader let `sudo git push -f` through until the F31 review, 16/11/2026). `-h`
    # takes a host as sudo reads it (`-h host`, `-hhost`); a bare `-h` is help and runs nothing.
    'sudo': {'-u', '--user', '-g', '--group', '-h', '--host', '-p', '--prompt', '-C',
             '-a', '--auth-type', '-c', '--login-class',
             '--close-from', '-r', '--role', '-t', '--type', '-U', '--other-user', '-D', '--chdir',
             '-R', '--chroot', '-T', '--command-timeout'},
    'doas': {'-u', '-C', '-a'},
}
# `ssh [options] host <command words>`: the words are a script the remote shell runs.
SSH_VALUE_OPTIONS = {'-' + c for c in 'BbcDEeFIiJLlmOopQRSWw'}
CHDIR_OPTIONS = {'env': ('-C', '--chdir'), 'sudo': ('-D', '--chdir')}


def option_value(word, words, i, takes_value):
    """Read one option at `words[i]` the way getopt does: (name, value, next index).

    In a `-abc` cluster the first letter that takes a value takes the rest of the word, or the
    next word when nothing is left (`-iu X`, `-uX`); a `--name=value` carries its own.
    """
    if word.startswith('--'):
        name = word.split('=', 1)[0]
        if '=' in word:
            return name, word.split('=', 1)[1], i + 1
        if name in takes_value:
            return name, words[i + 1] if i + 1 < len(words) else None, i + 2
        return name, None, i + 1
    for k, letter in enumerate(word[1:]):
        name = '-' + letter
        if name in takes_value:
            rest = word[2 + k:]
            if rest:
                return name, rest, i + 1
            return name, words[i + 1] if i + 1 < len(words) else None, i + 2
    return word, None, i + 1


# sudo options that are read both ways: with a value (`-h host`, `-hhost`) and as a bare flag
# (`-h` is also help). Made value-taking by the F32 fix, they let `sudo -h git push -f` through,
# the `git` read as a host (F33 review); every check now runs on both readings and refuses if
# either does, so nothing refused before or after that fix is allowed.
SUDO_EITHER_WAY = {'-h', '-a', '--auth-type', '-c', '--login-class'}


def readings(words, cwd):
    """Each distinct (words, cwd) a simple command can run as once its prefix is stripped."""
    first = strip_prefix(words, cwd)
    second = strip_prefix(words, cwd, flags=SUDO_EITHER_WAY)
    return [first] if second == first else [first, second]


def strip_prefix(words, cwd, flags=frozenset()):
    """Drop `VAR=x`, `rtk`, `env -i`, `timeout 5`, `sudo -u bob` and the like in front of the real
    command.

    Returns (words, cwd): `env -C <dir>` and `sudo -D <dir>` move the place the command runs.
    """
    while words:
        head = os.path.basename(words[0])
        if words[0] in KEYWORDS or ASSIGNMENT.match(words[0]):
            words = words[1:]
            continue
        if head not in WRAPPER_VALUE_OPTIONS:
            return words, cwd
        takes_value, i = WRAPPER_VALUE_OPTIONS[head] - (flags if head == 'sudo' else set()), 1
        while i < len(words):
            word = words[i]
            if word == '--':
                i += 1
                break
            if head == 'env' and (word == '-' or ASSIGNMENT.match(word)):
                i += 1
                continue
            if not word.startswith('-') or word == '-':
                break
            name, value, i = option_value(word, words, i, takes_value)
            if name in CHDIR_OPTIONS.get(head, ()) and value:
                cwd = resolve(cwd, value)
            if head == 'env' and name in ('-S', '--split-string') and value:
                words = shlex.split(value) + words[i:]
                i = 0
                break
        if head == 'timeout' and i < len(words):
            i += 1  # the duration
        words = words[i:]
    return words, cwd


def git_place(directory):
    """(git dir, common dir, branch) of a directory, or None when it is not in a repo.

    `--path-format=absolute` needs git 2.31 or later; below it the call fails and the guard is off.
    """
    try:
        out = subprocess.run(
            ['git', '-C', directory, 'rev-parse', '--path-format=absolute',
             '--git-dir', '--git-common-dir', '--abbrev-ref', 'HEAD'],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    lines = out.stdout.split('\n')
    if out.returncode != 0 or len(lines) < 3:
        return None
    return os.path.realpath(lines[0]), os.path.realpath(lines[1]), lines[2]


def git_ok(directory, *args):
    try:
        return subprocess.run(['git', '-C', directory, *args], capture_output=True,
                              timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def is_path(directory, name):
    """A name git reads as a file, not a revision: not a commit, and on disk or in the index.

    In an unknown place (None) nothing is a path, so the command is read as a branch move.
    """
    if directory is None:
        return False
    if git_ok(directory, 'rev-parse', '--verify', '--quiet', name + '^{commit}'):
        return False
    return os.path.exists(resolve(directory, name)) or git_ok(
        directory, 'ls-files', '--error-unmatch', '--', name)


def resolve(base, path):
    """`path` from `base`; None (unknown) when the base is unknown and the path relative."""
    path = os.path.expanduser(path)
    if base is None and not os.path.isabs(path):
        return None
    return os.path.normpath(os.path.join(base or '/', path))


def git_parts(words):
    """For `git [global options] <sub> <args>`: (directory from -C or None, sub, args)."""
    directory, i = None, 1
    while i < len(words):
        word = words[i]
        if word == '-C' and i + 1 < len(words):
            directory, i = words[i + 1], i + 2
        elif word in ('-c', '--git-dir', '--work-tree', '--namespace') and i + 1 < len(words):
            i += 2
        elif word.startswith('-'):
            i += 1
        else:
            return directory, word, words[i + 1:]
    return directory, None, []


CREATE_FLAGS = {'-b', '-B', '-c', '-C', '--orphan', '--detach', '--create', '--force-create'}


def switch_target(sub, args, cwd):
    """The branch a checkout/switch moves to: a name, '' for a new or unnamed one, None for a path form."""
    if '--' in args and args.index('--') < len(args) - 1:
        return None
    if any(a in ('-p', '--patch') for a in args):
        return None
    if any(a in CREATE_FLAGS or a.startswith(('--orphan=', '--detach')) for a in args):
        return ''
    positional = [a for a in args if a != '--' and (a == '-' or not a.startswith('-'))]
    if not positional:
        return None
    if sub == 'checkout':
        if len(positional) > 1:
            return None  # <tree-ish> <path>: restores files, HEAD does not move
        if positional[0] != '-' and is_path(cwd, positional[0]):
            return None  # `git checkout file.php`, also when the file was deleted on disk
    return '' if positional[0] == '-' else positional[0]


def positionals(args, takes_value=()):
    out, i = [], 0
    while i < len(args):
        if args[i] == '--':
            return out + args[i + 1:]
        if args[i] in takes_value:
            i += 2
            continue
        if not args[i].startswith('-'):
            out.append(args[i])
        i += 1
    return out


SEQUENCE_ENDS = {'--abort', '--quit', '--show-current-patch'}
REBASE_VALUES = {'--onto', '-s', '--strategy', '-X', '--strategy-option', '-x', '--exec'}


def rebase_branch(args):
    """The branch `git rebase <upstream> <branch>` checks out first, or None."""
    rest = positionals(args, REBASE_VALUES)
    return rest[1] if len(rest) > 1 else None


def moves_main(sub, args, cwd):
    """True when a command rewrites or moves the branch the main checkout holds."""
    if sub in ('merge', 'cherry-pick', 'revert', 'rebase', 'am'):
        return not any(a in SEQUENCE_ENDS for a in args)
    if sub == 'commit':
        return True
    if sub == 'reset':
        if any(a in ('-p', '--patch') for a in args):
            return False
        if any(a in ('--hard', '--keep', '--merge') for a in args):
            return True
        if '--' in args:
            return False
        rest = positionals(args)
        return len(rest) == 1 and rest[0] not in ('HEAD', '@') and not is_path(cwd, rest[0])
    if sub == 'pull':
        rebase = [a for a in args if a in ('-r', '--no-ff') or a.startswith('--rebase')]
        if any(a not in ('--rebase=false', '--no-rebase') for a in rebase):
            return True
        refs = positionals(args, {'-s', '--strategy', '-X', '--strategy-option', '--depth'})
        return any(r not in ('main', 'refs/heads/main') for r in refs[1:])
    if sub == 'branch':
        # Force, rename and delete move or drop a branch; listing and `--show-current` read.
        return any(a in ('--force', '--move', '--delete') or re.match(r'^-[a-zA-Z]*[fmMdD]', a)
                   for a in args)
    if sub == 'update-ref':
        return True  # writes (or with -d drops) a ref, whatever its arguments
    if sub == 'symbolic-ref':
        # `git symbolic-ref HEAD` reads; a second name points HEAD elsewhere, -d drops it.
        deletes = any(a in ('-d', '--delete') for a in args)
        return deletes or len(positionals(args, {'-m'})) > 1
    return False


GUARDED = {'commit', 'merge', 'cherry-pick', 'revert', 'rebase', 'am', 'reset', 'pull',
           'checkout', 'switch', 'branch', 'update-ref', 'symbolic-ref', 'stash', 'read-tree',
           'restore'}
MAX_DEPTH = 4


def nested_script(words):
    """The script of `bash -c '<script>'`, `sh -lc …` or `eval …`, else None."""
    head = os.path.basename(words[0])
    if head == 'eval':
        return ' '.join(words[1:])
    if head not in SHELLS:
        return None
    i = 1
    while i < len(words):
        word = words[i]
        if word in ('-o', '+o', '-O', '+O'):
            i += 2  # `bash -o pipefail -c …`
            continue
        if not word.startswith(('-', '+')):
            return None
        if not word.startswith('--') and 'c' in word[1:]:
            return words[i + 1] if i + 1 < len(words) else None
        i += 1
    return None


PUSH_VALUE_OPTIONS = {'--push-option', '--receive-pack', '--exec'}


def is_force(args):
    """`git push` arguments that overwrite the remote: `--force*`, a `-…f` cluster, a `+refspec`.

    The value of `-o`/`--push-option` is not a refspec: `git push -o +opt origin x` is no force.
    """
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == '--':
            return any(a.startswith('+') and len(a) > 1 for a in args[i + 1:])
        if arg.startswith('--force'):
            return True
        if arg.startswith('--'):
            i += 2 if arg in PUSH_VALUE_OPTIONS else 1
            continue
        if arg.startswith('-') and arg != '-':
            flags = arg[1:]
            cut = flags.find('o')  # `-o` takes the rest of the cluster, or the next word
            if 'f' in (flags if cut < 0 else flags[:cut]):
                return True
            i += 2 if cut == len(flags) - 1 else 1
            continue
        if arg.startswith('+') and len(arg) > 1:
            return True
        i += 1
    return False


def ssh_script(words):
    """The remote command of `ssh [options] host <words>`, joined as the remote shell reads it."""
    i = 1
    while i < len(words):
        word = words[i]
        if word == '--':
            i += 1
            break
        if not word.startswith('-'):
            break
        _, _, i = option_value(word, words, i, SSH_VALUE_OPTIONS)
    rest = words[i + 1:]
    return ' '.join(rest) if rest else None


def redirects_to_disk(words):
    """True when one simple command redirects its output to a whole disk.

    Read on the parsed words, so the shell's quotes are gone (`> '/dev/sda'` is the disk) and a
    quoted mention (`git commit -m 'x > /dev/sda'`) or a heredoc body is text, not a write.
    """
    for k, word in enumerate(words):
        nxt = words[k + 1] if k + 1 < len(words) else ''
        # `> /dev/sda`, `hi> /dev/sda`; a word with a space in it was a quoted argument, not a redirect.
        if re.search(r'>[>|]?$', word) and not re.search(r'\s', word) and re.match(DISK, nxt):
            return True
        # `>/dev/sda`, `1>/dev/sda`, `hi>/dev/sda`, `>>/dev/sda`
        if not re.search(r'\s', word) and re.search(r'>[>|]?' + DISK, word):
            return True
    return False


def dd_to_disk(words):
    """True for a `dd` word followed by `of=<disk>` (the quotes of `of='/dev/sda'` are gone once
    parsed). Any `dd` word, not only the head: `find … -exec dd of=/dev/sda` runs it too."""
    starts = [k for k, w in enumerate(words) if os.path.basename(w) == 'dd']
    return bool(starts) and any(re.match('of=' + DISK, w) for w in words[starts[0] + 1:])


def substitution_end(text, j):
    """The index just past the `)` closing the `$(` at `text[j]` (quotes inside honoured), or the
    end of the text when nothing closes it."""
    k, level, quote = j + 2, 1, None
    while k < len(text):
        ch = text[k]
        if quote:
            if ch == '\\' and quote == '"':
                k += 1
            elif ch == quote:
                quote = None
        elif ch in '\'"':
            quote = ch
        elif ch == '\\':
            k += 1
        elif ch == '(':
            level += 1
        elif ch == ')':
            level -= 1
            if level == 0:
                return k + 1
        k += 1
    return len(text)


def expanded_scripts(text, j=0, in_body=False):
    """The scripts of the `$(…)` and backtick substitutions in `text` that the shell runs although
    `tokens` reads them as text: inside double quotes, and inside an unquoted heredoc body (or
    the whole of `text` when `in_body`). Single-quoted text and a quoted-delimiter body stay inert.

    `echo "$(dd of=<disk>)"` passed the first per-command scan (F33 re-review, 16/11/2026).
    """
    scripts, quote, pending, line_start = [], '"' if in_body else None, [], 0
    while j < len(text):
        ch = text[j]
        if quote == '"':
            if ch == '\\':
                j += 2
                continue
            if ch == '"' and not in_body:
                quote = None
            elif text.startswith('$(', j):
                end = substitution_end(text, j)
                scripts.append(text[j + 2:end - 1] if text[end - 1:end] == ')' else text[j + 2:end])
                j = end
                continue
            elif ch == '`':
                end = text.find('`', j + 1)
                end = len(text) if end < 0 else end
                scripts.append(text[j + 1:end])
                j = end + 1
                continue
            j += 1
            continue
        if quote == "'":
            if ch == "'":
                quote = None
        elif ch in '\'"':
            quote = ch
        elif ch == '\\':
            j += 1
        elif text.startswith('<<', j) and not text.startswith('<<<', j):
            m = re.match(r'<<(-?)\s*([\'"]?)([A-Za-z_][A-Za-z0-9_]*)\2', text[j:])
            if m:
                pending.append((m.group(3), m.group(1) == '-', bool(m.group(2))))
                j += m.end() - 1
        elif ch == '\n' and pending:
            first = text[line_start:j].split()
            shell = bool(first) and os.path.basename(first[0]) in SHELLS
            pos = j + 1  # where the next body starts
            for word, strip_tabs, quoted in pending:
                k = pos
                while k < len(text):
                    nl = text.find('\n', k)
                    nl = len(text) if nl < 0 else nl
                    line = text[k:nl]
                    if (line.lstrip('\t') if strip_tabs else line) == word:
                        break
                    k = nl + 1
                if not quoted and not shell:  # a shell's body is parsed as commands already
                    scripts.extend(expanded_scripts(text[pos:k], in_body=True))
                nl = text.find('\n', k)
                pos = len(text) if nl < 0 or k >= len(text) else nl + 1
            pending = []
            j = line_start = pos
            continue
        elif ch == '\n':
            line_start = j + 1
        j += 1
    return scripts


def danger(text, depth=0):
    """The label of the first force push or raw-disk write in `text`, nested scripts too, or None."""
    if depth > MAX_DEPTH:
        return None
    for script in expanded_scripts(text):
        label = danger(script, depth + 1)
        if label:
            return label
    for item in simple_commands(text):
        if item in ('(', ')'):
            continue
        if redirects_to_disk(item[0]):
            return '> /dev/sda'
        if dd_to_disk(item[0]):
            return 'dd of=/dev/sda'
        for words, _ in readings(item[0], None):
            if not words:
                continue
            script = nested_script(words)
            if script is None and os.path.basename(words[0]) == 'ssh':
                script = ssh_script(words)  # runs on the remote host, but a force push all the same
                if script is None:
                    continue
            if script is not None:
                label = danger(script, depth + 1)
                if label:
                    return label
                continue
            if os.path.basename(words[0]) != 'git':
                continue
            _, sub, args = git_parts(words)
            if sub == 'push' and is_force(args):
                return 'git push --force'
    return None


def foreign_source(sub, args, directory):
    """The revision a `restore --source` or `checkout <rev> <path>` takes files from, when it is
    not main's own line (HEAD, main, origin/main and their ancestors), else None."""
    source = None
    if sub == 'restore':
        i = 0
        while i < len(args) and args[i] != '--':
            arg = args[i]
            if arg in ('-s', '--source'):
                source = args[i + 1] if i + 1 < len(args) else None
                i += 2
                continue
            if arg.startswith('--source='):
                source = arg.split('=', 1)[1]
            elif arg.startswith('-s') and len(arg) > 2:
                source = arg[2:]
            i += 1
    elif sub == 'checkout':
        before = args[:args.index('--')] if '--' in args else args
        named = [a for a in before if not a.startswith('-')]
        if '--' in args:
            source = named[0] if named else None
        elif len(named) > 1 and not is_path(directory, named[0]):
            source = named[0]  # `checkout a.php b.php` names two files, not a revision and a file
    if not source or MAIN_LINE.match(source):
        return None
    return source


MAIN_LINE = re.compile(r'^(HEAD|@|main|origin/main|refs/heads/main|refs/remotes/origin/main)([~^][0-9]*)*$')


def takes_other_work(sub, args, directory):
    """In the main checkout: a command that writes another revision's (or session's) work into
    main's tree without moving HEAD. The stash stack is shared by every worktree."""
    if sub == 'stash':
        return bool(args) and args[0] in ('pop', 'apply', 'branch')
    if sub == 'read-tree':
        return '-u' in args
    if sub in ('restore', 'checkout'):
        return foreign_source(sub, args, directory) is not None
    return False


def main_reason(action, directory):
    """The refusal for the main checkout; for an unknown place (None) it also says why."""
    reason = f'`{action}` in the main checkout'
    if directory is not None:
        return reason
    # The payload carries only the session's folder (`cwd`), never the shell's OLDPWD, and the
    # hook's own environment is Claude Code's, not the Bash tool's shell: nothing names that place.
    return (f'{reason}, read that way because `cd -` with no earlier `cd` in this command goes to '
            'the shell\'s previous folder, which this hook cannot see. Name the folder instead: '
            '`cd <absolute path>` or `git -C <path>`')


def check(words, cwd, project_common, depth):
    """A block reason for one simple command, or None."""
    for words, cwd in readings(words, cwd):
        reason = check_one(words, cwd, project_common, depth)
        if reason:
            return reason
    return None


def check_one(words, cwd, project_common, depth):
    """`check` for one reading of the command, its prefix already stripped."""
    if not words:
        return None
    tool = os.path.basename(words[0])

    script = nested_script(words)
    if script is not None:
        return walk(script, cwd, project_common, depth + 1)
    if tool == 'gh':
        if words[1:3] == ['pr', 'checkout']:
            action, sub, args, directory = 'gh pr checkout', 'switch', [''], cwd
        else:
            return None
    elif tool == 'git':
        directory, sub, args = git_parts(words)
        directory = resolve(cwd, directory) if directory else cwd
        if sub not in GUARDED:
            return None
        action = f'git {sub}'
    else:
        return None

    if directory is None:
        # `cd -` with no earlier `cd` in this command: the place is unknown, so the strictest
        # reading holds (the main checkout's) rather than letting the command through.
        branch, in_main = None, True
    else:
        place = git_place(directory)
        if place is None or place[1] != project_common:
            return None
        git_dir, common_dir, branch = place
        in_main = git_dir == common_dir

    if sub in ('checkout', 'switch'):
        target = '' if tool == 'gh' else switch_target(sub, args, directory)
        if target is None:
            # A path form restores files; in main only from main's own line (W148).
            if in_main and sub == 'checkout' and takes_other_work(sub, args, directory):
                return main_reason(f'{action} {foreign_source(sub, args, directory)} -- <path>', directory)
            return None
        if in_main:
            return main_reason(action, directory)
        if target != branch:
            return f'`{action}` would move this worktree off its branch `{branch}`'
        return None

    if not in_main:
        if sub == 'rebase':
            other = rebase_branch(args)
            if other is not None and other != branch:
                return f'`{action}` would move this worktree off its branch `{branch}`'
        return None
    if moves_main(sub, args, directory):
        return main_reason(action, directory)
    if takes_other_work(sub, args, directory):
        return main_reason(f'{action} {args[0]}' if sub == 'stash' else action, directory)
    return None


def walk(text, cwd, project_common, depth=0):
    """The first block reason in a command list, following `cd` the way the shell does."""
    if depth > MAX_DEPTH:
        return None
    stack, previous = [], None
    for item in simple_commands(text):
        if item == '(':
            stack.append((cwd, previous))
            continue
        if item == ')':
            cwd, previous = stack.pop() if stack else (cwd, previous)
            continue
        words, before, after = item
        if words[0] in ('cd', 'pushd') and len(words) > 1:
            # A `cd` in a pipeline or sent to the background runs in a subshell and moves nothing.
            if '|' not in (before, after) and after != '&' and before != '&':
                # `cd -` returns to the place before the last `cd`; with none in this command
                # that place is the shell's own, unknown here (None), not a folder named `-`.
                cwd, previous = (previous, cwd) if words[1] == '-' else (resolve(cwd, words[1]), cwd)
            continue
        reason = check(words, cwd, project_common, depth)
        if reason:
            return reason
    return None


def branch_guard():
    project = os.environ.get('CLAUDE_PROJECT_DIR')
    cwd = payload.get('cwd') if isinstance(payload, dict) else None
    cwd = cwd if isinstance(cwd, str) and cwd else os.getcwd()
    if not project:
        return None
    project_place = git_place(project)
    if project_place is None:
        return None
    try:
        return walk(command, cwd, project_place[1])
    except ValueError:
        return None  # unbalanced quotes: let it through, the shell will refuse it anyway


try:
    label = danger(command)
except ValueError:  # unbalanced quotes: the old text rules
    label = next((name for name, pattern in TEXT_FALLBACK if re.search(pattern, command)), None)
if label:
    refuse(label)

reason = branch_guard()
if reason:
    print(
        f'BLOCKED: {reason}. The main checkout stays on main and each worktree on its own branch, '
        'so parallel sessions never take each other\'s files. Work in a worktree under '
        '.claude/worktrees/ (`python3 scripts/worktree.py new <id>`, then enter it). File restores stay allowed: '
        '`git checkout -- <path>`, `git restore <path>`. If the main checkout is already off main, '
        'the owner types `! git switch main` (owner commands skip this hook).',
        file=sys.stderr,
    )
    sys.exit(2)

sys.exit(0)
PY
