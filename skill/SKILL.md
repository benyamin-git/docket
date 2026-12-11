---
name: docket
description: Use when a project under ~/dev has an issue in docket, when the
  user says "check the docket", or when filing/fixing issues. Reads a project's
  issues in one curl; mutations need explicit approval.
---

# docket

Docket is a single-user issue board for `~/dev` projects at `:7413`.

Read a project's open issues (TSV: id, state, age, project, text):

    curl -s 'http://localhost:7413/api/issues?project=PROJECT&format=text'

All or settled:

    curl -s 'http://localhost:7413/api/issues?project=PROJECT&state=all&format=text'
    curl -s 'http://localhost:7413/api/issues?project=PROJECT&state=settled&format=text'

Projects with issue counts:

    curl -s 'http://localhost:7413/api/projects?format=text'

Create an issue:

    curl -s -X POST http://localhost:7413/api/issues \
      -H 'Content-Type: application/json' \
      -d '{"project":"PROJECT","text":"..."}'

Rules:

- JSON is the default when `format` is omitted.
- Read and create freely.
- Never settle, reopen, edit or delete without explicit user approval. Settle:
  `curl -s -X PATCH http://localhost:7413/api/issues/ID -H 'Content-Type: application/json' -d '{"state":"settled"}'`
- On another machine use `http://100.66.26.83:7413` instead of localhost.
