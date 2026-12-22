# Instructions for agents working in this repository

Start with README.md, then docs/STATUS.md (assessment), docs/ROADMAP.md (plan
and current goal) and docs/FORMAT.md (format overview).

## The repository lives on a network drive

`/Volumes/Source/dvd-recovery` is an SMB share. On the Mac it is plain slow
IO. From the Cowork Linux VM (`device_bash`, mounted at
`$HOME/mnt/dvd-recovery`) it is also **not read-after-write coherent**, and
that has broken git and file edits before. Keep this in mind.

Observed failure modes (Dec 2026):
- A file written moments ago can read back **stale, empty or truncated**.
  `git add` once read a just-written `.git/index` as empty and wrote an index
  with 2 entries (every other file showed as deleted). A freshly written loose
  object was reported as **corrupt** although its bytes were fine a second
  later. `git log` right after `update-ref` said the branch had no commits.
- `sed -i` (write temp file + rename) leaves the file **missing** for a moment
  ("No such file or directory"), and can leave `.smbdelete*` placeholders.
- Porcelain `git commit` / `git rm -r` over thousands of files exceeds the
  180 s tool timeout. The killed process leaves `.git/index.lock` and a
  half-done operation.
- Deleting files runs at about **2–5 files/s**, even with parallelism.
  Recursive `rm` can fail with "Directory not empty" until the listing
  catches up; retry after a few seconds.
- Files written by `device_commit_files` can land with a **stale copy**
  if the container file was edited just before. Verify by staging back, or
  write files from `device_bash` instead.

Rules:
1. **Commit with a local index and plumbing**, never porcelain commit:
   ```sh
   export GIT_INDEX_FILE=$HOME/scratch/index   # local VM disk, not the share
   git read-tree HEAD                           # fresh copy of HEAD's index
   git add <paths>                              # or: git ls-files <gone paths> | git update-index --remove --stdin
   git diff --cached --name-status | cut -c1 | sort | uniq -c   # sanity check the counts!
   T=$(git write-tree); sleep 2
   C=$(git commit-tree $T -p HEAD -F msg.txt); sleep 2
   git update-ref refs/heads/master $C <old-HEAD>; sleep 2
   cp $GIT_INDEX_FILE .git/index.new && mv -f .git/index.new .git/index
   ```
   Then confirm with `git log --oneline -3` and `env -u GIT_INDEX_FILE git
   status --porcelain` (it may take a few seconds to settle).
2. **Always sanity-check staged counts** before committing. Thousands of
   unexpected `D` entries mean a stale index read: rebuild with
   `git read-tree HEAD`, never commit it.
3. If `.git/index.lock` exists and no git process is running (each
   `device_bash` call has its own process namespace, so a killed call's git is
   gone), remove the lock and rebuild the index as above.
4. **Edit files in place** with a short Python read-modify-write (`open(p,'w')`),
   not `sed -i`. Write new files with a heredoc from `device_bash`.
5. Keep each command under the 180 s timeout. Split bulk operations, prefer
   `git update-index --stdin` over `git rm`, and never `git add -A` on the whole
   tree (`outputs/` holds many GB).
6. Never stage `.smbdelete*` files (they are git-ignored, so check with
   `git diff --cached` anyway).
7. For bulk deletes, move the tree into `.trash/` (git-ignored) and let the user
   delete it in Finder, or delete in time-boxed chunks.
8. Run Python on our code without `-I` (it drops the repo from `sys.path`),
   e.g. `python3 -m ntg1 …`, `python3 -m unittest discover -s tests -t .`.
   The VM has no pip access and no pytest or flask.

Since Dec 21 the repository is public and `master` on GitHub is protected:
every change goes through a pull request from a branch (no direct push to
`master`).

Commit identity used so far: `TNapravnik <tomasnapravnik@seznam.cz>`, plus the
co-author/session trailer lines required by the harness.

**History was rewritten on Dec 14, 2026** (the old `work/` tree, which held
data decoded from the disc, and two home street names were taken out of
every commit, before the repository went public). Every commit got a new
hash and the root changed, so a clone made before that has an unrelated
history: `git merge`/`pull` refuses it, and it must stay that way. Never
push old history back (no `--allow-unrelated-histories`, no force-push of
an old branch). To bring an old clone over: `git fetch origin`, list your
own commits that are not on GitHub (`git log origin/master..master` shows
them all, so compare by subject), then `git reset --soft origin/master`
(the tip's files are the same) and re-commit or cherry-pick only your own
work. With the share's rules above: `git update-ref refs/heads/master
origin/master` and rebuild the index with `git read-tree HEAD`.

## Data and safety

- The source ISOs (`*.iso` in the repo root) are **read-only**. New images go
  under `outputs/` with new names; never overwrite anything.
- NAVTEQ map data (members extracted from the ISOs, `tests/fixtures/`) must
  never be committed. The repo is mirrored to GitHub.
- Generated discs must carry the original software and GPS archives unchanged
  (brick-risk rule, ROADMAP M1a).
- Use the REA plugin (Rizin backend) for firmware reverse engineering. Images
  come from `python3 -m ntg1 firmware ISO DIR`, raw SuperH, big-endian, base
  `0x0c002000`.
