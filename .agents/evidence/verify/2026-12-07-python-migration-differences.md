# Python migration guide verification

The guide compares the aligned preview at `5057cc3` with the December candidate at `fba2171`. The documentation base on the named `0.0.1` branch is `37c7761`. The older package on that branch accepts `team_name`, while both packages compared in the guide accept `name`. The version number alone cannot distinguish them.

## Public differences and supporting evidence

- Independently inspected the Python module bytes in the preview wheel (SHA-256 `07249dd985b4c722b84245f0f4c3b7bb8a78d28fb0a31cbf7e9ead811062999e`) and candidate wheel (`28d31f0972c2a7fed42b077e47d45e6504fbe004fc5caa117c659ff76e198d78`). They matched the public source for their respective revisions. All 46 synchronous and 46 asynchronous control declarations matched between the archives. Both constructors and all displayed resource methods were checked. The guide uses the Python spellings on the client.
- Reconciled the caller-visible differences with the supplied December contract, the preview restrictions and previously recorded runs. Examples include the four constructor options, binding again after reconnect, the known five-versus-nine Sandbox list states, an empty successful preview update, quota memory increments, snapshot eligibility and the last warm-pool page. The five nullable warm-pool observations have the same Python types in both wheels. [Preview method results](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/5057cc3cc0b1b10b65152c7bb6480bc844afc094/.agents/evidence/verify/2026-12-05-preview-live-methods.md) · [Candidate and package comparison](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/fba21712dee3ff4bd82a7ebd134a41721f4a3e0a/.agents/evidence/verify/2026-12-05-preview-migration-retest.md)
- Three reviewers checked the Sandbox and Template workflows, the other seven resources, and the public navigation. The second round challenged the draft against response-field requirements, the scope of each network rule, page exhaustion and instance provenance. The two sources now carry byte-identical guides. The historical route inventory remains accessible at the revision it described. [Earlier technical comparison](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/fba21712dee3ff4bd82a7ebd134a41721f4a3e0a/docs/versions.md)

## Document checks

GitHub's Markdown renderer produced one table with 28 method or constructor rows and two cells per row. Each Python resource method in the first column and its asynchronous counterpart was found in both wheels. The reference for the earlier 51-operation comparison links to the original table in its historical commit.

On each documentation branch, `python scripts/check_docs.py` and `git diff --check` passed. The candidate check also verified control generation and its generated single-version reference. Both standalone worktrees omit the optional historical design pack.

This was a documentation review. No new service requests, changes to cloud resources or package publication were needed. The candidate still requires a region that accepts its control version.
