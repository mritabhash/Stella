# Local multi-agent setup

Run these PowerShell commands from the original Stella checkout. Worktrees live in the sibling Stella-Development directory. Setup reuses the shared Python environments and model files. Each worktree has its own branch and Node dependencies.

```powershell
./scripts/setup_agent_worktrees.ps1
./scripts/launch_agent.ps1 -Agent astra
./scripts/launch_agent.ps1 -Agent claude
./scripts/launch_agent.ps1 -Agent luna
```

Run each launch command in a separate terminal. Astra and Luna start Codex. Choose the available model in its model picker. Claude starts Claude Code and supports /model. The role name alone does not select a model. Use -CheckOnly to verify the executable and worktree without starting a model session.

Codex uses the existing ChatGPT login. Claude Code requires the developer to run claude auth login with their subscription. GitHub CLI requires gh auth login. Git originally had no origin. Verify the repository URL with its owner before attaching it, then verify fetch, branch permissions and an actual reviewed pull request. Remote access and hosted CI are pending.

## Taking over work

Read AGENTS.md, HANDOVER.md, TASK_REGISTRY.md and EVALUATION_REPORT.md. Check the local shared claims from your worktree. Example for a Luna fixture task:

```powershell
python scripts/agents/coordinate.py status
python scripts/agents/coordinate.py claim P1-LANG-001 --agent luna
python scripts/agents/coordinate.py checkpoint P1-LANG-001 --agent luna --note "Fixtures added; native review pending"
python scripts/agents/coordinate.py release P1-LANG-001 --agent luna --note "Ready for review"
```

Commit scoped changes and record the commit and tests in the handover. The next engineer reviews the diff and runs the fixtures in their worktree before integration. Use git merge --ff-only main to refresh an idle branch. Inspect divergence before integrating active branches.

## Shared resources and verification

The original checkout hosts Vite on 5173, calculations on 8001, the conversation adapter on 8100 and Qwen on 8099, all on loopback. Start the existing services there with scripts/start_ai_services.ps1 and npm run dev:all. Branch unit tests use that branch's code. Live browser tests use whichever checkout started the services. Coordinate restarts with other users.

The RTX 5060 has 8151 MiB VRAM. CPU fixtures can run concurrently. Use the coordinator gpu command for foreground GPU jobs after claiming a task. Check nvidia-smi for existing services because the reservation is cooperative. Models and shared environments are mutable across worktrees. Coordinate dependency changes before installation.

Run npm test, npm run test:engine, npm run build and python scripts/agents/test_coordinate.py. The live browser regression is node scripts/profile-chat-check.cjs in the original checkout. Use synthetic data only. The machine-readable model inventory is docs/ai/AI_INFRASTRUCTURE_MANIFEST.json. Beta gates and licensing gaps are in BETA_READINESS.md and LICENSE_REGISTER.md.
