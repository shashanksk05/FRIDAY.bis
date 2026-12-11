# Instructions for agents working on FRIDAY.bis

Read this before doing anything. Then read `docs/00-handoff.md` (status and next steps) and `docs/01-decisions.md` (what has been decided and why).

## How the owner wants you to work

These rules come from the owner's own instructions. Follow them strictly.

1. **Don't assume, ask.** The owner said: "do not assume anything always ask me to have clear understanding of what my intent is and my vision is." For any choice that isn't already in `docs/01-decisions.md`, ask with multiple-choice questions (2–4 options each). Mark one option "(Recommended)" and put it first, and give each option a one-line trade-off.
2. **Research first, then ask, then plan.** The owner asked for online research before decisions, and explicitly said "Don't plan anything" until the questions were answered. Don't write an implementation plan or code until the owner approves the step.
3. **Don't reopen settled decisions.** Everything in `docs/01-decisions.md` is decided. Reopen one only if new evidence contradicts it, and then present the evidence and ask.
4. **Layered and debuggable.** The owner wants "every layer of the pipeline properly separated for layer debugging": data, preprocessing, backend layers and frontend. Each layer must be runnable and inspectable on its own.
5. **Readable for everyone.** FRIDAY is for all users, not only consumers (D-103), so don't write for, or name, one particular audience. Answers must be plain-language verdict cards, with the reasoning ("why these nodes were chosen") visible in a demo-friendly way.
6. **Never commit secrets.** The Gemini key lives only in a local `.env`, which is git-ignored. This repository is **public**.

## Where things stand (short version)

- **Done:** v2 audit, research, design decisions (D-01…D-40), retrieval experiments, the scoped download list (`docs/06-download-list.md`), and the v3 skeleton with its `config` and `trace` layers plus Neo4j in Docker.
- **Waiting on the owner:** the downloaded official documents.
- **Next:** see `docs/00-handoff.md` § "Next steps".

## Environment notes

- Current machine (since session 2): macOS, Apple M2, 8 GB RAM. Repo at `~/dev/FRIDAY.bis`, outside iCloud (D-31). Tools: Python 3.13, uv, Node 24, Docker. 8 GB is tight: keep the Neo4j heap and page cache small.
- Old laptop (session 1, no longer used): Windows 11, Intel i3-1005G1, no GPU. The experiment timings in `docs/05-experiments.md` come from it.
- Gemini is used through the `google-genai` SDK with `GEMINI_API_KEY` in `.env`. The v2 model was `gemini-3.1-flash-lite`. Newer models were listed as available on 2026-12-10, including gemini-3.5-flash-lite and 3.x-flash. Choose by the golden test set (decision D-22).
- Watch out: on the old laptop a separate `GOOGLE_API_KEY` was set in the Windows environment. v2 silently fell back to it. v3 must read the key only from `.env` and say which source it used, without ever logging the value.
