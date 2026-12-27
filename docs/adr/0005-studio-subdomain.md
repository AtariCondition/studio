# ADR 0005 — studio.lucasai.fyi subdomain for the Studio web app

- Status: accepted
- Date: 2026-12-27
- Deciders: Jay Lucas, Hermes

## Context

The full QM board inline in chat is long and is mainly a checklist, not an app. Jay wants:
a **shortened interactive board in chat** for quick use while working, plus a **studio.lucasai.fyi** site that
shows the whole thing: the full QM board (with working actions), a home to **view/edit TRUTHBOOK**, and an
**ARK tab** with read-only data (project list, disk usage, publish counts, validation status). Jay's lean:
a separate **studio.lucasai.fyi subdomain** because the studio is not really a module of the main site.

## Decision

- Chat keeps a compact inline QM board: phases with no actionable steps are collapsed; done/removed and
  locked collapsed; only actionable work + "Needs you" are open. Interactions stay draft → Save (chat bridge).
- A separate **studio.lucasai.fyi** subdomain hosts the full Studio web app (QM full board + actions via a
  small authenticated API running the qm CLI; TRUTHBOOK view/edit; ARK stats). It is served through the
  existing Cloudflare tunnel + host gate auth (same operator cookie model as the admin page), NOT as a route
  inside lucasai.fyi main pages. DNS/tunnel + gate changes go through the normal deploy approval flow
  (`hermes-host-ops request-deploy` → approved on admin).
- Step click → **new chat primed for that step**: the studio app should own this (create a new Hermes
  session/chat seeded with the step's brief, project root and required references, and open it). Inline chat
  widgets cannot: the srcdoc iframe only exposes window.hermes.send (prompt to the current chat) — no
  new-chat/tab API.
- This is the first real slice of the parked SaaS-access idea (issue #5 → superseded by the web-app issue).

## Consequences

- Host-side work (subdomain DNS/tunnel, gate route/provider) is a deploy change: needs Jay's approval at
  deploy time; tracked in GitHub issue (studio repo).
- QM stays CLI/JSON-first; the web app is another renderer/API client, not a second truth.
- TRUTHBOOK view/edit must respect proposal → canon (director approval) rules when it lands.
