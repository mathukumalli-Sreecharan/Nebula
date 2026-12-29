# Development Workflow

## Branches and reviews

Each of the five members creates a feature branch from `main` and submits changes through a pull request. The initial `main` branch contains the agreed scaffold. Keep pull requests focused on the owned module and describe contract changes and integration impacts.

## Local setup

Use the frontend and backend instructions in the root and backend READMEs. Keep environment-specific values in an ignored `.env` file and use `.env.example` as the safe reference. Do not commit generated build output, databases, recordings, or model weights.

## Working in parallel

1. Review ownership and existing contracts before changing a shared boundary.
2. Keep implementation within the relevant feature/service package.
3. Propose shared event changes in `contracts/` and coordinate with Member 1.
4. Add focused documentation alongside any future module interface.
5. Integrate through reviewed pull requests; do not push directly to `main`.

## Quality checks

As implementation begins, module owners should document and run their appropriate formatter, type checks, and tests. This scaffold does not define feature tests or claim that checks have been run.
