# Murder Mystery Vault: site source

Static site. No framework. `build.py` reads `site.config.json` and `src/pages/*.html`, then writes `public/`.

## The one config file
Everything you will change lives in `site.config.json`:

| Key | What it does |
| --- | --- |
| `frostbrook_status` | `"coming_soon"` or `"buy"`. Flip to `"buy"` after the December 23 playtest. The page swaps the notify form for the checkout button, adds Product Offer schema and changes "Built for 9 to 12" to "Tested with 9 to 12". |
| `checkout.*` | The three Paddle checkout links (Crimson Gala, Frostbrook, bundle). Currently placeholders. |
| `forms.sample_action`, `forms.notify_action` | Form endpoints from your email tool. Currently placeholders. |
| `site.allow_indexing` | `false` while previewing (noindex meta, `Disallow: /`). Set `true` on launch day. |
| `analytics.cloudflare_web_analytics_token` | Paste the Cloudflare Web Analytics token to switch on analytics. |
| `prices` | $29 single, $49 bundle. |

Build: `python3 build.py`. The spoiler guard reads a private `spoiler_terms.txt` (gitignored, never publish it). Without that file the build still works but the guard is off. (add `--strict` to fail on warnings). Needs Python 3 only.
`python3 tools/make_images.py` regenerates placeholder art and OG cards (needs Playwright, Pillow and Chrome; dev only). The built `public/` folder already contains everything.

## Blog posts on hold
`how-to-host-a-murder-mystery-party` is live. The other three (`post-ideas.html`, `post-dinner.html`, `post-best-kit.html`) have `"hold": true` so the site doesn't publish four posts on one date, which looks like scaled content to search engines. To release one: delete `"hold": true`, set `"published"` to that day's date, rebuild. About one a week is plenty. When you release the comparison post, re-check the competitor prices and quotes in it first. When all are live, add a link to the comparison post from the how-to post.

## Deploy on Cloudflare Pages
1. Put this folder in a GitHub repo (private is fine). Do not commit secrets, there are none in it.
2. Cloudflare dashboard, Workers & Pages, Create, Pages, Connect to Git. Pick the repo.
3. Build command: `python3 build.py`. Build output directory: `public`. Environment variable: none needed (if the build picks an old Python, add `PYTHON_VERSION` = `3.11`).
4. Save and deploy. You get `your-project.pages.dev`. It stays noindex because of `allow_indexing: false` and the header in `_headers`.
5. Custom domain: Pages project, Custom domains, Set up a domain, enter `murdermysteryvault.com`. If the domain's DNS is already on Cloudflare, accept the records it proposes. If not, either move the nameservers to Cloudflare (simplest) or add a CNAME at your registrar: `www` to `your-project.pages.dev`. An apex (root) CNAME needs Cloudflare DNS.
6. Add `www.murdermysteryvault.com` as a second custom domain, then create a redirect rule from www to the root (Rules, Redirect Rules).
7. Wait for the certificate to show Active, open the site, and click through the pages.
8. Launch day: set `allow_indexing` to `true`, commit, let it rebuild. Then add the site in Google Search Console and Bing Webmaster Tools and submit `https://murdermysteryvault.com/sitemap.xml`.

## Audits to run once there is a preview URL
- Ubersuggest site audit: Site Audit, add the project, enter the pages.dev URL (or the real domain once live), run it, and sort issues by priority. Expect "noindex" notices on the preview, and on the draft legal pages by design.
- PageSpeed: open pagespeed.web.dev, run the home page, a product page and a blog post, on mobile first. Aim for green on Performance, Accessibility, Best Practices and SEO. Re-run after you swap placeholder art for real photos.
- Search Console: after launch, use URL Inspection on the home page and each product page, then request indexing.

## Only you can do these
1. Confirm you own murdermysteryvault.com at your registrar, and run a USPTO trademark search for "Murder Mystery Vault".
2. Open a Paddle account and confirm they approve a small PDF shop. Create three products, copy the checkout links into `site.config.json`, and run a test purchase.
3. Choose the email tool, make two forms (free sample, Frostbrook notify), paste the endpoints into the config, and upload `email-assets/` PDFs as the sample delivery. Write the welcome emails.
4. Set up Search Console and Bing Webmaster Tools. Claim matching TikTok, Pinterest and Instagram handles.
5. Have an attorney review the terms, refund policy, privacy policy and license. Decide the bracketed items: refund window, and whether the license allows paid-entry events (default: no).
6. Replace placeholder art with photos from a real party. Get guest consent before you film or photograph.
7. Host the Frostbrook playtest on December 23, then flip `frostbrook_status`.
8. Add real reviews only after real customers write them. The site has none, on purpose.
9. Optional: a founder name and photo on the About page. Add setup time and prop cost for Frostbrook if you want them stated (not given, so not stated).
10. Add the Cloudflare Web Analytics token.
