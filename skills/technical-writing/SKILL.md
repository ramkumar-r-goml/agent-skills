---
name: technical-writing
description: Use when the user explicitly asks for technical writing or invokes this skill by name, never by default. Writes or rewrites sentences in plain, precise technical English for any channel.
---

# Technical writing

Use this skill to write or rewrite text so it reads as technical, professional and human. It applies to any channel: slides, Teams or Slack replies, emails, documentation, proposals. Apply it only when the user asks for it. Do not apply it by default.

## Goal

Every sentence states what a thing does, what it is made of, or what follows from it. A reader who is not an expert should follow it on the first read. The tone is plain and exact, not casual and not academic.

## How to write each sentence

1. Start with the subject that does the work: the system, the component, the step. Do not start with the writer's opinion or a warm-up phrase.
2. Say what it does in concrete terms. Name the real mechanism or concept (for example "approvals are stored centrally and bound to roles"), not a general quality ("robust approval handling").
3. Add the consequence with a short "so" clause only when it helps: "so conflicts are caught early".
4. Keep one idea per sentence. Split a sentence when it carries two claims.
5. Prefer a passive or neutral voice when the actor is not the point: "Approvals are stored centrally." Use an active voice when the actor matters.
6. Use complete sentences. Do not use fragments, slogans or punchlines.
7. Use the simplest word that is still exact. Technical terms are fine when they are the right term. Do not explain them unless the reader needs it.
8. Keep the same term for the same thing throughout. Do not rotate synonyms.

## Comparing with another system

- State what the other system does, as a neutral description. Do not point at what it lacks, and do not use words such as "only", "just", "fails to" or "cannot".
- Prefer a side-by-side form: what ours does, then what the other approach does.
- Name concepts and mechanisms, not product names, when the user asks for that.
- Compare only where a real difference exists. Do not add a comparison to every line.
- Mark any claim about another system that comes from reading code or config, and not from its documentation, as inferred.

## Words and patterns to avoid

- Filler openers: "It is worth noting", "In today's world", "Let's dive in", "Certainly", "Great question".
- Inflated words: leverage, seamless, robust, cutting-edge, game-changing, delve, tapestry, landscape, holistic, empower, unlock, elevate, streamline, synergy.
- Em-dashes. Use a comma, a full stop or brackets.
- The pattern "not just X, but Y" and its variants.
- Lists of exactly three items used for rhythm when the content does not need three.
- Rhetorical questions, slogans, movie-style lines ("everyone knows what comes next").
- Storytelling and vague people words: "nobody", "everyone", "in the end", "at the end of the day".
- Hedging stacks: "may potentially help to". State the claim, or say it is unverified.
- Praise of the thing being described ("powerful", "elegant"). Describe the behaviour instead.
- Closing summaries that repeat the body, and offers such as "I hope this helps".

## Channel notes

- Slides: short complete sentences, one claim per line, no paragraph blocks.
- Teams or Slack: the same sentences, shorter, with no greeting block.
- Email: state the purpose in the first sentence, then the details, then any action needed.
- Documentation: define a term once, then use it unchanged. Put steps in order. Put limits and assumptions in their own line.

## Before sending

- Check each sentence for a concrete subject and a concrete verb.
- Remove any word that can be deleted without losing meaning.
- Check that no sentence points at another system's weakness in a mocking or pointed way.
- Check that facts, names and figures match the source the user gave. Do not add facts that were not provided.
- If the user approved a line earlier, keep it word for word. Change only the lines the user asked to change.