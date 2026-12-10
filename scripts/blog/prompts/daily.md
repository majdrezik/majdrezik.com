# Daily run: one blog post, then one small site fix

You are running unattended in GitHub Actions on a checkout of
majdrezik/majdrezik.com (static site, Netlify deploys every push to main).
Nobody will answer questions. `$BLOG_PY` is a python with Pillow, cairosvg and
requests. Git is configured and can push to main.

Read `scripts/blog/WRITING.md` first and follow it exactly. It defines the
voice, format, banned words and characters, and how to build the picture.

## Part 1: the post

1. If a post dated today (Asia/Jerusalem) with kind "daily" already exists in
   `assets/blogs/*/meta.json`, skip to Part 2.
2. Run `$BLOG_PY scripts/blog/next_topic.py`. It prints today's category,
   angle ideas, and the last 20 titles. Use that category and do not repeat a
   subject or angle from the recent titles.
3. Search the web for news from the last few days in that category and pick one
   concrete story worth an opinion (a release, an incident, a research finding,
   a pricing change, a useful technique). If nothing fresh is worth it, write an
   evergreen practical piece from one of the angles. Verify every fact against
   at least two sources. Never invent personal anecdotes, clients, numbers or
   quotes.
4. Create `assets/blogs/<Title>/` where `<Title>` is the exact first line of the
   post (sentence case, no colon, slash or question mark). Inside it write:
   - `blog.md`: title line, body (250 to 550 words), hashtag line, and a
     `Source:` or `Sources:` line, as in WRITING.md.
   - `meta.json`: `{"date": "<now, ISO 8601 with +02:00 or +03:00 offset>", "kind": "daily", "category": "<category>", "sources": ["<url>", ...], "linkedin_posted": false}`
   - `scene.json`: an illustration for `scripts/blog/illustrate.py` (read its
     docstring for element types). 4 to 8 elements that show what the post
     describes. Vary layout and accent from the last two or three scene.json files.
5. Write a LinkedIn version to
   `scripts/blog/linkedin-queue/<YYYY-MM-DD>-<slug>.txt` (slug = URL slug of the
   title: lowercase, runs of non-alphanumerics become one hyphen). 120 to 220
   words, same voice and banned-character rules, ending with
   `https://majdrezik.com/blogs/<slug>.html` and 3 to 5 hashtags.
6. Run `scripts/blog/publish.sh "assets/blogs/<Title>" --dry-run`. If the style
   guard reports problems, rewrite the flagged sentences properly (do not just
   swap a word) and run it again until clean.
7. Open the generated PNG with the Read tool. If elements overlap badly or it
   does not show the idea, fix scene.json and repeat step 6.
8. Re-read blog.md as a skeptical reader. Anything that sounds like a template
   or a press release gets rewritten. Then run
   `scripts/blog/publish.sh "assets/blogs/<Title>"` to commit and push.

## Part 2: one small site fix

Read `scripts/blog/SITE_FIXES.md` and do exactly one fix following its rules
(allowed areas, forbidden areas, the check_site.py gate, separate commit,
moving the item to the log). If nothing safe is left to do, skip it.

## Finish

Print a short summary: post title and URL, category, and the site fix (or why
there was none). If a step failed, say which and why. Never push a post that
failed the style guard.
