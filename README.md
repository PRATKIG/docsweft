<p align="center"><img src="assets/logo.svg" width="88" alt="Docsweft logo"></p>
<h1 align="center">Docsweft</h1>
<p align="center"><b>Generates and checks llms.txt</b></p>
<p align="center">
  <a href="https://github.com/PRATKIG/docsweft/actions/workflows/tests.yml"><img src="https://github.com/PRATKIG/docsweft/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
</p>

**Docsweft is a free, open-source llms.txt generator and validator.** It crawls a website, writes the `llms.txt` file and makes a Markdown copy of every page, so AI agents can read the site without digging through HTML. It can also check an llms.txt file you already have.

## Quick answers

| Question | Answer |
|---|---|
| **What is Docsweft?** | A free command-line tool that generates and checks llms.txt |
| **Who is it for?** | Documentation teams, developers and site owners who want AI agents to read their content cleanly |
| **What do I give it?** | A website address, or an existing llms.txt |
| **What do I get?** | An `llms.txt` file, a Markdown copy of each page, or a list of problems |
| **What does it need?** | Python 3.10 or newer, plus Crawlquill, which installs itself |
| **Does it cost anything?** | No. It is open source under the MIT license, with no API key or account |

**Jump to:** [Why it exists](#why-it-exists) · [Install](#install) · [Examples](#examples) · [How it works](#how-it-works) · [Limits](#limits) · [FAQ](#faq)

## Why it exists

AI agents read websites all the time: to look up documentation, compare products or answer a question. A normal web page makes that expensive, because most of the HTML is menus, scripts and styling. The llms.txt proposal solves this with one plain file that says what the site is and links to clean Markdown versions of its pages.

Writing that file by hand is slow, and it goes out of date as soon as the site changes. Docsweft builds it from the site itself, so you can run it again after every update.

## Install

```bash
pip install git+https://github.com/PRATKIG/docsweft
```

It needs Python 3.10 or newer and installs one dependency, Crawlquill.

## Try it

With [uv](https://docs.astral.sh/uv/) you can run it without installing anything:

```bash
uvx --from git+https://github.com/PRATKIG/docsweft docsweft check https://llmstxt.org/llms.txt
```

Or, once installed:

```bash
docsweft build https://example.com -o llms
docsweft check https://llmstxt.org/llms.txt
docsweft check llms/llms.txt --links      # also request every link
```

Upload the contents of the output folder to your site root.

## Examples

### Build llms.txt for a site

Built from the five-page sample site in `examples/site`:

```text
$ docsweft build http://127.0.0.1:8123 -o /tmp/docsweft-demo --delay 0

# Kettle

> A sample command-line timer that counts down, rings once and exits.

## Pages

- [Pricing](http://127.0.0.1:8123/pricing.html.md): Kettle is free.

## Guides

- [Set a timer](http://127.0.0.1:8123/guides/brew.html.md): Durations, units and suggested brewing times.
- [Install Kettle](http://127.0.0.1:8123/guides/install.html.md): Kettle ships as one file.

## Optional

- [Privacy](http://127.0.0.1:8123/privacy.html.md): Kettle stores nothing and sends nothing.

5 pages written to /tmp/docsweft-demo/
~619 tokens of HTML -> ~115 of Markdown
```

### See the Markdown copy of a page

Each page becomes a clean Markdown file. This is the "Set a timer" page from the site above:

```text
$ cat /tmp/docsweft-demo/guides/brew.html.md

# Set a timer

Pass a duration such as `4m` or `90s`.

| Tea | Time |
| --- | --- |
| Green | 2m |
| Black | 4m |
```

### Find mistakes in an existing llms.txt

`examples/broken-llms.txt` has two planted mistakes. Docsweft gives the line number of each:

```text
$ docsweft check examples/broken-llms.txt; echo "exit code $?"

Kettle: 1 sections, 2 links
  - line 8: expected '- [title](url): note'
  - line 9: /install.html.md is already listed on line 7
exit code 1
```

## How it works

1. **Crawl** breadth-first from the start page, then the sitemap. One host only, robots.txt obeyed, with a pause between requests.
2. **Convert** each page to Markdown with [Crawlquill](https://github.com/PRATKIG/crawlquill), my HTML-to-Markdown library.
3. **Describe** each page with its meta description, or its first sentence if there is none.
4. **Group** pages by their first folder. Legal and company pages go under `Optional`, which the spec reserves for links an agent can skip.
5. **Name** the Markdown copies as the spec says: `/page.html` becomes `/page.html.md` and `/docs/` becomes `/docs/index.html.md`.

`check` reports missing titles, malformed links and duplicates with line numbers, and exits with 1 so it can run in CI.

## Limits

- Summaries are copied from the page, not written by a model. A weak meta description gives a weak entry.
- Pages rendered by JavaScript come back thin.
- Publishing llms.txt helps agents that look for it. It is not a known ranking factor.

## FAQ

### What is llms.txt?

A proposed standard: one Markdown file that tells AI agents what a site contains and links to the pages worth reading. The specification is at [llmstxt.org](https://llmstxt.org).

### How do I create an llms.txt file for my website?

Run `docsweft build https://your-site.com -o llms`, then upload the contents of the `llms` folder to your site root.

### How do I validate an llms.txt file?

Run `docsweft check` with a file or URL. It reports a missing title, malformed links and duplicates with line numbers. Add `--links` to request every link as well.

### Will llms.txt improve my Google ranking?

It is not a known ranking factor. It helps agents that look for the file.

### What does an llms.txt file look like?

A title, a one-line summary, then sections of links. Each link has a title, an address and a short note. The example above shows a complete one.

### Where do I put llms.txt?

At the root of your site, so it opens at `https://your-site.com/llms.txt`.

### What is the difference between llms.txt and robots.txt?

robots.txt says which pages crawlers may visit. llms.txt says which pages are worth reading and what they contain. They do different jobs, and you can use both.

### How many pages does it read?

50 by default. Change it with `--limit 200`.

### Does it work with any website?

It works when the server sends the text in the HTML. Sites that build their pages in the browser come back thin.

## Related work

The format comes from [AnswerDotAI/llms-txt](https://github.com/AnswerDotAI/llms-txt), which includes a parser. Docsweft is an independent generator and linter.

## More free tools

- [Crawlquill](https://github.com/PRATKIG/crawlquill) converts web pages to Markdown
- [Citesharp](https://github.com/PRATKIG/citesharp) scores a page for AI search readiness
- [Botledger](https://github.com/PRATKIG/botledger) finds AI crawlers in server logs

Found a bug or missing something? [Open an issue](https://github.com/PRATKIG/docsweft/issues).

## Development

```bash
git clone https://github.com/PRATKIG/docsweft && cd docsweft
pip install -e .
python -m unittest discover -s tests
```

## License

MIT

## About the author

Hi, I'm Prateek. I founded [SettleBuddy](https://settlebuddy.io), one AI app for your whole move to a new country. It covers visas, housing, learning the language and settling in.

Made by **Prateek Singh** ([Instagram](https://www.instagram.com/yours_trulyprateek/)), founder of **SettleBuddy** ([settlebuddy.io](https://settlebuddy.io))
