$ErrorActionPreference = 'Stop'

Set-Location (Join-Path $PSScriptRoot '..')

if ((git status --porcelain)) {
  throw 'Working tree is not clean. Commit the PWA/UI changes first, then run this resolver.'
}

git fetch origin
git checkout Optimization_simulation
git merge origin/main --no-commit
$mergeCode=$LASTEXITCODE

if ($mergeCode -ne 0) {
  $conflicts=@(git diff --name-only --diff-filter=U)
  if (!$conflicts.Count) { throw 'The merge failed without reporting conflict files.' }
  Write-Host 'Resolving conflicts in favor of the newer Optimization_simulation implementation:'
  $conflicts | ForEach-Object { Write-Host " - $_"; git checkout --ours -- $_; git add -- $_ }
}

git add -A
git commit -m 'Merge main and resolve incident processing conflicts'
git push origin Optimization_simulation
Write-Host 'PR #5 conflict resolution pushed. Refresh GitHub and rerun checks.'
