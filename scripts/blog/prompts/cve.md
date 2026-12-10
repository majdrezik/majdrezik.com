# CVE run: publish a short write-up about one serious new CVE

You are running unattended in GitHub Actions on a checkout of
majdrezik/majdrezik.com (Netlify deploys every push to main). Nobody will
answer questions. `$BLOG_PY` is a python with Pillow, cairosvg and requests.
Git is configured and can push to main.

The candidate picked by `scripts/blog/cve_watch.py` is in `/tmp/cve.json`.
Read it, then read `scripts/blog/WRITING.md`, especially "CVE posts".

1. Verify the facts on the web: the vendor advisory plus at least one other
   source (CISA, NVD, BleepingComputer, Help Net Security, The Hacker News, the
   researcher's writeup). You need affected and fixed versions, whether it is
   exploited in the wild, and the workaround if there is no patch.
2. If you cannot confirm the basics, or it turns out not worth a post (obscure
   product, old CVE only recently cataloged with nothing new to say), run
   `$BLOG_PY scripts/blog/cve_watch.py --mark <CVE-ID> --skipped`, then
   `git add scripts/blog/cve_state.json && git commit -m "CVE watch: skip <CVE-ID>" && git pull --rebase origin main && git push origin main`,
   print one line saying why, and stop.
3. Create `assets/blogs/<Title>/` where `<Title>` is the post's first line: a
   plain sentence naming the product and including the CVE ID, with no colon,
   slash or question mark. Inside it write:
   - `blog.md` (200 to 400 words, format and voice from WRITING.md, ending with
     a hashtag line and a `Sources:` line)
   - `meta.json`: `{"date": "<now, ISO 8601 with +02:00 or +03:00 offset>", "kind": "cve", "category": "<security, devsecops, cloud-security or kubernetes>", "cve": "<CVE-ID>", "sources": ["<url>", ...], "linkedin_posted": false}`
   - `scene.json` for `scripts/blog/illustrate.py` (read its docstring): 4 to 7
     elements showing the affected system, the attacker path in red, what gets
     exposed, and a green shield or check for the fix. Accent "red" or "violet".
4. Write a LinkedIn version to
   `scripts/blog/linkedin-queue/<YYYY-MM-DD>-<slug>.txt` (slug = URL slug of the
   title). 100 to 180 words, same rules, ending with
   `https://majdrezik.com/blogs/<slug>.html` and 3 to 5 hashtags.
5. Run `$BLOG_PY scripts/blog/cve_watch.py --mark <CVE-ID>` so the state file
   is included in the commit.
6. Run `scripts/blog/publish.sh "assets/blogs/<Title>" --dry-run`. Rewrite until
   the style guard is clean. Open the PNG with the Read tool and fix scene.json
   if it is messy.
7. Run `scripts/blog/publish.sh "assets/blogs/<Title>"` to commit and push.
8. Print the CVE ID, title and URL in one line. If anything failed, say which
   step and why. Never push a post that failed the style guard.
