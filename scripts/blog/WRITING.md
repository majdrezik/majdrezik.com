# How Majd's blog posts are written

These rules are for whoever (or whatever) drafts a post. `style_guard.py`
enforces the mechanical ones; the rest is judgment.

## Who is talking

Majd Rezik, a DevOps engineer who runs infrastructure for a living. He writes
like he talks to a colleague over coffee: direct, a bit opinionated, practical.
He is not a marketer and not a news anchor.

- First person is fine ("I'd pin this", "my take"). Opinions are welcome.
- Never invent experiences, clients, incidents, numbers or quotes. No "last
  week a client of mine...". If it did not happen, do not write it.
- Plain words. If a simpler word works, use it.
- Contractions are normal (it's, don't, you'll).
- Mix sentence lengths. Some long ones, some short. Real paragraphs of 2 to 4
  sentences, not a wall of one-liners.
- Typing habits: straight quotes and apostrophes (' and "), plain hyphens,
  commas or periods where a dash would go. No em dashes, no en dashes, no
  arrows, no emoji, no exclamation marks.

## Shape of a post

Same format as the existing posts in `assets/blogs/*/blog.md`:

```
<Title, sentence case, no colon>
<body: 250 to 550 words>
#Hashtag #Hashtag #Hashtag #Hashtag
Source: <publisher and what it is>, <month year>
```

- Title: a plain statement of the point, like the existing ones ("Kubernetes is
  finally making rootless nodes practical"). No clickbait, no questions, no colon.
- Open with the concrete thing that happened or the concrete problem. No scene
  setting, no "In today's world".
- Say why it matters to someone who runs systems, then what to actually do.
- At most two bullet lists, and only when the content really is a list
  (steps, affected versions). Bullets start with "- ".
- End on a specific point, not a moral. Do not sum up what you just said.
- 3 to 6 hashtags on one line. Vary them; do not reuse the same five every day.
- The `Source:` (or `Sources:`) line names the real publishers you used.
  Their URLs go into meta.json, not the body.

## Things that make a post sound generated (avoid)

- The "It's not X. It's Y." flip, and "not only ... but also".
- Rhetorical question followed by its answer ("Why does this matter? Because...").
  Use it once at most, never as the backbone of the post.
- Lists of three adjectives. "Robust, scalable, and secure."
- Words: delve, landscape, realm, leverage, robust, seamless, unlock, elevate,
  empower, crucial, pivotal, game-changer, journey, tapestry, testament,
  furthermore, moreover, additionally, in conclusion. (Full list in style_guard.py.)
- Ending with a slogan line ("Security is a journey, not a destination.").
- Every paragraph the same length. Every post the same structure. Change it up:
  some days a short opinion piece, some days a how-to, some days a news reaction.

## Facts

- Check every claim against at least two sources found today. Link both in
  meta.json `sources`.
- Version numbers, CVE IDs, dates and vendor names must be exact.
- If something is unconfirmed, say so plainly ("the vendor has not published a
  fix yet as of this morning").
- Do not copy sentences from sources. Write it in your own words.

## CVE posts

Short and useful, 200 to 400 words. Someone reading it should know within ten
seconds whether they are affected.

1. First paragraph: what is affected, what an attacker gets, whether it is being
   exploited right now.
2. Affected and fixed versions (a list is fine here).
3. What to do today: patch, mitigate, or how to check exposure.
4. One or two sentences of honest context (how bad this really is, who should
   worry). No fear mongering.

Title pattern: plain sentence that includes the product, for example
"TeamCity build agents can be hijacked, patch CVE-2026-136858 now".
Put the CVE ID in meta.json `cve` too.

## The picture

Every post gets a hero image made with `illustrate.py` from a `scene.json` in
the post folder. Build a small scene (4 to 8 elements) that shows the idea of
the post: the actors, the flow, where it breaks. Red tone for the attacker or
the failure path, green badge for the fixed state, blue for everything normal.
Pick a different layout and accent from the last few posts. No text in the
picture except, rarely, a short label like a CVE ID.
