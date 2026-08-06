# Rule: Git Conventions & Workflow Standards

1. **Branch Naming Conventions**:
   - Feature branches: `feat/<short-description>` or `feat/issue-<id>`
   - Bug fixes: `fix/<short-description>` or `fix/issue-<id>`
   - Refactoring & Maintenance: `chore/<description>`, `docs/<description>`, or `refactor/<description>`

2. **Commit Message Format (Conventional Commits)**:
   - Format: `<type>(<scope>): <short description in present tense>`
   - Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`
   - Example: `feat(api): add user authentication endpoint`
   - Example: `fix(frontend): handle null response in user profile card`

3. **Pull Request & Merge Hygiene**:
   - Keep commits atomic and self-contained.
   - Rebase on the default branch (`main` or `primary`) before requesting review.
   - Do not force push to shared default branches (`main`).
