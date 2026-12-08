# Official Docs Policy & Knowledge Grounding

## 1. Version Pinning

Always align technical explanations and recommended practices to the **actual dependency version** used by the target repository (extracted from `pyproject.toml`, `requirements*.txt`, `package.json`, `docker-compose.yml`, `go.mod`, `Cargo.toml`, etc.):

- Record the exact or minor-pinned version (e.g., Django `5.2.x`, PostgreSQL `18`, React `18.3`) in both the lesson prose and `docs/learning/RESOURCES.md`.
- Do not cite deprecated APIs from older major versions or unreleased APIs from newer versions as if they apply to the project's current version.

## 2. Documentation Retrieval Priority

Follow this strict lookup order for every technology before writing or updating its lesson:

1. **Context7 MCP First (Preferred)**
   - Resolve the library ID and query documentation pinned to the project's dependency version.
   - Record the Context7 library ID, matched version, official documentation URL, and verification date in `docs/learning/RESOURCES.md` so future `lesson`, `add`, and `supplement` runs reuse the same version baseline.
2. **Official Web Documentation Fallback**
   - If Context7 MCP is not configured, unavailable, or returns no match for the library/version, search for and consult the **official documentation** for that exact major.minor version.
   - Prefer official docs over third-party blogs or Q&A threads; record the official URL and verification date in `docs/learning/RESOURCES.md`.
3. **Explicit Unverified Marking (Graceful Degradation)**
   - If neither Context7 nor official web docs can verify a detail (e.g., offline environment, private/internal package, or undocumented behavior), **never fabricate** official claims or URLs.
   - Attach the explicit badge `【未通过官方文档核验】` next to the affected section or statement and note what could not be verified.

## 3. Strict 3-Layer Source Separation

Never blend official guidance, project implementation, and AI commentary into one undifferentiated voice. Explicitly distinguish the three layers whenever explaining or critiquing code:

- **【官方文档/推荐】**: Verified official definitions, API behavior, and recommended practices for the pinned version (accompanied by version + link, or `【未通过官方文档核验】`).
- **【本项目实际写法】**: Objective, factual description of what the repository currently does, backed by exact file paths, line ranges, and commit SHA.
- **【AI 分析/建议】**: Engineering trade-offs, comparison between the project's implementation and official idioms, or actionable improvement suggestions.

**Hard Red Line**: Never present a project's non-standard workaround, shortcut, or anti-pattern as an official best practice.

Official links and `RESOURCES.md` are evidence and 延伸阅读. Explain the version-relevant mechanism needed to understand this lesson inside its local README or snapshot. If the repository does not establish why a particular parameter was chosen, label the explanation as teaching inference or pending verification rather than attributing intent to the author.
